"""Valor ganado (PV, EV, AC), índices, tres fórmulas de EAC y la fecha por *earned schedule*.

Todo en Bs de costo directo (el presupuesto de las partidas) y semanas de obra:

* **PV** (valor planificado): lo que la línea base decía que se iba a hacer hasta la semana,
  valorizado a presupuesto. Cada partida reparte su presupuesto en línea recta entre su inicio
  y su fin tempranos.
* **EV** (valor ganado): lo que de verdad se hizo, valorizado a presupuesto
  (avance de cada partida × su presupuesto).
* **AC** (costo real): lo que de verdad se gastó.

``CV = EV − AC``, ``SV = EV − PV``, ``SPI = EV / PV``, ``CPI = EV / AC``. Las tres EAC
(costo final estimado), con ``ETC = EAC − AC`` y ``VAC = BAC − EAC``:

1. ``BAC / CPI``: lo que falta cuesta como lo hecho (el sobrecosto de hoy se repite);
2. ``AC + (BAC − EV)``: lo que falta cuesta lo presupuestado (el sobrecosto de hoy no se repite);
3. ``AC + (BAC − EV) / (CPI × SPI)``: lo que falta cuesta como lo hecho y además el atraso
   presiona el costo.

*Earned schedule* (Lipke, 2003): ``ES`` es la semana de la línea base en que el PV alcanzó el
EV de hoy, ``SPI(t) = ES / AT`` y ``IEAC(t) = PD / SPI(t)``, con ``AT`` la semana de corte y
``PD`` la duración planificada. A diferencia del SPI en Bs, que vuelve a 1 al terminar la
obra aunque termine tarde, ``SPI(t)`` sigue midiendo el atraso hasta el final.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.cpm import Programa
from obra.red import Red
from obra.simulacion import Avance

FORMULAS = ("cpi", "presupuesto", "cpi_spi")
NOMBRE_FORMULA = {
    "cpi": "EAC 1 = BAC / CPI",
    "presupuesto": "EAC 2 = AC + (BAC − EV)",
    "cpi_spi": "EAC 3 = AC + (BAC − EV) / (CPI × SPI)",
}
FORMULA_CORTA = {"cpi": "BAC/CPI", "presupuesto": "AC + (BAC − EV)", "cpi_spi": "AC + (BAC − EV)/(CPI·SPI)"}
SUPUESTO_FORMULA = {
    "cpi": "lo que falta cuesta como lo hecho",
    "presupuesto": "lo que falta cuesta lo presupuestado",
    "cpi_spi": "lo que falta cuesta como lo hecho y el atraso lo encarece",
}

Vector = NDArray[np.float64]


def presupuestos(red: Red) -> Vector:
    return np.array([a.presupuesto for a in red.actividades], dtype=np.float64)


def curva_pv(red: Red, base: Programa, semanas: int) -> Vector:
    """PV acumulado al final de cada semana, de la 0 a ``semanas`` (después del fin, BAC)."""
    t = np.arange(semanas + 1, dtype=np.float64)[:, None]
    hecho = np.clip((t - base.inicio_temprano[None, :]) / base.duraciones[None, :], 0.0, 1.0)
    return np.asarray(hecho @ presupuestos(red), dtype=np.float64)


def curva_ev(avance: Avance, semanas: int) -> Vector:
    filas = [min(t, avance.semanas) for t in range(semanas + 1)]
    return np.asarray(avance.progreso[filas] @ presupuestos(avance.red), dtype=np.float64)


def curva_ac(avance: Avance, semanas: int) -> Vector:
    filas = [min(t, avance.semanas) for t in range(semanas + 1)]
    return np.asarray(avance.costo[filas].sum(axis=1), dtype=np.float64)


def earned_schedule(pv: Vector, ev: float) -> float:
    """La semana (con decimales) en que la curva de PV alcanzó ``ev``. ``pv[k]`` = PV al final de la semana k."""
    if ev <= pv[0]:
        return 0.0
    if ev >= pv[-1]:
        return float(len(pv) - 1)
    c = int(np.searchsorted(pv, ev, side="right") - 1)  # última semana con PV ≤ EV
    tramo = pv[c + 1] - pv[c]
    return float(c + (ev - pv[c]) / tramo) if tramo > 0 else float(c)


def eac(bac: float, ev: float, ac: float, spi: float, cpi: float) -> dict[str, float]:
    """Las tres fórmulas de EAC, en el orden de ``FORMULAS``."""
    return {
        "cpi": bac / cpi,
        "presupuesto": ac + (bac - ev),
        "cpi_spi": ac + (bac - ev) / (cpi * spi),
    }


@dataclass(frozen=True)
class Indicadores:
    """El valor ganado en una semana de corte."""

    semana: int  # AT
    duracion_plan: float  # PD
    bac: float
    pv: float
    ev: float
    ac: float
    es: float  # earned schedule, semanas

    @property
    def cv(self) -> float:
        return self.ev - self.ac

    @property
    def sv(self) -> float:
        return self.ev - self.pv

    @property
    def spi(self) -> float:
        return self.ev / self.pv

    @property
    def cpi(self) -> float:
        return self.ev / self.ac

    @property
    def spi_t(self) -> float:
        return self.es / self.semana

    @property
    def ieac_t(self) -> float:
        """Duración estimada por earned schedule: PD / SPI(t), en semanas desde el inicio."""
        return self.duracion_plan / self.spi_t

    @property
    def atraso_es(self) -> float:
        """Semanas de atraso a la fecha según earned schedule: AT − ES."""
        return self.semana - self.es

    @property
    def avance_fisico(self) -> float:
        """Avance físico ponderado por presupuesto: EV / BAC."""
        return self.ev / self.bac

    @property
    def avance_plan(self) -> float:
        return self.pv / self.bac

    @property
    def eac(self) -> dict[str, float]:
        return eac(self.bac, self.ev, self.ac, self.spi, self.cpi)

    @property
    def etc(self) -> dict[str, float]:
        return {f: v - self.ac for f, v in self.eac.items()}

    @property
    def vac(self) -> dict[str, float]:
        return {f: self.bac - v for f, v in self.eac.items()}

    def factor_restante(self, formula: str) -> float:
        """Cuánto cuesta cada Bs de presupuesto que falta, según la fórmula: ETC / (BAC − EV)."""
        return self.etc[formula] / (self.bac - self.ev) if self.bac > self.ev else 1.0


def indicadores(red: Red, base: Programa, avance: Avance, semana: int) -> Indicadores:
    pv = curva_pv(red, base, int(np.ceil(base.duracion)))
    ev = avance.ev(semana)
    return Indicadores(
        semana=semana,
        duracion_plan=base.duracion,
        bac=red.presupuesto_total,
        pv=float(pv[min(semana, len(pv) - 1)]),
        ev=ev,
        ac=avance.ac(semana),
        es=earned_schedule(pv, ev),
    )
