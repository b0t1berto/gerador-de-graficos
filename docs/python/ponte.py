"""Ponte entre a interface (JavaScript) e o mecanismo matemático.

Este módulo é a única porta de entrada usada pela interface. Ele não calcula
nada por conta própria: recebe o texto digitado, reaproveita o interpretador
(AST), o validador, o avaliador e o cálculo já existentes e devolve apenas
dicionários simples (texto, números e listas), fáceis de enviar ao JavaScript.

Nenhuma função aqui usa eval/exec. Toda função devolve {"ok": False, "erro": ...}
em vez de levantar exceção, com mensagens em português para o usuário final.
"""
import re
from functools import lru_cache

import numpy as np
import sympy as sp

from calculo import calcular
from curvas import ESCALA_PADRAO, quebrar_descontinuidades
from interpretador import interpretar
from malha import PONTOS_MAX_2D, PONTOS_MAX_3D, gerar_malha
from validador import validar_limites

_DEFINICAO = re.compile(
    r"^\s*([a-z][a-z0-9]{0,7})\s*\(\s*(?:x|y|x\s*,\s*y)\s*\)\s*=(?!=)(.*)$")

_EIXO = re.compile(r"^\s*([yz])\s*=(?!=)(.*)$")

_SUBSTITUICOES = str.maketrans({
    "×": "*", "·": "*", "−": "-", "–": "-", "÷": "/",
    " ": " ",
})

_MENSAGEM_SEM_VALOR = "A função não tem valores reais nesse intervalo."


def _separar_nome(texto):
    """Separa "f(x) = x^2" em ("f", "x^2"). Sem prefixo, o nome é None."""
    texto = (texto or "").strip().translate(_SUBSTITUICOES).lower()
    texto = re.sub(r"π\s*(?=[a-z0-9(])", "pi*", texto).replace("π", "pi")
    for padrao in (_DEFINICAO, _EIXO):
        m = padrao.match(texto)
        if m:
            nome = m.group(1)
            return (None if nome in ("y", "z") else nome), m.group(2).strip()
    return None, texto


@lru_cache(maxsize=128)
def _interpretar(corpo):
    """Interpreta o texto (sem nome). Retorna (expr, None) ou (None, erro)."""
    if "=" in corpo:
        return None, "Use o formato f(x) = expressão, ou digite só a expressão."
    try:
        expr = interpretar(corpo, permitir_constante=True)
    except ValueError as erro:
        return None, str(erro)
    except (RecursionError, OverflowError, TypeError, ZeroDivisionError):
        return None, "Não foi possível interpretar essa expressão."
    if expr is None:  # "0" é o comando de sair do programa original
        return None, "Digite uma função que dependa de x, por exemplo: x^2."
    nomes = {s.name for s in expr.free_symbols}
    desconhecidas = sorted(nomes - {"x", "y"})
    if desconhecidas:
        return None, (f"Variável '{desconhecidas[0]}' não é suportada. "
                      "Use apenas x (e y, para superfícies 3D).")
    if nomes == {"y"}:
        return None, "Escreva a função em termos de x, por exemplo: f(x) = x^2."
    return expr, None


def _latex(expr):
    try:
        return sp.latex(expr, ln_notation=True)
    except Exception:
        return str(expr)


def analisar(texto):
    """Interpreta e valida uma expressão digitada.

    Retorna {"ok", "erro", "nome", "corpo", "latex", "dimensao", "variaveis"}.
    `dimensao` é 2 para y = f(x) (inclui constantes) e 3 para z = f(x, y).
    """
    nome, corpo = _separar_nome(texto)
    expr, erro = _interpretar(corpo)
    if erro:
        return {"ok": False, "erro": erro}
    variaveis = sorted(s.name for s in expr.free_symbols)
    return {
        "ok": True,
        "erro": None,
        "nome": nome,
        "corpo": corpo,
        "latex": _latex(expr),
        "dimensao": 3 if len(variaveis) == 2 else 2,
        "variaveis": variaveis,
    }


def validar_janela(xmin, xmax, ymin, ymax):
    """Valida os limites da janela usando o validador original."""
    ok, erro, limites = validar_limites(f"{xmin!r}, {xmax!r}, {ymin!r}, {ymax!r}")
    if not ok:
        return {"ok": False, "erro": erro}
    return {"ok": True, "erro": None, "limites": list(limites)}


def _preparar(texto, xmin, xmax, ymin, ymax):
    nome, corpo = _separar_nome(texto)
    expr, erro = _interpretar(corpo)
    if erro:
        return None, None, erro
    janela = validar_janela(xmin, xmax, ymin, ymax)
    if not janela["ok"]:
        return None, None, janela["erro"]
    return expr, tuple(janela["limites"]), None


def curva(texto, xmin, xmax, pontos=2000, escala_y=ESCALA_PADRAO):
    """Calcula y = f(x) em [xmin, xmax].

    Pontos sem valor real e polos (1/x, tan x...) viram NaN, de modo que a
    interface não ligue os dois lados da descontinuidade.
    Retorna {"ok", "erro", "x", "y", "avisos", "vazio"}.
    """
    expr, limites, erro = _preparar(texto, xmin, xmax, -10, 10)
    if erro:
        return {"ok": False, "erro": erro}
    if len(expr.free_symbols) == 2:
        return {"ok": False, "erro": "Essa expressão usa x e y: use a visualização 3D."}
    try:
        pontos = int(min(max(pontos, 2), PONTOS_MAX_2D))
        r = calcular(expr, limites, pontos, exigir_validos=False)
    except ValueError as erro:
        return {"ok": False, "erro": str(erro)}
    z = quebrar_descontinuidades(r["z"], max(float(escala_y), 1e-9))
    vazio = bool(np.isnan(z).all())
    return {
        "ok": True, "erro": None,
        "x": r["x"].tolist(), "y": z.tolist(),
        "avisos": r["avisos"], "vazio": vazio,
    }


def superficie(texto, xmin, xmax, ymin, ymax, pontos=80):
    """Calcula z = f(x, y) em uma grade. Funções só de x são estendidas em y.

    Retorna {"ok", "erro", "x", "y", "z", "avisos", "vazio"}, com x e y
    unidimensionais e z como lista de linhas (uma por valor de y).
    """
    expr, limites, erro = _preparar(texto, xmin, xmax, ymin, ymax)
    if erro:
        return {"ok": False, "erro": erro}
    try:
        pontos = int(min(max(pontos, 2), PONTOS_MAX_3D))
        r = calcular(expr, limites, pontos, exigir_validos=False)
        if r["dimensao"] == 2:
            X, Y = gerar_malha(limites, pontos)
            z = np.tile(r["z"], (pontos, 1))
            x1, y1 = X[0, :], Y[:, 0]
        else:
            x1, y1, z = r["x"][0, :], r["y"][:, 0], r["z"]
    except ValueError as erro:
        return {"ok": False, "erro": str(erro)}
    return {
        "ok": True, "erro": None,
        "x": x1.tolist(), "y": y1.tolist(), "z": z.tolist(),
        "avisos": r["avisos"], "vazio": bool(np.isnan(z).all()),
    }