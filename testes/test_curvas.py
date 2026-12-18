import numpy as np
from docs.python.curvas import quebrar_descontinuidades


def test_nao_altera_o_original():
    z = np.array([1.0, 2.0, 100.0, -100.0, -2.0, -1.0])
    copia = z.copy()
    quebrar_descontinuidades(z)
    assert np.array_equal(z, copia)


def test_polo_com_troca_de_sinal_vira_nan():
    z = np.array([-1.0, -3.0, -30.0, 30.0, 3.0, 1.0])
    r = quebrar_descontinuidades(z)
    assert np.isnan(r[2:4]).all() and not np.isnan(r[[0, 1, 4, 5]]).any()


def test_passagem_suave_por_zero_nao_quebra():
    z = np.array([-3.0, -2.0, -1.0, 1.0, 2.0, 3.0])
    assert not np.isnan(quebrar_descontinuidades(z)).any()


def test_pico_suave_nao_quebra():
    x = np.linspace(-3, 3, 13)
    assert not np.isnan(quebrar_descontinuidades(np.exp(-x ** 2))).any()


def test_polo_sem_troca_de_sinal_exige_valor_grande():
    z = np.array([1.0, 2.0, 40.0, 40.0, 2.0, 1.0])
    assert np.isnan(quebrar_descontinuidades(z, escala=20)[2:4]).all()
    assert not np.isnan(quebrar_descontinuidades(z, escala=100)).any()


def test_nan_existente_e_curvas_curtas():
    z = np.array([np.nan, 1.0, np.nan])
    assert np.array_equal(quebrar_descontinuidades(z), z, equal_nan=True)
    assert quebrar_descontinuidades(np.array([1.0, -1.0])).tolist() == [1.0, -1.0]


def test_degrau_nao_e_polo():
    z = np.array([0.0, 0.0, 0.0, 1.0, 1.0, 1.0])
    assert not np.isnan(quebrar_descontinuidades(z)).any()