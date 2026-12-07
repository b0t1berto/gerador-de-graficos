import numpy as np
import sympy as sp
import calculo
import entrada

def gerar_malha(limites, pontos):
    """Gera as grades X e Y dentro dos limites físicos (xmin, xmax, ymin, ymax)."""
    xmin, xmax, ymin, ymax = limites
    x = np.linspace(xmin, xmax, pontos)
    y = np.linspace(ymin, ymax, pontos)
    return np.meshgrid(x, y), pontos

