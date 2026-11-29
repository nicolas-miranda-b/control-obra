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
ruta crítica.

**Hasta dónde acelerar: con el riesgo a la vista.** El cronograma usa la duración más probable de
cada partida y la cola de la beta PERT va a la derecha: un punto que llega «justo» a la fecha
contractual en el cronograma casi nunca la cumple. Por eso cada punto de la curva se mira con el
Monte Carlo (``evaluar``: semanas de obra y de atraso esperadas, con las mismas extracciones para
todos) y se elige el de **menor costo final esperado**::

    costo esperado = EAC + costo de la decisión
                     + gastos generales × semanas esperadas + multa × semanas de atraso esperadas

El punto de menor costo final con el cronograma solo (``Curva.mejor_cronograma``) queda como
referencia.

**Renegociar el suministro.** Pagar un adelanto al proveedor del ascensor a cambio de despacho
prioritario: la entrega llega antes y la partida cuesta más. Las semanas que gana la obra
pueden ser menos que las que gana la entrega, si aparece otra ruta crítica.

**Combinar.** Renegociar y, sobre ese cronograma, acelerar con la misma regla.

La recomendada es la opción de menor costo final esperado.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from dataclasses import dataclass, replace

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
Evaluar = Callable[[Vector], tuple[float, float]]  # duraciones → (semanas de obra, semanas de atraso) esperadas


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

    def esperado(self, semanas: float, atraso: float) -> float:
        """Gastos generales y multa esperados, en Bs, con las semanas de obra y de atraso esperadas."""
        return self.gastos_generales * semanas + self.multa * atraso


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
    """Un punto de la curva donde se mira el costo final, con el fin recalculado por el CPM.

    ``semanas`` y ``atraso`` son las semanas de obra y de atraso esperadas con el riesgo de lo
    que falta (Monte Carlo); ``nan`` hasta que se evalúa la curva (``con_riesgo``).
    """

    fin: float
    costo: float  # costo de acelerar, Bs
    duraciones: Vector
    semanas: float = math.nan
    atraso: float = math.nan

    def esperado(self, valor: Valor) -> float:
        """Gastos generales y multa esperados en este punto, en Bs."""
        if math.isnan(self.semanas):
            raise ValueError("el punto no tiene riesgo: falta evaluar la curva (con_riesgo)")
        return valor.esperado(self.semanas, self.atraso)


@dataclass(frozen=True)
class Curva:
    """La curva tiempo-costo de acelerar, desde un cronograma de partida."""

    pasos: tuple[Paso, ...]
    candidatos: tuple[Punto, ...]  # el inicio, el final de cada tramo y cada cruce de una semana entera

    @property
    def maximo(self) -> float:
        """Cuántas semanas se pueden ganar como máximo, acelerando."""
        return self.pasos[-1].semanas

    @property
    def inicio(self) -> Punto:
        """El punto de partida: sin acelerar nada."""
        return self.candidatos[0]

    def mejor(self, eac: float, extra: float, valor: Valor, escala: float = 1.0) -> Punto:
        """El punto de menor costo final esperado (con el costo de acelerar multiplicado por ``escala``).

        A igualdad de costo esperado (al boliviano), el que menos acelera.
        """
        return min(
            self.candidatos,
            key=lambda p: (round(eac + extra + escala * p.costo + p.esperado(valor)), p.costo),
        )

    def mejor_cronograma(self, eac: float, extra: float, valor: Valor, escala: float = 1.0) -> Punto:
        """El punto de menor costo final con el cronograma solo (la duración más probable de cada partida)."""
        return min(
            self.candidatos,
            key=lambda p: (round(eac + extra + escala * p.costo + valor.tiempo(p.fin)), p.costo),
        )

    def con_fin(self, fin: float) -> Punto | None:
        """El punto más barato que termina el cronograma justo en ``fin``, si la curva llega ahí."""
        return next((p for p in self.candidatos if abs(p.fin - fin) < 1e-6), None)


def con_riesgo(curva: Curva, evaluar: Evaluar) -> Curva:
    """La misma curva, con las semanas de obra y de atraso esperadas en cada punto."""
    candidatos = []
    for p in curva.candidatos:
        semanas, atraso = evaluar(p.duraciones)
        candidatos.append(replace(p, semanas=semanas, atraso=atraso))
    return Curva(curva.pasos, tuple(candidatos))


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
    semanas_esperadas: float  # semanas de obra esperadas (Monte Carlo)
    atraso_esperado: float  # semanas de atraso esperadas (Monte Carlo)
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
        """El costo final con el cronograma (la duración más probable de cada partida)."""
        return costo_final(plan, self.eac, self.valor)

    def esperado(self, plan: Plan) -> CostoEsperado:
        """El costo final esperado, con el riesgo de lo que falta (Monte Carlo)."""
        return CostoEsperado(
            directo=self.eac + plan.costo_extra,
            gastos_generales=self.valor.gastos_generales * plan.semanas_esperadas,
            multa=self.valor.multa * plan.atraso_esperado,
            semanas=plan.semanas_esperadas,
            atraso=plan.atraso_esperado,
        )

    @property
    def recomendada(self) -> Plan:
        """La decisión de menor costo final esperado; a igualdad, la que gasta menos en la decisión."""
        disponibles = [p for p in self.planes if p.disponible]
        return min(disponibles, key=lambda p: (round(self.esperado(p).total), p.costo_extra))

    @property
    def segunda(self) -> Plan:
        reco = self.recomendada
        resto = [p for p in self.planes if p.disponible and p.id != reco.id]
        return min(resto, key=lambda p: (round(self.esperado(p).total), p.costo_extra))

    def curva(self, id: str) -> tuple[Curva, float]:
        """La curva de aceleración de «acelerar» o «combinar» y lo que se paga además de acelerar."""
        if id == "acelerar":
            return self.curva_acelerar, 0.0
        if id == "combinar":
            return self.curva_combinar, self.plan("renegociar").costo_renegociar
        raise ValueError(f"«{id}» no tiene curva de aceleración")

    def punto(self, id: str) -> Punto:
        """El punto elegido de la curva de «acelerar» o «combinar»: el de menor costo final esperado."""
        curva, extra = self.curva(id)
        return curva.mejor(self.eac, extra, self.valor)

    def cronograma(self, id: str) -> Punto:
        """El punto que se elegiría con el cronograma solo, sin mirar el riesgo (la referencia)."""
        curva, extra = self.curva(id)
        return curva.mejor_cronograma(self.eac, extra, self.valor)

    def esperado_de(self, id: str, p: Punto) -> float:
        """El costo final esperado de un punto de la curva de «acelerar» o «combinar»."""
        _, extra = self.curva(id)
        return self.eac + extra + p.costo + p.esperado(self.valor)


@dataclass(frozen=True)
class CostoEsperado:
    """El costo final esperado con el Monte Carlo: gastos generales y multa por las semanas esperadas."""

    directo: float  # EAC + costo de la decisión
    gastos_generales: float
    multa: float
    semanas: float  # semanas de obra esperadas
    atraso: float  # semanas de atraso esperadas

    @property
    def total(self) -> float:
        return self.directo + self.gastos_generales + self.multa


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


def decidir(replan: Replan, eac: float, valor: Valor, params: Parametros, evaluar: Evaluar) -> Decisiones:
    """Las cuatro opciones: no hacer nada, acelerar, renegociar y combinar.

    ``evaluar`` da las semanas de obra y de atraso esperadas de un cronograma (el Monte Carlo):
    en cada curva se acelera hasta el punto de menor costo final esperado.
    """
    s = params.decision
    base = replan.duraciones
    curva_a = con_riesgo(curva_aceleracion(replan, base, s.max_frentes), evaluar)
    punto_a = curva_a.mejor(eac, 0.0, valor)
    dur_r, hay = renegociado(replan, base, s.renegociar_actividad, s.renegociar_semanas)
    costo_r = s.renegociar_costo_bs if hay else 0.0
    curva_c = con_riesgo(curva_aceleracion(replan, dur_r, s.max_frentes), evaluar)
    punto_c = curva_c.mejor(eac, costo_r, valor)
    reneg = s.renegociar_actividad

    def plan(id: str, p: Punto, costo_r: float, cambios: tuple[Cambio, ...], disponible: bool = True) -> Plan:
        d = p.duraciones.copy()
        return Plan(id, d, p.costo, costo_r, replan.calcular(d), cambios, p.semanas, p.atraso, disponible)

    planes = (
        plan("nada", curva_a.inicio, 0.0, ()),
        plan("acelerar", punto_a, 0.0, _cambios(replan, base, punto_a.duraciones, None, 0.0)),
        plan("renegociar", curva_c.inicio, costo_r, _cambios(replan, base, dur_r, reneg, costo_r), hay),
        plan("combinar", punto_c, costo_r, _cambios(replan, base, punto_c.duraciones, reneg, costo_r), hay),
    )
    semanas = float(base[replan.pendiente.indice[reneg]] - dur_r[replan.pendiente.indice[reneg]]) if hay else 0.0
    return Decisiones(replan, valor, eac, curva_a, curva_c, planes, reneg, semanas)
