"""Método de la ruta crítica (CPM), implementación propia sobre la red de ``red.py``.

Pasada hacia adelante (inicio y fin tempranos) y hacia atrás (inicio y fin tardíos) en el
orden topológico de la red, con dos tipos de precedencia:

* fin-comienzo con desfase *l*:  ``IT_j ≥ FT_i + l``;
* comienzo-comienzo con desfase *l*:  ``IT_j ≥ IT_i + l`` y ``FT_j ≥ FT_i``.

Holgura total = ``IA − IT`` (cuánto se puede atrasar sin mover el fin de la obra); holgura
libre = cuánto se puede atrasar sin mover el inicio temprano de ninguna sucesora. Una partida
es crítica si su holgura total es cero.

El cálculo está vectorizado: las duraciones pueden venir en un lote (``k`` filas, una por
corrida del Monte Carlo o por combinación que se prueba al acelerar) y cada pasada recorre
las partidas una vez, con numpy sobre las filas.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.red import Red

TOLERANCIA = 1e-6  # semanas: una holgura menor que esto es cero

Matriz = NDArray[np.float64]


@dataclass(frozen=True)
class Pasadas:
    """Resultado del CPM sobre un lote: matrices de ``k`` filas por ``n`` partidas."""

    inicio_temprano: Matriz
    fin_temprano: Matriz
    inicio_tardio: Matriz
    fin_tardio: Matriz
    holgura_libre: Matriz
    duracion: NDArray[np.float64]  # (k,) fin de la obra en cada fila

    @property
    def holgura_total(self) -> Matriz:
        return self.inicio_tardio - self.inicio_temprano

    @property
    def critica(self) -> NDArray[np.bool_]:
        return self.holgura_total <= TOLERANCIA


def _lote(valores: Matriz | NDArray[np.float64], k: int, n: int) -> Matriz:
    arreglo = np.asarray(valores, dtype=np.float64)
    if arreglo.ndim == 1:
        arreglo = np.broadcast_to(arreglo, (k, n))
    if arreglo.shape != (k, n):
        raise ValueError(f"se esperaba un lote de forma {(k, n)} y llegó {arreglo.shape}")
    return arreglo


def pasadas(
    red: Red,
    duraciones: Matriz,
    desfases: Matriz | None = None,
    piso: NDArray[np.float64] | None = None,
) -> Pasadas:
    """CPM sobre un lote de duraciones.

    ``duraciones``: (k, n) o (n,). ``desfases``: (k, m) o (m,) con un desfase por precedencia
    (``red.aristas``); por defecto, los de la red. ``piso``: (n,) o (k, n), el instante más
    temprano en que puede empezar cada partida (al replanificar, la semana de corte).
    """
    n, m = len(red), len(red.aristas)
    dur = np.atleast_2d(np.asarray(duraciones, dtype=np.float64))
    k = dur.shape[0]
    if dur.shape[1] != n:
        raise ValueError(f"se esperaban {n} duraciones por fila y llegaron {dur.shape[1]}")
    if np.any(dur < 0):
        raise ValueError("una duración no puede ser negativa")
    lag = _lote(np.array([a.desfase for a in red.aristas]) if desfases is None else desfases, k, m)
    base = _lote(np.zeros(n) if piso is None else piso, k, n)

    it = np.zeros((k, n))
    ft = np.zeros((k, n))
    for j in red.orden:
        valor = base[:, j].copy()
        for e in red.entradas[j]:
            ar = red.aristas[e]
            if ar.tipo == "FC":
                np.maximum(valor, ft[:, ar.i] + lag[:, e], out=valor)
            else:
                np.maximum(valor, it[:, ar.i] + lag[:, e], out=valor)
                np.maximum(valor, ft[:, ar.i] - dur[:, j], out=valor)
        it[:, j] = valor
        ft[:, j] = valor + dur[:, j]
    fin = ft.max(axis=1) if n else np.zeros(k)

    ia = np.zeros((k, n))
    fa = np.zeros((k, n))
    libre = np.zeros((k, n))
    for i in reversed(red.orden):
        valor = fin.copy()
        holgura = fin - ft[:, i] if not red.salidas[i] else np.full(k, np.inf)
        for e in red.salidas[i]:
            ar = red.aristas[e]
            if ar.tipo == "FC":
                np.minimum(valor, ia[:, ar.j] - lag[:, e], out=valor)
                np.minimum(holgura, it[:, ar.j] - lag[:, e] - ft[:, i], out=holgura)
            else:
                np.minimum(valor, ia[:, ar.j] - lag[:, e] + dur[:, i], out=valor)
                np.minimum(valor, fa[:, ar.j], out=valor)
                np.minimum(holgura, it[:, ar.j] - lag[:, e] - it[:, i], out=holgura)
                np.minimum(holgura, ft[:, ar.j] - ft[:, i], out=holgura)
        fa[:, i] = valor
        ia[:, i] = valor - dur[:, i]
        libre[:, i] = np.maximum(holgura, 0.0)
    return Pasadas(it, ft, ia, fa, libre, fin)


@dataclass(frozen=True)
class Programa:
    """Un cronograma (una sola fila del CPM), con acceso por id de partida."""

    red: Red
    duraciones: NDArray[np.float64]
    inicio_temprano: NDArray[np.float64]
    fin_temprano: NDArray[np.float64]
    inicio_tardio: NDArray[np.float64]
    fin_tardio: NDArray[np.float64]
    holgura_libre: NDArray[np.float64]
    duracion: float

    @property
    def holgura_total(self) -> NDArray[np.float64]:
        return self.inicio_tardio - self.inicio_temprano

    @property
    def critica(self) -> NDArray[np.bool_]:
        return self.holgura_total <= TOLERANCIA

    @property
    def criticas(self) -> tuple[str, ...]:
        """Las partidas críticas, en orden topológico (la ruta crítica, o la unión si hay varias)."""
        return self.criticas_con(TOLERANCIA)

    def criticas_con(self, tolerancia: float) -> tuple[str, ...]:
        """Las partidas con holgura total hasta ``tolerancia``, en orden topológico."""
        return tuple(self.red.ids[k] for k in self.red.orden if self.holgura_total[k] <= tolerancia)

    def de(self, id: str) -> dict[str, float]:
        k = self.red.indice[id]
        return {
            "duracion": float(self.duraciones[k]),
            "it": float(self.inicio_temprano[k]),
            "ft": float(self.fin_temprano[k]),
            "ia": float(self.inicio_tardio[k]),
            "fa": float(self.fin_tardio[k]),
            "ht": float(self.holgura_total[k]),
            "hl": float(self.holgura_libre[k]),
        }


def calcular(
    red: Red,
    duraciones: NDArray[np.float64] | None = None,
    desfases: NDArray[np.float64] | None = None,
    piso: NDArray[np.float64] | None = None,
) -> Programa:
    """CPM de un solo cronograma. Sin ``duraciones``, las de la línea base."""
    dur = np.array([a.duracion for a in red.actividades], dtype=np.float64) if duraciones is None else duraciones
    p = pasadas(red, dur, desfases, piso)
    return Programa(
        red=red,
        duraciones=np.asarray(dur, dtype=np.float64).copy(),
        inicio_temprano=p.inicio_temprano[0],
        fin_temprano=p.fin_temprano[0],
        inicio_tardio=p.inicio_tardio[0],
        fin_tardio=p.fin_tardio[0],
        holgura_libre=p.holgura_libre[0],
        duracion=float(p.duracion[0]),
    )
