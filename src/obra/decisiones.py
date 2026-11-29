"""Las dos decisiones, recalculando el CPM desde el corte: acelerar o renegociar un suministro.

**Lo que cuesta el tiempo.** Cada semana que la obra sigue abierta cuesta los gastos generales;
cada semana de entrega después de la fecha contractual cuesta además la multa. Con eso, el
costo final de una decisión es::

    costo final = EAC (costo directo, sin la decisión) + costo de la decisión
                  + gastos generales × semanas de obra + multa × semanas de atraso

**Acelerar (crashing).** En cada paso se busca la manera más barata de adelantar el fin de la
obra: se prueban todas las partidas críticas que todavía se pueden acelerar, solas y en grupos
de hasta ``max_frentes`` (cuando hay dos rutas críticas en paralelo hay que acelerar las dos),
se recalcula el CPM de cada combinación en un lote, y gana la que menos cuesta por semana que
de verdad adelanta. Se acorta hasta que aparece otra ruta crítica o se agota lo acelerable, y
se repite. Sale la curva tiempo-costo: el costo por semana ganada sube cada vez que cambia la
ruta crítica. Se acelera hasta el punto de la curva de menor costo final: mientras una semana
menos de obra ahorre más (gastos generales y, si hay atraso, multa) de lo que cuesta.

**Renegociar el suministro.** Pagar un adelanto al proveedor del ascensor a cambio de despacho
prioritario: la entrega llega antes y la partida cuesta más. Las semanas que gana la obra
pueden ser menos que las que gana la entrega, si aparece otra ruta crítica.

**Combinar.** Renegociar y, sobre ese cronograma, acelerar con la misma regla.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from obra.config import Parametros
from obra.cpm import Programa
from obra.formato import semana_de
from obra.replan import Replan

GANANCIA_MINIMA = 1e-3  # semanas: un tramo que adelanta menos que esto no cuenta
PASO_CHICO = 0.01  # semanas: el paso con que se mide cuánto rinde acelerar cada grupo
CASI_CRITICA = 0.01  # semanas: con menos holgura que esto, una partida cuenta como crítica al acelerar
PASOS_MAX = 400
IDS = ("nada", "acelerar", "renegociar", "combinar")
NOMBRE = {
    "nada": "No hacer nada",
    "acelerar": "Acelerar partidas críticas",
    "renegociar": "Renegociar el ascensor",
    "combinar": "Renegociar y acelerar",
}

Vector = NDArray[np.float64]


@dataclass(frozen=True)
class Valor:
    """Lo que cuesta el tiempo: gastos generales por semana, multa por semana de atraso y la fecha contractual."""

    gastos_generales: float
    multa: float
    contractual: int  # semana

    def atraso(self, fin: float) -> int:
        return max(0, semana_de(fin) - self.contractual)

    def tiempo(self, fin: float) -> float:
        """Gastos generales de toda la obra más la multa, en Bs."""
        return self.gastos_generales * semana_de(fin) + self.multa * self.atraso(fin)

    def de_una_semana(self, fin: float) -> float:
        """Lo que se ahorra adelantando una semana el fin (multa solo si hay atraso)."""
        return self.gastos_generales + (self.multa if self.atraso(fin) > 0 else 0.0)


def valor_del_tiempo(params: Parametros, duracion_base: float) -> Valor:
    c = params.costo
    return Valor(c.gastos_generales_bs_sem, c.multa_bs_sem, semana_de(duracion_base) + c.holgura_contractual_sem)


@dataclass(frozen=True)
class Paso:
    """Un tramo de la curva de aceleración (el primero es el punto de partida)."""

    semanas: float  # semanas ganadas acumuladas
    costo: float  # costo de acelerar acumulado, Bs
    marginal: float  # Bs por semana ganada en este tramo
    partidas: tuple[str, ...]  # las que se aceleran en este tramo
    fin: float
    criticas: tuple[str, ...]
    cambia_ruta: bool  # al terminar el tramo hay partidas críticas que antes no lo eran
    duraciones: Vector


@dataclass(frozen=True)
class Punto:
    """Un punto de la curva donde se mira el costo final, con el fin recalculado por el CPM."""

    fin: float
    costo: float  # costo de acelerar, Bs
    duraciones: Vector


@dataclass(frozen=True)
class Curva:
    """La curva tiempo-costo de acelerar, desde un cronograma de partida."""

    pasos: tuple[Paso, ...]
    candidatos: tuple[Punto, ...]  # el inicio, el final de cada tramo y cada cruce de una semana entera

    @property
    def maximo(self) -> float:
        """Cuántas semanas se pueden ganar como máximo, acelerando."""
        return self.pasos[-1].semanas

    def mejor(self, eac: float, extra: float, valor: Valor, escala: float = 1.0) -> Punto:
        """El punto de menor costo final (con el costo de acelerar multiplicado por ``escala``).

        A igualdad de costo final (al boliviano), el que menos acelera.
        """
        return min(
            self.candidatos,
            key=lambda p: (round(eac + extra + escala * p.costo + valor.tiempo(p.fin)), p.costo),
        )


def _puntos(pasos: tuple[Paso, ...]) -> list[tuple[float, float, Vector]]:
    """Puntos donde mirar el costo final: el final de cada tramo y cada vez que el fin cruza una semana entera."""
    salida: list[tuple[float, float, Vector]] = [(pasos[0].fin, 0.0, pasos[0].duraciones)]
    for a, b in itertools.pairwise(pasos):
        for n in range(math.floor(a.fin), math.ceil(b.fin) - 1, -1):
            if b.fin + 1e-9 < n < a.fin - 1e-9:
                f = (a.fin - n) / (a.fin - b.fin)
                salida.append(
                    (float(n), a.costo + f * (b.costo - a.costo), a.duraciones + f * (b.duraciones - a.duraciones))
                )
        salida.append((b.fin, b.costo, b.duraciones))
    return salida


def curva_aceleracion(replan: Replan, duraciones: Vector, max_frentes: int) -> Curva:
    """Acelera de a un tramo, siempre por la combinación de partidas críticas más barata por semana ganada."""
    acts = replan.pendiente.actividades
    costo_sem = np.array([a.costo_acelerar for a in acts])
    queda = replan.capacidad() - (replan.duraciones - duraciones)  # lo que ya se le sacó no se vuelve a sacar
    queda = np.maximum(queda, 0.0)
    dur = duraciones.astype(np.float64).copy()
    prog = replan.calcular(dur)
    pasos = [Paso(0.0, 0.0, 0.0, (), prog.duracion, prog.criticas_con(CASI_CRITICA), False, dur.copy())]
    inicial, costo = prog.duracion, 0.0
    for _ in range(PASOS_MAX):
        critica = prog.holgura_total <= CASI_CRITICA
        candidatas = [k for k in range(len(acts)) if critica[k] and queda[k] > 1e-9 and costo_sem[k] > 0]
        grupos = [g for r in range(1, max_frentes + 1) for g in itertools.combinations(candidatas, r)]
        if not grupos:
            break
        # Razón local: cuánto adelanta el fin un paso chico (hasta otro quiebre todo es lineal).
        chico = np.array([min(PASO_CHICO, *(queda[k] for k in g)) for g in grupos])
        ritmo = (prog.duracion - _fin(replan, dur, grupos, chico)) / chico
        validos = [f for f in range(len(grupos)) if ritmo[f] * chico[f] > GANANCIA_MINIMA * PASO_CHICO]
        if not validos:
            break

        claves = [
            (round(sum(costo_sem[k] for k in g) / max(float(ritmo[f]), 1e-12), 6), len(g), tuple(acts[k].id for k in g))
            for f, g in enumerate(grupos)
        ]
        elegido = min(validos, key=claves.__getitem__)
        g = grupos[elegido]
        tasa = float(ritmo[elegido])
        delta = _largo_del_tramo(
            replan, dur, g, prog.duracion, tasa, float(chico[elegido]), min(1.0, *(queda[k] for k in g))
        )
        nueva = dur.copy()
        nueva[list(g)] -= delta
        prog_nuevo = replan.calcular(nueva)
        gano = prog.duracion - prog_nuevo.duracion
        if gano <= GANANCIA_MINIMA:
            break
        gasto = float(sum(costo_sem[k] for k in g) * delta)
        costo += gasto
        queda[list(g)] -= delta
        antes = set(prog.criticas_con(CASI_CRITICA))
        dur, prog = nueva, prog_nuevo
        pasos.append(
            Paso(
                semanas=inicial - prog.duracion,
                costo=costo,
                marginal=gasto / gano,
                partidas=tuple(acts[k].id for k in g),
                fin=prog.duracion,
                criticas=prog.criticas_con(CASI_CRITICA),
                cambia_ruta=bool(set(prog.criticas_con(CASI_CRITICA)) - antes),
                duraciones=dur.copy(),
            )
        )
    tramos = _juntar(pasos)
    candidatos = tuple(Punto(replan.calcular(d).duracion, c, d) for _, c, d in _puntos(tramos))
    return Curva(tramos, candidatos)


def _fin(replan: Replan, dur: Vector, grupos: list[tuple[int, ...]], pasos: Vector) -> Vector:
    """Fin de la obra acortando cada grupo (una fila del lote por grupo)."""
    lote = np.repeat(dur[None, :], len(grupos), axis=0)
    for fila, (g, delta) in enumerate(zip(grupos, pasos, strict=True)):
        lote[fila, list(g)] -= delta
    return np.asarray(replan.lote(lote).duracion, dtype=np.float64)


def _largo_del_tramo(
    replan: Replan, dur: Vector, grupo: tuple[int, ...], fin: float, tasa: float, lineal: float, tope: float
) -> float:
    """Cuánto acortar el grupo antes de que aparezca otra ruta crítica, sin pasar el tope.

    El fin de la obra baja en línea recta con lo que se acorta hasta el próximo quiebre: se
    prueba una grilla de largos en un lote, se toma el último que sigue en línea recta y se
    afina con una segunda grilla entre ese y el siguiente.
    """
    bajo, alto = lineal, tope
    for _ in range(2):
        largos = np.linspace(bajo, alto, 65)
        ganado = fin - _fin(replan, dur, [grupo] * len(largos), largos)
        lineales = np.nonzero(ganado >= tasa * largos - 1e-7)[0]
        ultimo = int(lineales.max()) if len(lineales) else 0
        if ultimo == len(largos) - 1:
            return float(largos[-1])
        bajo, alto = float(largos[ultimo]), float(largos[ultimo + 1])
    return bajo


def _juntar(pasos: list[Paso]) -> tuple[Paso, ...]:
    """Une los tramos seguidos que aceleran las mismas partidas al mismo costo por semana."""
    salida = [pasos[0]]
    for p in pasos[1:]:
        q = salida[-1]
        if len(salida) > 1 and q.partidas == p.partidas and abs(q.marginal - p.marginal) < 1e-3:
            salida[-1] = Paso(
                p.semanas,
                p.costo,
                p.marginal,
                p.partidas,
                p.fin,
                p.criticas,
                q.cambia_ruta or p.cambia_ruta,
                p.duraciones,
            )
        else:
            salida.append(p)
    return tuple(salida)


@dataclass(frozen=True)
class Cambio:
    """Una partida que la decisión cambia: lo que le falta antes y después, y lo que cuesta."""

    id: str
    antes: float
    despues: float
    costo: float
    como: str  # "acelerar" o "renegociar"


@dataclass(frozen=True)
class Plan:
    """Una decisión con su cronograma de lo que falta."""

    id: str
    duraciones: Vector
    costo_acelerar: float
    costo_renegociar: float
    programa: Programa
    cambios: tuple[Cambio, ...]
    disponible: bool = True

    @property
    def nombre(self) -> str:
        return NOMBRE[self.id]

    @property
    def costo_extra(self) -> float:
        return self.costo_acelerar + self.costo_renegociar

    @property
    def fin(self) -> float:
        return self.programa.duracion

    @property
    def semana_fin(self) -> int:
        return semana_de(self.fin)


@dataclass(frozen=True)
class CostoFinal:
    directo: float  # EAC + costo de la decisión
    gastos_generales: float
    multa: float
    semanas_atraso: int

    @property
    def total(self) -> float:
        return self.directo + self.gastos_generales + self.multa


@dataclass(frozen=True)
class Decisiones:
    replan: Replan
    valor: Valor
    eac: float  # costo directo final estimado sin decisión (la EAC recomendada)
    curva_acelerar: Curva
    curva_combinar: Curva
    planes: tuple[Plan, ...]
    renegociar_actividad: str
    renegociar_semanas: float  # las que gana la entrega

    def plan(self, id: str) -> Plan:
        return next(p for p in self.planes if p.id == id)

    def costo(self, plan: Plan) -> CostoFinal:
        return costo_final(plan, self.eac, self.valor)

    @property
    def recomendada(self) -> Plan:
        """La decisión de menor costo final; a igualdad, la que gasta menos en la decisión."""
        disponibles = [p for p in self.planes if p.disponible]
        return min(disponibles, key=lambda p: (round(self.costo(p).total), p.costo_extra))

    @property
    def segunda(self) -> Plan:
        reco = self.recomendada
        resto = [p for p in self.planes if p.disponible and p.id != reco.id]
        return min(resto, key=lambda p: (round(self.costo(p).total), p.costo_extra))


def costo_final(plan: Plan, eac: float, valor: Valor) -> CostoFinal:
    return CostoFinal(
        directo=eac + plan.costo_extra,
        gastos_generales=valor.gastos_generales * plan.semana_fin,
        multa=valor.multa * valor.atraso(plan.fin),
        semanas_atraso=valor.atraso(plan.fin),
    )


def _cambios(replan: Replan, base: Vector, nueva: Vector, reneg: str | None, costo_reneg: float) -> tuple[Cambio, ...]:
    salida = []
    for k, a in enumerate(replan.pendiente.actividades):
        if abs(base[k] - nueva[k]) > 1e-6:
            if a.id == reneg:
                salida.append(Cambio(a.id, float(base[k]), float(nueva[k]), costo_reneg, "renegociar"))
            else:
                salida.append(
                    Cambio(
                        a.id,
                        float(base[k]),
                        float(nueva[k]),
                        float((base[k] - nueva[k]) * a.costo_acelerar),
                        "acelerar",
                    )
                )
    return tuple(salida)


def renegociado(replan: Replan, duraciones: Vector, actividad: str, semanas: float) -> tuple[Vector, bool]:
    """Las duraciones con la entrega adelantada (deja al menos una semana de lo que faltaba)."""
    if actividad not in replan.pendiente.indice:
        return duraciones.copy(), False
    k = replan.pendiente.indice[actividad]
    nueva = duraciones.copy()
    nueva[k] = max(duraciones[k] - semanas, min(1.0, duraciones[k]))
    return nueva, True


def decidir(replan: Replan, eac: float, valor: Valor, params: Parametros) -> Decisiones:
    """Las cuatro opciones: no hacer nada, acelerar, renegociar y combinar."""
    s = params.decision
    base = replan.duraciones
    curva_a = curva_aceleracion(replan, base, s.max_frentes)
    punto_a = curva_a.mejor(eac, 0.0, valor)
    costo_a, dur_a = punto_a.costo, punto_a.duraciones
    dur_r, hay = renegociado(replan, base, s.renegociar_actividad, s.renegociar_semanas)
    costo_r = s.renegociar_costo_bs if hay else 0.0
    curva_c = curva_aceleracion(replan, dur_r, s.max_frentes)
    punto_c = curva_c.mejor(eac, costo_r, valor)
    costo_c, dur_c = punto_c.costo, punto_c.duraciones
    reneg = s.renegociar_actividad
    planes = (
        Plan("nada", base.copy(), 0.0, 0.0, replan.calcular(base), ()),
        Plan("acelerar", dur_a, costo_a, 0.0, replan.calcular(dur_a), _cambios(replan, base, dur_a, None, 0.0)),
        Plan(
            "renegociar",
            dur_r,
            0.0,
            costo_r,
            replan.calcular(dur_r),
            _cambios(replan, base, dur_r, reneg, costo_r),
            hay,
        ),
        Plan(
            "combinar",
            dur_c,
            costo_c,
            costo_r,
            replan.calcular(dur_c),
            _cambios(replan, base, dur_c, reneg, costo_r),
            hay,
        ),
    )
    semanas = float(base[replan.pendiente.indice[reneg]] - dur_r[replan.pendiente.indice[reneg]]) if hay else 0.0
    return Decisiones(replan, valor, eac, curva_a, curva_c, planes, reneg, semanas)
