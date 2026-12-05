import re

padrao = re.compile(r'^[a-zA-Z0-9²³⁴⁵⁶⁷⁸⁹⁰+\-*/^.()\[\]{} ]+$')
operadores = set("+-*/^")
permitidos = {"**", "//"}


def validar(funcao):
    funcao = funcao.replace(" ", "")

    if funcao == "0":
        return (True, None, "sair")

    if len(funcao) > 30:
        return (False, "Função muito longa.", None)

    if not padrao.match(funcao):
        return (False, "Caracteres inválidos.", None)

    for a, b in zip(funcao, funcao[1:]):
        if a in operadores and b in operadores:
            if b != '-' and a + b not in permitidos:
                return (False, "Operadores consecutivos.", None)

    return (True, None, funcao)