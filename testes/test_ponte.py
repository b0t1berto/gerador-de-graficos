import math
import numpy as np
import pytest
from docs.python import ponte


def finitos(lista):
    return [v for v in lista if not math.isnan(v)]


class TestAnalisar:
    @pytest.mark.parametrize("texto,nome,corpo", [
        ("x^2", None, "x^2"),
        ("f(x) = x^2", "f", "x^2"),
        ("g(x)=sen(x)", "g", "sen(x)"),
        ("y = 2x + 3", None, "2x + 3"),
        ("H(X) = SIN(X)", "h", "sin(x)"),
        ("(x + 1)(x - 2)", None, "(x + 1)(x - 2)"),
        ("2π", None, "2pi"),
    ])
    def test_formas_aceitas(self, texto, nome, corpo):
        r = ponte.analisar(texto)
        assert r["ok"], r
        assert r["nome"] == nome
        assert r["corpo"] == corpo

    def test_latex_e_dimensao(self):
        assert ponte.analisar("x^2")["latex"] == "x^{2}"
        assert ponte.analisar("1/x")["latex"] == r"\frac{1}{x}"
        assert "\\ln" in ponte.analisar("ln(x)")["latex"]
        assert ponte.analisar("x^2")["dimensao"] == 2
        assert ponte.analisar("x^2 + y^2")["dimensao"] == 3
        assert ponte.analisar("x^2 + y^2")["variaveis"] == ["x", "y"]

    def test_constante_e_funcao_valida(self):
        r = ponte.analisar("f(x) = 5")
        assert r["ok"] and r["dimensao"] == 2

    @pytest.mark.parametrize("texto", [
        "", "   ", "sin(", "x = ", "x = 2", "foo(x)", "x++y", "x^", "((x)", "sqrt(-1)",
        "x + z", "y^2", "0", "x" * 31, '__import__("os")', "x; y", "x.real",
    ])
    def test_entradas_invalidas_voltam_com_mensagem(self, texto):
        r = ponte.analisar(texto)
        assert r["ok"] is False
        assert isinstance(r["erro"], str) and r["erro"]
        assert "Traceback" not in r["erro"]

    def test_mensagens_amigaveis(self):
        assert "f(x) = expressão" in ponte.analisar("x = 2")["erro"]
        assert "'z'" in ponte.analisar("x + z")["erro"]
        assert "em termos de x" in ponte.analisar("y^2")["erro"]
        assert ponte.analisar("x+")["erro"] == "Expressão mal formada."


class TestCurva:
    def test_parabola_confere_ponto_a_ponto(self):
        r = ponte.curva("x^2", -5, 5, 501)
        x, y = np.array(r["x"]), np.array(r["y"])
        assert r["ok"] and not r["vazio"]
        assert np.allclose(y, x ** 2, rtol=0, atol=1e-12)

    @pytest.mark.parametrize("texto,funcao", [
        ("2x + 3", lambda x: 2 * x + 3),
        ("sin(x)", np.sin),
        ("cos(x)", np.cos),
        ("exp(x)", np.exp),
        ("abs(x)", np.abs),
        ("x^3 - 4x + 2", lambda x: x ** 3 - 4 * x + 2),
        ("(x + 1)(x - 2)", lambda x: (x + 1) * (x - 2)),
    ])
    def test_funcoes_basicas(self, texto, funcao):
        r = ponte.curva(texto, -10, 10, 1000)
        x, y = np.array(r["x"]), np.array(r["y"])
        assert np.allclose(y, funcao(x), rtol=1e-12, atol=1e-12)

    def test_dominio_da_raiz_e_do_log(self):
        raiz = ponte.curva("sqrt(x)", -5, 5, 1001)
        ln = ponte.curva("ln(x)", -5, 5, 1001)
        for r, f, fora in ((raiz, np.sqrt, lambda x: x < 0), (ln, np.log, lambda x: x <= 0)):
            x, y = np.array(r["x"]), np.array(r["y"])
            assert np.isnan(y[fora(x)]).all()
            assert np.allclose(y[~fora(x)], f(x[~fora(x)]))

    def test_inverso_nao_liga_os_dois_lados(self):
        r = ponte.curva("1/x", -10, 10, 1000)
        x, y = np.array(r["x"]), np.array(r["y"])
        assert (x != 0).all()
        assert np.isnan(y).sum() >= 2
        ligados = ~np.isnan(y[:-1]) & ~np.isnan(y[1:])
        assert not np.any(ligados & (y[:-1] * y[1:] < 0))

    def test_tangente_quebra_em_cada_assintota(self):
        r = ponte.curva("tan(x)", -10, 10, 2000)
        x, y = np.array(r["x"]), np.array(r["y"])
        lacunas = x[np.isnan(y)]
        assintotas = [math.pi / 2 + k * math.pi for k in range(-3, 3)]
        for a in assintotas:
            assert np.any(np.abs(lacunas - a) < 0.05), a
        for xi in lacunas:
            assert min(abs(xi - a) for a in assintotas) < 0.1
        ligados = ~np.isnan(y[:-1]) & ~np.isnan(y[1:])
        assert not np.any(ligados & (y[:-1] * y[1:] < 0) & (np.abs(y[:-1]) > 5))

    def test_polo_sem_troca_de_sinal(self):
        r = ponte.curva("1/x^2", -10, 10, 1000)
        assert np.isnan(np.array(r["y"])).sum() >= 2

    def test_curvas_suaves_nao_sao_cortadas(self):
        for texto in ("exp(-x^2)", "sin(x)", "x^2", "2x + 1", "abs(x)", "sqrt(x)"):
            r = ponte.curva(texto, -10, 10, 1000)
            nan = np.isnan(r["y"]).sum()  # 1000 pontos: 500 com x < 0
            esperado = 500 if texto == "sqrt(x)" else 0
            assert nan == esperado, (texto, nan)

    def test_janela_sem_valores_reais_nao_e_erro(self):
        r = ponte.curva("sqrt(x)", -20, -10, 200)
        assert r["ok"] and r["vazio"]
        assert r["avisos"] == ["A função não tem valores reais nesse intervalo."]

    def test_nunca_passa_do_limite_de_valor(self):
        r = ponte.curva("tan(x)", -10, 10, 1000)
        assert np.nanmax(np.abs(r["y"])) <= 1e6

    def test_pontos_sao_limitados(self):
        assert len(ponte.curva("x", -1, 1, 10 ** 9)["x"]) == 5000
        assert len(ponte.curva("x", -1, 1, 0)["x"]) == 2

    def test_constante(self):
        r = ponte.curva("5", -3, 3, 50)
        assert r["ok"] and set(r["y"]) == {5.0}

    def test_erros_viram_mensagem(self):
        assert ponte.curva("sin(", -1, 1)["ok"] is False
        r = ponte.curva("x", 5, -5)
        assert r == {"ok": False, "erro": "xmin deve ser menor que xmax."}
        assert ponte.curva("x", -1e9, 1e9)["erro"] == "Limite fora do intervalo permitido."
        assert ponte.curva("x", float("nan"), 1)["ok"] is False

    def test_expressao_de_duas_variaveis_pede_3d(self):
        assert "3D" in ponte.curva("x + y", -1, 1)["erro"]


class TestSuperficie:
    def test_paraboloide(self):
        r = ponte.superficie("x^2 + y^2", -3, 3, -2, 2, 31)
        x, y, z = np.array(r["x"]), np.array(r["y"]), np.array(r["z"])
        assert z.shape == (31, 31) and x[0] == -3 and y[-1] == 2
        assert np.allclose(z, x[None, :] ** 2 + y[:, None] ** 2)

    def test_funcao_so_de_x_e_estendida(self):
        r = ponte.superficie("x^2", -3, 3, -2, 2, 11)
        z = np.array(r["z"])
        assert z.shape == (11, 11)
        assert np.allclose(z, z[0][None, :])

    def test_pontos_sem_valor_real_viram_nan(self):
        z = np.array(ponte.superficie("sqrt(x) + y", -2, 2, -1, 1, 21)["z"])
        assert np.isnan(z[:, :10]).all() and not np.isnan(z[:, 11:]).any()

    def test_erros(self):
        assert ponte.superficie("x + y", 1, 0, -1, 1)["ok"] is False
        assert ponte.superficie("x +", -1, 1, -1, 1)["ok"] is False


class TestJanela:
    def test_usa_a_estrutura_limites(self):
        assert ponte.validar_janela(-10, 10, -10, 10) == {"ok": True, "erro": None, "limites": [-10.0, 10.0, -10.0, 10.0]}

    def test_erros(self):
        assert ponte.validar_janela(3, 1, 0, 1)["erro"] == "xmin deve ser menor que xmax."
        assert ponte.validar_janela(0, 1, 5, 5)["erro"] == "ymin deve ser menor que ymax."