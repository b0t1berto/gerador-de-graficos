import unittest

import numpy as np
import sympy as sp

from docs.python.avaliador import gerar_malha, avaliar_em_malha
from docs.python.validador import Limites
from docs.python.interpretador import interpretar


class TestAvaliador(unittest.TestCase):
    def test_gerar_malha_respeita_limites(self):
        limites = Limites(0, 2, -1, 1)
        X, Y = gerar_malha(limites, pontos=5)
        self.assertEqual(X.shape, (5, 5))
        self.assertEqual(Y.shape, (5, 5))
        self.assertAlmostEqual(float(X.min()), 0)
        self.assertAlmostEqual(float(X.max()), 2)
        self.assertAlmostEqual(float(Y.min()), -1)
        self.assertAlmostEqual(float(Y.max()), 1)

    def test_avaliar_em_malha_uma_variavel(self):
        expr = interpretar("x**2")
        limites = Limites(-2, 2, -10, 10)
        X, Y, Z = avaliar_em_malha(expr, limites, pontos=9)
        self.assertEqual(Z.shape, (9, 9))
        # x**2 em x=0 -> 0; em x=2 ou -2 -> 4
        self.assertAlmostEqual(float(np.min(Z)), 0)
        self.assertAlmostEqual(float(np.max(Z)), 4)

    def test_avaliar_em_malha_duas_variaveis(self):
        expr = interpretar("x + y")
        limites = Limites(0, 1, 0, 1)
        X, Y, Z = avaliar_em_malha(expr, limites, pontos=3)
        self.assertAlmostEqual(float(np.min(Z)), 0)
        self.assertAlmostEqual(float(np.max(Z)), 2)

    def test_nao_reais_viram_nan(self):
        expr = interpretar("1/x")
        limites = Limites(-1, 1, -1, 1)
        X, Y, Z = avaliar_em_malha(expr, limites, pontos=5)
        # em x=0 deve ser NaN
        centro = Z.shape[0] // 2
        self.assertTrue(np.isnan(Z[centro, centro]))


if __name__ == "__main__":
    unittest.main()