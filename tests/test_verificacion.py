"""La decisión simulada, la frontera costo-plazo y el índice de sensibilidad."""

from __future__ import annotations

import itertools

import numpy as np
import pytest

from obra.montecarlo import rangos, sensibilidad
from obra.pipeline import Resultado
from obra.verificacion import diferencia, intervencion


def test_cada_punto_de_la_curva_es_una_intervencion(resultado: Resultado) -> None:
    rp, dec = resultado.replan, resultado.decisiones
    nada = intervencion(rp, rp.duraciones)
    assert nada.ritmo == {}
    assert nada.adelanto == {}
    combinar = intervencion(rp, dec.plan("combinar").duraciones)
    assert set(combinar.adelanto) == {dec.renegociar_actividad}
    assert combinar.adelanto[dec.renegociar_actividad] == pytest.approx(dec.renegociar_semanas)
    for ch in dec.plan("combinar").cambios:
        if ch.como == "acelerar":
            assert combinar.ritmo[ch.id] == pytest.approx(ch.antes / ch.despues)


def test_la_verificacion_simula_cada_opcion_con_la_misma_suerte(resultado: Resultado) -> None:
    v = resultado.verificacion
    assert v.futuros == resultado.params.verificacion.futuros
    assert set(v.planes) == {"nada", "acelerar", "renegociar", "combinar"}
    for s in v.planes.values():
        assert s.costo.shape == (v.futuros,)
    assert v.ahorro("nada").media == 0.0
    assert 0.0 <= v.frecuencia_mejor() <= 1.0
    # Con la misma suerte, renegociar (el ascensor llega antes) nunca termina después que no hacer nada.
    assert np.all(v.planes["renegociar"].fin <= v.planes["nada"].fin + 1e-9)
    assert v.mejor in v.planes


def test_diferencia_pareada() -> None:
    a, b = np.array([10.0, 12.0, 14.0]), np.array([9.0, 10.0, 11.0])
    d = diferencia(a, b)
    assert d.media == pytest.approx(2.0)
    assert d.error == pytest.approx(1.0 / np.sqrt(3))
    assert d.intervalo[0] < 2.0 < d.intervalo[1]


def test_la_frontera(resultado: Resultado) -> None:
    puntos = resultado.frontera
    assert sum(p.recomendado for p in puntos) == 1
    eficientes = sorted((p for p in puntos if p.eficiente), key=lambda p: p.costo_decision)
    assert eficientes[0].costo_decision == 0.0
    assert eficientes[0].costo_semana is None
    for a, b in itertools.pairwise(eficientes):
        assert b.semanas < a.semanas
        assert b.costo_semana is not None
        assert b.costo_semana > 0
    for p in puntos:
        if not p.eficiente:  # alguno eficiente termina antes por lo mismo o menos
            assert any(q.costo_decision <= p.costo_decision and q.semanas <= p.semanas for q in eficientes)


def test_rangos_y_sensibilidad() -> None:
    np.testing.assert_array_equal(rangos(np.array([3.0, 1.0, 2.0, 2.0])), [4.0, 1.0, 2.5, 2.5])
    rng = np.random.default_rng(1)
    x = rng.random((500, 3))
    fin = 2 * x[:, 0] + 0.01 * x[:, 1]
    s = sensibilidad(x, fin)
    assert s[0] > 0.99
    assert abs(s[2]) < 0.15
    assert sensibilidad(np.ones((10, 1)), np.arange(10.0))[0] == 0.0
