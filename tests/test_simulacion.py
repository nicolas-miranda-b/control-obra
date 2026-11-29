"""La obra simulada: avance, precedencias, costo y determinismo."""

from __future__ import annotations

import math

import numpy as np
import pytest

from obra.config import FLUJO_REPLICAS, Parametros
from obra.cpm import Programa
from obra.red import Red
from obra.simulacion import Avance, eventos_al_azar, simular, sin_eventos
from obra.valor_ganado import curva_ac, curva_ev, curva_pv


def _replicas(red: Red, params: Parametros, n: int = 6) -> list[Avance]:
    salida = []
    for r in range(n):
        rng = np.random.default_rng([params.semilla, FLUJO_REPLICAS, r])
        salida.append(simular(red, params.simulacion, eventos_al_azar(red, params.validacion.replicas, rng),
                              params.inicio, rng))  # fmt: skip
    return salida


@pytest.fixture(scope="module")
def obras(red: Red, params: Parametros, avance: Avance) -> list[Avance]:
    return [avance, *_replicas(red, params)]


def test_sin_ruido_la_obra_simulada_es_la_linea_base(red: Red, base: Programa, params: Parametros) -> None:
    av = simular(red, params.simulacion, sin_eventos(), params.inicio, np.random.default_rng(0))
    assert av.fin_obra == base.duracion
    np.testing.assert_allclose(av.inicio, base.inicio_temprano)
    np.testing.assert_allclose(av.fin, base.fin_temprano)
    pv = curva_pv(red, base, av.semanas)
    np.testing.assert_allclose(curva_ev(av, av.semanas), pv, atol=1e-6)
    np.testing.assert_allclose(curva_ac(av, av.semanas), pv, atol=1e-6)


def test_el_avance_nunca_baja_y_llega_como_maximo_a_100(obras: list[Avance]) -> None:
    for av in obras:
        assert np.all(np.diff(av.progreso, axis=0) >= -1e-12)
        assert np.all(av.progreso <= 1.0 + 1e-12)
        assert np.all(av.progreso >= 0.0)
        np.testing.assert_allclose(av.progreso[-1], 1.0)
        assert np.all(np.diff(av.costo, axis=0) >= -1e-9)  # el costo acumulado tampoco baja


def test_nada_empieza_antes_que_sus_predecesoras(obras: list[Avance]) -> None:
    for av in obras:
        red = av.red
        for j, a in enumerate(red.actividades):
            for v in a.predecesoras:
                i = red.indice[v.pred]
                if v.tipo == "FC":
                    assert av.inicio[j] >= av.fin[i] + v.desfase - 1e-9, (a.id, v.pred)
                else:
                    # La predecesora ya llevaba el desfase de trabajo hecho al final de la semana en que entra.
                    semana = math.ceil(av.inicio[j] - 1e-9)
                    hecho = av.progreso_al(semana)[i] * red.actividades[i].duracion
                    assert av.inicio[j] >= av.inicio[i] - 1e-9, (a.id, v.pred)
                    assert hecho >= v.desfase - 1e-9, (a.id, v.pred)
                    assert av.fin[j] >= av.fin[i] - 1e-9, (a.id, v.pred)


def test_comienzo_comienzo_nunca_adelanta_a_su_predecesora(obras: list[Avance]) -> None:
    for av in obras:
        red = av.red
        for j, a in enumerate(red.actividades):
            for v in a.predecesoras:
                if v.tipo == "CC":
                    i = red.indice[v.pred]
                    assert np.all(av.progreso[:, j] <= av.progreso[:, i] + 1e-9), (a.id, v.pred)


def test_algunas_partidas_se_atrasan_y_otras_cuestan_mas(avance: Avance, base: Programa) -> None:
    assert avance.fin_obra > base.duracion  # la obra del caso termina tarde
    assert avance.costo_final > avance.red.presupuesto_total  # y cuesta más
    atrasos = avance.fin - base.fin_temprano
    assert (atrasos > 0.5).sum() >= 10
    assert (avance.factor_costo > 1).sum() >= 15
    assert (avance.lluvia > 0).any()
    # El ascensor llega en la fecha que avisó el fabricante: 6 semanas tarde.
    k = avance.red.indice["A26"]
    assert avance.fin[k] == pytest.approx(avance.inicio[k] + 32 + 6)
    # El acero de los pisos 3 y 4 llegó una semana tarde.
    k7, k6 = avance.red.indice["A07"], avance.red.indice["A06"]
    assert avance.inicio[k7] == pytest.approx(avance.fin[k6] + 1)


def test_misma_semilla_misma_obra(red: Red, params: Parametros) -> None:
    a, b = _replicas(red, params, 2), _replicas(red, params, 2)
    for x, y in zip(a, b, strict=True):
        np.testing.assert_array_equal(x.progreso, y.progreso)
        np.testing.assert_array_equal(x.costo, y.costo)
    assert not np.array_equal(a[0].fin, a[1].fin)
