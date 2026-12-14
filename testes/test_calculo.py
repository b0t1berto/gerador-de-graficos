import numpy as np
import pytest
import sympy as sp

from docs.python.malha import completar_limites
from docs.python.malha import completar_limites
from docs.python.calculo import limitar_valores, verificar_resultado, calcular
from docs.python.calculo import LIMITE_VALOR

x, y = sp.symbols("x y")


def test_completar_limites_none():
    assert completar_limites(None) == (-10, 10, -10, 10)


def test_completar_limites_parcial():
    assert completar_limites((0, None, None, 5)) == (0, 10, -10, 5)


def test_completar_limites_tamanho_errado():
    with pytest.raises(ValueError):
        completar_limites((0, 1, 2))


def test_limitar_valores_troca_gigantes_por_nan():
    original = np.array([1.0, 1e7, -1e7, np.nan])
    r = limitar_valores(original, 1e6)
    assert r[0] == 1
    assert np.isnan(r[1:]).all()
    assert original[1] == 1e7 


def test_verificar_tudo_nan_levanta_erro():
    with pytest.raises(ValueError):
        verificar_resultado(np.full(10, np.nan))


def test_verificar_um_valido_avisa():
    z = np.full(10, np.nan)
    z[3] = 1.0
    assert len(verificar_resultado(z)) == 1


def test_verificar_tudo_valido_sem_avisos():
    assert verificar_resultado(np.arange(10.0)) == []


def test_calcular_2d():
    r = calcular(x**2)
    assert r["dimensao"] == 2
    assert r["x"].shape == (1000,) and r["z"].shape == (1000,)
    assert r["y"] is None and r["avisos"] == []


def test_calcular_3d():
    r = calcular(x + y)
    assert r["dimensao"] == 3
    assert r["x"].shape == r["y"].shape == r["z"].shape == (100, 100)


def test_calcular_1_sobre_x_tem_nan_e_nao_trava():
    r = calcular(1 / x, (-1, 1, None, None), 1001)
    assert np.isnan(r["z"][500])  # x = 0


def test_calcular_sqrt_nan_nos_negativos():
    r = calcular(sp.sqrt(x), (-5, 5, None, None))
    assert np.isnan(r["z"][r["x"] < 0]).all()


def test_calcular_constante():
    r = calcular(sp.Integer(5))
    assert r["dimensao"] == 2
    assert np.all(r["z"] == 5)


def test_calcular_sem_valores_reais():
    with pytest.raises(ValueError):
        calcular(sp.sqrt(-x**2 - 1))


def test_calcular_tan_respeita_limite():
    r = calcular(sp.tan(x))
    assert np.nanmax(np.abs(r["z"])) <= LIMITE_VALOR


def test_calcular_so_y_da_erro():
    with pytest.raises(ValueError):
        calcular(y**2)


def test_calcular_variavel_desconhecida_da_erro():
    with pytest.raises(ValueError):
        calcular(sp.Symbol("z") + 1)


def test_calcular_tres_variaveis_da_erro():
    with pytest.raises(ValueError):
        calcular(x + y + sp.Symbol("z"))
