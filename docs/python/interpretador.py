import ast
import operator
import re
import sympy as sp
try:
    from .validador import validar, validar_limites
except ImportError:
    from validador import validar, validar_limites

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
SOBRESCRITOS = str.maketrans("⁰²³⁴⁵⁶⁷⁸⁹", "023456789")
COLCHETES = str.maketrans("[]{}", "()()")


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


def interpretar(texto, permitir_constante=False):
    """Converte o texto em uma expressão SymPy, sem usar eval/exec.

    Com `permitir_constante=True`, expressões sem variável (como "5") são
    aceitas e representam uma função constante.
    """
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

    if expr.has(sp.zoo, sp.nan):
        raise ValueError("Divisão por zero ou resultado indefinido.")
    if expr.has(sp.I):
        raise ValueError("A função resulta em números imaginários.")

    quantidade = len(expr.free_symbols)
    if quantidade == 0 and not permitir_constante:
        raise ValueError("A função precisa de pelo menos 1 variável.")
    if quantidade > 2:
        raise ValueError("Mais de 2 variáveis.")

    return expr


def variaveis(expr):
    """Retorna uma tupla com as variáveis da expressão (x, y)."""
    if not isinstance(expr, sp.Basic):
        raise ValueError("A função precisa conter variáveis.")
    simbolos = expr.free_symbols
    if len(simbolos) > 2:
        raise ValueError("Mais de 2 variáveis.")
    return tuple(sorted(simbolos, key=lambda s: s.name))


def interpretar_grafico(expressao, limites_texto=""):
    """Interpreta a expressão e valida os limites físicos do gráfico.

    Retorna (expressao_simbolica, Limites). Levanta ValueError quando a
    expressão ou os limites são inválidos.
    """
    expr = interpretar(expressao)
    ok, erro, limites = validar_limites(limites_texto)
    if not ok:
        raise ValueError(erro)
    return expr, limites