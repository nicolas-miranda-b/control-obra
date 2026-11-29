"""Replanificación desde el corte: el CPM de lo que falta, con lo que la obra sabe ese día.

* Las partidas terminadas salen de la red (sus precedencias ya se cumplieron).
* Una partida en curso empieza en el corte con lo que le falta, al ritmo que lleva: si hizo
  el 40 % en 3 semanas, el 60 % que falta lleva 4,5. Con menos del 15 % hecho o menos de una
  semana en obra se usa el ritmo planificado, y el ritmo observado se acota entre 0,7 y 2
  veces el planificado.
* Un suministro en curso termina en la fecha de entrega que conoce la obra: la de la línea
  base o, si el fabricante ya avisó un atraso, la nueva (y para el Monte Carlo pasa a ser un
  "suministro confirmado", con menos riesgo que uno que nunca revisó su fecha).
* Lo que no empezó dura lo de la línea base: la replanificación no inventa atrasos; el
  riesgo de lo que falta lo pone el Monte Carlo.
* Un comienzo-comienzo con la predecesora en curso espera solo el desfase que le falta, al
  ritmo de la predecesora.

Nada empieza antes del corte. Con esto salen la fecha de fin proyectada, la holgura de cada
partida pendiente, la ruta crítica de lo que falta y la base de las dos decisiones.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.cpm import Pasadas, Programa, calcular, pasadas
from obra.red import Red
from obra.simulacion import Avance

AVANCE_MINIMO = 0.15  # con menos avance, el ritmo observado no dice mucho
RITMO_ACOTADO = (0.7, 2.0)

Vector = NDArray[np.float64]


@dataclass(frozen=True)
class Replan:
    """Lo que falta de la obra, replanificado en la semana de corte."""

    red: Red  # la obra completa
    corte: int
    pendiente: Red  # solo las partidas sin terminar
    duraciones: Vector  # lo que le falta a cada pendiente (semanas)
    desfases: Vector  # desfase de cada precedencia de ``pendiente`` (semanas)
    progreso: Vector  # avance al corte, en la red completa
    inicio_real: Vector  # NaN si no empezó
    fin_real: Vector  # NaN si no terminó al corte
    ritmo: Vector  # semanas de calendario por semana de trabajo planificado, por pendiente
    riesgo: tuple[str, ...]  # tipo de partida para el Monte Carlo, por pendiente
    programa: Programa  # CPM de lo pendiente

    @property
    def fin(self) -> float:
        """Fin proyectado de la obra (semanas desde el inicio)."""
        return self.programa.duracion if len(self.pendiente) else float(np.nanmax(self.fin_real))

    def calcular(self, duraciones: Vector) -> Programa:
        """El CPM de lo pendiente con otras duraciones (una decisión), con los mismos desfases."""
        return calcular(
            self.pendiente, duraciones, self._desfases(duraciones), np.full(len(self.pendiente), self.corte)
        )

    def _desfases(self, duraciones: Vector) -> Vector:
        """Un desfase CC se estira o se encoge con la duración de su predecesora."""
        return np.asarray(self._desfases_lote(np.atleast_2d(duraciones))[0], dtype=np.float64)

    def _desfases_lote(self, duraciones: NDArray[np.float64]) -> NDArray[np.float64]:
        escala = duraciones / np.where(self.duraciones > 0, self.duraciones, 1.0)[None, :]
        lag = np.broadcast_to(self.desfases, (duraciones.shape[0], len(self.desfases))).copy()
        for e, ar in enumerate(self.pendiente.aristas):
            if ar.tipo == "CC":
                lag[:, e] *= escala[:, ar.i]
        return lag

    def lote(self, duraciones: NDArray[np.float64]) -> Pasadas:
        """El CPM de lo pendiente para un lote de duraciones (k, n): Monte Carlo y combinaciones."""
        return pasadas(
            self.pendiente, duraciones, self._desfases_lote(duraciones), np.full(len(self.pendiente), self.corte)
        )

    def capacidad(self) -> Vector:
        """Semanas que se le pueden sacar a lo que falta de cada pendiente, acelerando."""
        cap = []
        for k, a in enumerate(self.pendiente.actividades):
            p = self.progreso[self.red.indice[a.id]]
            cap.append(min(a.acortable * (1.0 - p), 0.6 * self.duraciones[k]))
        return np.array(cap)

    def estado(self, id: str) -> str:
        k = self.red.indice[id]
        if not math.isnan(self.fin_real[k]):
            return "terminada"
        return "en curso" if not math.isnan(self.inicio_real[k]) else "sin empezar"

    def fechas(self, programa: Programa | None = None) -> tuple[Vector, Vector]:
        """Inicio y fin de cada partida de la obra completa: reales si ya pasaron, si no proyectados."""
        prog = programa or self.programa
        inicio = self.inicio_real.copy()
        fin = self.fin_real.copy()
        for k, a in enumerate(self.pendiente.actividades):
            j = self.red.indice[a.id]
            if math.isnan(inicio[j]):
                inicio[j] = prog.inicio_temprano[k]
            fin[j] = prog.fin_temprano[k]
        return inicio, fin


def entrega_conocida(avance: Avance, corte: int, k: int) -> float:
    """La fecha de entrega de un suministro que conoce la obra al corte."""
    a = avance.red.actividades[k]
    inicio = float(avance.inicio[k])
    if corte > avance.aviso:
        return inicio + a.duracion + avance.eventos.atraso_ascensor
    return inicio + a.duracion


def replanificar(red: Red, avance: Avance, corte: int) -> Replan:
    """Replanifica lo que falta con la información de la semana ``corte``."""
    progreso = avance.progreso_al(corte)
    inicio_real = np.where(avance.inicio < corte - 1e-9, avance.inicio, np.nan)
    fin_real = np.where(avance.fin <= corte + 1e-9, avance.fin, np.nan)
    pendientes = [a.id for k, a in enumerate(red.actividades) if math.isnan(fin_real[k])]
    sub = red.sub(pendientes)
    duraciones, ritmos, riesgos = [], [], []
    for a in sub.actividades:
        k = red.indice[a.id]
        p = float(progreso[k])
        ritmo = 1.0
        riesgos.append(a.riesgo)
        if math.isnan(inicio_real[k]):
            restante = a.duracion
        elif a.suministro:
            restante = max(entrega_conocida(avance, corte, k) - corte, 0.25)
            ritmo = restante / max((1 - p) * a.duracion, 1e-9)
            if corte > avance.aviso:
                riesgos[-1] = "suministro confirmado"
        else:
            transcurrido = corte - float(inicio_real[k])
            if p >= AVANCE_MINIMO and transcurrido >= 1.0:
                ritmo = float(np.clip(transcurrido / (p * a.duracion), *RITMO_ACOTADO))
            restante = max((1 - p) * a.duracion * ritmo, 0.05)
        duraciones.append(restante)
        ritmos.append(ritmo)
    dur = np.array(duraciones, dtype=np.float64)
    ritmo_arr = np.array(ritmos, dtype=np.float64)
    desfases = []
    for ar in sub.aristas:
        if ar.tipo == "CC":
            pred = sub.actividades[ar.i]
            hecho = float(progreso[red.indice[pred.id]]) * pred.duracion
            desfases.append(max(ar.desfase - hecho, 0.0) * ritmo_arr[ar.i])
        else:
            desfases.append(ar.desfase)
    desfase_arr = np.array(desfases, dtype=np.float64)
    programa = calcular(sub, dur, desfase_arr, np.full(len(sub), float(corte)))
    return Replan(
        red=red,
        corte=corte,
        pendiente=sub,
        duraciones=dur,
        desfases=desfase_arr,
        progreso=progreso,
        inicio_real=inicio_real,
        fin_real=fin_real,
        ritmo=ritmo_arr,
        riesgo=tuple(riesgos),
        programa=programa,
    )


def proyeccion(
    replan: Replan, ev_corte: float, ac_corte: float, factor: float, programa: Programa | None = None
) -> tuple[Vector, Vector, Vector]:
    """EV y AC acumulados proyectados, semana a semana, desde el corte hasta el fin.

    Lo que falta de cada partida se reparte en línea recta entre su inicio y su fin
    replanificados. El AC proyectado suma ``factor`` Bs por cada Bs de presupuesto que se gana
    (``Indicadores.factor_restante`` de la fórmula de EAC elegida). Devuelve las semanas
    (del corte al fin, enteras), el EV y el AC.
    """
    prog = programa or replan.programa
    fin = prog.duracion if len(replan.pendiente) else float(replan.corte)
    semanas = np.arange(replan.corte, math.ceil(fin - 1e-9) + 1, dtype=np.float64)
    resto = np.array(
        [a.presupuesto * (1.0 - replan.progreso[replan.red.indice[a.id]]) for a in replan.pendiente.actividades]
    )
    dur = np.where(prog.duraciones > 0, prog.duraciones, 1e-9)
    hecho = np.clip((semanas[:, None] - prog.inicio_temprano[None, :]) / dur[None, :], 0.0, 1.0)
    ganado = hecho @ resto
    ev = ev_corte + ganado
    ac = ac_corte + factor * ganado
    return semanas, ev, ac
