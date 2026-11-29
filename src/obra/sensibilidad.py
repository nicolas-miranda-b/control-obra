"""Sensibilidad de la decisión: qué supuesto, movido solo, cambiaría la recomendación.

Se mueve **un supuesto a la vez** y se vuelve a elegir entre las cuatro opciones, con el punto
de aceleración que mejor convenga en cada escenario:

* la **multa** por semana de atraso (de ×0, sin multa, a ×2);
* los **gastos generales** por semana;
* el **costo de acelerar** de todas las partidas (las curvas no cambian de forma: todo el costo
  escala igual, así que solo cambia hasta dónde conviene acelerar);
* el **costo de renegociar** el ascensor;
* las **semanas que gana la entrega** si se renegocia (lo que promete el proveedor): cambia el
  cronograma de partida de la combinación, así que se recalcula su curva.

El **quiebre** de cada supuesto es el valor en que otra opción pasa a costar menos que la
recomendada. Se busca en una grilla fina y se afina por bisección. Uno fuera de
``rango_quiebre`` se informa como «sin quiebre en un rango razonable».
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from obra.config import Parametros
from obra.decisiones import IDS, Curva, Decisiones, Valor, curva_aceleracion, renegociado

FACTORES = ("multa", "gastos_generales", "costo_acelerar", "costo_renegociar", "semanas_renegociacion")
NOMBRE_FACTOR = {
    "multa": "Multa por semana de atraso",
    "gastos_generales": "Gastos generales por semana",
    "costo_acelerar": "Costo de acelerar (todas las partidas)",
    "costo_renegociar": "Costo de renegociar el ascensor",
    "semanas_renegociacion": "Semanas que gana la entrega del ascensor",
}
UNIDAD_FACTOR = {
    "multa": "Bs por semana",
    "gastos_generales": "Bs por semana",
    "costo_acelerar": "multiplicador",
    "costo_renegociar": "Bs",
    "semanas_renegociacion": "semanas",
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

    def __init__(self, dec: Decisiones, params: Parametros) -> None:
        self.dec = dec
        self.params = params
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
            self._curvas[clave] = curva_aceleracion(r, dur, s.max_frentes)
        return self._curvas[clave]

    def totales(self, s: Supuestos) -> dict[str, tuple[float, float]]:
        """Costo final y semana de fin (fin continuo) de cada opción disponible."""
        valor = Valor(s.gastos_generales, s.multa, self.dec.valor.contractual)
        eac = self.dec.eac
        a = self.dec.curva_acelerar
        salida = {"nada": (eac + valor.tiempo(a.candidatos[0].fin), a.candidatos[0].fin)}
        mejor_a = a.mejor(eac, 0.0, valor, s.escala_acelerar)
        salida["acelerar"] = (eac + s.escala_acelerar * mejor_a.costo + valor.tiempo(mejor_a.fin), mejor_a.fin)
        if self.disponible:
            c = self._curva_combinar(s.semanas_renegociacion)
            reneg = c.candidatos[0]
            salida["renegociar"] = (eac + s.costo_renegociar + valor.tiempo(reneg.fin), reneg.fin)
            mejor_c = c.mejor(eac, s.costo_renegociar, valor, s.escala_acelerar)
            salida["combinar"] = (
                eac + s.costo_renegociar + s.escala_acelerar * mejor_c.costo + valor.tiempo(mejor_c.fin),
                mejor_c.fin,
            )
        return salida

    def ganador(self, s: Supuestos) -> str:
        return _ganador(self.totales(s))


def _ganador(totales: dict[str, tuple[float, float]]) -> str:
    """La opción de menor costo final; a igualdad, la primera de ``IDS`` (la que menos hace)."""
    return min(totales, key=lambda p: (round(totales[p][0]), IDS.index(p)))


@dataclass(frozen=True)
class Escenario:
    factor: str
    multiplicador: float
    valor: float  # en la unidad del factor
    ganador: str
    totales: dict[str, float]  # costo final de cada opción
    cambia: bool  # el ganador no es el del caso base
    recomendada_base: str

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

    def de(self, factor: str) -> list[Escenario]:
        return [e for e in self.escenarios if e.factor == factor]

    @property
    def cambios(self) -> int:
        return sum(e.cambia for e in self.escenarios)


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


def sensibilidad(dec: Decisiones, params: Parametros) -> Sensibilidad:
    ev = Evaluador(dec, params)
    reco = ev.ganador(ev.base)
    escenarios = []
    for factor in FACTORES:
        if factor in ("costo_renegociar", "semanas_renegociacion") and not ev.disponible:
            continue
        for m in _multiplicadores(factor, params):
            s = ev.base.con(factor, m, ev.base)
            totales = ev.totales(s)
            ganador = _ganador(totales)
            escenarios.append(
                Escenario(
                    factor=factor,
                    multiplicador=float(m),
                    valor=s.valor(factor),
                    ganador=ganador,
                    totales={p: v[0] for p, v in totales.items()},
                    cambia=ganador != reco,
                    recomendada_base=reco,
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
    return Sensibilidad(reco, tuple(escenarios), tuple(quiebres), rango)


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
