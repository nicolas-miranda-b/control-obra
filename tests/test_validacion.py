"""Validación contra la obra simulada hasta el final, y línea base."""

from __future__ import annotations

import numpy as np
import pytest

from obra.cpm import Programa
from obra.pipeline import Resultado
from obra.red import Red
from obra.simulacion import Avance
from obra.validacion import METODOS_COSTO, METODOS_FECHA, pronosticar, validar_obra
from obra.valor_ganado import FORMULAS, indicadores


def test_los_pronosticos_salen_del_valor_ganado_de_cada_corte(red: Red, base: Programa, avance: Avance) -> None:
    v = validar_obra(red, base, avance, (20, 40, 60, 200))
    assert [p.corte for p in v.pronosticos] == [20, 40, 60]  # la semana 200 ya pasó el fin
    for p in v.pronosticos:
        ind = indicadores(red, base, avance, p.corte)
        for f in FORMULAS:
            assert p.costo[f] == pytest.approx(ind.eac[f])
        assert p.fecha["es"] == pytest.approx(ind.ieac_t)
    assert v.costo_real == pytest.approx(avance.costo_final)
    np.testing.assert_allclose(v.error_costo("cpi"), [p.costo["cpi"] / avance.costo_final - 1 for p in v.pronosticos])


def test_cerca_del_final_todos_aciertan(red: Red, base: Programa, avance: Avance) -> None:
    p = pronosticar(red, base, avance, int(avance.fin_obra) - 2)
    for m in FORMULAS:
        assert abs(p.costo[m] / avance.costo_final - 1) < 0.03
    assert abs(p.fecha["cpm"] - avance.fin_obra) < 1.0


def test_replicas_con_forma_y_eleccion(resultado: Resultado) -> None:
    v = resultado.validacion
    assert v.n == resultado.params.validacion.replicas.n
    for m in METODOS_COSTO:
        assert v.error_costo[m].shape == (v.n, len(v.cortes))
    for m in METODOS_FECHA:
        assert v.error_fecha[m].shape == (v.n, len(v.cortes))
    assert v.formula_elegida in FORMULAS
    assert v.formula_elegida == min(FORMULAS, key=lambda f: v.mape(f, v.cortes_eleccion))
    assert 0 <= v.cobertura(0.5) <= v.cobertura(0.8) <= 1
    assert resultado.formula == v.formula_elegida
    # La regla sin valor ganado siempre se queda corta en una obra atrasada y con sobrecosto.
    assert v.sesgo_costo("sin_valor_ganado") < 0


def test_la_linea_base_del_caso(resultado: Resultado) -> None:
    lb, ind = resultado.linea_base, resultado.indicadores
    assert lb.costo_regla == pytest.approx(ind.eac["presupuesto"])
    assert lb.sobrecosto_hoy == pytest.approx(-ind.cv)
    assert lb.fecha_regla == pytest.approx(resultado.corte * ind.bac / ind.ev)
