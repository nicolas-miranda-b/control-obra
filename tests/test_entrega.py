"""El plan ya pagado con un proveedor que adelanta la entrega menos de lo negociado."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pytest

from obra.config import Parametros
from obra.entrega import PlanFijo, _cruce, plan_fijo
from obra.formato import bs, decimal
from obra.pipeline import Resultado, ejecutar
from obra.reporte import bloque_ingles, bloque_recomendacion, bloque_sensibilidad, bloque_titular
from obra.salidas import filas_plan_fijo, filas_quiebres
from obra.sensibilidad import FACTOR_PLAN_FIJO
from obra.verificacion import simular_plan
from obra.web import obra_json


@pytest.fixture(scope="module")
def fijo(resultado: Resultado) -> PlanFijo:
    p = resultado.sensibilidad.plan_fijo
    assert p is not None  # la recomendada del caso renegocia
    return p


def test_el_plan_no_cambia_solo_la_entrega(resultado: Resultado, fijo: PlanFijo) -> None:
    reco = resultado.decisiones.recomendada
    assert fijo.costo == reco.costo_extra
    assert [c.semanas for c in fijo.casos] == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    # Cumpliendo lo negociado es la decisión que se informa.
    assert fijo.casos[-1].ahorro == resultado.verificacion.ahorro(reco.id)
    # Sin adelanto se paga todo; el resultado es el de acelerar lo mismo sin renegociar, más la renegociación.
    k = resultado.replan.pendiente.ids.index(fijo.actividad)
    duraciones = np.array(reco.duraciones)
    duraciones[k] = resultado.replan.duraciones[k]
    sin_entrega = simular_plan(
        resultado.replan, resultado.avance, resultado.valor, resultado.params, duraciones, reco.costo_acelerar, "x"
    )
    perdida = float(np.mean(resultado.verificacion.planes["nada"].costo - sin_entrega.costo)) - reco.costo_renegociar
    assert math.isclose(fijo.casos[0].ahorro.media, perdida, abs_tol=0.01)


def test_cada_semana_de_adelanto_ahorra_mas(fijo: PlanFijo) -> None:
    ahorros = [c.ahorro.media for c in fijo.casos]
    assert ahorros == sorted(ahorros)
    assert ahorros[0] < 0 < ahorros[-1]


def test_el_quiebre_cruza_cero(resultado: Resultado, fijo: PlanFijo) -> None:
    assert fijo.quiebre is not None
    assert fijo.quiebre_alternativa is not None
    assert 0 < fijo.quiebre < fijo.quiebre_alternativa < fijo.negociadas
    reco = resultado.decisiones.recomendada
    k = resultado.replan.pendiente.ids.index(fijo.actividad)

    def ahorro(semanas: float) -> float:
        duraciones = np.array(reco.duraciones)
        duraciones[k] = resultado.replan.duraciones[k] - semanas
        s = simular_plan(
            resultado.replan, resultado.avance, resultado.valor, resultado.params, duraciones, reco.costo_extra, "x"
        )
        return float(np.mean(resultado.verificacion.planes["nada"].costo - s.costo))

    assert ahorro(fijo.quiebre) > 0 >= ahorro(fijo.quiebre - 0.02)


def test_la_corrida_publicada_cruza_cerca_de_dos_semanas() -> None:
    """La cifra del README: con 300 futuros, el plan pagado pierde por debajo de unas 2,1 semanas."""
    res = ejecutar(Parametros())
    p = res.sensibilidad.plan_fijo
    assert p is not None
    assert p.quiebre is not None
    assert math.isclose(p.quiebre, 2.1, abs_tol=0.05)
    assert [round(c.ahorro.media) for c in p.casos] == [-208108, -108108, -8108, 91892, 189892, 265892, 305559]


def test_entra_en_los_quiebres_y_en_el_veredicto(resultado: Resultado, fijo: PlanFijo) -> None:
    assert fijo.quiebre is not None
    s = resultado.sensibilidad
    q = next(q for q in s.en_rango() if q.factor == FACTOR_PLAN_FIJO)
    assert (q.valor, q.rival, q.lado) == (fijo.quiebre, "nada", "abajo")
    assert math.isclose(q.multiplicador or 0, fijo.quiebre / fijo.negociadas)
    cifra = f"menos de {decimal(fijo.quiebre, 1)} de las 6 semanas negociadas"
    titular = bloque_titular(resultado)
    assert cifra in titular.splitlines()[0]  # la frase de la decisión, no solo la tabla
    assert "| Si el proveedor no cumple |" in titular
    recomendacion = bloque_recomendacion(resultado)
    assert cifra in recomendacion.split("\n\n")[1]
    assert cifra in recomendacion.split("**Qué la cambiaría.**")[1]
    assert bs(fijo.casos[0].ahorro.media) in bloque_sensibilidad(resultado)
    assert f"less than {fijo.quiebre:.1f} weeks early" in bloque_ingles(resultado)
    assert any(f["factor"] == FACTOR_PLAN_FIJO for f in filas_quiebres(resultado))
    assert len(filas_plan_fijo(resultado)) == len(fijo.casos)
    web = obra_json(resultado)["sensibilidad"]["plan_fijo"]
    assert web["quiebre"] == round(fijo.quiebre, 2)
    assert web["casos"][0]["ahorro"] == round(fijo.casos[0].ahorro.media)


def test_sin_renegociar_no_hay_plan_que_incumplir(resultado: Resultado) -> None:
    planes = tuple(p for p in resultado.decisiones.planes if p.costo_renegociar == 0)
    dec = replace(resultado.decisiones, planes=planes)
    assert plan_fijo(dec, resultado.avance, resultado.verificacion, resultado.params) is None


def test_cruce() -> None:
    semanas = (0.0, 1.0, 2.0, 3.0)
    cruce = _cruce(lambda s: s - 1.3, semanas)
    assert cruce is not None
    assert 1.3 < cruce < 1.31
    assert _cruce(lambda s: s + 1, semanas) is None  # gana aunque no cumpla
    assert _cruce(lambda s: s - 9, semanas) is None  # pierde aunque cumpla
