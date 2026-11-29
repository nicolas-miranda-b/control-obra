"""Sensibilidad de la decisión: escenarios y quiebres coherentes con el recálculo."""

from __future__ import annotations

import math

from obra.pipeline import Resultado
from obra.sensibilidad import FACTORES, Evaluador


def test_el_caso_base_de_cada_supuesto_es_la_recomendada(resultado: Resultado) -> None:
    s = resultado.sensibilidad
    assert s.recomendada == resultado.decisiones.recomendada.id
    for factor in FACTORES:
        base = [e for e in s.de(factor) if math.isclose(e.multiplicador, 1.0)]
        assert len(base) == 1
        assert base[0].ganador == s.recomendada
        assert not base[0].cambia
        dec = resultado.decisiones
        assert math.isclose(base[0].totales[s.recomendada], dec.esperado(dec.recomendada).total, abs_tol=1.0)


def test_los_quiebres_cambian_al_ganador(resultado: Resultado) -> None:
    ev = Evaluador(resultado.decisiones, resultado.params, resultado.evaluar)
    reco = resultado.sensibilidad.recomendada
    for q in resultado.sensibilidad.quiebres:
        if not q.en_rango or q.multiplicador is None:
            continue
        # En el quiebre ya gana otra; un poco más cerca del caso base todavía gana la recomendada.
        paso = 0.02 if q.factor != "semanas_renegociacion" else 0.1
        adentro = q.multiplicador - (paso if q.lado == "arriba" else -paso)
        assert ev.ganador(ev.base.con(q.factor, q.multiplicador, ev.base)) == q.rival != reco
        assert ev.ganador(ev.base.con(q.factor, adentro, ev.base)) == reco


def test_sin_multa_no_hace_falta_acelerar(resultado: Resultado) -> None:
    """Si el atraso no tuviera multa, acelerar (más caro que los gastos generales) dejaría de convenir."""
    sin_multa = next(e for e in resultado.sensibilidad.de("multa") if e.multiplicador == 0)
    assert sin_multa.ganador in ("nada", "renegociar")
    # Es un cambio de decisión (se deja de acelerar), pero sin diferencia de costo: queda marcado como empate.
    assert sin_multa.cambia
    assert sin_multa.empata
    assert sin_multa.ventaja == 0
