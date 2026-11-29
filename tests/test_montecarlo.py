"""Monte Carlo PERT: extracciones, determinismo, criticidad y comparación entre decisiones."""

from __future__ import annotations

import numpy as np
import pytest

from obra.config import SupuestosRiesgo
from obra.montecarlo import correr, duraciones, extracciones, parametros_beta
from obra.pipeline import Resultado


def test_las_duraciones_pert_caen_entre_el_optimista_y_el_pesimista(resultado: Resultado) -> None:
    rp, s = resultado.replan, SupuestosRiesgo()
    x = extracciones(rp, s, 20_000, np.random.default_rng(1))
    d = duraciones(rp, s, rp.duraciones, x)
    opt, pes, _, _ = parametros_beta(rp, s)
    a, b = rp.duraciones * (1 - opt), rp.duraciones * (1 + pes)
    assert np.all(d >= a - 1e-9)
    assert np.all(d <= b + 1e-9)
    # La media de una beta PERT es (a + 4m + b) / 6.
    np.testing.assert_allclose(d.mean(axis=0), (a + 4 * rp.duraciones + b) / 6, rtol=0.01)


def test_misma_semilla_mismo_resultado(resultado: Resultado) -> None:
    rp, s = resultado.replan, SupuestosRiesgo(corridas=500)
    uno = correr(rp, s, rp.duraciones, extracciones(rp, s, 500, np.random.default_rng(5)))
    dos = correr(rp, s, rp.duraciones, extracciones(rp, s, 500, np.random.default_rng(5)))
    np.testing.assert_array_equal(uno.fin, dos.fin)
    np.testing.assert_array_equal(uno.criticidad, dos.criticidad)


def test_criticidad_entre_cero_y_uno(resultado: Resultado) -> None:
    for c in resultado.riesgo.por_plan.values():
        assert np.all((c.criticidad >= 0) & (c.criticidad <= 1))
        assert c.criticidad[resultado.replan.pendiente.indice["A30"]] == 1.0  # la última siempre es crítica
        assert np.all(c.fin >= resultado.corte)


def test_una_decision_que_acorta_nunca_baja_la_probabilidad(resultado: Resultado) -> None:
    rg, contractual = resultado.riesgo, resultado.contractual
    nada = rg.por_plan["nada"]
    for plan in ("acelerar", "renegociar", "combinar"):
        c = rg.por_plan[plan]
        assert np.all(c.fin <= nada.fin + 1e-9)  # mismas extracciones: corrida por corrida
        assert c.p_a_tiempo(contractual) >= nada.p_a_tiempo(contractual)


def test_histograma_suma_las_corridas(resultado: Resultado) -> None:
    semanas, conteos = resultado.riesgo.histograma()
    assert semanas == list(range(semanas[0], semanas[-1] + 1))
    for valores in conteos.values():
        assert sum(valores) == resultado.riesgo.corridas


def test_con_riesgo_el_optimo_es_el_de_menor_costo_esperado(resultado: Resultado) -> None:
    for curva in resultado.curvas_riesgo.values():
        assert curva.optimo.costo_esperado == min(p.costo_esperado for p in curva.puntos)
        probabilidades = [p.p_a_tiempo for p in curva.puntos]
        assert probabilidades == sorted(probabilidades)  # acelerar más nunca baja la probabilidad
        meta = curva.para(0.5)
        assert meta is None or meta.p_a_tiempo >= 0.5
    with pytest.raises(KeyError):
        SupuestosRiesgo().de("nada")
