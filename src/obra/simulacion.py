"""La obra simulada: avance y costo real semana a semana, de la primera a la última.

En un proyecto real esto es lo que se mide en obra (el avance físico de cada partida, lo
gastado y los atrasos). Aquí se simula con reglas simples y una semilla fija:

* **Rendimiento.** Cada partida trabaja a un ritmo ``1 / factor de duración`` semanas de
  trabajo planificado por semana de calendario. El factor es común a toda la obra (las
  cuadrillas, la supervisión) por uno propio de la partida (lognormal).
* **Lluvia.** Cada semana llueve o no, con la probabilidad de su mes; si llueve se pierde una
  fracción de la semana, que multiplica la exposición de cada partida (0 bajo techo, 1 a cielo
  abierto).
* **Suministros que llegan tarde.** Una partida puede quedar esperando su suministro clave
  unas semanas después de estar lista (el acero de un piso). El ascensor avanza con el
  calendario del fabricante; si avisa un atraso, lo que falta se estira hasta la nueva fecha.
* **Costo.** Los materiales se pagan según el avance; la mano de obra y los equipos, por cada
  semana que la cuadrilla está en obra: si llueve o la partida va más lenta, cuesta más. Cada
  partida tiene además un sobrecosto de precios (común, por grupo de insumos y propio).

Reglas que nunca se rompen (las prueban ``tests/test_simulacion.py``): el avance de cada
partida nunca baja y llega como máximo a 100 %; nada empieza antes que sus predecesoras
(fin-comienzo: después de que terminan; comienzo-comienzo: cuando la anterior lleva el
desfase de trabajo hecho); una partida en comienzo-comienzo nunca va más adelantada que su
predecesora. Sin lluvia, sin atrasos y sin sobrecostos, la obra simulada es exactamente la
línea base.

El tiempo es continuo dentro de cada semana (una partida puede empezar a mitad de semana),
pero el avance y el costo se registran al final de cada semana: la semana *t* va de
``t − 1`` a ``t``.

**Decisiones.** La obra simulada también se puede intervenir desde una semana de corte
(:class:`Intervencion`), para comprobar una decisión contra el mismo mundo que mide los
pronósticos:

* **Acelerar** una partida le multiplica el ritmo desde el corte (una segunda cuadrilla, horas
  extra). La mano de obra se paga por cuadrilla y por semana, así que el trabajo cuesta lo mismo
  que sin acelerar; lo que se paga de más es la prima de ``red.py`` (``costo_acelerar``), que
  cobra la decisión, no el simulador.
* **Renegociar** un suministro adelanta su entrega unas semanas respecto de la fecha que tendría
  (deja al menos una semana de lo que faltaba al corte).

Con la misma suerte (:class:`Suerte`: la lluvia y lo propio de cada partida), dos decisiones se
comparan obra por obra; y la suerte se puede volver a sortear solo de un corte en adelante
(:func:`otro_futuro`), dejando el pasado como fue.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from obra.config import EventosObra, SupuestosReplicas, SupuestosSimulacion
from obra.red import Red

SEMANAS_MAX = 260  # una obra que no termina en cinco años es un error del modelo
EPS = 1e-9

Vector = NDArray[np.float64]


@dataclass(frozen=True)
class Eventos:
    """Lo que le pasa a una obra: derivas de rendimiento y de precios, el ascensor y las esperas."""

    productividad_comun: float = 1.0
    sobrecosto_comun: float = 0.0
    sobrecosto_grupo: dict[str, float] = field(default_factory=dict)
    atraso_ascensor: float = 0.0
    # Semana en que el fabricante avisa el atraso (absoluta), o semanas desde que empezó la fabricación.
    aviso_semana: int | None = None
    aviso_tras_inicio: float | None = None
    esperas: dict[str, float] = field(default_factory=dict)
    con_ruido: bool = True  # sin ruido: sin lluvia y sin desvíos propios de cada partida


def eventos_del_caso(e: EventosObra) -> Eventos:
    """Los eventos con nombre de la obra del caso (``config.EventosObra``)."""
    return Eventos(
        productividad_comun=e.productividad_comun,
        sobrecosto_comun=e.sobrecosto_comun,
        sobrecosto_grupo={"acero": e.sobrecosto_acero, "importado": e.sobrecosto_importado, "local": 0.0},
        atraso_ascensor=e.atraso_ascensor_sem,
        aviso_semana=e.aviso_ascensor_semana,
        esperas=dict(e.esperas),
    )


def sin_eventos() -> Eventos:
    """Ni lluvia, ni atrasos, ni sobrecostos: la obra sale igual que la línea base."""
    return Eventos(con_ruido=False)


def eventos_al_azar(red: Red, s: SupuestosReplicas, rng: np.random.Generator) -> Eventos:
    """Eventos de una obra de la validación, sorteados con las distribuciones de ``SupuestosReplicas``."""
    mediana, desvio = s.productividad_comun
    productividad = float(mediana * math.exp(rng.normal(0.0, desvio)))
    comun = float(rng.normal(*s.sobrecosto_comun))
    acero = float(rng.normal(*s.sobrecosto_acero))
    importado = float(rng.normal(*s.sobrecosto_importado))
    hay_atraso = bool(rng.random() < s.prob_atraso_ascensor)
    atraso = float(rng.integers(s.atraso_ascensor_sem[0], s.atraso_ascensor_sem[1] + 1))
    suministro = next(a for a in red.actividades if a.suministro)
    aviso = float(rng.uniform(0.3, 0.8) * suministro.duracion)
    esperas: dict[str, float] = {}
    for a in red.actividades:
        sorteo, semanas = rng.random(), int(rng.integers(s.espera_sem[0], s.espera_sem[1] + 1))
        if a.puede_esperar and sorteo < s.prob_espera:
            esperas[a.id] = float(semanas)
    return Eventos(
        productividad_comun=productividad,
        sobrecosto_comun=comun,
        sobrecosto_grupo={"acero": acero, "importado": importado, "local": 0.0},
        atraso_ascensor=atraso if hay_atraso else 0.0,
        aviso_tras_inicio=round(aviso),
        esperas=esperas,
    )


@dataclass(frozen=True)
class Suerte:
    """Lo que sale del azar en una obra: la lluvia de cada semana y lo propio de cada partida."""

    lluvia: Vector  # (SEMANAS_MAX,) fracción de cada semana perdida por lluvia
    ruido_duracion: Vector  # (n,) logaritmo del rendimiento propio de cada partida
    ruido_costo: Vector  # (n,) logaritmo del sobrecosto propio de cada partida


@dataclass(frozen=True)
class Intervencion:
    """Una decisión aplicada a la obra simulada desde el final de la semana ``corte``."""

    corte: int
    ritmo: dict[str, float] = field(default_factory=dict)  # partida → por cuánto se multiplica su ritmo (≥ 1)
    adelanto: dict[str, float] = field(default_factory=dict)  # suministro → semanas que se adelanta su entrega

    def __post_init__(self) -> None:
        if any(r < 1.0 for r in self.ritmo.values()):
            raise ValueError("acelerar multiplica el ritmo por 1 o más")
        if any(a < 0.0 for a in self.adelanto.values()):
            raise ValueError("una entrega no se adelanta semanas negativas")


@dataclass(frozen=True)
class Avance:
    """La historia simulada de una obra, semana a semana, hasta que termina la última partida."""

    red: Red
    progreso: NDArray[np.float64]  # (semanas + 1, n): fracción hecha al final de cada semana; fila 0 = inicio
    costo: NDArray[np.float64]  # (semanas + 1, n): costo real acumulado, Bs
    inicio: Vector  # instante real de inicio de cada partida (semanas desde el inicio de obra)
    fin: Vector  # instante real de fin
    lluvia: Vector  # (semanas,) fracción de la semana perdida por lluvia (0: no llovió)
    factor_duracion: Vector
    factor_costo: Vector
    eventos: Eventos
    entrega_suministro: Vector  # fecha de entrega que conoce la obra (NaN si la partida no es un suministro)
    aviso: float  # instante en que el fabricante avisó el atraso (inf si no hubo atraso)
    suerte: Suerte  # el azar con que se simuló (para repetirla con otra decisión o con otro futuro)

    @property
    def semanas(self) -> int:
        return int(self.progreso.shape[0] - 1)

    @property
    def fin_obra(self) -> float:
        return float(self.fin.max())

    @property
    def costo_final(self) -> float:
        return float(self.costo[-1].sum())

    def fila(self, semana: int) -> int:
        """La fila de una semana (después del fin, la última)."""
        return min(max(semana, 0), self.semanas)

    def progreso_al(self, semana: int) -> Vector:
        return np.asarray(self.progreso[self.fila(semana)], dtype=np.float64)

    def costo_al(self, semana: int) -> Vector:
        return np.asarray(self.costo[self.fila(semana)], dtype=np.float64)

    def ev(self, semana: int) -> float:
        presupuesto = np.array([a.presupuesto for a in self.red.actividades])
        return float(presupuesto @ self.progreso_al(semana))

    def ac(self, semana: int) -> float:
        return float(self.costo_al(semana).sum())


def lluvia_semanal(
    s: SupuestosSimulacion, inicio: dt.date, rng: np.random.Generator, semanas: int = SEMANAS_MAX
) -> Vector:
    """Fracción de cada semana que se pierde por lluvia (0 si no llovió). El mes es el del miércoles."""
    sorteo = rng.random(semanas)
    perdida = rng.uniform(s.perdida_lluvia[0], s.perdida_lluvia[1], semanas)
    meses = [(inicio + dt.timedelta(days=7 * t + 2)).month for t in range(semanas)]
    probabilidad = np.array([s.prob_lluvia[m - 1] for m in meses])
    return np.where(sorteo < probabilidad, perdida, 0.0)


def sortear(red: Red, s: SupuestosSimulacion, inicio: dt.date, rng: np.random.Generator) -> Suerte:
    """La suerte de una obra. El orden de las extracciones está fijo: lluvia, rendimiento y costo."""
    lluvia = lluvia_semanal(s, inicio, rng)
    ruido_duracion = rng.normal(0.0, s.productividad_sigma, len(red))
    ruido_costo = rng.normal(0.0, s.costo_sigma, len(red))
    return Suerte(lluvia, ruido_duracion, ruido_costo)


def otro_futuro(
    avance: Avance, corte: int, s: SupuestosSimulacion, inicio: dt.date, rng: np.random.Generator
) -> Suerte:
    """La misma obra hasta el corte y otra suerte después.

    Se vuelve a sortear la lluvia de las semanas que siguen al corte y lo propio de las partidas
    que todavía no empezaron; lo ya pasado (y el rendimiento de lo que está en curso) queda igual.
    """
    nueva = sortear(avance.red, s, inicio, rng)
    empezo = avance.inicio < corte - EPS
    return Suerte(
        np.concatenate([avance.suerte.lluvia[:corte], nueva.lluvia[corte:]]),
        np.where(empezo, avance.suerte.ruido_duracion, nueva.ruido_duracion),
        np.where(empezo, avance.suerte.ruido_costo, nueva.ruido_costo),
    )


def simular(
    red: Red,
    s: SupuestosSimulacion,
    eventos: Eventos,
    inicio: dt.date,
    rng: np.random.Generator,
    intervencion: Intervencion | None = None,
    suerte: Suerte | None = None,
) -> Avance:
    """Simula la obra entera, con una decisión desde su corte si se pasa ``intervencion``.

    Sin ``suerte`` se sortea con ``rng`` (:func:`sortear`); con ella, ``rng`` no se usa: es la
    manera de repetir la misma obra con otra decisión o con otro futuro.
    """
    n = len(red)
    acts = red.actividades
    suerte = sortear(red, s, inicio, rng) if suerte is None else suerte
    lluvia, ruido_duracion, ruido_costo = suerte.lluvia, suerte.ruido_duracion, suerte.ruido_costo
    if not eventos.con_ruido:
        lluvia = np.zeros_like(lluvia)
        ruido_duracion = np.zeros(n)
        ruido_costo = np.zeros(n)
    factor_duracion = np.array(
        [1.0 if a.suministro else eventos.productividad_comun * math.exp(ruido_duracion[k]) for k, a in enumerate(acts)]
    )
    factor_costo = np.array(
        [
            (1 + eventos.sobrecosto_comun) * (1 + eventos.sobrecosto_grupo.get(a.grupo_costo, 0.0)) * math.exp(e)
            for a, e in zip(acts, ruido_costo, strict=True)
        ]
    )
    d = np.array([a.duracion for a in acts])
    presupuesto = np.array([a.presupuesto for a in acts])

    trabajo = np.zeros(n)  # semanas de trabajo planificado ya hechas
    inicio_real = np.full(n, np.nan)
    fin_real = np.full(n, np.nan)
    cruce = np.full(len(red.aristas), np.nan)  # cuándo la predecesora de un CC completó el desfase
    entrega = np.full(n, np.nan)
    aviso = math.inf
    filas_progreso = [np.zeros(n)]
    filas_costo = [np.zeros(n)]
    costo = np.zeros(n)
    desde_corte = math.inf if intervencion is None else float(intervencion.corte)
    acelera = np.ones(n)
    adelanto = np.zeros(n)
    if intervencion is not None:
        for id, factor in intervencion.ritmo.items():
            acelera[red.indice[id]] = factor
        for id, semanas in intervencion.adelanto.items():
            adelanto[red.indice[id]] = semanas

    for t in range(1, SEMANAS_MAX + 1):
        t0 = t - 1.0
        perdida = float(lluvia[t - 1])
        decidido = t0 >= desde_corte - EPS
        for j in red.orden:
            a = acts[j]
            if not math.isnan(fin_real[j]):
                continue
            if math.isnan(inicio_real[j]):
                listo = 0.0
                for e in red.entradas[j]:
                    ar = red.aristas[e]
                    momento = fin_real[ar.i] + ar.desfase if ar.tipo == "FC" else cruce[e]
                    listo = max(listo, float(momento)) if not math.isnan(momento) else math.inf
                arranque = listo + eventos.esperas.get(a.id, 0.0)
                if arranque >= t - EPS:
                    continue
                inicio_real[j] = arranque
                for e in red.salidas[j]:
                    if red.aristas[e].tipo == "CC" and red.aristas[e].desfase <= 0:
                        cruce[e] = arranque
                if a.suministro:
                    entrega[j] = arranque + a.duracion
                    if eventos.atraso_ascensor > 0:
                        aviso = (
                            float(eventos.aviso_semana - 1)
                            if eventos.aviso_semana is not None
                            else arranque + float(eventos.aviso_tras_inicio or 0.0)
                        )
            desde = max(float(inicio_real[j]), t0)
            # Ritmo: semanas de trabajo planificado por semana de calendario.
            cuadrillas = float(acelera[j]) if decidido and not a.suministro else 1.0
            if a.suministro:
                atrasado = t0 >= aviso - EPS and eventos.atraso_ascensor > 0
                adelantado = decidido and adelanto[j] > 0
                if atrasado or adelantado:
                    fecha = float(inicio_real[j]) + a.duracion + (eventos.atraso_ascensor if atrasado else 0.0)
                    if adelantado:  # deja al menos una semana de lo que faltaba al decidir
                        piso = max(desde_corte, float(inicio_real[j]))
                        fecha = max(fecha - float(adelanto[j]), piso + min(1.0, fecha - piso))
                    entrega[j] = fecha
                    ritmo = (d[j] - trabajo[j]) / max(fecha - desde, EPS)
                else:
                    ritmo = 1.0
            else:
                ritmo = cuadrillas * (1.0 - a.lluvia * perdida) / factor_duracion[j]
            disponible = t - desde
            tope = d[j] - trabajo[j]
            fin_predecesoras = 0.0
            for e in red.entradas[j]:
                ar = red.aristas[e]
                if ar.tipo == "CC":
                    if math.isnan(fin_real[ar.i]):
                        tope = min(tope, trabajo[ar.i] / d[ar.i] * d[j] - trabajo[j])
                    else:
                        fin_predecesoras = max(fin_predecesoras, float(fin_real[ar.i]))
            hecho = max(0.0, min(ritmo * disponible, tope))
            termina = hecho >= d[j] - trabajo[j] - EPS
            if termina:
                hecho = d[j] - trabajo[j]
                fin_real[j] = min(max(desde + hecho / ritmo, fin_predecesoras), float(t))
                en_obra = fin_real[j] - desde
            else:
                en_obra = disponible
            antes = trabajo[j]
            trabajo[j] = d[j] if termina else trabajo[j] + hecho
            for e in red.salidas[j]:
                ar = red.aristas[e]
                if ar.tipo == "CC" and math.isnan(cruce[e]) and trabajo[j] >= ar.desfase - EPS:
                    cruce[e] = min(desde + max(ar.desfase - antes, 0.0) / ritmo, float(t))
            # Los materiales se pagan por avance; la mano de obra, por cuadrilla y por semana en obra.
            mano_de_obra = (1 - a.materiales) * en_obra * cuadrillas / d[j]
            costo[j] += presupuesto[j] * factor_costo[j] * (a.materiales * hecho / d[j] + mano_de_obra)
        filas_progreso.append(np.minimum(trabajo / d, 1.0))
        filas_costo.append(costo.copy())
        if not np.isnan(fin_real).any():
            break
    else:  # pragma: no cover - una red válida siempre termina
        raise RuntimeError(f"la obra no terminó en {SEMANAS_MAX} semanas")

    semanas = len(filas_progreso) - 1
    return Avance(
        red=red,
        progreso=np.array(filas_progreso),
        costo=np.array(filas_costo),
        inicio=inicio_real,
        fin=fin_real,
        lluvia=lluvia[:semanas].copy(),
        factor_duracion=factor_duracion,
        factor_costo=factor_costo,
        eventos=eventos,
        entrega_suministro=entrega,
        aviso=aviso,
        suerte=suerte,
    )
