import ast
import operator
import re
import sympy as sp
from entrada import validar

SOBRESCRITOS = str.maketrans("⁰²³⁴⁵⁶⁷⁸⁹", "023456789")
COLCHETES = str.maketrans("[]{}", "()()")

x, y = sp.symbols("x y", real=True)

NOMES = {"x": x, "y": y, "pi": sp.pi, "e": sp.E}

FUNCOES = {
    "sin": sp.sin, "sen": sp.sin, "cos": sp.cos,
    "tan": sp.tan, "tg": sp.tan, "sqrt": sp.sqrt, "raiz": sp.sqrt,
    "log": sp.log, "ln": sp.log, "exp": sp.exp, "abs": sp.Abs,
}

OPERADORES = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Pow: operator.pow, ast.FloorDiv: operator.floordiv,
}


def preparar(texto):
    texto = re.sub(r"[⁰²³⁴⁵⁶⁷⁸⁹]+",
                   lambda m: "**" + m.group().translate(SOBRESCRITOS), texto)
    texto = texto.translate(COLCHETES).replace("^", "**")
    texto = re.sub(r"(\d|\))(?=[a-zA-Z(])", r"\1*", texto)
    texto = re.sub(r"\)(?=\d)", ")*", texto)
    return texto



def converter(no):
    if isinstance(no, ast.Constant) and type(no.value) in (int, float):
        if abs(no.value) > 1_000_000:
            raise ValueError("Número grande demais.")
        return sp.Rational(str(no.value))

    if isinstance(no, ast.Name) and no.id in NOMES:
        return NOMES[no.id]

    if isinstance(no, ast.UnaryOp) and isinstance(no.op, (ast.UAdd, ast.USub)):
        valor = converter(no.operand)
        return -valor if isinstance(no.op, ast.USub) else valor

    if isinstance(no, ast.BinOp) and type(no.op) in OPERADORES:
        a, b = converter(no.left), converter(no.right)
        if isinstance(no.op, ast.Pow) and b.is_number:
            if abs(b.evalf()) > 100 or (a.is_number and abs(a.evalf()) > 1_000_000):
                raise ValueError("Potência grande demais.")
        return OPERADORES[type(no.op)](a, b)

    if (isinstance(no, ast.Call) and isinstance(no.func, ast.Name)
            and no.func.id in FUNCOES and len(no.args) == 1 and not no.keywords):
        return FUNCOES[no.func.id](converter(no.args[0]))
    
    if isinstance(no, ast.Name) and len(no.id) == 1:
        return sp.Symbol(no.id, real=True)

    raise ValueError("A expressão contém algo não permitido.")


def interpretar(texto):
    ok, erro, funcao = validar(texto)
    if not ok:
        raise ValueError(erro)
    if funcao == "sair":
        return None

    try:
        arvore = ast.parse(preparar(funcao), mode="eval")
    except SyntaxError:
        raise ValueError("Expressão mal formada.")

    expr = converter(arvore.body)
    if len(expr.free_symbols) > 2:
        raise ValueError("Mais de 2 variáveis.")
    return expr


if __name__ == "__main__":
    while True:
        try:
            expr = interpretar(input("f = (0 para sair) "))
        except ValueError as erro:
            print("Erro:", erro)
            continue

        if expr is None:
            break

        tipo = "3D" if len(expr.free_symbols) == 2 else "2D"
        print(f"{expr}  ->  gráfico {tipo}")