"""El pronóstico que aprende del avance: rendimiento observado, costo por grupo de insumos y banda.

Las fórmulas clásicas extrapolan un índice de toda la obra (CPI, SPI(t)); la replanificación CPM
mira las partidas en curso pero deja lo que no empezó con la duración de la línea base, y por eso
se queda corta. Este pronóstico aprende de lo que ya pasó, semana a semana:

* **Fecha: el rendimiento de la obra.** Cada partida que ya empezó (no los suministros, que van
  con el calendario del fabricante) dice cuánto más lenta fue que lo planificado:
  ``r = log(semanas reales / semanas planificadas)``, con lo hecho hasta el corte si sigue en
  curso (desde el 15 % de avance y una semana en obra). El rendimiento común de la obra se estima
  con un modelo normal-normal: un previo centrado en el plan, ``μ ~ N(0, τ²)``, y cada partida
  como una medición ruidosa, ``r_i ~ N(μ, σ²)``. La media posterior

      μ̂ = (Σ r_i / σ²) / (1/τ² + n/σ²)

  contrae hacia el plan cuando hay pocas partidas y sigue a los datos cuando hay muchas. Lo que
  no empezó dura ``d · exp(μ̂)`` y se vuelve a calcular el CPM de lo que falta.
* **Costo: el CPI de cada grupo de insumos.** El sobrecosto no es parejo: el acero subió más que
  lo local. Lo que falta de cada grupo (acero, importado, local) se divide por el CPI del grupo,
  contraído hacia el CPI de la obra (*partial pooling*): al grupo se le «prestan» ``κ · BAC_grupo``
  Bs de presupuesto ganados al CPI de la obra. Un grupo sin avance usa el CPI de la obra.
* **Banda: predicción conforme.** El error de cada pronóstico (pronóstico − real) se mide en obras
  de entrenamiento, corte por corte; sus cuantiles dan la banda alrededor del pronóstico de hoy.

τ, σ y κ se eligen en ``SupuestosAprendizaje.obras`` obras de **entrenamiento** (otro flujo del
generador que las 200 de la validación), por el menor error absoluto medio en los cortes de
elección; las cifras que se publican se miden en las obras de validación, fuera de muestra.

Lo que no hace: no separa la lluvia del rendimiento (lo que se atrasó la estructura en la época de
lluvias se le carga también a lo interior), no aprende la correlación entre partidas y no sirve
antes de que haya partidas empezadas: sin datos, es la replanificación CPM.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.config import FLUJO_AJUSTE, Parametros
from obra.red import Red
from obra.replan import AVANCE_MINIMO, Replan, replanificar
from obra.simulacion import Avance, eventos_al_azar, simular

Vector = NDArray[np.float64]
GRUPOS = ("acero", "importado", "local")


def observaciones(avance: Avance, corte: int) -> Vector:
    """``log(semanas reales / planificadas)`` de cada partida (no suministro) que empezó antes del corte."""
    progreso = avance.progreso_al(corte)
    salida = []
    for k, a in enumerate(avance.red.actividades):
        inicio, fin = float(avance.inicio[k]), float(avance.fin[k])
        if a.suministro or not inicio < corte - 1e-9:
            continue
        if fin <= corte + 1e-9:
            salida.append(math.log(max(fin - inicio, 1e-6) / a.duracion))
        elif progreso[k] >= AVANCE_MINIMO and corte - inicio >= 1.0:
            salida.append(math.log((corte - inicio) / (float(progreso[k]) * a.duracion)))
    return np.array(salida, dtype=np.float64)


def posterior(obs: Vector, previo: float, ruido: float) -> tuple[float, float]:
    """Media y desvío posteriores del logaritmo del rendimiento común (previo centrado en el plan)."""
    precision = 1.0 / previo**2 + len(obs) / ruido**2
    return float(obs.sum() / ruido**2 / precision), math.sqrt(1.0 / precision)


def sin_empezar(replan: Replan) -> NDArray[np.bool_]:
    """Las pendientes que no empezaron y no son suministros: las que se escalan por el rendimiento."""
    return np.array(
        [
            math.isnan(replan.inicio_real[replan.red.indice[a.id]]) and not a.suministro
            for a in replan.pendiente.actividades
        ]
    )


def duraciones(replan: Replan, factor: float) -> Vector:
    """Lo que falta con lo no empezado escalado por el rendimiento aprendido."""
    return np.asarray(np.where(sin_empezar(replan), replan.duraciones * factor, replan.duraciones), dtype=np.float64)


def costo_por_grupo(avance: Avance, corte: int, contraccion: float) -> float:
    """EAC = AC + Σ (presupuesto que falta del grupo) / CPI del grupo, contraído hacia el CPI de la obra."""
    red = avance.red
    presupuesto = np.array([a.presupuesto for a in red.actividades])
    grupo = np.array([a.grupo_costo for a in red.actividades])
    progreso, costo = avance.progreso_al(corte), avance.costo_al(corte)
    ev, ac = float(presupuesto @ progreso), float(costo.sum())
    cpi = ev / ac
    etc = 0.0
    for g in GRUPOS:
        m = grupo == g
        prestado = contraccion * float(presupuesto[m].sum())
        ev_g, ac_g = float(presupuesto[m] @ progreso[m]), float(costo[m].sum())
        cpi_g = (ev_g + prestado) / (ac_g + prestado / cpi) if ev_g + prestado > 0 else cpi
        etc += float(presupuesto[m] @ (1.0 - progreso[m])) / cpi_g
    return ac + etc


@dataclass(frozen=True)
class Pronostico:
    """El pronóstico que aprende en una semana de corte."""

    corte: int
    n: int  # partidas que aportan al rendimiento
    log_rendimiento: float  # μ̂
    desvio: float  # desvío posterior de μ
    fin: float  # CPM de lo que falta con lo no empezado escalado
    costo: float  # EAC por grupo de insumos

    @property
    def rendimiento(self) -> float:
        """Semanas reales por semana planificada que se esperan en lo que falta."""
        return math.exp(self.log_rendimiento)


def pronosticar(
    avance: Avance, corte: int, previo: float, ruido: float, contraccion: float, replan: Replan | None = None
) -> Pronostico:
    rp = replan or replanificar(avance.red, avance, corte)
    obs = observaciones(avance, corte)
    mu, sd = posterior(obs, previo, ruido)
    fin = rp.calcular(duraciones(rp, math.exp(mu))).duracion if len(rp.pendiente) else rp.fin
    return Pronostico(corte, len(obs), mu, sd, fin, costo_por_grupo(avance, corte, contraccion))


@dataclass(frozen=True)
class Ajuste:
    """Los hiperparámetros elegidos en las obras de entrenamiento y los errores con que se arma la banda."""

    obras: int
    cortes: tuple[int, ...]
    cortes_eleccion: tuple[int, ...]
    previo: float
    ruido: float
    contraccion: float
    banda: tuple[float, float]
    error_fecha: NDArray[np.float64]  # (obras, cortes): pronóstico − real, semanas (NaN si ya terminó)
    error_costo: NDArray[np.float64]  # (obras, cortes): pronóstico / real − 1
    grilla_fecha: tuple[tuple[float, float, float], ...]  # (τ, σ, error absoluto medio) de cada punto
    grilla_costo: tuple[tuple[float, float], ...]  # (κ, error absoluto medio)

    def cuantiles(self, corte: int, costo: bool = False) -> tuple[float, float, float]:
        """Cuantiles bajo, medio y alto del error en el corte de entrenamiento más cercano."""
        c = min(range(len(self.cortes)), key=lambda i: (abs(self.cortes[i] - corte), self.cortes[i]))
        errores = (self.error_costo if costo else self.error_fecha)[:, c]
        errores = errores[~np.isnan(errores)]
        bajo, alto = self.banda
        return (
            float(np.quantile(errores, bajo)),
            float(np.quantile(errores, 0.5)),
            float(np.quantile(errores, alto)),
        )

    def banda_fecha(self, corte: int, fin: float) -> tuple[float, float, float]:
        """Fin de la obra: cuantil bajo, mediana y alto (real = pronóstico − error)."""
        e_bajo, e_medio, e_alto = self.cuantiles(corte)
        return fin - e_alto, fin - e_medio, fin - e_bajo

    def banda_costo(self, corte: int, costo: float) -> tuple[float, float, float]:
        """Costo directo final: cuantil bajo, mediana y alto (real = pronóstico / (1 + error))."""
        e_bajo, e_medio, e_alto = self.cuantiles(corte, costo=True)
        return costo / (1 + e_alto), costo / (1 + e_medio), costo / (1 + e_bajo)


def _media_abs(errores: NDArray[np.float64], columnas: list[int]) -> float:
    return float(np.nanmean(np.abs(errores[:, columnas])))


def ajustar(red: Red, params: Parametros) -> Ajuste:
    """Elige τ, σ y κ en obras de entrenamiento y guarda sus errores para la banda."""
    a, v = params.aprendizaje, params.validacion
    cortes = tuple(sorted({*v.cortes_obra, *v.cortes_replicas}))
    grilla = list(itertools.product(a.previo, a.ruido))
    fecha = np.full((len(grilla), a.obras, len(cortes)), np.nan)
    costo = np.full((len(a.contraccion), a.obras, len(cortes)), np.nan)
    for r in range(a.obras):
        rng = np.random.default_rng([params.semilla, FLUJO_AJUSTE, r])
        avance = simular(red, params.simulacion, eventos_al_azar(red, v.replicas, rng), params.inicio, rng)
        for c, corte in enumerate(cortes):
            if corte >= avance.fin_obra - 1:
                continue
            rp = replanificar(red, avance, corte)
            obs = observaciones(avance, corte)
            factores = [math.exp(posterior(obs, tau, sigma)[0]) for tau, sigma in grilla]
            lote = np.vstack([duraciones(rp, f) for f in factores])
            fecha[:, r, c] = rp.lote(lote).duracion - avance.fin_obra
            for k, kappa in enumerate(a.contraccion):
                costo[k, r, c] = costo_por_grupo(avance, corte, kappa) / avance.costo_final - 1
    columnas = [cortes.index(c) for c in v.cortes_eleccion]
    errores_fecha = [_media_abs(fecha[g], columnas) for g in range(len(grilla))]
    errores_costo = [_media_abs(costo[k], columnas) for k in range(len(a.contraccion))]
    g = min(range(len(grilla)), key=lambda i: (round(errores_fecha[i], 8), i))
    k = min(range(len(a.contraccion)), key=lambda i: (round(errores_costo[i], 8), i))
    return Ajuste(
        obras=a.obras,
        cortes=cortes,
        cortes_eleccion=v.cortes_eleccion,
        previo=grilla[g][0],
        ruido=grilla[g][1],
        contraccion=a.contraccion[k],
        banda=a.banda,
        error_fecha=fecha[g],
        error_costo=costo[k],
        grilla_fecha=tuple((tau, sigma, e) for (tau, sigma), e in zip(grilla, errores_fecha, strict=True)),
        grilla_costo=tuple(zip(a.contraccion, errores_costo, strict=True)),
    )
