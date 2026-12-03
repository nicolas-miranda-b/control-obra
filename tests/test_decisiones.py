"""Las decisiones: la curva de aceleración, la renegociación y el costo final."""

from __future__ import annotations

import itertools

import numpy as np
import pytest

from obra.cpm import calcular
from obra.decisiones import IDS, Curva, Decisiones, curva_aceleracion
from obra.formato import bs, semana_de
from obra.pipeline import Resultado
from obra.red import Actividad, Red, Vinculo
from obra.replan import Replan
from obra.reporte import bloque_recomendacion, por_que, semana_siguiente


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
    # La recomendada es la de menor costo final esperado, con el Monte Carlo de cada opción.
    esperados = {p.id: dec.esperado(p).total for p in dec.planes}
    assert esperados[dec.recomendada.id] == min(esperados.values())
    for plan in dec.planes:
        c = resultado.riesgo.por_plan[plan.id]
        assert esperados[plan.id] == pytest.approx(resultado.eac + plan.costo_extra + c.costo_tiempo(resultado.valor))
    # Con estos supuestos gana la combinación, con el cronograma en la fecha contractual.
    assert dec.recomendada.id == "combinar"
    assert dec.recomendada.semana_fin == resultado.contractual


def test_el_punto_elegido_es_el_de_menor_costo_esperado_de_su_curva(resultado: Resultado, dec: Decisiones) -> None:
    for id, curva in (("acelerar", dec.curva_acelerar), ("combinar", dec.curva_combinar)):
        plan = dec.plan(id)
        esperados = [dec.esperado_de(id, p) for p in curva.candidatos]
        assert dec.esperado(plan).total == pytest.approx(min(esperados), abs=1.0)
        # El Monte Carlo de cada punto de la curva es el mismo que se usa para elegir.
        for p, r in zip(curva.candidatos, resultado.curvas_riesgo[id].puntos, strict=True):
            assert r.costo_esperado == pytest.approx(dec.esperado_de(id, p), abs=1e-6)
        # La referencia, con el cronograma solo, es el de menor costo final determinista.
        ref = dec.cronograma(id)
        _, extra = dec.curva(id)
        deterministas = [dec.eac + extra + p.costo + resultado.valor.tiempo(p.fin) for p in curva.candidatos]
        assert dec.eac + extra + ref.costo + resultado.valor.tiempo(ref.fin) == pytest.approx(min(deterministas))
        # Con el riesgo a la vista se acelera al menos lo mismo que con el cronograma solo.
        assert plan.costo_acelerar >= ref.costo - 1e-6


def test_la_semana_siguiente_cuesta_la_diferencia_entre_dos_puntos(resultado: Resultado, dec: Decisiones) -> None:
    """La cifra de «la semana siguiente costaría…» es lo que cuesta llevar el cronograma una semana antes."""
    punto = dec.punto("combinar")
    siguiente = semana_siguiente(resultado, dec.curva_combinar, punto)
    assert siguiente is not None
    sig, grupo = siguiente
    assert semana_de(sig.fin) == semana_de(punto.fin) - 1
    assert resultado.replan.calcular(sig.duraciones).duracion == pytest.approx(sig.fin)
    # Es el punto más barato que llega a esa semana: ninguno de la curva llega antes por menos.
    assert all(p.costo >= sig.costo - 1e-6 for p in dec.curva_combinar.candidatos if p.fin <= sig.fin + 1e-9)
    assert grupo
    assert set(grupo) <= set(resultado.replan.pendiente.ids)
    # Y ahí deja de convenir: cuesta más de lo que baja el costo esperado del tiempo.
    costo_mas = sig.costo - punto.costo
    assert costo_mas > punto.esperado(resultado.valor) - sig.esperado(resultado.valor)
    assert bs(costo_mas) in por_que(resultado)


def test_las_cifras_del_titular_son_las_de_la_tabla(resultado: Resultado, dec: Decisiones) -> None:
    texto = bloque_recomendacion(resultado)
    titular = texto.split("\n\n")[1]
    reco, nada = dec.recomendada, dec.plan("nada")
    ahorro = dec.esperado(nada).total - dec.esperado(reco).total
    for cifra in (reco.costo_extra, dec.esperado(nada).total, dec.esperado(reco).total, ahorro):
        assert bs(cifra) in titular
    tabla = next(linea for linea in texto.splitlines() if linea.startswith("| Ahorro esperado"))
    assert tabla.endswith(f"| {bs(ahorro)} |")
    # Y debajo, el ahorro de cada opción aplicada a la obra simulada, con su intervalo.
    simulado = resultado.verificacion.ahorro(reco.id)
    fila = next(linea for linea in texto.splitlines() if linea.startswith("| **Ahorro en la obra simulada"))
    assert bs(simulado.media) in fila
    assert bs(simulado.media) in titular


def _toy_replan() -> Replan:
    """Dos caminos en paralelo que se juntan en una partida final, con costos de acelerar conocidos."""

    def a(id: str, d: float, preds: list[str], acortable: float, costo: float) -> Actividad:
        return Actividad(
            id, id, "manual", d, 1.0, tuple(Vinculo(p) for p in preds), "r", acortable=acortable, costo_acelerar=costo
        )

    red = Red(
        [
            a("A1", 4, [], 2, 10),
            a("A2", 3, ["A1"], 1, 25),
            a("B1", 6, [], 2, 12),
            a("D", 2, ["A2", "B1"], 1, 40),
        ]
    )
    n = len(red)
    dur = np.array([x.duracion for x in red.actividades], dtype=np.float64)
    lag = np.array([ar.desfase for ar in red.aristas], dtype=np.float64)
    return Replan(
        red=red,
        corte=0,
        pendiente=red,
        duraciones=dur,
        desfases=lag,
        progreso=np.zeros(n),
        inicio_real=np.full(n, np.nan),
        fin_real=np.full(n, np.nan),
        ritmo=np.ones(n),
        riesgo=("interior",) * n,
        programa=calcular(red, dur, lag, np.zeros(n)),
    )


def test_la_curva_coincide_con_la_busqueda_exhaustiva() -> None:
    """En una red chica, la regla codiciosa da el costo mínimo de cada semana de fin (búsqueda en grilla de 0,25)."""
    rp = _toy_replan()
    curva = curva_aceleracion(rp, rp.duraciones, max_frentes=3)
    costo = np.array([x.costo_acelerar for x in rp.pendiente.actividades])
    cap = rp.capacidad()
    grillas = [np.arange(0.0, c + 1e-9, 0.25) for c in cap]
    minimo: dict[float, float] = {}
    for sacado in itertools.product(*grillas):
        s = np.array(sacado)
        fin = round(rp.calcular(rp.duraciones - s).duracion, 6)
        minimo[fin] = min(minimo.get(fin, np.inf), float(costo @ s))
    assert curva.inicio.fin == 9
    for semana in (8.0, 7.0, 6.0, 5.0):
        exhaustivo = min(c for f, c in minimo.items() if f <= semana + 1e-9)
        punto = curva.con_fin(semana)
        assert punto is not None
        assert punto.costo == pytest.approx(exhaustivo)
    # A mano: A1 (10), después A1 y B1 juntos (22), después A2 y B1 (37) y por último D (40).
    assert [round(p.marginal) for p in curva.pasos[1:]] == [10, 22, 37, 40]
