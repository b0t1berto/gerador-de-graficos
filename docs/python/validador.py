import re
import math
from collections import namedtuple

padrao = re.compile(r'^[a-zA-Z0-9²³⁴⁵⁶⁷⁸⁹⁰+\-*/^.()\[\]{} ]+$')
operadores = set("+-*/^")
permitidos = {"**", "//"}

Limites = namedtuple("Limites", ["xmin", "xmax", "ymin", "ymax"])
LIMITE_PADRAO = Limites(-10.0, 10.0, -10.0, 10.0)
LIMITE_ABS_MAX = 1_000_000.0


def validar(funcao):
    funcao = funcao.replace(" ", "")
    if not funcao:
        return (False, "Digite uma função.", None)
    if funcao == "0":
        return (True, None, "sair")
    if len(funcao) > 30:
        return (False, "Função muito longa.", None)
    if not padrao.match(funcao):
        return (False, "Caracteres inválidos.", None)
    pares = {")": "(", "]": "[", "}": "{"}
    for grupo in re.findall(r"[+\-*/^]+", funcao):
        if len(grupo) > 1 and grupo.endswith("-"):
            grupo = grupo[:-1]
        if len(grupo) > 1 and grupo not in permitidos:
            return (False, "Operadores consecutivos.", None)

    pilha = []
    for c in funcao:
        if c in "([{":
            pilha.append(c)
        elif c in pares:
            if not pilha or pilha.pop() != pares[c]:
                return (False, "Expressão mal formada.", None)
    if pilha:
        return (False, "Expressão mal formada.", None)

    if "()" in funcao or "[]" in funcao or "{}" in funcao:
        return (False, "Expressão mal formada.", None)

    return (True, None, funcao)


def validar_limites(texto):
    """Valida os limites físicos (janela) do gráfico na tela.

    O texto deve trazer 4 números reais separados por vírgula:
    xmin, xmax, ymin, ymax. Texto vazio usa os limites padrão.

    Retorna (ok, erro, Limites).
    """
    if texto is None or not texto.strip():
        return (True, None, LIMITE_PADRAO)

    partes = [parte.strip() for parte in texto.split(",")]
    if len(partes) != 4:
        return (
            False,
            "Informe 4 limites separados por vírgula: xmin, xmax, ymin, ymax.",
            None,
        )

    try:
        xmin, xmax, ymin, ymax = (float(parte) for parte in partes)
    except ValueError:
        return (False, "Os limites devem ser números reais.", None)

    valores = (xmin, xmax, ymin, ymax)
    for valor in valores:
        if not math.isfinite(valor) or abs(valor) > LIMITE_ABS_MAX:
            return (False, "Limite fora do intervalo permitido.", None)

    if not xmin < xmax:
        return (False, "xmin deve ser menor que xmax.", None)
    if not ymin < ymax:
        return (False, "ymin deve ser menor que ymax.", None)

    return (True, None, Limites(xmin, xmax, ymin, ymax))
