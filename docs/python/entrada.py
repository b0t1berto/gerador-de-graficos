import re

padrao = re.compile(r'^[a-zA-Z0-9²³⁴⁵⁶⁷⁸⁹⁰+\-*/^.()\[\]{} ]+$')
operadores = set("+-*/^")
permitidos = {"**", "//"}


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
