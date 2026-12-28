"""El cálculo completo, en orden. Determinista con la semilla.

1. La red de la obra y su CPM (la línea base del cronograma) y el PV semana a semana.
2. La obra simulada hasta el final (la "verdad": lo que en una obra real se mediría).
3. Al corte: el valor ganado, las tres EAC y earned schedule.
4. La validación en la obra del caso y en las réplicas: elige la fórmula de EAC.
5. La replanificación CPM desde el corte y la proyección de la curva S.
6. Las dos decisiones (y su combinación): cada punto de las curvas de aceleración se mira con
   el Monte Carlo y se elige el de menor costo final esperado.
7. El Monte Carlo de cada decisión elegida y de los puntos de las curvas de aceleración.
8. La referencia sin valor ganado (las reglas de la obra) y la sensibilidad de la decisión, también
   con el plan ya pagado y un proveedor que adelanta la entrega menos de lo negociado.
9. Lo nuevo: el pronóstico que aprende del avance (entrenado en otras obras y validado en las de
   la validación), el riesgo de cada partida, la frontera costo-plazo y la comprobación de cada
   decisión simulándola en otros futuros de la obra.
10. El contraste: de dónde sale la diferencia entre el ahorro que promete el Monte Carlo y el
    simulado, y la decisión que saldría escalando lo pendiente por el rendimiento aprendido.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.aprende import Ajuste, ajustar, pronosticar
from obra.aprende import Pronostico as PronosticoAprende
from obra.brecha import Brecha, Escalada, brecha, escalada
from obra.config import FLUJO_MONTECARLO, FLUJO_OBRA, Parametros
from obra.cpm import Programa, calcular
from obra.decisiones import Decisiones, Evaluar, Valor, decidir, valor_del_tiempo
from obra.entrega import plan_fijo
from obra.formato import semana_de
from obra.frontera import PuntoFrontera, frontera
from obra.linea_base import LineaBase, linea_base
from obra.montecarlo import CurvaRiesgo, Riesgo, curva_riesgo, esperanza, extracciones, montecarlo, sensibilidad
from obra.red import Red, obra
from obra.replan import Replan, proyeccion, replanificar
from obra.sensibilidad import Sensibilidad
from obra.sensibilidad import sensibilidad as sensibilidad_decision
from obra.simulacion import Avance, eventos_del_caso, simular
from obra.validacion import ValidacionObra, ValidacionReplicas, validar_obra, validar_replicas
from obra.valor_ganado import Indicadores, curva_ac, curva_ev, curva_pv, indicadores
from obra.verificacion import Verificacion, verificar

Vector = NDArray[np.float64]


@dataclass(frozen=True)
class Resultado:
    params: Parametros
    red: Red
    base: Programa  # la línea base del cronograma
    avance: Avance  # la obra simulada hasta el final
    pv: Vector  # PV acumulado, semana 0 a la última (de la línea base o de la obra real)
    ev: Vector  # EV acumulado real, semana 0 al corte
    ac: Vector  # AC acumulado real, semana 0 al corte
    indicadores: Indicadores
    validacion_obra: ValidacionObra
    validacion: ValidacionReplicas
    formula: str  # la EAC recomendada (la de menor error en las réplicas)
    replan: Replan
    proyeccion: tuple[Vector, Vector, Vector]  # semanas, EV y AC proyectados desde el corte
    valor: Valor
    evaluar: Evaluar  # cronograma → semanas de obra y de atraso esperadas (el Monte Carlo)
    decisiones: Decisiones
    riesgo: Riesgo
    curvas_riesgo: dict[str, CurvaRiesgo]
    linea_base: LineaBase
    sensibilidad: Sensibilidad
    ajuste: Ajuste  # el pronóstico que aprende: hiperparámetros y errores de entrenamiento
    aprende: tuple[PronosticoAprende, ...]  # el pronóstico que aprende en cada corte de la obra del caso
    sensibilidad_partidas: dict[str, Vector]  # índice de Spearman de cada pendiente: "nada" y la recomendada
    frontera: tuple[PuntoFrontera, ...]
    verificacion: Verificacion
    brecha: Brecha  # el ahorro del Monte Carlo contra el simulado, y de dónde sale la diferencia
    escalada: Escalada  # la decisión que saldría con lo no empezado escalado por el rendimiento aprendido

    @property
    def corte(self) -> int:
        return self.params.corte

    @property
    def eac(self) -> float:
        """El costo directo final estimado con la fórmula recomendada."""
        return self.indicadores.eac[self.formula]

    @property
    def contractual(self) -> int:
        return self.valor.contractual

    @property
    def semana_base(self) -> int:
        return semana_de(self.base.duracion)

    @property
    def percentil_real(self) -> float:
        """En qué percentil del Monte Carlo (sin decisión) cae la fecha real simulada de la obra."""
        return float(np.mean(self.riesgo.por_plan["nada"].fin <= self.avance.fin_obra))

    @property
    def aprende_corte(self) -> PronosticoAprende:
        """El pronóstico que aprende en la semana de corte del caso."""
        return next(p for p in self.aprende if p.corte == self.corte)


def ejecutar(params: Parametros) -> Resultado:
    red = obra()
    base = calcular(red)
    rng_obra = np.random.default_rng([params.semilla, FLUJO_OBRA])
    avance = simular(red, params.simulacion, eventos_del_caso(params.eventos), params.inicio, rng_obra)
    if not 1 <= params.corte < avance.fin_obra - 1:
        raise ValueError(
            f"el corte tiene que caer mientras la obra sigue abierta (entre la semana 1 y la "
            f"{semana_de(avance.fin_obra) - 2}); llegó la semana {params.corte}"
        )
    ultima = max(semana_de(avance.fin_obra), semana_de(base.duracion))
    pv = curva_pv(red, base, ultima)
    ind = indicadores(red, base, avance, params.corte)
    validacion_obra = validar_obra(red, base, avance, params.validacion.cortes_obra)
    ajuste = ajustar(red, params)
    validacion = validar_replicas(red, base, params, ajuste)
    formula = validacion.formula_elegida

    replan = replanificar(red, avance, params.corte)
    proy = proyeccion(replan, ind.ev, ind.ac, ind.factor_restante(formula))
    valor = valor_del_tiempo(params, base.duracion)
    rng_mc = np.random.default_rng([params.semilla, FLUJO_MONTECARLO])
    x = extracciones(replan, params.riesgo, params.riesgo.corridas, rng_mc)
    evaluar = esperanza(replan, params.riesgo, x, valor.contractual)
    dec = decidir(replan, ind.eac[formula], valor, params, evaluar)

    riesgo = montecarlo(replan, {p.id: p.duraciones for p in dec.planes}, params.riesgo, valor.contractual, x)
    reneg = dec.plan("renegociar")
    curvas = {"acelerar": curva_riesgo(replan, params.riesgo, x, "acelerar", dec.curva_acelerar, dec.eac, valor)}
    if reneg.disponible:
        curvas["combinar"] = curva_riesgo(
            replan, params.riesgo, x, "combinar", dec.curva_combinar, dec.eac + reneg.costo_renegociar, valor
        )
    cortes_aprende = sorted({*(p.corte for p in validacion_obra.pronosticos), params.corte})
    pronosticos = tuple(pronosticar(avance, c, ajuste.previo, ajuste.ruido, ajuste.contraccion) for c in cortes_aprende)
    reco = dec.recomendada.id
    sens = {p: sensibilidad(x, riesgo.por_plan[p].fin) for p in dict.fromkeys(("nada", reco))}
    verificacion = verificar(replan, avance, dec, valor, params)
    rendimiento = next(p for p in pronosticos if p.corte == params.corte).rendimiento
    return Resultado(
        params=params,
        red=red,
        base=base,
        avance=avance,
        pv=pv,
        ev=curva_ev(avance, params.corte),
        ac=curva_ac(avance, params.corte),
        indicadores=ind,
        validacion_obra=validacion_obra,
        validacion=validacion,
        formula=formula,
        replan=replan,
        proyeccion=proy,
        valor=valor,
        evaluar=evaluar,
        decisiones=dec,
        riesgo=riesgo,
        curvas_riesgo=curvas,
        linea_base=linea_base(ind),
        sensibilidad=sensibilidad_decision(dec, params, evaluar, plan_fijo(dec, avance, verificacion, params)),
        ajuste=ajuste,
        aprende=pronosticos,
        sensibilidad_partidas=sens,
        frontera=frontera(dec, curvas),
        verificacion=verificacion,
        brecha=brecha(replan, dec, verificacion, params.riesgo, x, rendimiento),
        escalada=escalada(replan, avance, dec, verificacion, params, x, rendimiento),
    )
