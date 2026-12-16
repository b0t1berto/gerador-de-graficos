import numpy as np

from avaliador import avaliar_em_malha
from malha import completar_limites

LIMITE_VALOR = 1e6
FRACAO_AVISO_NAN = 0.9


def limitar_valores(z, limite=LIMITE_VALOR):
    """Devolve uma cópia de z com NaN onde |z| > limite."""
    copia = np.array(z, dtype=float)
    with np.errstate(all="ignore"):
        copia[np.abs(copia) > limite] = np.nan
    return copia


def verificar_resultado(z):
    """Confere se sobraram pontos válidos em z.

    Levanta ValueError se nenhum ponto for válido.
    Retorna uma lista de avisos (vazia se estiver tudo certo).
    """
    z = np.asarray(z, dtype=float)
    validos = int(np.count_nonzero(~np.isnan(z)))

    if validos == 0:
        raise ValueError("A função não tem valores reais nesse intervalo.")

    avisos = []
    if validos == 1:
        avisos.append("Quase nenhum ponto válido: o gráfico pode ficar vazio.")
    elif (z.size - validos) / z.size > FRACAO_AVISO_NAN:
        avisos.append("A maior parte do intervalo não tem valores reais.")
    return avisos


def calcular(expr, limites=None, pontos=None, exigir_validos=True):
    """Calcula os pontos do gráfico de expr.

    `limites` = (xmin, xmax, ymin, ymax); cada valor pode ser None (usa o padrão).
    Retorna um dicionário sempre com as mesmas chaves:
      "dimensao": 2 ou 3
      "x": sequência (2D) ou grade (3D)
      "y": None (2D) ou grade (3D)
      "z": array com NaN nos pontos inválidos
      "avisos": lista de textos
    Levanta ValueError com mensagem clara se algo estiver errado.

    Com `exigir_validos=False`, uma janela sem nenhum valor real não é erro:
    devolve apenas os NaN e um aviso (útil ao arrastar o gráfico para fora
    do domínio da função).
    """
    limites = completar_limites(limites)
    X, Y, Z = avaliar_em_malha(expr, limites, pontos)
    Z = limitar_valores(Z)
    try:
        avisos = verificar_resultado(Z)
    except ValueError as erro:
        if exigir_validos:
            raise
        avisos = [str(erro)]

    dimensao = 2 if Y is None else 3

    if Z.shape != X.shape or (Y is not None and Y.shape != X.shape):
        raise ValueError("Erro interno: X, Y e Z com formatos diferentes.")

    return {"dimensao": dimensao, "x": X, "y": Y, "z": Z, "avisos": avisos}