"""Línea base: las reglas que usa una obra sin valor ganado, contra el valor ganado.

* **Costo, la regla de la obra:** «el costo final es el presupuesto más los sobrecostos de
  hoy». Medido el sobrecosto de hoy contra lo ejecutado (``AC − EV``), la regla es
  ``BAC + (AC − EV)``: exactamente la EAC 2, la que supone que lo que falta cuesta lo
  presupuestado. Si el sobrecosto se mide contra lo que el flujo de caja decía que se iba a
  gastar a la fecha (``AC − PV``, sin valor ganado), una obra atrasada parece ahorrar: gasta
  menos de lo previsto porque hizo menos de lo previsto.
* **Plazo, la proyección lineal del avance físico:** si a la semana ``AT`` va el ``EV/BAC``
  de la obra, terminará en ``AT / (EV/BAC)``. No ve que la curva S arranca lenta y se acelera.

La comparación con lo que de verdad pasa (la obra simulada hasta el final) está en
``validacion.py``.
"""

from __future__ import annotations

from dataclasses import dataclass

from obra.valor_ganado import Indicadores

REGLA_COSTO = "presupuesto + sobrecostos de hoy"
REGLA_FECHA = "proyección lineal del avance físico"


@dataclass(frozen=True)
class LineaBase:
    bac: float
    sobrecosto_hoy: float  # AC − EV
    costo_regla: float  # BAC + (AC − EV) = EAC 2
    desvio_contra_flujo: float  # AC − PV
    costo_sin_valor_ganado: float  # BAC + (AC − PV)
    avance_fisico: float  # EV / BAC
    fecha_regla: float  # AT / (EV / BAC), semanas desde el inicio


def costo_regla(ind: Indicadores) -> float:
    return ind.bac + (ind.ac - ind.ev)


def costo_sin_valor_ganado(ind: Indicadores) -> float:
    return ind.bac + (ind.ac - ind.pv)


def fecha_regla(ind: Indicadores) -> float:
    return ind.semana / ind.avance_fisico


def linea_base(ind: Indicadores) -> LineaBase:
    return LineaBase(
        bac=ind.bac,
        sobrecosto_hoy=ind.ac - ind.ev,
        costo_regla=costo_regla(ind),
        desvio_contra_flujo=ind.ac - ind.pv,
        costo_sin_valor_ganado=costo_sin_valor_ganado(ind),
        avance_fisico=ind.avance_fisico,
        fecha_regla=fecha_regla(ind),
    )
