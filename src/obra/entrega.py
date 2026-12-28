"""Si el proveedor incumple: el plan ya pagado, con la entrega adelantada menos de lo negociado.

La sensibilidad vuelve a elegir la decisión para cada valor de un supuesto. Sirve antes de firmar:
con la entrega adelantada 2 semanas en vez de 6, se aceleraría otra cosa. Pero lo que promete un
proveedor se sabe **después** de pagar la renegociación y de acelerar. Aquí el plan queda fijo:

* se paga todo (la renegociación y la aceleración elegidas), se cumpla o no la entrega;
* la entrega se adelanta *h* semanas, de 0 a las negociadas, y lo demás del plan no cambia;
* cada caso se simula en los mismos futuros que :mod:`obra.verificacion` y se compara, futuro por
  futuro, con no hacer nada y con la mejor opción que no renegocia.

El **quiebre** es el adelanto por debajo del cual el plan pagado cuesta más que no hacer nada. Se
busca bajando de a una semana desde lo negociado y se afina por bisección. No supone reclamos,
retenciones ni devolución de lo pagado: con una cláusula así, el quiebre estaría más abajo.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.config import Parametros
from obra.decisiones import Decisiones
from obra.simulacion import Avance
from obra.verificacion import Diferencia, Verificacion, diferencia, simular_plan

Vector = NDArray[np.float64]
PASO = 1.0  # semanas
BISECCIONES = 7  # deja el quiebre a menos de una centésima de semana


@dataclass(frozen=True)
class Incumplimiento:
    """El plan fijo con la entrega adelantada ``semanas``."""

    semanas: float
    ahorro: Diferencia  # frente a no hacer nada (negativo: se pierde)
    ventaja_alternativa: Diferencia | None  # frente a la mejor opción que no renegocia


@dataclass(frozen=True)
class PlanFijo:
    actividad: str
    plan: str  # la recomendada
    negociadas: float  # las semanas que adelanta la entrega si el proveedor cumple
    costo: float  # lo que se paga aunque no cumpla, Bs
    alternativa: str | None  # la mejor opción simulada que no renegocia, si no es «no hacer nada»
    casos: tuple[Incumplimiento, ...]  # de 0 semanas a las negociadas
    quiebre: float | None  # por debajo, el plan pagado cuesta más que no hacer nada
    quiebre_alternativa: float | None  # por debajo, habría convenido la alternativa

    @property
    def multiplicador(self) -> float | None:
        """El quiebre como fracción de lo negociado."""
        return None if self.quiebre is None else self.quiebre / self.negociadas


def _cruce(f: Callable[[float], float], semanas: tuple[float, ...]) -> float | None:
    """El adelanto más alto en que ``f`` deja de ser positiva, bajando desde lo negociado."""
    alto = semanas[-1]
    if f(alto) <= 0:
        return None
    for s in reversed(semanas[:-1]):
        if f(s) <= 0:
            bajo = s
            for _ in range(BISECCIONES):
                medio = (bajo + alto) / 2
                if f(medio) <= 0:
                    bajo = medio
                else:
                    alto = medio
            return alto
        alto = s
    return None


def plan_fijo(dec: Decisiones, avance: Avance, verificacion: Verificacion, params: Parametros) -> PlanFijo | None:
    """El quiebre de la recomendada por semanas de adelanto de la entrega; None si no renegocia."""
    reco = dec.recomendada
    if reco.costo_renegociar <= 0:
        return None
    replan = dec.replan
    k = replan.pendiente.ids.index(params.decision.renegociar_actividad)
    antes, despues = float(replan.duraciones[k]), float(reco.duraciones[k])
    negociadas = antes - despues
    if negociadas <= 1e-9:
        return None
    vistos: dict[float, Vector] = {negociadas: verificacion.planes[reco.id].costo}

    def costo(semanas: float) -> Vector:
        if semanas not in vistos:
            duraciones = np.array(reco.duraciones, dtype=np.float64)
            duraciones[k] = antes - semanas
            vistos[semanas] = simular_plan(
                replan, avance, dec.valor, params, duraciones, reco.costo_extra, "plan fijo"
            ).costo
        return vistos[semanas]

    nada = verificacion.planes["nada"].costo
    acelerar = verificacion.planes["acelerar"].costo
    alternativa = "acelerar" if float(np.mean(nada - acelerar)) > 0 else None
    enteras = [float(s) for s in np.arange(0.0, math.ceil(negociadas), PASO) if s < negociadas - 1e-9]
    semanas = (*enteras, negociadas)
    return PlanFijo(
        actividad=params.decision.renegociar_actividad,
        plan=reco.id,
        negociadas=negociadas,
        costo=reco.costo_extra,
        alternativa=alternativa,
        casos=tuple(
            Incumplimiento(
                s,
                diferencia(nada, costo(s)),
                diferencia(acelerar, costo(s)) if alternativa else None,
            )
            for s in semanas
        ),
        quiebre=_cruce(lambda s: float(np.mean(nada - costo(s))), semanas),
        quiebre_alternativa=_cruce(lambda s: float(np.mean(acelerar - costo(s))), semanas) if alternativa else None,
    )
