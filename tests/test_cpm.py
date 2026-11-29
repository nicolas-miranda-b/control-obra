"""CPM propio: una red de manual con su resultado conocido, comienzo-comienzo y el cálculo en lote."""

from __future__ import annotations

import numpy as np
import pytest
from numpy.typing import NDArray

from obra.cpm import calcular, pasadas
from obra.red import Actividad, Red, Tipo, Vinculo


def _red(filas: list[tuple[str, float, list[str | tuple[str, Tipo, float]]]]) -> Red:
    return Red(
        [
            Actividad(
                id,
                id,
                "manual",
                d,
                1.0,
                tuple(Vinculo(p) if isinstance(p, str) else Vinculo(*p) for p in preds),
                "r",
            )
            for id, d, preds in filas
        ]
    )


# La casa de 14 actividades de los textos de investigación operativa (en semanas): resultado
# conocido, 44 semanas, ruta crítica A-B-C-E-F-J-L-N, holguras D 4, G 4, H 4, I 2, K 1 y M 4.
MANUAL: list[tuple[str, float, list[str | tuple[str, Tipo, float]]]] = [
    ("A", 2, []),  # excavar
    ("B", 4, ["A"]),  # fundaciones
    ("C", 10, ["B"]),  # muros
    ("D", 6, ["C"]),  # techo
    ("E", 4, ["C"]),  # cañería exterior
    ("F", 5, ["E"]),  # cañería interior
    ("G", 7, ["D"]),  # revestimiento exterior
    ("H", 9, ["E", "G"]),  # pintura exterior
    ("I", 7, ["C"]),  # electricidad
    ("J", 8, ["F", "I"]),  # paneles interiores
    ("K", 4, ["J"]),  # pisos
    ("L", 5, ["J"]),  # pintura interior
    ("M", 2, ["H"]),  # artefactos exteriores
    ("N", 6, ["K", "L"]),  # artefactos interiores
]


def test_la_red_de_manual_da_su_resultado_conocido() -> None:
    prog = calcular(_red(MANUAL))
    assert prog.duracion == 44
    assert prog.criticas == ("A", "B", "C", "E", "F", "J", "L", "N")
    holgura = dict(zip(prog.red.ids, prog.holgura_total, strict=True))
    assert {k: v for k, v in holgura.items() if v > 0} == {"D": 4, "G": 4, "H": 4, "I": 2, "K": 1, "M": 4}
    libre = dict(zip(prog.red.ids, prog.holgura_libre, strict=True))
    assert {k: v for k, v in libre.items() if v > 0} == {"I": 2, "K": 1, "M": 4}
    assert prog.de("H") == {"duracion": 9, "it": 29, "ft": 38, "ia": 33, "fa": 42, "ht": 4, "hl": 0}
    assert prog.de("J")["it"] == 25  # espera a F (25), no a I (23)


def test_comienzo_comienzo_con_desfase_calculado_a_mano() -> None:
    # B entra una semana después de que empieza A, pero no puede terminar antes que A (dura 2, A dura 4).
    prog = calcular(_red([("A", 4, []), ("B", 2, [("A", "CC", 1)]), ("C", 3, ["B"])]))
    assert prog.de("B") == {"duracion": 2, "it": 2, "ft": 4, "ia": 2, "fa": 4, "ht": 0, "hl": 0}
    assert prog.duracion == 7
    assert prog.criticas == ("A", "B", "C")
    # Si B es larga, manda el desfase: B empieza en la semana 1 y termina en la 7, después que A.
    prog = calcular(_red([("A", 4, []), ("B", 6, [("A", "CC", 1)])]))
    assert prog.de("B")["it"] == 1
    assert prog.duracion == 7
    assert prog.de("A")["ht"] == 0  # atrasar A atrasa a B por el desfase
    assert prog.de("A")["hl"] == 0


def test_el_piso_corre_todo_el_cronograma() -> None:
    red = _red(MANUAL)
    prog = calcular(red, piso=np.full(len(red), 10.0))
    assert prog.duracion == 54
    np.testing.assert_allclose(prog.holgura_total, calcular(red).holgura_total)


def test_holguras_libres_entre_cero_y_la_total(red: Red) -> None:
    prog = calcular(red)
    assert np.all(prog.holgura_libre >= -1e-9)
    assert np.all(prog.holgura_libre <= prog.holgura_total + 1e-9)
    assert np.all(prog.inicio_tardio >= prog.inicio_temprano - 1e-9)


def test_el_lote_da_lo_mismo_que_cada_fila(red: Red) -> None:
    rng = np.random.default_rng(7)
    base = np.array([a.duracion for a in red.actividades])
    lote = base * rng.uniform(0.6, 1.6, size=(25, len(red)))
    p = pasadas(red, lote)
    for k in range(len(lote)):
        prog = calcular(red, lote[k])
        assert p.duracion[k] == prog.duracion
        np.testing.assert_array_equal(p.holgura_total[k], prog.holgura_total)
        np.testing.assert_array_equal(p.holgura_libre[k], prog.holgura_libre)


def test_mas_duracion_nunca_adelanta_el_fin(red: Red) -> None:
    """Con fin-comienzo y comienzo-comienzo (con fin ≥ fin), el fin de la obra crece con cada duración."""
    rng = np.random.default_rng(3)
    base = np.array([a.duracion for a in red.actividades])
    for _ in range(20):
        dur = base * rng.uniform(0.7, 1.4, len(red))
        k = rng.integers(len(red))
        mas = dur.copy()
        mas[k] += rng.uniform(0.1, 3.0)
        assert calcular(red, mas).duracion >= calcular(red, dur).duracion - 1e-9


def _atrasar(red: Red, k: int, inicio: float) -> tuple[NDArray[np.float64], float]:
    """Inicios tempranos y fin de la obra si la partida ``k`` no puede empezar antes de ``inicio``."""
    piso = np.zeros(len(red))
    piso[k] = inicio
    p = pasadas(red, np.array([a.duracion for a in red.actividades]), piso=piso)
    return np.asarray(p.inicio_temprano[0], dtype=np.float64), float(p.duracion[0])


def test_holgura_libre_con_comienzo_comienzo_a_mano() -> None:
    # R espera a P (fin-comienzo) y a Q (comienzo-comienzo con 1 semana, y no termina antes que Q).
    prog = calcular(_red([("P", 3, []), ("Q", 2, []), ("R", 5, ["P", ("Q", "CC", 1)])]))
    assert prog.de("R")["it"] == 3
    # Q puede atrasarse 2 semanas sin mover a R: su inicio pide IT_Q + 1 ≤ 3 y su fin, FT_Q ≤ 8.
    assert prog.de("Q")["hl"] == 2
    assert prog.de("Q")["ht"] == 2


def test_la_holgura_libre_es_lo_que_se_atrasa_sin_mover_a_ninguna_otra(red: Red) -> None:
    """En la obra (con comienzo-comienzo y fin ≥ fin): atrasar una partida su holgura libre no mueve a nadie más."""
    prog = calcular(red)
    for k in range(len(red)):
        libre = float(prog.holgura_libre[k])
        otras = np.arange(len(red)) != k
        inicio, fin = _atrasar(red, k, float(prog.inicio_temprano[k]) + libre)
        np.testing.assert_allclose(inicio[otras], prog.inicio_temprano[otras], atol=1e-9)
        assert fin == pytest.approx(prog.duracion)
        # Un poco más ya mueve a una sucesora o el fin de la obra.
        inicio, fin = _atrasar(red, k, float(prog.inicio_temprano[k]) + libre + 0.1)
        movio = np.any(inicio[otras] > prog.inicio_temprano[otras] + 1e-9) or fin > prog.duracion + 1e-9
        assert movio, red.ids[k]
