"""El ahorro que prometía el Monte Carlo contra el simulado, y qué pasaría escalando lo pendiente.

La decisión se elige con el Monte Carlo PERT y se comprueba aplicándola a la obra simulada
(``verificacion.py``). Las dos cifras de ahorro no coinciden, y este módulo mide dos cosas sin
cambiar la decisión ni ninguna cifra de las otras piezas:

* **De dónde sale la diferencia** (:func:`brecha`). El ahorro es lo que cuesta la decisión contra
  las semanas de obra y de atraso que evita; se separan las semanas que gana la recomendada según
  el Monte Carlo y en la simulación, el costo directo simulado (¿cambia con la decisión?) y el fin
  medio de cada opción en los dos mundos. Y se prueban dos explicaciones volviendo a correr el
  Monte Carlo con las **mismas decisiones y las mismas extracciones**:

  - sin el rango PERT de la entrega confirmada del suministro (en el simulador, el ascensor llega
    en la fecha avisada, sin cola);
  - con lo que no empezó escalado por el rendimiento aprendido (``aprende.py``), cada decisión
    con los mismos ritmos.

* **La decisión con lo pendiente escalado** (:func:`escalada`). La replanificación deja lo que no
  empezó con la duración de la línea base. Aquí se escala por el rendimiento aprendido, se vuelve
  a decidir con la misma regla (curvas de aceleración y Monte Carlo) y la decisión que sale se
  aplica a la obra simulada en los mismos futuros que la verificación: ¿gana la misma opción?,
  ¿ahorra más o menos que la recomendada? Es una sensibilidad: ``replan.py`` no cambia.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import NDArray

from obra import aprende
from obra.config import Parametros, SupuestosRiesgo
from obra.decisiones import Decisiones, Valor, decidir
from obra.montecarlo import correr, esperanza, parametros_beta
from obra.replan import Replan
from obra.simulacion import Avance
from obra.verificacion import Diferencia, Simulada, Verificacion, diferencia, simular_plan

Vector = NDArray[np.float64]
CONFIRMADO = "suministro confirmado"  # el tipo de riesgo de un suministro que ya corrigió su fecha


@dataclass(frozen=True)
class Brecha:
    """El ahorro de la recomendada según el Monte Carlo y simulado, y de dónde sale la diferencia."""

    plan: str  # la recomendada
    montecarlo: float  # ahorro esperado frente a no hacer nada según el Monte Carlo, Bs
    simulado: Diferencia  # el mismo ahorro, aplicando la decisión a la obra simulada
    semanas_montecarlo: float  # semanas de obra esperadas que gana la recomendada, según el Monte Carlo
    semanas_simuladas: float  # las que gana en la simulación
    directo: float  # costo directo simulado de la recomendada menos el de no hacer nada (media), Bs
    fin_montecarlo: dict[str, float]  # fin medio de cada opción (instante, en semanas), Monte Carlo
    fin_simulado: dict[str, float]  # y en la simulación
    suministro: str | None  # el suministro pendiente con la fecha confirmada, si lo hay
    cola: float  # semanas que su rango PERT le suma en promedio a esa entrega
    sin_cola: dict[str, float]  # ahorro de cada opción según el Monte Carlo sin ese rango
    escalado: dict[str, float]  # y con lo que no empezó escalado por el rendimiento aprendido

    @property
    def exceso(self) -> float:
        """Cuánto más promete el Monte Carlo que la simulación, como fracción del ahorro simulado."""
        return self.montecarlo / self.simulado.media - 1.0 if self.simulado.media > 0 else 0.0

    @property
    def dentro(self) -> bool:
        """¿El ahorro del Monte Carlo cae dentro del intervalo de 95 % del simulado?"""
        bajo, alto = self.simulado.intervalo
        return bajo <= self.montecarlo <= alto

    def sesgo_fin(self, plan: str) -> float:
        """Semanas que el Monte Carlo termina después que la simulación, en promedio, con una opción."""
        return self.fin_montecarlo[plan] - self.fin_simulado[plan]


def ahorros(replan: Replan, dec: Decisiones, s: SupuestosRiesgo, x: Vector, factor: float = 1.0) -> dict[str, float]:
    """Ahorro esperado de cada opción frente a no hacer nada, con el Monte Carlo de ``replan`` y ``s``.

    Con ``factor`` distinto de 1, lo que no empezó de cada decisión se escala (los mismos ritmos de
    aceleración y el mismo adelanto de la entrega) y ``replan`` tiene que ser el escalado.
    """
    escala = np.where(aprende.sin_empezar(replan), factor, 1.0)
    costo = {}
    for plan in dec.planes:
        if plan.disponible:
            semanas, atraso = correr(replan, s, plan.duraciones * escala, x).esperanza(dec.valor.contractual)
            costo[plan.id] = plan.costo_extra + dec.valor.esperado(semanas, atraso)
    return {id: costo["nada"] - c for id, c in costo.items()}


def escalar(replan: Replan, factor: float) -> Replan:
    """La replanificación con lo que no empezó (salvo los suministros) escalado por ``factor``."""
    dur = aprende.duraciones(replan, factor)
    return replace(replan, duraciones=dur, desfases=replan._desfases(dur), programa=replan.calcular(dur))


def brecha(
    replan: Replan, dec: Decisiones, verificacion: Verificacion, s: SupuestosRiesgo, x: Vector, factor: float
) -> Brecha:
    """Compara el ahorro de la recomendada en los dos mundos y prueba las dos explicaciones."""
    reco, valor = dec.recomendada, dec.valor
    nada_mc, reco_mc = dec.esperado(dec.plan("nada")), dec.esperado(reco)
    sim_nada, sim_reco = verificacion.planes["nada"], verificacion.planes[reco.id]
    directo = _directo(sim_reco, valor) - _directo(sim_nada, valor)
    fin_mc = {
        p.id: float(np.mean(correr(replan, s, p.duraciones, x).fin)) for p in dec.planes if p.id in verificacion.planes
    }
    fin_sim = {id: float(np.mean(sim.fin)) for id, sim in verificacion.planes.items()}
    k = next((i for i, tipo in enumerate(replan.riesgo) if tipo == CONFIRMADO), None)
    cola = 0.0
    if k is not None:
        opt, pes, alfa, beta = parametros_beta(replan, s)
        cola = float(replan.duraciones[k] * ((opt[k] + pes[k]) * alfa[k] / (alfa[k] + beta[k]) - opt[k]))
    sin_rango = replace(
        s, pert=tuple((tipo, 0.0, 0.0) if tipo == CONFIRMADO else (tipo, o, p) for tipo, o, p in s.pert)
    )
    return Brecha(
        plan=reco.id,
        montecarlo=nada_mc.total - reco_mc.total,
        simulado=verificacion.ahorro(reco.id),
        semanas_montecarlo=nada_mc.semanas - reco_mc.semanas,
        semanas_simuladas=sim_nada.semanas() - sim_reco.semanas(),
        directo=directo,
        fin_montecarlo=fin_mc,
        fin_simulado=fin_sim,
        suministro=None if k is None else replan.pendiente.ids[k],
        cola=cola,
        sin_cola=ahorros(replan, dec, sin_rango, x),
        escalado=ahorros(escalar(replan, factor), dec, s, x, factor),
    )


def _directo(sim: Simulada, valor: Valor) -> float:
    """Costo directo simulado medio: el costo final menos la decisión, los gastos generales y la multa."""
    tiempo = np.array([valor.tiempo(float(f)) for f in sim.fin])
    return float(np.mean(sim.costo - sim.costo_decision - tiempo))


@dataclass(frozen=True)
class Escalada:
    """La decisión que saldría con lo que no empezó escalado por el rendimiento aprendido."""

    caso: str  # la recomendada con la replanificación clásica (la del caso)
    factor: float  # semanas reales por semana planificada (``aprende.Pronostico.rendimiento``)
    replan: Replan  # la replanificación escalada
    decisiones: Decisiones  # las cuatro opciones con esa replanificación y su Monte Carlo
    simulada: Simulada  # su recomendada, en los mismos futuros que la verificación
    ahorro: Diferencia  # lo que ahorra frente a no hacer nada, simulado
    ventaja: Diferencia  # lo que cuesta de más que la recomendada del caso, simulado (positivo: gana la del caso)

    @property
    def misma_opcion(self) -> bool:
        """¿Gana la misma de las cuatro opciones que con la replanificación clásica?"""
        return self.decisiones.recomendada.id == self.caso


def escalada(
    replan: Replan,
    avance: Avance,
    dec: Decisiones,
    verificacion: Verificacion,
    params: Parametros,
    x: Vector,
    factor: float,
) -> Escalada:
    """Vuelve a decidir con lo no empezado escalado y simula esa decisión en los futuros de la verificación."""
    valor = dec.valor
    rp = escalar(replan, factor)
    nueva = decidir(rp, dec.eac, valor, params, esperanza(rp, params.riesgo, x, valor.contractual))
    reco = nueva.recomendada
    curva = "acelerar" if reco.id in ("nada", "acelerar") else "combinar"
    sim = simular_plan(rp, avance, valor, params, reco.duraciones, reco.costo_extra, curva)
    return Escalada(
        caso=dec.recomendada.id,
        factor=factor,
        replan=rp,
        decisiones=nueva,
        simulada=sim,
        ahorro=diferencia(verificacion.planes["nada"].costo, sim.costo),
        ventaja=diferencia(sim.costo, verificacion.planes[dec.recomendada.id].costo),
    )
