import unittest

from docs.python.validador import validar


class TestValidador(unittest.TestCase):
    def assertValida(self, texto, esperado=None):
        ok, erro, funcao = validar(texto)
        self.assertTrue(ok, f"{texto!r} deveria ser válida (erro: {erro})")
        self.assertIsNone(erro)
        if esperado is not None:
            self.assertEqual(funcao, esperado)

    def assertInvalida(self, texto, mensagem):
        ok, erro, funcao = validar(texto)
        self.assertFalse(ok, f"{texto!r} deveria ser inválida")
        self.assertEqual(erro, mensagem)
        self.assertIsNone(funcao)

    def test_entradas_validas(self):
        for texto in ["x**2 + y", "sin(x)", "(x+1)^2", "5", "2x", "x²",
                      "[x+1]*{y}", "x//2", "2.5x", "x**-2", "x*-y", "-x"]:
            with self.subTest(texto=texto):
                self.assertValida(texto)

    def test_remove_espacos(self):
        self.assertValida("x ** 2 + y", "x**2+y")

    def test_zero_sai(self):
        ok, erro, funcao = validar("0")
        self.assertEqual((ok, erro, funcao), (True, None, "sair"))

    def test_zero_com_espacos_sai(self):
        self.assertEqual(validar(" 0 ")[2], "sair")

    def test_zero_dentro_de_expressao_nao_sai(self):
        self.assertValida("x+0", "x+0")
        self.assertValida("10", "10")

    def test_vazio(self):
        for texto in ["", "   "]:
            with self.subTest(texto=texto):
                self.assertInvalida(texto, "Digite uma função.")

    def test_muito_longa(self):
        self.assertValida("x" * 30)
        self.assertInvalida("x" * 31, "Função muito longa.")

    def test_tamanho_conta_sem_espacos(self):
        self.assertValida("x + " * 7 + "x")  # 22 caracteres sem espaços

    def test_caracteres_invalidos(self):
        for texto in ["x=2", "x!", "x<2", "x>2", "x,y", "x;y", "x_1",
                      '__import__("os")', "x'", "x%2", "x@y", "x\ny", "₁"]:
            with self.subTest(texto=texto):
                self.assertInvalida(texto, "Caracteres inválidos.")

    def test_operadores_consecutivos(self):
        for texto in ["x++y", "x+*y", "x*/y", "x^*2", "x///2", "x**/2"]:
            with self.subTest(texto=texto):
                self.assertInvalida(texto, "Operadores consecutivos.")

    def test_operadores_permitidos(self):
        for texto in ["x**2", "x//2", "x*-y", "x+-y", "x--y", "x/-2"]:
            with self.subTest(texto=texto):
                self.assertValida(texto)


if __name__ == "__main__":
    unittest.main()
