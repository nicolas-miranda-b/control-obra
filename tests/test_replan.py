"""Replanificación desde el corte y proyección de la curva S."""

from __future__ import annotations

import math

import numpy as np
import pytest

from obra.config import Parametros
from obra.cpm import Programa
from obra.red import Red
from obra.replan import proyeccion, replanificar
from obra.simulacion import Avance, simular, sin_eventos


def test_nada_pendiente_empieza_antes_del_corte(red: Red, avance: Avance) -> None:
    rp = replanificar(red, avance, 40)
    assert np.all(rp.programa.inicio_temprano >= 40 - 1e-9)
    assert np.all(rp.duraciones > 0)
    for a in rp.pendiente.actividades:
        assert math.isnan(rp.fin_real[red.indice[a.id]])
    terminadas = [a.id for a in red.actividades if a.id not in rp.pendiente.indice]
    assert "A01" in terminadas
    assert all(rp.estado(i) == "terminada" for i in terminadas)


def test_el_ascensor_termina_en_la_fecha_que_aviso_el_fabricante(red: Red, avance: Avance) -> None:
    k = red.indice["A26"]
    antes = replanificar(red, avance, 32)  # el aviso llega en la semana 33
    despues = replanificar(red, avance, 40)
    assert antes.programa.de("A26")["ft"] == pytest.approx(avance.inicio[k] + 32)
    assert despues.programa.de("A26")["ft"] == pytest.approx(avance.inicio[k] + 38)
    assert despues.riesgo[despues.pendiente.indice["A26"]] == "suministro confirmado"


def test_una_obra_al_dia_se_replanifica_igual_que_la_linea_base(red: Red, base: Programa) -> None:
    p = Parametros()
    av = simular(red, p.simulacion, sin_eventos(), p.inicio, np.random.default_rng(0))
    for corte in (20, 40, 60):
        rp = replanificar(red, av, corte)
        assert rp.fin == pytest.approx(base.duracion)
        _, fin = rp.fechas()
        np.testing.assert_allclose(fin, base.fin_temprano)


def test_la_proyeccion_va_del_corte_al_fin(red: Red, avance: Avance) -> None:
    rp = replanificar(red, avance, 40)
    ev, ac = avance.ev(40), avance.ac(40)
    semanas, ev_p, ac_p = proyeccion(rp, ev, ac, 1.1)
    assert semanas[0] == 40
    assert ev_p[0] == pytest.approx(ev)
    assert ev_p[-1] == pytest.approx(red.presupuesto_total)
    assert ac_p[-1] == pytest.approx(ac + 1.1 * (red.presupuesto_total - ev))
    assert np.all(np.diff(ev_p) >= 0)
