"""Cifras y fechas en español."""

from __future__ import annotations

import datetime as dt

from obra.formato import bs, decimal, fecha, miles, millones, pct, sabado, semana_de, semanas


def test_numeros() -> None:
    assert miles(1234567.8) == "1.234.568"
    assert miles(-909616) == "−909.616"
    assert bs(19880000) == "Bs 19.880.000"
    assert bs(-500) == "−Bs 500"
    assert millones(21722971) == "Bs 21,72 millones"
    assert decimal(2.345, 1) == "2,3"
    assert pct(0.0751) == "7,5 %"
    assert pct(-0.019, signo=True) == "−1,9 %"
    assert pct(0.025, signo=True) == "+2,5 %"


def test_semanas_y_fechas() -> None:
    assert semana_de(70.0) == 70
    assert semana_de(73.2) == 74
    assert semana_de(0.0) == 1
    assert semanas(1) == "1 semana"
    assert semanas(6) == "6 semanas"
    assert semanas(3.8) == "3,8 semanas"
    inicio = dt.date(2026, 2, 23)
    assert sabado(inicio, 1) == dt.date(2026, 2, 28)
    assert sabado(inicio, 40) == dt.date(2026, 11, 28)
    assert fecha(dt.date(2027, 7, 10)) == "10 de julio de 2027"
