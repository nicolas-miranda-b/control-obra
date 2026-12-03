"""Comprobar la decisión simulándola: cada opción, aplicada a la obra simulada en muchos futuros.

Las decisiones se eligen con el CPM de lo que falta y el Monte Carlo PERT. Ninguno de los dos es
el mundo que genera la obra: el CPM usa duraciones fijas y el Monte Carlo, rangos supuestos por
tipo de partida. Como la obra es simulada, la decisión se puede comprobar contra ese mundo:

1. La obra del caso queda como fue hasta el corte. Desde el corte se sortea otro futuro
   (:func:`obra.simulacion.otro_futuro`: otra lluvia y otro rendimiento en lo que no empezó),
   ``SupuestosVerificacion.futuros`` veces.
2. En cada futuro se simula la obra con cada punto de las dos curvas de aceleración (sin acelerar,
   cada tramo y cada semana entera), con la **misma suerte** para todos: la diferencia entre dos
   decisiones es la de la decisión, no la del azar (números aleatorios comunes).
3. Acelerar una partida multiplica su ritmo por lo que se le saca (``antes / después``);
   renegociar adelanta la entrega del ascensor. El costo directo sale de la simulación y se le
   suman la prima de la decisión, los gastos generales y la multa de la semana en que termina.

Se compara el costo final esperado de cada opción simulada con el del Monte Carlo, y se mira si
la recomendada también gana en la simulación. Lo que no hace: no vuelve a elegir con la
simulación (la decisión se sigue eligiendo con el Monte Carlo), y el mundo simulado es el mismo
que generó la obra, así que comprueba la cadena CPM + Monte Carlo, no las reglas del simulador.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.config import FLUJO_FUTUROS, Parametros
from obra.decisiones import Curva, Decisiones, Valor
from obra.formato import semana_de
from obra.replan import Replan
from obra.simulacion import Avance, Intervencion, eventos_del_caso, otro_futuro, simular

Vector = NDArray[np.float64]
Z95 = 1.959963984540054


def intervencion(replan: Replan, duraciones: Vector) -> Intervencion:
    """La decisión que lleva el cronograma de lo que falta de ``replan.duraciones`` a ``duraciones``.

    Un suministro que termina antes es una entrega adelantada; cualquier otra partida que termina
    antes, una partida acelerada por ``antes / después``.
    """
    ritmo: dict[str, float] = {}
    adelanto: dict[str, float] = {}
    for k, a in enumerate(replan.pendiente.actividades):
        antes, despues = float(replan.duraciones[k]), float(duraciones[k])
        if antes - despues <= 1e-9:
            continue
        if a.suministro:
            adelanto[a.id] = antes - despues
        else:
            ritmo[a.id] = antes / despues
    return Intervencion(replan.corte, ritmo=ritmo, adelanto=adelanto)


@dataclass(frozen=True)
class Simulada:
    """Un cronograma de decisión aplicado a la obra simulada en cada futuro."""

    curva: str  # "acelerar" o "combinar"
    costo_decision: float  # renegociar + acelerar, Bs
    fin_cpm: float  # fin del cronograma de la decisión
    costo: Vector  # (futuros,) costo final simulado: directo + decisión + gastos generales + multa
    fin: Vector  # (futuros,) fin de la obra simulada

    def esperado(self) -> float:
        return float(np.mean(self.costo))

    def p_a_tiempo(self, contractual: int) -> float:
        return float(np.mean([semana_de(f) <= contractual for f in self.fin]))

    def percentil(self, q: float) -> float:
        return float(np.quantile(self.fin, q))

    def semanas(self) -> float:
        """Semanas de obra esperadas (la media de la semana de fin)."""
        return float(np.mean([semana_de(f) for f in self.fin]))


@dataclass(frozen=True)
class Diferencia:
    """Una diferencia de costo esperado entre dos opciones, con la misma suerte (pareada)."""

    media: float
    error: float  # error estándar de la media

    @property
    def intervalo(self) -> tuple[float, float]:
        return self.media - Z95 * self.error, self.media + Z95 * self.error


def diferencia(a: Vector, b: Vector) -> Diferencia:
    """E[a − b], con su error estándar (las dos con los mismos futuros)."""
    d = np.asarray(a - b, dtype=np.float64)
    return Diferencia(float(np.mean(d)), float(np.std(d, ddof=1) / math.sqrt(len(d))))


@dataclass(frozen=True)
class Verificacion:
    futuros: int
    contractual: int
    curvas: dict[str, tuple[Simulada, ...]]  # cada candidato de cada curva, en el orden de la curva
    planes: dict[str, Simulada]  # las cuatro opciones
    recomendada: str  # la elegida con el Monte Carlo

    @property
    def mejor(self) -> str:
        """La opción de menor costo esperado en la simulación; a igualdad, la que gasta menos en decidir."""
        return min(self.planes, key=lambda p: (round(self.planes[p].esperado()), self.planes[p].costo_decision))

    @property
    def gana(self) -> bool:
        return self.mejor == self.recomendada

    def ahorro(self, plan: str) -> Diferencia:
        """Lo que ahorra ``plan`` frente a no hacer nada, en la simulación."""
        return diferencia(self.planes["nada"].costo, self.planes[plan].costo)

    def ventaja(self, rival: str) -> Diferencia:
        """Lo que cuesta de más ``rival`` frente a la recomendada (positivo: gana la recomendada)."""
        return diferencia(self.planes[rival].costo, self.planes[self.recomendada].costo)

    def frecuencia_mejor(self) -> float:
        """En qué fracción de los futuros la recomendada es la más barata de las cuatro (empates al boliviano)."""
        costos = np.vstack([np.round(s.costo) for s in self.planes.values()])
        reco = np.round(self.planes[self.recomendada].costo)
        return float(np.mean(reco <= costos.min(axis=0)))

    def optimo(self, curva: str) -> Simulada:
        """El punto de la curva de menor costo esperado en la simulación."""
        return min(self.curvas[curva], key=lambda s: (round(s.esperado()), s.costo_decision))


def _indice(curva: Curva, punto: object) -> int:
    return next(i for i, c in enumerate(curva.candidatos) if c is punto)


def verificar(replan: Replan, avance: Avance, dec: Decisiones, valor: Valor, params: Parametros) -> Verificacion:
    """Simula cada punto de las curvas de aceleración (y así las cuatro opciones) en los mismos futuros."""
    eventos = eventos_del_caso(params.eventos)
    curvas: dict[str, tuple[Curva, float]] = {"acelerar": (dec.curva_acelerar, 0.0)}
    if dec.plan("renegociar").disponible:
        curvas["combinar"] = (dec.curva_combinar, dec.plan("renegociar").costo_renegociar)
    decisiones = {
        nombre: [(intervencion(replan, p.duraciones), extra + p.costo, p.fin) for p in curva.candidatos]
        for nombre, (curva, extra) in curvas.items()
    }
    n = params.verificacion.futuros
    costos = {nombre: np.zeros((len(d), n)) for nombre, d in decisiones.items()}
    fines = {nombre: np.zeros((len(d), n)) for nombre, d in decisiones.items()}
    rng = np.random.default_rng([params.semilla, FLUJO_FUTUROS])
    for f in range(n):
        suerte = otro_futuro(avance, replan.corte, params.simulacion, params.inicio, rng)
        for nombre, lista in decisiones.items():
            for i, (interv, costo_decision, _) in enumerate(lista):
                obra = simular(replan.red, params.simulacion, eventos, params.inicio, rng, interv, suerte)
                fines[nombre][i, f] = obra.fin_obra
                costos[nombre][i, f] = obra.costo_final + costo_decision + valor.tiempo(obra.fin_obra)
    simuladas = {
        nombre: tuple(
            Simulada(nombre, costo_decision, fin_cpm, costos[nombre][i], fines[nombre][i])
            for i, (_, costo_decision, fin_cpm) in enumerate(lista)
        )
        for nombre, lista in decisiones.items()
    }
    planes = {
        "nada": simuladas["acelerar"][0],
        "acelerar": simuladas["acelerar"][_indice(dec.curva_acelerar, dec.punto("acelerar"))],
    }
    if "combinar" in simuladas:
        planes["renegociar"] = simuladas["combinar"][0]
        planes["combinar"] = simuladas["combinar"][_indice(dec.curva_combinar, dec.punto("combinar"))]
    return Verificacion(n, valor.contractual, simuladas, planes, dec.recomendada.id)


def simular_plan(
    replan: Replan,
    avance: Avance,
    valor: Valor,
    params: Parametros,
    duraciones: Vector,
    costo_decision: float,
    curva: str,
) -> Simulada:
    """Un cronograma de decisión cualquiera, en los mismos futuros que :func:`verificar`.

    El generador sale de la misma semilla y solo lo consume :func:`obra.simulacion.otro_futuro`
    (con la suerte dada, ``simular`` no sortea nada): el futuro *f* de aquí es el futuro *f* de la
    verificación, y el costo se puede restar obra por obra del de cualquiera de sus opciones.
    ``replan`` es la replanificación contra la que se mide la decisión (``duraciones`` más cortas
    que ``replan.duraciones`` son partidas aceleradas o una entrega adelantada).
    """
    eventos = eventos_del_caso(params.eventos)
    interv = intervencion(replan, duraciones)
    n = params.verificacion.futuros
    costo, fin = np.zeros(n), np.zeros(n)
    rng = np.random.default_rng([params.semilla, FLUJO_FUTUROS])
    for f in range(n):
        suerte = otro_futuro(avance, replan.corte, params.simulacion, params.inicio, rng)
        obra = simular(replan.red, params.simulacion, eventos, params.inicio, rng, interv, suerte)
        fin[f] = obra.fin_obra
        costo[f] = obra.costo_final + costo_decision + valor.tiempo(obra.fin_obra)
    return Simulada(curva, costo_decision, replan.calcular(duraciones).duracion, costo, fin)
