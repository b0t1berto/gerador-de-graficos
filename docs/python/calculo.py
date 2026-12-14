import numpy as np
import sympy as sp
from .interpretador import interpretar_grafico, variaveis
from .avaliador import avaliar_em_malha
from .malha import gerar_malha

xmin = -10
xmax = 10
ymin = -10
ymax = 10
pontos = 400


def calcular_grafico_2D(expressao, limites=(xmin, xmax), pontos=pontos):
    """Calcula os valores de Y para a expressão dada, dentro dos limites e pontos especificados.

    Retorna (X, Y), prontos para plotagem (curva de 1 variável).
    """
    if not isinstance(limites, (list, tuple)) or len(limites) != 2:
        raise ValueError("Limites devem ser uma tupla ou lista com 2 elementos.")
    if limites[0] >= limites[1]:
        raise ValueError("O limite inferior deve ser menor que o limite superior.")
    if pontos <= 0:
        raise ValueError("O número de pontos deve ser positivo.")
    if pontos > 1000:
        raise ValueError("O número de pontos não pode ser maior que 1000.")
    if not isinstance(expressao, str):
        raise ValueError("A expressão deve ser uma string.")
    if not expressao.strip():
        raise ValueError("A expressão não pode ser vazia.")
    if len(variaveis(interpretar_grafico(expressao)[0])) > 1:
        raise ValueError("A expressão deve conter apenas uma variável para gráficos 2D.")
    
    x_min, x_max = limites
    limites_texto = f"{x_min}, {x_max}, {ymin}, {ymax}"

    expr, limites = interpretar_grafico(expressao, limites_texto)
    X, Y = gerar_malha(limites, pontos)
    Z = avaliar_em_malha(expr, limites, pontos)[2]
    return X[0], Z[0]


def calcular_grafico_3D(expressao, limites=(xmin, xmax, ymin, ymax), pontos=pontos):
    """Calcula os valores de Z para a expressão dada, dentro dos limites e pontos especificados.

    Retorna (X, Y, Z), prontos para plotagem (curva de 1 variável ou
    superfície de 2 variáveis, conforme o número de símbolos livres).
    """
    if not isinstance(limites, (list, tuple)) or len(limites) != 4:
        raise ValueError("Limites devem ser uma tupla ou lista com 4 elementos.")
    if limites[0] >= limites[1] or limites[2] >= limites[3]:
        raise ValueError("Os limites inferiores devem ser menores que os limites superiores.")
    if pontos <= 0:
        raise ValueError("O número de pontos deve ser positivo.")
    if pontos > 1000:
        raise ValueError("O número de pontos não pode ser maior que 1000.")
    if not isinstance(expressao, str):
        raise ValueError("A expressão deve ser uma string.")
    if not expressao.strip():
        raise ValueError("A expressão não pode ser vazia.")
    if len(variaveis(interpretar_grafico(expressao)[0])) != 2:
        raise ValueError("A expressão deve conter exatamente duas variáveis para gráficos 3D.")
    
    expr, limites = interpretar_grafico(expressao, limites)
    X, Y, Z = avaliar_em_malha(expr, limites, pontos)
    return X, Y, Z