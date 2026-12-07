import numpy as np
import sympy as sp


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


def gerar_malha(limites, pontos=400):
    """Gera as grades X e Y dentro dos limites físicos (xmin, xmax, ymin, ymax)."""
    xmin, xmax, ymin, ymax = limites
    x = np.linspace(xmin, xmax, pontos)
    y = np.linspace(ymin, ymax, pontos)
    return np.meshgrid(x, y)


def avaliar_em_malha(expr, limites, pontos=400):
    """Avalia expr na malha definida pelos limites físicos do gráfico.

    Retorna (X, Y, Z), prontos para plotagem (curva de 1 variável ou
    superfície de 2 variáveis, conforme o número de símbolos livres).
    """
    X, Y = gerar_malha(limites, pontos)
    Z = avaliar(expr, [X, Y])
    return X, Y, Z