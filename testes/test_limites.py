import unittest

from docs.python.validador import validar_limites, Limites, LIMITE_PADRAO


class TestLimites(unittest.TestCase):
    def assertValidos(self, texto, esperado=None):
        ok, erro, limites = validar_limites(texto)
        self.assertTrue(ok, f"{texto!r} deveria ser válido (erro: {erro})")
        self.assertIsNone(erro)
        self.assertIsInstance(limites, Limites)
        if esperado is not None:
            self.assertEqual(limites, esperado)

    def assertInvalidos(self, texto, mensagem):
        ok, erro, limites = validar_limites(texto)
        self.assertFalse(ok, f"{texto!r} deveria ser inválido")
        self.assertEqual(erro, mensagem)
        self.assertIsNone(limites)

    def test_vazio_usa_padrao(self):
        for texto in [None, "", "   "]:
            with self.subTest(texto=texto):
                self.assertValidos(texto, LIMITE_PADRAO)

    def test_limites_validos(self):
        casos = {
            "-10, 10, -10, 10": Limites(-10, 10, -10, 10),
            "0,5,-3,7": Limites(0, 5, -3, 7),
            "-1.5,2.5,0,100": Limites(-1.5, 2.5, 0, 100),
            "1e2, 2e2, -1e2, 1e2": Limites(100.0, 200.0, -100.0, 100.0),
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertValidos(texto, esperado)

    def test_quantidade_errada(self):
        self.assertInvalidos("-10, 10, -10",
                             "Informe 4 limites separados por vírgula: xmin, xmax, ymin, ymax.")
        self.assertInvalidos("-10, 10, -10, 10, 0",
                             "Informe 4 limites separados por vírgula: xmin, xmax, ymin, ymax.")

    def test_nao_numerico(self):
        self.assertInvalidos("a, 10, -10, 10", "Os limites devem ser números reais.")
        self.assertInvalidos("-10, x, -10, 10", "Os limites devem ser números reais.")

    def test_ordem_x_invalida(self):
        self.assertInvalidos("10, -10, -10, 10", "xmin deve ser menor que xmax.")
        self.assertInvalidos("5, 5, -10, 10", "xmin deve ser menor que xmax.")

    def test_ordem_y_invalida(self):
        self.assertInvalidos("-10, 10, 10, -10", "ymin deve ser menor que ymax.")

    def test_fora_do_intervalo(self):
        self.assertInvalidos("-1e9, 1e9, -10, 10", "Limite fora do intervalo permitido.")
        self.assertInvalidos("nan, 10, -10, 10", "Limite fora do intervalo permitido.")
        self.assertInvalidos("inf, 10, -10, 10", "Limite fora do intervalo permitido.")


if __name__ == "__main__":
    unittest.main()