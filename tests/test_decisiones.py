"""Las decisiones: la curva de aceleración, la renegociación y el costo final."""

from __future__ import annotations

import pytest

from obra.decisiones import IDS, Curva, Decisiones
from obra.formato import semana_de
from obra.pipeline import Resultado


@pytest.fixture(scope="module")
def dec(resultado: Resultado) -> Decisiones:
    return resultado.decisiones


def _curvas(dec: Decisiones) -> list[Curva]:
    return [dec.curva_acelerar, dec.curva_combinar]


def test_acelerar_nunca_acorta_mas_de_lo_posible(resultado: Resultado, dec: Decisiones) -> None:
    rp = resultado.replan
    capacidad = rp.capacidad()
    for curva, desde in ((dec.curva_acelerar, rp.duraciones), (dec.curva_combinar, dec.plan("renegociar").duraciones)):
        for paso in curva.pasos:
            sacado = desde - paso.duraciones
            assert (sacado >= -1e-9).all()
            assert (sacado <= capacidad + 1e-9).all()
            assert (paso.duraciones > 0).all()
        # Lo que no se puede acelerar no se acelera (la fabricación del ascensor, la limpieza final).
        for id in ("A26", "A30"):
            k = rp.pendiente.indice[id]
            assert curva.pasos[-1].duraciones[k] == pytest.approx(desde[k])
        assert curva.maximo <= capacidad.sum() + 1e-9


def test_el_costo_de_acelerar_crece_con_las_semanas(resultado: Resultado, dec: Decisiones) -> None:
    for curva in _curvas(dec):
        assert len(curva.pasos) >= 2
        for a, b in zip(curva.pasos[:-1], curva.pasos[1:], strict=True):
            assert b.costo > a.costo
            assert b.semanas > a.semanas
            assert b.fin < a.fin
            assert b.marginal == pytest.approx((b.costo - a.costo) / (b.semanas - a.semanas), rel=1e-6)
        # Cada punto de la curva es el CPM de sus duraciones.
        for paso in curva.pasos:
            assert resultado.replan.calcular(paso.duraciones).duracion == pytest.approx(paso.fin)


def test_el_costo_por_semana_sube_cuando_cambia_la_ruta_critica(dec: Decisiones) -> None:
    pasos = dec.curva_combinar.pasos
    cambios = [k for k, p in enumerate(pasos) if p.cambia_ruta]
    assert cambios
    k = cambios[0]
    # Después de que aparece la otra ruta crítica hay que acelerar dos frentes: cuesta más por semana.
    assert max(p.marginal for p in pasos[k + 1 :]) > max(p.marginal for p in pasos[1 : k + 1])
    assert any(len(p.partidas) > 1 for p in pasos[k + 1 :])


def test_renegociar_gana_como_mucho_lo_que_gana_la_entrega(resultado: Resultado, dec: Decisiones) -> None:
    nada, reneg = dec.plan("nada"), dec.plan("renegociar")
    assert 0 < nada.fin - reneg.fin <= dec.renegociar_semanas + 1e-9
    assert reneg.costo_renegociar == resultado.params.decision.renegociar_costo_bs
    assert [c.id for c in reneg.cambios] == ["A26"]


def test_costo_final_y_recomendada(resultado: Resultado, dec: Decisiones) -> None:
    assert [p.id for p in dec.planes] == list(IDS)
    assert dec.plan("nada").cambios == ()
    for plan in dec.planes:
        cf = dec.costo(plan)
        assert cf.total == pytest.approx(cf.directo + cf.gastos_generales + cf.multa)
        assert cf.directo == pytest.approx(resultado.eac + plan.costo_extra)
        assert cf.gastos_generales == pytest.approx(resultado.valor.gastos_generales * semana_de(plan.fin))
        assert cf.semanas_atraso == max(0, plan.semana_fin - resultado.contractual)
    totales = {p.id: dec.costo(p).total for p in dec.planes}
    assert totales[dec.recomendada.id] == min(totales.values())
    # Con estos supuestos gana la combinación y termina en la fecha contractual.
    assert dec.recomendada.id == "combinar"
    assert dec.recomendada.semana_fin == resultado.contractual


def test_el_punto_elegido_es_el_de_menor_costo_de_su_curva(resultado: Resultado, dec: Decisiones) -> None:
    for curva, extra, plan in (
        (dec.curva_acelerar, 0.0, dec.plan("acelerar")),
        (dec.curva_combinar, dec.plan("renegociar").costo_renegociar, dec.plan("combinar")),
    ):
        totales = [dec.eac + extra + p.costo + resultado.valor.tiempo(p.fin) for p in curva.candidatos]
        assert dec.costo(plan).total == pytest.approx(min(totales), abs=1.0)
