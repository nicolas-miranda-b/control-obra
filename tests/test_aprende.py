"""El pronóstico que aprende: el previo, el costo por grupo, la banda y que se valida fuera de muestra."""

from __future__ import annotations

import math

import numpy as np
import pytest

from obra import aprende
from obra.config import FLUJO_AJUSTE, FLUJO_REPLICAS, Parametros
from obra.cpm import Programa
from obra.pipeline import Resultado
from obra.red import Red
from obra.replan import replanificar
from obra.simulacion import Avance, eventos_al_azar, simular, sin_eventos
from obra.validacion import APRENDE_COSTO, APRENDE_FECHA
from obra.valor_ganado import indicadores


def test_el_previo_contrae_hacia_el_plan() -> None:
    assert aprende.posterior(np.array([]), 0.05, 0.1) == (0.0, 0.05)
    pocas, _ = aprende.posterior(np.full(2, 0.1), 0.05, 0.1)
    muchas, desvio = aprende.posterior(np.full(200, 0.1), 0.05, 0.1)
    assert 0 < pocas < muchas < 0.1
    assert muchas == pytest.approx(0.1, abs=0.002)
    assert desvio < 0.01


def test_sin_ruido_aprende_que_la_obra_va_segun_el_plan(red: Red, base: Programa, params: Parametros) -> None:
    av = simular(red, params.simulacion, sin_eventos(), params.inicio, np.random.default_rng(0))
    p = aprende.pronosticar(av, 30, 0.05, 0.1, 0.05)
    assert p.n > 0
    assert p.log_rendimiento == pytest.approx(0.0, abs=1e-9)
    assert p.fin == pytest.approx(base.duracion)
    assert p.costo == pytest.approx(red.presupuesto_total)


def test_lo_no_empezado_se_escala_y_lo_demas_no(avance: Avance, params: Parametros) -> None:
    rp = replanificar(avance.red, avance, params.corte)
    escalado = aprende.duraciones(rp, 1.1)
    mascara = aprende.sin_empezar(rp)
    assert mascara.any()
    assert not mascara.all()
    np.testing.assert_allclose(escalado[mascara], rp.duraciones[mascara] * 1.1)
    np.testing.assert_array_equal(escalado[~mascara], rp.duraciones[~mascara])


def test_con_mucha_contraccion_el_costo_por_grupo_es_la_eac_1(
    red: Red, base: Programa, avance: Avance, params: Parametros
) -> None:
    ind = indicadores(red, base, avance, params.corte)
    assert aprende.costo_por_grupo(avance, params.corte, 1e9) == pytest.approx(ind.eac["cpi"], rel=1e-6)
    assert aprende.costo_por_grupo(avance, params.corte, 0.0) != pytest.approx(ind.eac["cpi"], rel=1e-4)


def test_se_entrena_en_otras_obras_que_las_de_validacion(red: Red, params: Parametros) -> None:
    def obra(flujo: int) -> Avance:
        rng = np.random.default_rng([params.semilla, flujo, 0])
        return simular(
            red, params.simulacion, eventos_al_azar(red, params.validacion.replicas, rng), params.inicio, rng
        )

    assert obra(FLUJO_AJUSTE).costo_final != obra(FLUJO_REPLICAS).costo_final


def test_el_ajuste_y_la_validacion(resultado: Resultado) -> None:
    aj, vr = resultado.ajuste, resultado.validacion
    assert aj.previo in resultado.params.aprendizaje.previo
    assert aj.contraccion in resultado.params.aprendizaje.contraccion
    assert aj.error_fecha.shape == (aj.obras, len(aj.cortes))
    # El elegido es el de menor error en la grilla.
    assert min(e for *_, e in aj.grilla_fecha) == pytest.approx(
        next(e for t, s, e in aj.grilla_fecha if (t, s) == (aj.previo, aj.ruido))
    )
    for corte in vr.cortes:
        bajo, medio, alto = aj.banda_fecha(corte, 75.0)
        assert bajo <= medio <= alto
        c_bajo, c_medio, c_alto = aj.banda_costo(corte, 2e7)
        assert c_bajo <= c_medio <= c_alto
        assert 0.0 <= vr.cobertura_banda(aj, corte) <= 1.0
    assert APRENDE_FECHA in vr.error_fecha
    assert APRENDE_COSTO in vr.error_costo
    assert not math.isnan(vr.mae(APRENDE_FECHA, vr.cortes_eleccion))
    # La elección de la fórmula y de la fecha recomendadas sigue entre las clásicas.
    assert vr.formula_elegida in ("cpi", "presupuesto", "cpi_spi")
    assert vr.fecha_elegida in ("es", "cpm", "lineal")
    assert resultado.aprende_corte.corte == resultado.corte
