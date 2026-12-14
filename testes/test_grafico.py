import unittest

import numpy as np
import sympy as sp

from docs.python.validador import Limites
from docs.python.interpretador import interpretar, interpretar_grafico
from docs.python.avaliador import avaliar_em_malha


def igual(expr, esperado):
    """Compara expr com uma expressão escrita em texto (x e y reais)."""
    x, y = sp.symbols("x y", real=True)
    alvo = sp.sympify(esperado, locals={"x": x, "y": y})
    return sp.simplify(expr - alvo) == 0


class TestGrafico(unittest.TestCase):
    def test_interpretar_grafico_retorna_expr_e_limites(self):
        expr, limites = interpretar_grafico("x**2 + 1", "-5, 5, -2, 8")
        self.assertTrue(igual(expr, "x**2 + 1"))
        self.assertEqual(limites, Limites(-5, 5, -2, 8))

    def test_interpretar_grafico_limites_vazios_usam_padrao(self):
        expr, limites = interpretar_grafico("sin(x)", "")
        self.assertTrue(igual(expr, "sin(x)"))
        self.assertEqual(limites.xmin, -10)
        self.assertEqual(limites.xmax, 10)

    def test_interpretar_grafico_expressao_invalida(self):
        with self.assertRaises(ValueError):
            interpretar_grafico("x = 2", "-10, 10, -10, 10")

    def test_interpretar_grafico_limites_invalidos(self):
        with self.assertRaises(ValueError) as ctx:
            interpretar_grafico("x**2", "10, -10, -10, 10")
        self.assertEqual(str(ctx.exception), "xmin deve ser menor que xmax.")

    def test_avaliacao_dentro_dos_limites(self):
        expr, limites = interpretar_grafico("x**2", "-2, 2, -1, 5")
        X, Y, Z = avaliar_em_malha(expr, limites, pontos=5)
        self.assertAlmostEqual(float(np.min(Z)), 0)
        self.assertAlmostEqual(float(np.max(Z)), 4)


if __name__ == "__main__":
    unittest.main()