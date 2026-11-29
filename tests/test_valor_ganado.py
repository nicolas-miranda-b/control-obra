"""Valor ganado: identidades, fórmulas con números a mano y earned schedule."""

from __future__ import annotations

import numpy as np
import pytest

from obra.config import Parametros
from obra.cpm import Programa
from obra.linea_base import costo_regla, costo_sin_valor_ganado, fecha_regla
from obra.red import Red
from obra.simulacion import Avance, simular, sin_eventos
from obra.valor_ganado import FORMULAS, Indicadores, curva_pv, eac, earned_schedule, indicadores


def test_identidades_del_valor_ganado(red: Red, base: Programa, avance: Avance) -> None:
    for corte in (10, 25, 40, 55, 70):
        ind = indicadores(red, base, avance, corte)
        assert ind.cv == pytest.approx(ind.ev - ind.ac)
        assert ind.sv == pytest.approx(ind.ev - ind.pv)
        assert ind.spi == pytest.approx(ind.ev / ind.pv)
        assert ind.cpi == pytest.approx(ind.ev / ind.ac)
        for f in FORMULAS:
            assert ind.eac[f] == pytest.approx(ind.ac + ind.etc[f])
            assert ind.vac[f] == pytest.approx(ind.bac - ind.eac[f])


def test_las_tres_eac_con_numeros_a_mano() -> None:
    # BAC 100, PV 50, EV 40, AC 50: CPI = SPI = 0,8.
    e = eac(bac=100, ev=40, ac=50, spi=0.8, cpi=0.8)
    assert e["cpi"] == pytest.approx(125.0)
    assert e["presupuesto"] == pytest.approx(110.0)
    assert e["cpi_spi"] == pytest.approx(50 + 60 / 0.64)


def test_earned_schedule_a_mano() -> None:
    pv = np.array([0.0, 10.0, 30.0, 60.0, 100.0])
    assert earned_schedule(pv, 45.0) == pytest.approx(2.5)  # entre la semana 2 (30) y la 3 (60)
    assert earned_schedule(pv, 30.0) == pytest.approx(2.0)
    assert earned_schedule(pv, 0.0) == 0.0
    assert earned_schedule(pv, 100.0) == 4.0
    ind = Indicadores(semana=4, duracion_plan=4.0, bac=100.0, pv=100.0, ev=45.0, ac=50.0, es=2.5)
    assert ind.spi_t == pytest.approx(0.625)
    assert ind.ieac_t == pytest.approx(6.4)
    assert ind.atraso_es == pytest.approx(1.5)


def test_una_obra_al_dia_tiene_indices_uno(red: Red, base: Programa) -> None:
    p = Parametros()
    av = simular(red, p.simulacion, sin_eventos(), p.inicio, np.random.default_rng(0))
    for corte in (10, 35, 60):
        ind = indicadores(red, base, av, corte)
        assert ind.spi == pytest.approx(1.0)
        assert ind.cpi == pytest.approx(1.0)
        assert ind.es == pytest.approx(corte)
        assert ind.ieac_t == pytest.approx(base.duracion)
        for f in FORMULAS:
            assert ind.eac[f] == pytest.approx(ind.bac)


def test_la_curva_pv_llega_al_presupuesto(red: Red, base: Programa) -> None:
    pv = curva_pv(red, base, 80)
    assert pv[0] == 0
    assert np.all(np.diff(pv) >= 0)
    assert pv[70] == pytest.approx(red.presupuesto_total)
    assert pv[80] == pytest.approx(red.presupuesto_total)


def test_la_regla_de_la_obra_es_la_eac_2(red: Red, base: Programa, avance: Avance) -> None:
    ind = indicadores(red, base, avance, 40)
    assert costo_regla(ind) == pytest.approx(ind.eac["presupuesto"])
    assert costo_sin_valor_ganado(ind) == pytest.approx(ind.bac + ind.ac - ind.pv)
    assert fecha_regla(ind) == pytest.approx(40 / (ind.ev / ind.bac))
