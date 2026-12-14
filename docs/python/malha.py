import math

import numpy as np

PONTOS_PADRAO_2D = 1000
PONTOS_PADRAO_3D = 100
PONTOS_MAX_2D = 5000
PONTOS_MAX_3D = 300
LIMITES_PADRAO = (-10, 10, -10, 10)


def _validar_limite(minimo, maximo, nome):
    for valor in (minimo, maximo):
        if isinstance(valor, bool) or not isinstance(valor, (int, float, np.integer, np.floating)):
            raise ValueError(f"Os limites de {nome} precisam ser números.")
        if not math.isfinite(valor):
            raise ValueError(f"Os limites de {nome} precisam ser finitos.")
    if minimo >= maximo:
        raise ValueError(f"O valor mínimo de {nome} precisa ser menor que o máximo.")


def _validar_pontos(pontos, padrao, maximo):
    if pontos is None:
        return padrao
    if isinstance(pontos, bool) or not isinstance(pontos, (int, np.integer)):
        raise ValueError("A quantidade de pontos precisa ser um número inteiro.")
    if pontos < 2:
        raise ValueError("A quantidade de pontos precisa ser pelo menos 2.")
    if pontos > maximo:
        raise ValueError(f"A quantidade de pontos não pode passar de {maximo}.")
    return pontos


def gerar_pontos(limites, pontos=None):
    """2D: devolve os valores de x, igualmente espaçados."""
    xmin, xmax = limites[0], limites[1]
    _validar_limite(xmin, xmax, "x")
    pontos = _validar_pontos(pontos, PONTOS_PADRAO_2D, PONTOS_MAX_2D)
    return np.linspace(xmin, xmax, pontos)


def gerar_malha(limites, pontos=None):
    """3D: devolve as grades (X, Y), cada uma com formato (pontos, pontos)."""
    xmin, xmax, ymin, ymax = limites
    _validar_limite(xmin, xmax, "x")
    _validar_limite(ymin, ymax, "y")
    pontos = _validar_pontos(pontos, PONTOS_PADRAO_3D, PONTOS_MAX_3D)
    return np.meshgrid(np.linspace(xmin, xmax, pontos), np.linspace(ymin, ymax, pontos))


def completar_limites(limites):
    if limites is None:
        return LIMITES_PADRAO
    if len(limites) != 4:
        raise ValueError("Os limites precisam ser uma tupla de 4 números: (xmin, xmax, ymin, ymax).")
    return tuple(p if v is None else v for v, p in zip(limites, LIMITES_PADRAO))

