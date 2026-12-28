"""El ahorro del Monte Carlo contra el simulado, la decisión con lo pendiente escalado y el titular."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import numpy as np
import pytest

from obra import aprende
from obra.brecha import CONFIRMADO, ahorros, escalada, escalar
from obra.config import FLUJO_MONTECARLO
from obra.formato import bs, bs_en
from obra.galeria import bloque_escalado, bloque_limites, contra_simulado, parrafos_brecha
from obra.montecarlo import duraciones, extracciones
from obra.pipeline import Resultado
from obra.reporte import bloque_ingles, bloque_recomendacion, bloque_titular, bloques, reporte_md
from obra.verificacion import simular_plan
from obra.web import obra_json

Vector = np.ndarray[Any, np.dtype[np.float64]]


@pytest.fixture(scope="module")
def x(resultado: Resultado) -> Vector:
    """Las mismas extracciones del Monte Carlo que usa el pipeline."""
    p = resultado.params
    rng = np.random.default_rng([p.semilla, FLUJO_MONTECARLO])
    return extracciones(resultado.replan, p.riesgo, p.riesgo.corridas, rng)


def test_el_ahorro_del_monte_carlo_se_reproduce(resultado: Resultado, x: Vector) -> None:
    dec = resultado.decisiones
    nada = dec.esperado(dec.plan("nada")).total
    calculado = ahorros(resultado.replan, dec, resultado.params.riesgo, x)
    for plan in dec.planes:
        assert calculado[plan.id] == pytest.approx(nada - dec.esperado(plan).total, abs=1e-6)
    b = resultado.brecha
    assert b.plan == dec.recomendada.id
    assert b.montecarlo == pytest.approx(calculado[b.plan], abs=1e-6)
    for id, fin in b.fin_montecarlo.items():
        assert fin == pytest.approx(float(np.mean(resultado.riesgo.por_plan[id].fin)))


def test_un_plan_se_simula_en_los_mismos_futuros_que_la_verificacion(resultado: Resultado) -> None:
    """``simular_plan`` con el cronograma de la recomendada da, futuro por futuro, lo de la verificación."""
    dec, v = resultado.decisiones, resultado.verificacion
    reco = dec.recomendada
    sim = simular_plan(
        resultado.replan, resultado.avance, resultado.valor, resultado.params, reco.duraciones, reco.costo_extra, "x"
    )
    np.testing.assert_array_equal(sim.costo, v.planes[reco.id].costo)
    np.testing.assert_array_equal(sim.fin, v.planes[reco.id].fin)


def test_la_brecha_compara_los_dos_ahorros(resultado: Resultado) -> None:
    b, v, valor = resultado.brecha, resultado.verificacion, resultado.valor
    assert b.simulado == v.ahorro(b.plan)
    bajo, alto = b.simulado.intervalo
    assert b.dentro == (bajo <= b.montecarlo <= alto)
    assert b.exceso == pytest.approx(b.montecarlo / b.simulado.media - 1)
    # El ahorro simulado es lo que valen las semanas ganadas menos la decisión y la diferencia de costo directo.
    nada, reco = v.planes["nada"], v.planes[b.plan]
    atraso = [np.mean([valor.atraso(float(f)) for f in s.fin]) for s in (nada, reco)]
    tiempo = valor.gastos_generales * b.semanas_simuladas + valor.multa * (atraso[0] - atraso[1])
    assert b.simulado.media == pytest.approx(tiempo - reco.costo_decision - b.directo, abs=1e-3)
    assert "un " in contra_simulado(b)
    assert ("dentro" in contra_simulado(b)) == b.dentro


def test_sin_el_rango_la_entrega_confirmada_no_varia(resultado: Resultado, x: Vector) -> None:
    rp, s, b = resultado.replan, resultado.params.riesgo, resultado.brecha
    assert b.suministro is not None  # en la semana 40, el ascensor ya avisó el atraso
    k = rp.pendiente.indice[b.suministro]
    assert rp.riesgo[k] == CONFIRMADO
    # La cola es la media de lo que el rango PERT le suma a esa entrega en las corridas.
    con_rango = duraciones(rp, s, rp.duraciones, x)[:, k]
    assert b.cola > 0
    assert b.cola == pytest.approx(float(con_rango.mean() - rp.duraciones[k]), rel=0.15)
    sin = replace(s, pert=tuple((t, 0.0, 0.0) if t == CONFIRMADO else (t, o, p) for t, o, p in s.pert))
    np.testing.assert_allclose(duraciones(rp, sin, rp.duraciones, x)[:, k], rp.duraciones[k])
    assert b.sin_cola["nada"] == 0.0
    assert b.sin_cola[b.plan] == pytest.approx(ahorros(rp, resultado.decisiones, sin, x)[b.plan])


def test_escalar_cambia_solo_lo_que_no_empezo(resultado: Resultado) -> None:
    rp = resultado.replan
    igual = escalar(rp, 1.0)
    np.testing.assert_allclose(igual.duraciones, rp.duraciones)
    np.testing.assert_allclose(igual.desfases, rp.desfases)
    assert igual.fin == pytest.approx(rp.fin)
    e = resultado.escalada
    assert e.factor == pytest.approx(resultado.aprende_corte.rendimiento)
    quietas = ~aprende.sin_empezar(rp)
    np.testing.assert_allclose(e.replan.duraciones[quietas], rp.duraciones[quietas])
    np.testing.assert_allclose(e.replan.duraciones[~quietas], rp.duraciones[~quietas] * e.factor)
    # Es el mismo cronograma que el del pronóstico que aprende.
    assert e.replan.fin == pytest.approx(resultado.aprende_corte.fin)
    # replan.py no cambió: la replanificación del caso sigue con la duración de la línea base.
    for k, a in enumerate(rp.pendiente.actividades):
        if not quietas[k]:
            assert rp.duraciones[k] == pytest.approx(a.duracion)


def test_escalando_por_uno_sale_la_decision_del_caso(resultado: Resultado, x: Vector) -> None:
    dec, v = resultado.decisiones, resultado.verificacion
    e = escalada(resultado.replan, resultado.avance, dec, v, resultado.params, x, 1.0)
    assert e.misma_opcion
    assert e.decisiones.recomendada.costo_extra == pytest.approx(dec.recomendada.costo_extra)
    np.testing.assert_array_equal(e.simulada.costo, v.planes[dec.recomendada.id].costo)
    assert e.ventaja.media == 0.0
    assert e.ahorro == v.ahorro(dec.recomendada.id)


def test_la_decision_escalada_se_compara_con_la_misma_suerte(resultado: Resultado) -> None:
    e, v = resultado.escalada, resultado.verificacion
    assert e.caso == resultado.decisiones.recomendada.id
    assert e.simulada.costo.shape == (v.futuros,)
    assert e.ahorro.media == pytest.approx(float(np.mean(v.planes["nada"].costo - e.simulada.costo)))
    assert e.ventaja.media == pytest.approx(v.ahorro(e.caso).media - e.ahorro.media)
    texto = bloque_escalado(resultado)
    for cifra in (e.decisiones.recomendada.costo_extra, e.ahorro.media):
        assert bs(cifra) in texto
    assert "replan.py" in texto
    limites = bloque_limites(resultado)
    assert limites.endswith(texto)
    assert bs(resultado.brecha.montecarlo) in limites.split("\n\n")[0]


def test_el_titular_informa_primero_el_ahorro_simulado(resultado: Resultado) -> None:
    b = resultado.brecha
    bajo, alto = b.simulado.intervalo
    titular = bloque_titular(resultado)
    primera = titular.splitlines()[0]
    assert primera.startswith("**Decisión: ")
    for texto in (primera, bloque_recomendacion(resultado).split("\n\n")[1]):
        for cifra in (b.simulado.media, bajo, alto, b.montecarlo):
            assert bs(cifra) in texto
        assert texto.index(bs(b.simulado.media)) < texto.index(bs(b.montecarlo))
        assert contra_simulado(b) in texto
    ingles = bloque_ingles(resultado)
    assert ingles.index(bs_en(b.simulado.media)) < ingles.index(bs_en(b.montecarlo))
    assert ("outside that interval" in ingles) == (not b.dentro)
    # La tabla: estado, decisión, ahorro, probabilidad de cumplir, la semana siguiente y el quiebre.
    filas = [linea.split(" | ")[0].strip("| ") for linea in titular.splitlines() if linea.startswith("| ")]
    assert filas[2:] == [
        "Cómo va la obra",
        "Decisión y costo",
        "Ahorro frente a no hacer nada",
        "Probabilidad de cumplir el contrato",
        "La semana siguiente",
        "Si el proveedor no cumple",
        "Qué la cambiaría",
    ]
    # El reporte abre con el mismo titular y el README lo lleva en su bloque.
    assert reporte_md(resultado, [], ".").index(primera) < reporte_md(resultado, [], ".").index("## Recomendación")
    assert bloques(resultado)["titular"] == titular


def test_la_explicacion_dice_lo_que_se_midio(resultado: Resultado) -> None:
    b = resultado.brecha
    texto = "\n".join(parrafos_brecha(resultado))
    for cifra in (b.montecarlo, b.simulado.media, b.sin_cola[b.plan], b.escalado[b.plan]):
        assert bs(cifra) in texto
    bajo, alto = b.simulado.intervalo
    if not bajo <= b.sin_cola[b.plan] <= alto:  # si quitar el rango no alcanza, se dice
        assert "explicad" in texto or "explicar" in texto


def test_las_claves_nuevas_del_json_cuadran_con_las_viejas(resultado: Resultado) -> None:
    datos = obra_json(resultado)
    t = datos["titular"]
    reco = datos["decisiones"]["recomendada"]
    assert t["decision"] == reco
    opcion = next(o for o in datos["decisiones"]["opciones"] if o["id"] == reco)
    simulada = next(o for o in datos["verificacion"]["opciones"] if o["id"] == reco)
    assert t["costo_decision"] == opcion["costo_extra"] == simulada["costo_decision"]
    assert t["ahorro_montecarlo"] == opcion["ahorro_esperado"] == simulada["ahorro_montecarlo"]
    assert t["ahorro_simulado"] == simulada["ahorro_simulado"]
    assert t["ahorro_ic95"] == simulada["ahorro_ic95"]
    assert t["p_a_tiempo_montecarlo"] == opcion["p_a_tiempo"]
    assert t["p_a_tiempo_simulado"] == simulada["p_a_tiempo_simulado"]
    assert t["spi"] == datos["indicadores"]["spi"]
    assert t["semana_siguiente"]["valor"] == datos["frontera"]["valor_semana"]
    assert t["montecarlo_en_ic"] == (t["ahorro_ic95"][0] <= t["ahorro_montecarlo"] <= t["ahorro_ic95"][1])
    assert {f["id"] for f in datos["brecha"]["fin_medio"]} == {o["id"] for o in datos["verificacion"]["opciones"]}
    assert datos["escalado"]["misma_opcion"] == (datos["escalado"]["recomendada"] == reco)
