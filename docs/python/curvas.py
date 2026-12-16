import numpy as np

FATOR_CRESCIMENTO = 1.9
ESCALA_PADRAO = 20.0


def _crescimento(proximo, anterior):
    """True onde |proximo| >= FATOR * |anterior| (e os dois são finitos)."""
    with np.errstate(all="ignore"):
        cresce = np.abs(proximo) >= FATOR_CRESCIMENTO * np.abs(anterior)
    return cresce & np.isfinite(proximo) & np.isfinite(anterior)


def quebrar_descontinuidades(z, escala=ESCALA_PADRAO):
    """Troca por NaN os pontos de uma curva que ligariam os dois lados de um polo.

    Uma assíntota vertical (1/x, tan(x), 1/x²...) aparece nas amostras como dois
    pontos vizinhos, ambos grandes, cujo módulo vinha crescendo em direção ao
    polo dos dois lados. Ligá-los desenharia uma linha falsa atravessando a
    descontinuidade.

    - Com troca de sinal (1/x, tan x): quebra sempre que o módulo cresce dos
      dois lados. Uma passagem suave por zero nunca cresce, então não é afetada.
    - Sem troca de sinal (1/x²): só quebra se o valor for maior que `escala`
      (altura da janela), para não cortar picos suaves como exp(-x²).

    Retorna uma cópia de `z`; o original não é modificado.
    """
    z = np.array(z, dtype=float)
    n = z.size
    if n < 4:
        return z

    a, b = z[1:-2], z[2:-1]
    antes, depois = z[:-3], z[3:]

    cresce_dos_dois_lados = _crescimento(a, antes) & _crescimento(b, depois)
    with np.errstate(all="ignore"):
        trocou_sinal = (a * b) < 0
        muito_grande = np.minimum(np.abs(a), np.abs(b)) > escala
    polo = cresce_dos_dois_lados & (trocou_sinal | muito_grande)

    indices = np.nonzero(polo)[0] + 1
    z[indices] = np.nan
    z[indices + 1] = np.nan
    return z