import numpy as np
import sympy as sp
from malha import gerar_malha, gerar_pontos

NOMES_VARIAVEIS = ("x", "y")


def avaliar(expr, valores):
    """Calcula expr nos pontos dados, trocando resultados não reais por NaN.

    `valores` segue a ordem de NOMES_VARIAVEIS: valores[0] é x e valores[1] é y.
    Cada variável da expressão recebe o valor do seu próprio nome, e não o da
    sua posição na lista.
    """
    por_nome = dict(zip(NOMES_VARIAVEIS, valores))

    variaveis = sorted(expr.free_symbols, key=lambda s: s.name)
    for s in variaveis:
        if s.name not in por_nome:
            raise ValueError(
                f"Variável '{s.name}' não é suportada ou não tem valores. "
                f"Use apenas: {', '.join(NOMES_VARIAVEIS)}."
            )

    f = sp.lambdify(variaveis, expr, "numpy")

    formato = np.shape(valores[0])
    entradas = [np.asarray(por_nome[s.name], dtype=float) for s in variaveis]

    with np.errstate(all="ignore"):
        z = np.asarray(f(*entradas), dtype=complex)

    z = np.broadcast_to(z, formato)
    validos = np.isfinite(z) & (np.abs(z.imag) < 1e-9)
    return np.where(validos, z.real, np.nan)


def avaliar_em_malha(expr, limites, pontos=None):
    """Avalia expr nos pontos gerados a partir dos limites.

    `limites` = (xmin, xmax, ymin, ymax).
    Retorna sempre (X, Y, Z):
      - 0 ou 1 variável (2D): X é uma sequência, Y é None e Z tem o mesmo formato de X.
      - 2 variáveis (3D): X e Y são grades e Z tem o mesmo formato delas.
    """
    n = len(expr.free_symbols)
    if n > 2:
        nomes = ", ".join(sorted(s.name for s in expr.free_symbols))
        raise ValueError(
            f"A função tem {n} variáveis ({nomes}). "
            "Só é possível desenhar funções com 1 ou 2."
        )

    if n <= 1:
        X = gerar_pontos(limites, pontos)
        Z = avaliar(expr, [X])
        return X, None, Z

    X, Y = gerar_malha(limites, pontos)
    Z = avaliar(expr, [X, Y])
    return X, Y, Z
