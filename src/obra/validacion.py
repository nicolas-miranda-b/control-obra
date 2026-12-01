"""Validación: como el futuro es simulado, la verdad se conoce.

Se simula la obra hasta el final y, en varias semanas de corte, se pronostica con lo que se
sabía ese día: las tres EAC (y la regla sin valor ganado) para el costo final; earned
schedule, la replanificación CPM y la proyección lineal del avance para la fecha de fin. Cada
pronóstico se compara con el costo y la fecha reales simulados.

Una sola obra es un solo caso: la misma comparación se repite en ``SupuestosReplicas.n``
obras simuladas con la misma red y las mismas reglas, y otra suerte (lluvia, rendimiento,
precios, el atraso del ascensor y las esperas de suministro). La fórmula de EAC que se
recomienda es la de menor error absoluto medio en las réplicas, en los cortes de
``cortes_eleccion``. En las réplicas también se mira si el Monte Carlo está calibrado: en qué
fracción de las obras la fecha real queda por debajo de su P50 y de su P80.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra import aprende
from obra.config import FLUJO_REPLICAS, Parametros
from obra.cpm import Programa
from obra.linea_base import costo_sin_valor_ganado, fecha_regla
from obra.montecarlo import correr, extracciones
from obra.red import Red
from obra.replan import replanificar
from obra.simulacion import Avance, eventos_al_azar, simular
from obra.valor_ganado import FORMULAS, indicadores

METODOS_COSTO = (*FORMULAS, "sin_valor_ganado")
METODOS_FECHA = ("es", "cpm", "lineal")
NOMBRE_METODO = {
    "cpi": "EAC 1 = BAC / CPI",
    "presupuesto": "EAC 2 = AC + (BAC − EV) (la regla de la obra)",
    "cpi_spi": "EAC 3 = AC + (BAC − EV) / (CPI × SPI)",
    "sin_valor_ganado": "Presupuesto + (AC − PV), sin valor ganado",
    "es": "Earned schedule: PD / SPI(t)",
    "cpm": "Replanificación CPM desde el corte",
    "lineal": "Proyección lineal del avance físico (la regla de la obra)",
    "grupos": "EAC por grupo de insumos (aprende)",
    "aprende": "CPM con el rendimiento aprendido (aprende)",
}
# Los pronósticos que aprenden del avance (``aprende.py``): se validan aparte, sin entrar en la
# elección de la fórmula ni de la fecha recomendadas (que siguen siendo las clásicas).
APRENDE_COSTO = "grupos"
APRENDE_FECHA = "aprende"

Matriz = NDArray[np.float64]


@dataclass(frozen=True)
class Pronostico:
    """Lo que se pronostica en una semana de corte."""

    corte: int
    avance: float  # EV / BAC
    avance_plan: float  # PV / BAC
    spi: float
    cpi: float
    spi_t: float
    costo: dict[str, float]
    fecha: dict[str, float]


def pronosticar(red: Red, base: Programa, avance: Avance, corte: int) -> Pronostico:
    ind = indicadores(red, base, avance, corte)
    costo = {**ind.eac, "sin_valor_ganado": costo_sin_valor_ganado(ind)}
    fecha = {"es": ind.ieac_t, "cpm": replanificar(red, avance, corte).fin, "lineal": fecha_regla(ind)}
    return Pronostico(corte, ind.avance_fisico, ind.avance_plan, ind.spi, ind.cpi, ind.spi_t, costo, fecha)


@dataclass(frozen=True)
class ValidacionObra:
    """Los pronósticos de la obra del caso en cada corte, contra su costo y su fecha reales."""

    costo_real: float
    fin_real: float
    pronosticos: tuple[Pronostico, ...]

    def error_costo(self, metodo: str) -> Matriz:
        """Error relativo de cada corte: (pronóstico − real) / real."""
        return np.array([p.costo[metodo] / self.costo_real - 1 for p in self.pronosticos])

    def error_fecha(self, metodo: str) -> Matriz:
        """Error en semanas de cada corte: pronóstico − real."""
        return np.array([p.fecha[metodo] - self.fin_real for p in self.pronosticos])

    def en(self, corte: int) -> Pronostico | None:
        return next((p for p in self.pronosticos if p.corte == corte), None)


def validar_obra(red: Red, base: Programa, avance: Avance, cortes: tuple[int, ...]) -> ValidacionObra:
    validos = tuple(c for c in cortes if c < avance.fin_obra - 1)
    return ValidacionObra(
        costo_real=avance.costo_final,
        fin_real=avance.fin_obra,
        pronosticos=tuple(pronosticar(red, base, avance, c) for c in validos),
    )


@dataclass(frozen=True)
class ValidacionReplicas:
    """Los errores de cada método en las obras simuladas de la validación."""

    n: int
    cortes: tuple[int, ...]
    cortes_eleccion: tuple[int, ...]
    corte_riesgo: int
    costo_real: Matriz  # (n,)
    fin_real: Matriz  # (n,)
    error_costo: dict[str, Matriz]  # (n, cortes), relativo; NaN si la obra ya terminó
    error_fecha: dict[str, Matriz]  # (n, cortes), semanas
    percentil_real: Matriz  # (n,) en qué percentil del Monte Carlo cae la fecha real, al corte de riesgo

    def corte_cercano(self, semana: int) -> int:
        """El corte de las réplicas más cercano a una semana (a igualdad, el anterior)."""
        return min(self.cortes, key=lambda c: (abs(c - semana), c))

    def _columnas(self, cortes: tuple[int, ...]) -> list[int]:
        return [self.cortes.index(c) for c in cortes]

    def mape(self, metodo: str, cortes: tuple[int, ...] | None = None) -> float:
        cols = self._columnas(cortes or self.cortes)
        return float(np.nanmean(np.abs(self.error_costo[metodo][:, cols])))

    def sesgo_costo(self, metodo: str, cortes: tuple[int, ...] | None = None) -> float:
        cols = self._columnas(cortes or self.cortes)
        return float(np.nanmean(self.error_costo[metodo][:, cols]))

    def mae(self, metodo: str, cortes: tuple[int, ...] | None = None) -> float:
        cols = self._columnas(cortes or self.cortes)
        return float(np.nanmean(np.abs(self.error_fecha[metodo][:, cols])))

    def sesgo_fecha(self, metodo: str, cortes: tuple[int, ...] | None = None) -> float:
        cols = self._columnas(cortes or self.cortes)
        return float(np.nanmean(self.error_fecha[metodo][:, cols]))

    def gana(self, metodo: str, contra: str, cortes: tuple[int, ...] | None = None, fecha: bool = False) -> float:
        """Fracción de las obras y cortes en que ``metodo`` se equivoca menos que ``contra``."""
        cols = self._columnas(cortes or self.cortes)
        errores = self.error_fecha if fecha else self.error_costo
        a, b = np.abs(errores[metodo][:, cols]), np.abs(errores[contra][:, cols])
        validos = ~(np.isnan(a) | np.isnan(b))
        return float(np.mean(a[validos] < b[validos]))

    @property
    def formula_elegida(self) -> str:
        """La fórmula de EAC de menor error absoluto medio en los cortes de elección."""
        return min(FORMULAS, key=lambda f: (round(self.mape(f, self.cortes_eleccion), 8), FORMULAS.index(f)))

    @property
    def fecha_elegida(self) -> str:
        return min(METODOS_FECHA, key=lambda m: (round(self.mae(m, self.cortes_eleccion), 8), METODOS_FECHA.index(m)))

    def cobertura(self, q: float) -> float:
        """Fracción de las obras cuya fecha real queda por debajo del percentil ``q`` del Monte Carlo."""
        return float(np.mean(self.percentil_real <= q))

    def cobertura_entre(self, bajo: float, alto: float) -> float:
        """Fracción de las obras cuya fecha real cae entre los percentiles ``bajo`` y ``alto`` del Monte Carlo."""
        return float(np.mean((self.percentil_real > bajo) & (self.percentil_real <= alto)))

    def cobertura_banda(self, ajuste: aprende.Ajuste, corte: int, costo: bool = False) -> float:
        """Fracción de las obras cuyo valor real cae dentro de la banda del pronóstico que aprende."""
        errores = self.error_costo[APRENDE_COSTO] if costo else self.error_fecha[APRENDE_FECHA]
        e = errores[:, self.cortes.index(corte)]
        e = e[~np.isnan(e)]
        bajo, _, alto = ajuste.cuantiles(corte, costo)
        return float(np.mean((e >= bajo) & (e <= alto)))


def validar_replicas(
    red: Red, base: Programa, params: Parametros, ajuste: aprende.Ajuste | None = None
) -> ValidacionReplicas:
    """Los errores de cada pronóstico en las obras de la validación (con ``ajuste``, también los que aprenden)."""
    v, s = params.validacion, params.validacion.replicas
    cortes = v.cortes_replicas
    costos = (*METODOS_COSTO, APRENDE_COSTO) if ajuste else METODOS_COSTO
    fechas = (*METODOS_FECHA, APRENDE_FECHA) if ajuste else METODOS_FECHA
    error_costo = {m: np.full((s.n, len(cortes)), np.nan) for m in costos}
    error_fecha = {m: np.full((s.n, len(cortes)), np.nan) for m in fechas}
    costo_real, fin_real, percentil = np.zeros(s.n), np.zeros(s.n), np.full(s.n, np.nan)
    riesgo = params.riesgo
    for r in range(s.n):
        rng = np.random.default_rng([params.semilla, FLUJO_REPLICAS, r])
        eventos = eventos_al_azar(red, s, rng)
        avance = simular(red, params.simulacion, eventos, params.inicio, rng)
        costo_real[r], fin_real[r] = avance.costo_final, avance.fin_obra
        for c_idx, corte in enumerate(cortes):
            if corte >= avance.fin_obra - 1:
                continue
            p = pronosticar(red, base, avance, corte)
            for m in METODOS_COSTO:
                error_costo[m][r, c_idx] = p.costo[m] / avance.costo_final - 1
            for m in METODOS_FECHA:
                error_fecha[m][r, c_idx] = p.fecha[m] - avance.fin_obra
            if ajuste is not None:
                a = aprende.pronosticar(avance, corte, ajuste.previo, ajuste.ruido, ajuste.contraccion)
                error_costo[APRENDE_COSTO][r, c_idx] = a.costo / avance.costo_final - 1
                error_fecha[APRENDE_FECHA][r, c_idx] = a.fin - avance.fin_obra
        if params.corte < avance.fin_obra - 1:
            replan = replanificar(red, avance, params.corte)
            x = extracciones(replan, riesgo, v.corridas_montecarlo, rng)
            fines = correr(replan, riesgo, replan.duraciones, x).fin
            percentil[r] = float(np.mean(fines <= avance.fin_obra))
    return ValidacionReplicas(
        n=s.n,
        cortes=cortes,
        cortes_eleccion=v.cortes_eleccion,
        corte_riesgo=params.corte,
        costo_real=costo_real,
        fin_real=fin_real,
        error_costo=error_costo,
        error_fecha=error_fecha,
        percentil_real=percentil[~np.isnan(percentil)],
    )
