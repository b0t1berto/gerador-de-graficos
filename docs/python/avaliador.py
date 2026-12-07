import numpy as np
import sympy as sp
import calculo
from malha import gerar_malha


def avaliar(expr, valores):
    """Calcula expr nos pontos dados, trocando resultados não reais por NaN."""
    variaveis = sorted(expr.free_symbols, key=lambda s: s.name)
    f = sp.lambdify(variaveis, expr, "numpy")

    formato = np.shape(valores[0])
    entradas = [np.asarray(v, dtype=float) for v in valores[:len(variaveis)]]

    with np.errstate(all="ignore"):
        z = np.asarray(f(*entradas), dtype=complex)

    z = np.broadcast_to(z, formato)
    validos = np.isfinite(z) & (np.abs(z.imag) < 1e-9)
    return np.where(validos, z.real, np.nan)


def avaliar_em_malha(expr, limites, pontos):
    """Avalia expr na malha definida pelos limites físicos do gráfico.

    Retorna (X, Y, Z), prontos para plotagem (curva de 1 variável ou
    superfície de 2 variáveis, conforme o número de símbolos livres).
    """
    X, Y = gerar_malha(limites, pontos)
    Z = avaliar(expr, [X, Y])
    return X, Y, Z