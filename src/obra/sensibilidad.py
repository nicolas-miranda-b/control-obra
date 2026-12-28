"""Sensibilidad de la decisión: qué supuesto, movido solo, cambiaría la recomendación.

Se mueve **un supuesto a la vez** y se vuelve a elegir entre las cuatro opciones por su costo
final esperado (con el Monte Carlo), con el punto de aceleración que mejor convenga en cada
escenario:

* la **multa** por semana de atraso (de ×0, sin multa, a ×2);
* los **gastos generales** por semana;
* el **costo de acelerar** de todas las partidas (las curvas no cambian de forma: todo el costo
  escala igual, así que solo cambia hasta dónde conviene acelerar);
* el **costo de renegociar** el ascensor;
* las **semanas que gana la entrega** si se renegocia (lo que promete el proveedor): cambia el
  cronograma de partida de la combinación, así que se recalcula su curva y su Monte Carlo.

Los cuatro primeros no cambian ningún cronograma: el costo esperado de cada punto se recalcula
con las semanas de obra y de atraso esperadas que ya tiene.

Un empate al boliviano con una opción que hace menos sí cuenta como cambio, pero se marca
(``Escenario.empata``): pasa cuando ya no conviene acelerar y «renegociar y acelerar» queda igual a
«renegociar» (o «acelerar» igual a «no hacer nada»). La decisión cambia, aunque las dos opciones
cuesten lo mismo: se deja de acelerar.

El **quiebre** de cada supuesto es el valor en que otra opción pasa a costar menos que la
recomendada. Se busca en una grilla fina y se afina por bisección. Uno fuera de
``rango_quiebre`` se informa como «sin quiebre en un rango razonable».

Volver a elegir supone que el supuesto se conoce antes de decidir. El adelanto de la entrega se
conoce después de pagar: ese quiebre, con el plan fijo, sale de :mod:`obra.entrega` y se ordena
junto con los demás.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from obra.config import Parametros
from obra.decisiones import IDS, Curva, Decisiones, Evaluar, Valor, con_riesgo, curva_aceleracion, renegociado
from obra.entrega import PlanFijo

# Los supuestos con que se vuelve a elegir la decisión.
FACTORES = ("multa", "gastos_generales", "costo_acelerar", "costo_renegociar", "semanas_renegociacion")
FACTOR_PLAN_FIJO = "semanas_plan_fijo"  # el adelanto de la entrega, con el plan ya pagado
NOMBRE_FACTOR = {
    "multa": "Multa por semana de atraso",
    "gastos_generales": "Gastos generales por semana",
    "costo_acelerar": "Costo de acelerar (todas las partidas)",
    "costo_renegociar": "Costo de renegociar el ascensor",
    "semanas_renegociacion": "Semanas que gana la entrega del ascensor",
    FACTOR_PLAN_FIJO: "Semanas que gana la entrega del ascensor, con el plan ya pagado",
}
UNIDAD_FACTOR = {
    "multa": "Bs por semana",
    "gastos_generales": "Bs por semana",
    "costo_acelerar": "multiplicador",
    "costo_renegociar": "Bs",
    "semanas_renegociacion": "semanas",
    FACTOR_PLAN_FIJO: "semanas",
}
PASO_GRILLA = 0.02  # multiplicadores
PASO_SEMANAS = 0.5
TOPE_SEMANAS = 2.0  # las semanas de la renegociación se mueven hasta el doble, no hasta el triple


@dataclass(frozen=True)
class Supuestos:
    """Los supuestos de la decisión en un escenario."""

    multa: float
    gastos_generales: float
    escala_acelerar: float
    costo_renegociar: float
    semanas_renegociacion: float

    def con(self, factor: str, mult: float, base: Supuestos) -> Supuestos:
        if factor == "multa":
            return replace(self, multa=base.multa * mult)
        if factor == "gastos_generales":
            return replace(self, gastos_generales=base.gastos_generales * mult)
        if factor == "costo_acelerar":
            return replace(self, escala_acelerar=base.escala_acelerar * mult)
        if factor == "costo_renegociar":
            return replace(self, costo_renegociar=base.costo_renegociar * mult)
        return replace(self, semanas_renegociacion=base.semanas_renegociacion * mult)

    def valor(self, factor: str) -> float:
        return {
            "multa": self.multa,
            "gastos_generales": self.gastos_generales,
            "costo_acelerar": self.escala_acelerar,
            "costo_renegociar": self.costo_renegociar,
            "semanas_renegociacion": self.semanas_renegociacion,
        }[factor]


class Evaluador:
    """Elige la mejor opción para unos supuestos, con las curvas de aceleración ya calculadas."""

    def __init__(self, dec: Decisiones, params: Parametros, evaluar: Evaluar) -> None:
        self.dec = dec
        self.params = params
        self.evaluar = evaluar
        self.base = Supuestos(
            multa=dec.valor.multa,
            gastos_generales=dec.valor.gastos_generales,
            escala_acelerar=1.0,
            costo_renegociar=params.decision.renegociar_costo_bs,
            semanas_renegociacion=params.decision.renegociar_semanas,
        )
        self._curvas: dict[float, Curva] = {round(self.base.semanas_renegociacion, 6): dec.curva_combinar}
        self.disponible = dec.plan("renegociar").disponible

    def _curva_combinar(self, semanas: float) -> Curva:
        clave = round(semanas, 6)
        if clave not in self._curvas:
            r, s = self.dec.replan, self.params.decision
            dur, _ = renegociado(r, r.duraciones, s.renegociar_actividad, semanas)
            self._curvas[clave] = con_riesgo(curva_aceleracion(r, dur, s.max_frentes), self.evaluar)
        return self._curvas[clave]

    def totales(self, s: Supuestos) -> dict[str, tuple[float, float]]:
        """Costo final esperado y fin del cronograma de cada opción disponible."""
        valor = Valor(s.gastos_generales, s.multa, self.dec.valor.contractual)
        eac = self.dec.eac
        a = self.dec.curva_acelerar
        salida = {"nada": (eac + a.inicio.esperado(valor), a.inicio.fin)}
        mejor_a = a.mejor(eac, 0.0, valor, s.escala_acelerar)
        salida["acelerar"] = (eac + s.escala_acelerar * mejor_a.costo + mejor_a.esperado(valor), mejor_a.fin)
        if self.disponible:
            c = self._curva_combinar(s.semanas_renegociacion)
            salida["renegociar"] = (eac + s.costo_renegociar + c.inicio.esperado(valor), c.inicio.fin)
            mejor_c = c.mejor(eac, s.costo_renegociar, valor, s.escala_acelerar)
            salida["combinar"] = (
                eac + s.costo_renegociar + s.escala_acelerar * mejor_c.costo + mejor_c.esperado(valor),
                mejor_c.fin,
            )
        return salida

    def ganador(self, s: Supuestos) -> str:
        return _ganador(self.totales(s))


def _ganador(totales: dict[str, tuple[float, float]]) -> str:
    """La opción de menor costo final esperado; a igualdad, la primera de ``IDS`` (la que menos hace)."""
    return min(totales, key=lambda p: (round(totales[p][0]), IDS.index(p)))


@dataclass(frozen=True)
class Escenario:
    factor: str
    multiplicador: float
    valor: float  # en la unidad del factor
    ganador: str
    totales: dict[str, float]  # costo final esperado de cada opción
    cambia: bool  # el ganador no es el del caso base
    recomendada_base: str
    empata: bool = False  # cambia, pero cuesta lo mismo: la recomendada quedó igual al ganador (sin acelerar)

    @property
    def ventaja(self) -> float:
        """Cuánto menos cuesta la recomendada del caso base que la mejor de las otras (negativo: otra gana)."""
        return self.ventaja_de(self.recomendada_base)

    def ventaja_de(self, plan: str) -> float:
        otras = [v for p, v in self.totales.items() if p != plan]
        return min(otras) - self.totales[plan] if plan in self.totales and otras else 0.0


@dataclass(frozen=True)
class Quiebre:
    factor: str
    rival: str | None  # la opción que pasa a ganar
    multiplicador: float | None
    valor: float | None
    en_rango: bool
    lado: str  # "abajo" o "arriba" del caso base


@dataclass(frozen=True)
class Sensibilidad:
    recomendada: str
    escenarios: tuple[Escenario, ...]
    quiebres: tuple[Quiebre, ...]
    rango: tuple[float, float]
    plan_fijo: PlanFijo | None = None  # el plan ya pagado y la entrega adelantada menos de lo negociado

    def de(self, factor: str) -> list[Escenario]:
        return [e for e in self.escenarios if e.factor == factor]

    @property
    def cambios(self) -> int:
        return sum(e.cambia for e in self.escenarios)

    @property
    def empates(self) -> int:
        return sum(e.empata for e in self.escenarios)

    @property
    def quiebre_plan_fijo(self) -> Quiebre | None:
        """El adelanto de la entrega por debajo del cual el plan ya pagado cuesta más que no hacer nada."""
        p = self.plan_fijo
        if p is None or p.quiebre is None:
            return None
        return Quiebre(FACTOR_PLAN_FIJO, "nada", p.multiplicador, p.quiebre, True, "abajo")

    @property
    def todos(self) -> tuple[Quiebre, ...]:
        """Los quiebres que vuelven a elegir y el del plan ya pagado."""
        q = self.quiebre_plan_fijo
        return self.quiebres if q is None else (*self.quiebres, q)

    def en_rango(self) -> list[Quiebre]:
        """Los quiebres dentro del rango, del más cercano al caso base al más lejano (en escala logarítmica)."""
        validos = [q for q in self.todos if q.en_rango and q.multiplicador is not None]
        return sorted(validos, key=lambda q: abs(math.log(max(q.multiplicador or 1e-9, 1e-9))))


def _multiplicadores(factor: str, params: Parametros) -> tuple[float, ...]:
    s = params.sensibilidad
    if factor == "multa":
        valores = s.multa
    elif factor == "semanas_renegociacion":
        base = params.decision.renegociar_semanas
        valores = tuple(v / base for v in s.semanas_renegociacion) if base > 0 else ()
    else:
        valores = s.multiplicadores
    return tuple(sorted({*valores, 1.0}))


def _quiebre(ev: Evaluador, factor: str, reco: str, lado: str, rango: tuple[float, float]) -> Quiebre:
    """El multiplicador más cercano a 1, de un lado, en que deja de ganar ``reco``."""
    semanas = factor == "semanas_renegociacion"
    paso = PASO_SEMANAS / ev.base.semanas_renegociacion if semanas else PASO_GRILLA
    tope = rango[0] if lado == "abajo" else rango[1]
    if semanas:  # lo que promete el proveedor: hasta el doble de lo negociado
        tope = max(rango[0], 0.0) if lado == "abajo" else min(rango[1], TOPE_SEMANAS)
    signo = -1 if lado == "abajo" else 1
    previo = 1.0
    n = round(abs(tope - 1.0) / paso)
    for i in range(1, n + 1):
        m = 1.0 + signo * paso * i
        s = ev.base.con(factor, m, ev.base)
        if ev.ganador(s) != reco:
            bajo, alto = previo, m  # bajo: gana reco; alto: gana otra
            for _ in range(8 if semanas else 30):
                medio = (bajo + alto) / 2
                if ev.ganador(ev.base.con(factor, medio, ev.base)) == reco:
                    bajo = medio
                else:
                    alto = medio
            final = ev.base.con(factor, alto, ev.base)
            return Quiebre(factor, ev.ganador(final), alto, final.valor(factor), True, lado)
        previo = m
    return Quiebre(factor, None, None, None, False, lado)


def sensibilidad(
    dec: Decisiones, params: Parametros, evaluar: Evaluar, plan_fijo: PlanFijo | None = None
) -> Sensibilidad:
    ev = Evaluador(dec, params, evaluar)
    reco = ev.ganador(ev.base)
    escenarios = []
    for factor in FACTORES:
        if factor in ("costo_renegociar", "semanas_renegociacion") and not ev.disponible:
            continue
        for m in _multiplicadores(factor, params):
            s = ev.base.con(factor, m, ev.base)
            totales = ev.totales(s)
            ganador = _ganador(totales)
            cambia = ganador != reco
            escenarios.append(
                Escenario(
                    factor=factor,
                    multiplicador=float(m),
                    valor=s.valor(factor),
                    ganador=ganador,
                    totales={p: v[0] for p, v in totales.items()},
                    cambia=cambia,
                    recomendada_base=reco,
                    empata=cambia and reco in totales and round(totales[reco][0]) == round(totales[ganador][0]),
                )
            )
    rango = params.sensibilidad.rango_quiebre
    quiebres = []
    for factor in FACTORES:
        if factor in ("costo_renegociar", "semanas_renegociacion") and not ev.disponible:
            continue
        for lado in ("abajo", "arriba"):
            q = _quiebre(ev, factor, reco, lado, rango)
            quiebres.append(q)
    return Sensibilidad(reco, tuple(escenarios), tuple(quiebres), rango, plan_fijo)


def extremos(sens: Sensibilidad) -> list[tuple[str, Escenario, Escenario]]:
    """Para el tornado: el escenario más bajo y el más alto de cada supuesto."""
    salida = []
    for factor in FACTORES:
        filas = sorted(sens.de(factor), key=lambda e: e.multiplicador)
        if filas:
            salida.append((factor, filas[0], filas[-1]))
    return salida


def ventaja_base(sens: Sensibilidad) -> float:
    base = next(e for e in sens.escenarios if np.isclose(e.multiplicador, 1.0))
    return base.ventaja
