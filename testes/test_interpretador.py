import unittest

import sympy as sp

from docs.python.interpretador import interpretar, preparar, x, y


def igual(expr, esperado):
    """Compara expr com uma expressão escrita em texto (x e y reais)."""
    alvo = sp.sympify(esperado, locals={"x": x, "y": y})
    return sp.simplify(expr - alvo) == 0


class TestPreparar(unittest.TestCase):
    def test_multiplicacao_implicita(self):
        casos = {
            "2x": "2*x", "2(x+1)": "2*(x+1)", "(x+1)(x-1)": "(x+1)*(x-1)",
            "(x+1)2": "(x+1)*2", "2sin(x)": "2*sin(x)",
        }
        for entrada, esperado in casos.items():
            with self.subTest(entrada=entrada):
                self.assertEqual(preparar(entrada), esperado)

    def test_potencias(self):
        self.assertEqual(preparar("x^2"), "x**2")
        self.assertEqual(preparar("x²"), "x**2")
        self.assertEqual(preparar("x²³"), "x**23")
        self.assertEqual(preparar("(x+1)²"), "(x+1)**2")

    def test_colchetes_e_chaves(self):
        self.assertEqual(preparar("[x+1]*{y}"), "(x+1)*(y)")


class TestInterpretar(unittest.TestCase):
    def assertErro(self, texto, mensagem):
        with self.assertRaises(ValueError) as ctx:
            interpretar(texto)
        self.assertEqual(str(ctx.exception), mensagem)

    def test_expressoes_basicas(self):
        casos = {
            "x**2 + 1": "x**2 + 1", "2x^2+1": "2*x**2 + 1",
            "(x+1)^2": "(x+1)**2", "(x+1)²": "(x+1)**2",
            "x²³": "x**23", "2(x+1)": "2*x + 2",
            "(x+1)(x-1)": "x**2 - 1", "[x+1]*{y}": "(x+1)*y",
            "2.5x": "5*x/2", "-x": "-x", "x/2": "x/2", "x**-2": "1/x**2",
            "x*-y": "-x*y", "x//2": "floor(x/2)",
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertTrue(igual(interpretar(texto), esperado))

    def test_funcoes(self):
        casos = {
            "sin(x)": "sin(x)", "sen(x)": "sin(x)", "cos(x)": "cos(x)",
            "tg(x)": "tan(x)", "sqrt(x)": "sqrt(x)", "raiz(x)": "sqrt(x)",
            "ln(x)": "log(x)", "exp(x)": "exp(x)", "abs(x)": "Abs(x)",
            "sen(x)+cos(y)": "sin(x)+cos(y)",
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertTrue(igual(interpretar(texto), esperado))

    def test_constantes(self):
        self.assertTrue(igual(interpretar("pi*x"), "pi*x"))
        self.assertTrue(igual(interpretar("e*x"), "E*x"))

    def test_variaveis(self):
        self.assertEqual(interpretar("x**2").free_symbols, {x})
        self.assertEqual(interpretar("x + y").free_symbols, {x, y})
        self.assertEqual({s.name for s in interpretar("2a + b").free_symbols},
                         {"a", "b"})

    def test_zero_sai(self):
        self.assertIsNone(interpretar("0"))

    def test_erros_do_validador(self):
        self.assertErro("", "Digite uma função.")
        self.assertErro("x" * 31, "Função muito longa.")
        self.assertErro("x=2", "Caracteres inválidos.")
        self.assertErro("x!", "Caracteres inválidos.")
        self.assertErro('__import__("os")', "Caracteres inválidos.")
        self.assertErro("x++y", "Operadores consecutivos.")

    def test_quantidade_de_variaveis(self):
        self.assertErro("x+y+z", "Mais de 2 variáveis.")
        self.assertErro("5", "A função precisa de pelo menos 1 variável.")
        self.assertErro("2+3", "A função precisa de pelo menos 1 variável.")
        self.assertErro("x - x", "A função precisa de pelo menos 1 variável.")
        self.assertErro("pi", "A função precisa de pelo menos 1 variável.")

    def test_divisao_por_zero(self):
        for texto in ["1/0", "x/0"]:
            with self.subTest(texto=texto):
                self.assertErro(texto, "Divisão por zero ou resultado indefinido.")

    def test_imaginarios(self):
        self.assertErro("sqrt(-1)", "A função resulta em números imaginários.")
        self.assertErro("x + sqrt(-4)", "A função resulta em números imaginários.")

    def test_sqrt_de_variavel_e_aceito(self):
        self.assertTrue(igual(interpretar("sqrt(x)"), "sqrt(x)"))

    def test_expressao_mal_formada(self):
        for texto in ["(x", "x)", "x+", "*x", "()"]:
            with self.subTest(texto=texto):
                with self.assertRaises(ValueError):
                    interpretar(texto)

    def test_nomes_e_funcoes_nao_permitidos(self):
        for texto in ["xy", "sin", "foo(x)", "sin(x,y)", "x.real", "x.y"]:
            with self.subTest(texto=texto):
                with self.assertRaises(ValueError):
                    interpretar(texto)

    def test_limites_de_seguranca(self):
        self.assertErro("9^9^9", "Potência grande demais.")
        self.assertErro("((9^99)^99)^99", "Potência grande demais.")
        self.assertErro("2^101", "Potência grande demais.")
        self.assertErro("x+10000000", "Número grande demais.")

    def test_potencia_no_limite(self):
        self.assertTrue(igual(interpretar("x**100"), "x**100"))
        
    def test_parenteses_mal_formados(self):
        for texto in ["(x", "x)", "((x)", "(x))", "()", ")x(", "(x]", "[x+1)", "{x)"]:
            with self.subTest(texto=texto):
                self.assertErro(texto, "Expressão mal formada.")


if __name__ == "__main__":
    unittest.main()
