import re

padrao = re.compile(r'^(?=[a-zA-Z0-9\-])(?=.*[a-zA-Z])[a-zA-Z0-9²³⁴⁵⁶⁷⁸⁹⁰₀₁₂₃₄₅₆₇₈₉+\-*/^!=\[\](){}<> ]*$')
operadores = set("+-*/^!=<>")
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
            if a != '-' and b != '-':
                if a + b not in permitidos:
                    return (False, "Operadores consecutivos.", None)

    if len(set(c for c in funcao if c.isalpha())) > 2:
        return (False, "Mais de 2 variáveis.", None)

    return (True, None, funcao)   


resultado = validar("x**2 + y")
if resultado is None:
    pass
elif isinstance(resultado, tuple) and resultado[0] is True:
    pass   