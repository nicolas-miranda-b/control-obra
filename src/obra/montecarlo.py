"""Riesgo de plazo: Monte Carlo con duraciones PERT (beta) en lo que falta.

Para cada partida pendiente, con *m* = lo que le falta según la replanificación (o según la
decisión), la duración de cada corrida sale de una beta PERT entre el optimista
``a = m (1 − opt)`` y el pesimista ``b = m (1 + pes)``, con moda *m*::

    α = 1 + 4 (m − a) / (b − a)        β = 1 + 4 (b − m) / (b − a)
    duración = a + X (b − a),           X ~ Beta(α, β)

Como *a* y *b* son proporcionales a *m*, α y β dependen solo del tipo de partida: las mismas
extracciones de X sirven para todas las decisiones (números aleatorios comunes), así la
diferencia entre dos decisiones es la de sus cronogramas y no la del azar. Las duraciones son
independientes entre partidas (ver «Límites» en el README).

Con cada corrida se hace el CPM de lo que falta (vectorizado: las 5.000 corridas en un lote).
Salen la distribución de la fecha de fin, la probabilidad de terminar en la fecha contractual
y el **índice de criticidad** de cada partida: en qué fracción de las corridas es crítica.

Las decisiones se eligen con este Monte Carlo (``esperanza``): las semanas de obra y de atraso
esperadas de cada punto de las curvas de aceleración dan su costo final esperado.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.config import SupuestosRiesgo
from obra.decisiones import Curva, Valor
from obra.replan import Replan

Vector = NDArray[np.float64]


def parametros_beta(replan: Replan, s: SupuestosRiesgo) -> tuple[Vector, Vector, Vector, Vector]:
    """(opt, pes, α, β) de cada partida pendiente."""
    opt = np.array([s.de(tipo)[0] for tipo in replan.riesgo])
    pes = np.array([s.de(tipo)[1] for tipo in replan.riesgo])
    rango = np.where(opt + pes > 0, opt + pes, 1.0)
    return opt, pes, 1 + 4 * opt / rango, 1 + 4 * pes / rango


def extracciones(replan: Replan, s: SupuestosRiesgo, corridas: int, rng: np.random.Generator) -> Vector:
    """X ~ Beta(α, β), una fila por corrida y una columna por partida pendiente."""
    _, _, alfa, beta = parametros_beta(replan, s)
    return np.asarray(rng.beta(alfa[None, :], beta[None, :], size=(corridas, len(alfa))), dtype=np.float64)


def duraciones(replan: Replan, s: SupuestosRiesgo, m: Vector, x: Vector) -> Vector:
    """Duraciones de cada corrida para un cronograma ``m``: a + X (b − a)."""
    opt, pes, _, _ = parametros_beta(replan, s)
    return np.asarray(m[None, :] * (1 - opt[None, :] + x * (opt + pes)[None, :]), dtype=np.float64)


@dataclass(frozen=True)
class Corridas:
    """El Monte Carlo de un cronograma: fin de cada corrida y en cuáles es crítica cada partida."""

    fin: Vector  # (corridas,)
    criticidad: Vector  # (n pendientes,) fracción de corridas en que es crítica

    def p_a_tiempo(self, contractual: int) -> float:
        return float(np.mean(self.fin <= contractual + 1e-9))

    def percentil(self, q: float) -> float:
        return float(np.quantile(self.fin, q))

    def semanas(self) -> NDArray[np.int64]:
        """La semana de fin de cada corrida."""
        return np.maximum(np.ceil(self.fin - 1e-9), 1).astype(np.int64)

    def esperanza(self, contractual: int) -> tuple[float, float]:
        """Semanas de obra y semanas de atraso esperadas (la media de las corridas)."""
        semanas = self.semanas()
        return float(np.mean(semanas)), float(np.mean(np.maximum(semanas - contractual, 0)))

    def costo_tiempo(self, valor: Valor) -> float:
        """Gastos generales y multa esperados, en Bs."""
        return valor.esperado(*self.esperanza(valor.contractual))


def correr(replan: Replan, s: SupuestosRiesgo, m: Vector, x: Vector) -> Corridas:
    p = replan.lote(duraciones(replan, s, m, x))
    return Corridas(fin=np.asarray(p.duracion, dtype=np.float64), criticidad=p.critica.mean(axis=0))


@dataclass(frozen=True)
class Riesgo:
    """El Monte Carlo de cada decisión, con las mismas extracciones."""

    replan: Replan
    corridas: int
    contractual: int
    por_plan: dict[str, Corridas]

    def histograma(self) -> tuple[list[int], dict[str, list[int]]]:
        """Corridas que terminan en cada semana, de la primera a la última que aparece en alguna decisión."""
        todas = np.concatenate([c.semanas() for c in self.por_plan.values()])
        semanas = list(range(int(todas.min()), int(todas.max()) + 1))
        conteos = {
            plan: [int(n) for n in np.bincount(c.semanas() - semanas[0], minlength=len(semanas))]
            for plan, c in self.por_plan.items()
        }
        return semanas, conteos


@dataclass(frozen=True)
class PuntoRiesgo:
    """Un punto de una curva de aceleración, visto con el Monte Carlo."""

    fin: float  # fin del cronograma (CPM)
    costo_acelerar: float
    p_a_tiempo: float
    p50: float
    p80: float
    costo_esperado: float  # costo directo + decisión + gastos generales y multa esperados


@dataclass(frozen=True)
class CurvaRiesgo:
    """Hasta dónde acelerar con el riesgo a la vista: el costo esperado de cada punto de la curva."""

    plan: str
    puntos: tuple[PuntoRiesgo, ...]

    @property
    def optimo(self) -> PuntoRiesgo:
        """El punto de menor costo esperado; a igualdad, el que menos acelera."""
        return min(self.puntos, key=lambda p: (round(p.costo_esperado), p.costo_acelerar))

    def para(self, probabilidad: float) -> PuntoRiesgo | None:
        """El primer punto (el que menos acelera) con al menos esa probabilidad de cumplir."""
        return next((p for p in self.puntos if p.p_a_tiempo >= probabilidad - 1e-12), None)


def curva_riesgo(
    replan: Replan, s: SupuestosRiesgo, x: Vector, plan: str, curva: Curva, base: float, valor: Valor
) -> CurvaRiesgo:
    """El Monte Carlo de cada punto de ``curva`` (``base``: costo directo y renegociación, sin acelerar)."""
    puntos = []
    for punto in curva.candidatos:
        c = correr(replan, s, punto.duraciones, x)
        puntos.append(
            PuntoRiesgo(
                fin=punto.fin,
                costo_acelerar=punto.costo,
                p_a_tiempo=c.p_a_tiempo(valor.contractual),
                p50=c.percentil(0.5),
                p80=c.percentil(0.8),
                costo_esperado=base + punto.costo + c.costo_tiempo(valor),
            )
        )
    return CurvaRiesgo(plan, tuple(puntos))


def rangos(v: Vector) -> Vector:
    """Rangos de 1 a n; los empates se llevan el rango promedio."""
    _, inversa, cuantos = np.unique(v, return_inverse=True, return_counts=True)
    promedio = np.cumsum(cuantos) - (cuantos - 1) / 2.0
    return np.asarray(promedio[inversa], dtype=np.float64)


def sensibilidad(x: Vector, fin: Vector) -> Vector:
    """Índice de sensibilidad de cada partida: correlación de Spearman entre su duración y el fin de la obra.

    La duración de una partida en cada corrida es creciente en su extracción X (``a + X (b − a)``),
    así que el rango de X es el de su duración. Una partida sin rango (sin riesgo) da 0.
    """
    rf = rangos(fin)
    rf = rf - rf.mean()
    salida = np.zeros(x.shape[1])
    for k in range(x.shape[1]):
        rx = rangos(x[:, k])
        rx = rx - rx.mean()
        denominador = math.sqrt(float(rx @ rx) * float(rf @ rf))
        salida[k] = float(rx @ rf) / denominador if denominador > 0 else 0.0
    return salida


def esperanza(
    replan: Replan, s: SupuestosRiesgo, x: Vector, contractual: int
) -> Callable[[Vector], tuple[float, float]]:
    """Para elegir las decisiones: un cronograma → sus semanas de obra y de atraso esperadas."""

    def evaluar(m: Vector) -> tuple[float, float]:
        return correr(replan, s, m, x).esperanza(contractual)

    return evaluar


def montecarlo(
    replan: Replan,
    planes: Mapping[str, Vector],
    s: SupuestosRiesgo,
    contractual: int,
    x: Vector,
) -> Riesgo:
    """Corre el Monte Carlo de cada cronograma con las mismas extracciones ``x``."""
    return Riesgo(
        replan=replan,
        corridas=s.corridas,
        contractual=contractual,
        por_plan={id: correr(replan, s, m, x) for id, m in planes.items()},
    )
