"""La paleta de las figuras se distingue con daltonismo: la cifra de docs/metodo.md sale de aquí.

Simulación de Machado, Oliveira y Fernandes (2009), severidad 1, en RGB lineal; distancia
euclídea en OKLab (Ottosson), ×100, entre todos los pares de la paleta.
"""

from __future__ import annotations

import itertools

import numpy as np
from numpy.typing import NDArray

from obra.reporte import AQUA, AZUL, NARANJA

MACHADO = {
    "protanopia": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deuteranopia": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritanopia": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}
A_LMS = np.array(
    [
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005],
    ]
)
A_LAB = np.array(
    [
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660],
    ]
)


def _lineal(color: str) -> NDArray[np.float64]:
    s = np.array([int(color[k : k + 2], 16) / 255 for k in (1, 3, 5)])
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)


def _oklab(lineal: NDArray[np.float64]) -> NDArray[np.float64]:
    return np.asarray(A_LAB @ np.cbrt(A_LMS @ lineal), dtype=np.float64)


def delta_e(a: str, b: str, vision: str | None = None) -> float:
    la, lb = _lineal(a), _lineal(b)
    if vision is not None:
        m = np.array(MACHADO[vision])
        la, lb = np.clip(m @ la, 0, 1), np.clip(m @ lb, 0, 1)
    return float(100 * np.linalg.norm(_oklab(la) - _oklab(lb)))


def test_la_paleta_se_distingue_con_daltonismo() -> None:
    pares = list(itertools.combinations((AZUL, NARANJA, AQUA), 2))
    con_daltonismo = min(delta_e(a, b, v) for a, b in pares for v in MACHADO)
    normal = min(delta_e(a, b) for a, b in pares)
    # Lo que dice docs/metodo.md, sección «Figuras»: los mínimos, redondeados.
    assert round(con_daltonismo, 1) == 10.8  # azul y aqua con tritanopia
    assert round(normal) == 23  # azul y aqua
    # El piso de la guía de visualización que se siguió: 8 con daltonismo, 15 con visión normal.
    assert con_daltonismo >= 8
    assert normal >= 15
