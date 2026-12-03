"""La obra simulada: avance, precedencias, costo y determinismo."""

from __future__ import annotations

import math

import numpy as np
import pytest

from obra.config import FLUJO_REPLICAS, Parametros
from obra.cpm import Programa
from obra.red import Red
from obra.simulacion import (
    Avance,
    Intervencion,
    eventos_al_azar,
    eventos_del_caso,
    otro_futuro,
    simular,
    sin_eventos,
)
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


def _caso(red: Red, params: Parametros, avance: Avance, intervencion: Intervencion | None = None) -> Avance:
    """La obra del caso otra vez, con la misma suerte y, si se pasa, una decisión."""
    eventos = eventos_del_caso(params.eventos)
    return simular(
        red, params.simulacion, eventos, params.inicio, np.random.default_rng(0), intervencion, avance.suerte
    )


def test_con_la_misma_suerte_sale_la_misma_obra(red: Red, params: Parametros, avance: Avance) -> None:
    otra = _caso(red, params, avance)
    np.testing.assert_array_equal(otra.progreso, avance.progreso)
    np.testing.assert_array_equal(otra.costo, avance.costo)


def test_acelerar_no_cambia_el_pasado_ni_el_costo_de_la_mano_de_obra(
    red: Red, params: Parametros, avance: Avance
) -> None:
    corte = params.corte
    acelerada = _caso(red, params, avance, Intervencion(corte, ritmo={"A19": 1.4, "A25": 1.25, "A27": 1.4}))
    np.testing.assert_array_equal(acelerada.progreso[: corte + 1], avance.progreso[: corte + 1])
    np.testing.assert_array_equal(acelerada.costo[: corte + 1], avance.costo[: corte + 1])
    assert acelerada.fin_obra <= avance.fin_obra
    for id in ("A19", "A25", "A27"):
        k = red.indice[id]
        assert acelerada.fin[k] < avance.fin[k], id
    # Dos cuadrillas hacen el trabajo en la mitad de semanas: la mano de obra cuesta lo mismo.
    assert acelerada.costo_final == pytest.approx(avance.costo_final, rel=1e-9)


def test_renegociar_adelanta_la_entrega_del_ascensor(red: Red, params: Parametros, avance: Avance) -> None:
    corte = params.corte
    k = red.indice["A26"]
    renegociada = _caso(red, params, avance, Intervencion(corte, adelanto={"A26": 4.0}))
    assert renegociada.fin[k] == pytest.approx(avance.fin[k] - 4.0)
    assert renegociada.fin_obra < avance.fin_obra
    # Nunca antes del corte más una semana de lo que faltaba.
    tope = _caso(red, params, avance, Intervencion(corte, adelanto={"A26": 50.0}))
    assert tope.fin[k] == pytest.approx(corte + 1.0)
    with pytest.raises(ValueError, match="1 o más"):
        Intervencion(corte, ritmo={"A19": 0.5})


def test_otro_futuro_deja_el_pasado_como_fue(red: Red, params: Parametros, avance: Avance) -> None:
    corte = params.corte
    eventos = eventos_del_caso(params.eventos)
    rng = np.random.default_rng(7)
    finales = set()
    for _ in range(3):
        suerte = otro_futuro(avance, corte, params.simulacion, params.inicio, rng)
        otra = simular(red, params.simulacion, eventos, params.inicio, rng, suerte=suerte)
        np.testing.assert_array_equal(otra.progreso[: corte + 1], avance.progreso[: corte + 1])
        np.testing.assert_array_equal(otra.costo[: corte + 1], avance.costo[: corte + 1])
        finales.add(round(otra.fin_obra, 6))
    assert len(finales) > 1  # el futuro sí cambia
