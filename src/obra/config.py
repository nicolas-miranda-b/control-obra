"""Parámetros del caso: todo lo que se puede cambiar está en un solo lugar.

Tres clases de cifras, rotuladas igual en el README:

* **Supuesto:** un dato que en una obra real sale del contrato, del presupuesto o de los
  proveedores (gastos generales, multa, costo de acelerar, costo de renegociar). Son órdenes
  de magnitud para Santa Cruz de la Sierra, **no relevados**.
* **Simulado:** lo que en una obra real se mide (avance, costo real, lluvia, atrasos). Sale
  de una simulación con semilla fija y con las reglas de :class:`SupuestosSimulacion`.
* **Escenario:** los valores que mueve la sensibilidad.

El presupuesto, las duraciones y las precedencias de cada partida están en ``red.py``.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field, replace
from pathlib import Path

SEMILLA = 20261129
INICIO_OBRA = dt.date(2026, 2, 23)  # lunes de la semana 1 (supuesto)
SEMANA_CORTE = 40

DIR_SALIDAS = Path("outputs")
DIR_FIGURAS = Path("docs/img")
DIR_WEB = Path("outputs/web")

# Flujos del generador aleatorio, derivados de la semilla: cada pieza tiene el suyo, así
# cambiar una (por ejemplo, el número de corridas del Monte Carlo) no mueve las demás.
FLUJO_OBRA = 1  # la obra simulada: lluvia, productividad y costo de cada partida
FLUJO_MONTECARLO = 2  # las duraciones PERT de lo que falta
FLUJO_REPLICAS = 3  # las obras simuladas de la validación
FLUJO_FUTUROS = 4  # otros futuros de la obra del caso, para simular cada decisión
FLUJO_AJUSTE = 5  # las obras de entrenamiento del pronóstico que aprende (aparte de las de validación)


@dataclass(frozen=True)
class SupuestosCosto:
    """Lo que cuesta el tiempo, en Bs por semana. **Supuestos a confirmar con el contrato.**

    Los gastos generales se pagan cada semana que la obra sigue abierta; la multa, cada
    semana que la entrega pasa de la fecha contractual. El presupuesto de las partidas (BAC)
    es costo directo: no incluye ninguna de las dos.
    """

    # Dirección técnica, residente, seguridad, obrador, grúa, seguros y alquileres generales.
    gastos_generales_bs_sem: float = 40_000.0
    # Multa del contrato por semana de atraso (el 0,3 % del costo directo por semana).
    multa_bs_sem: float = 60_000.0
    # Fecha contractual = fin de la línea base del cronograma + esta holgura: el programa
    # interno de la constructora tiene 2 semanas de colchón respecto del contrato.
    holgura_contractual_sem: int = 2

    def __post_init__(self) -> None:
        if self.gastos_generales_bs_sem < 0 or self.multa_bs_sem < 0:
            raise ValueError("los gastos generales y la multa no pueden ser negativos")
        if self.holgura_contractual_sem < 0:
            raise ValueError("la holgura contractual no puede ser negativa")


@dataclass(frozen=True)
class SupuestosSimulacion:
    """Reglas de la obra simulada (el "mundo"). Valen para la obra del caso y para las réplicas."""

    # Probabilidad de que una semana tenga lluvia que para la obra, de enero a diciembre:
    # en Santa Cruz llueve de noviembre a marzo y el invierno es seco.
    prob_lluvia: tuple[float, ...] = (0.60, 0.55, 0.45, 0.30, 0.20, 0.10, 0.05, 0.05, 0.10, 0.25, 0.40, 0.55)
    # Fracción de la semana que se pierde cuando llueve, uniforme (multiplica la exposición
    # de cada partida: 0 bajo techo, 1 a cielo abierto).
    perdida_lluvia: tuple[float, float] = (0.2, 0.6)
    # Desvío del logaritmo del rendimiento de cada partida (lo que cada una tiene de particular).
    productividad_sigma: float = 0.06
    # Desvío del logaritmo del costo de cada partida, aparte de las derivas comunes.
    costo_sigma: float = 0.03

    def __post_init__(self) -> None:
        if len(self.prob_lluvia) != 12 or not all(0 <= p <= 1 for p in self.prob_lluvia):
            raise ValueError("la probabilidad de lluvia va mes por mes, doce valores entre 0 y 1")
        if not 0 <= self.perdida_lluvia[0] <= self.perdida_lluvia[1] <= 1:
            raise ValueError("la pérdida por lluvia es una fracción de la semana")


@dataclass(frozen=True)
class EventosObra:
    """Lo que le pasa a la obra del caso, con nombre (el resto sale de la semilla). **Simulado.**"""

    # La obra entera rinde un 3 % menos de lo planificado (cuadrillas, supervisión).
    productividad_comun: float = 1.03
    # Sobrecosto de todas las partidas: mano de obra y materiales locales.
    sobrecosto_comun: float = 0.02
    # Sobrecosto adicional por grupo de insumos: el acero subió; lo importado, algo menos.
    sobrecosto_acero: float = 0.06
    sobrecosto_importado: float = 0.04
    # El fabricante del ascensor avisa que entrega 6 semanas tarde.
    atraso_ascensor_sem: float = 6.0
    aviso_ascensor_semana: int = 33
    # Suministros que llegan tarde al empezar una partida: (partida, semanas de espera).
    esperas: tuple[tuple[str, float], ...] = (("A07", 1.0),)  # el acero de los pisos 3 y 4


@dataclass(frozen=True)
class SupuestosReplicas:
    """Cómo varían las obras de la validación: la misma red y las mismas reglas, otra suerte."""

    n: int = 200
    # Rendimiento común de la obra: lognormal alrededor de 1,03.
    productividad_comun: tuple[float, float] = (1.03, 0.04)  # (mediana, desvío del logaritmo)
    sobrecosto_comun: tuple[float, float] = (0.02, 0.03)  # (media, desvío), normal
    sobrecosto_acero: tuple[float, float] = (0.05, 0.05)
    sobrecosto_importado: tuple[float, float] = (0.04, 0.05)
    prob_atraso_ascensor: float = 0.4
    atraso_ascensor_sem: tuple[int, int] = (2, 10)  # uniforme entero, extremos incluidos
    prob_espera: float = 0.15  # en cada partida que puede esperar un suministro
    espera_sem: tuple[int, int] = (1, 2)

    def __post_init__(self) -> None:
        if self.n < 2:
            raise ValueError("la validación necesita al menos dos obras simuladas")


@dataclass(frozen=True)
class SupuestosRiesgo:
    """Monte Carlo de lo que falta: duraciones PERT (beta) alrededor de la replanificación.

    Para cada partida pendiente, con *m* = duración que falta según la replanificación:
    optimista = m × (1 − opt) y pesimista = m × (1 + pes). **Supuestos** por tipo de partida.
    """

    corridas: int = 5000
    # Probabilidad de cumplir que se busca al mirar hasta dónde acelerar con riesgo.
    objetivo: float = 0.8
    pert: tuple[tuple[str, float, float], ...] = (
        ("interior", 0.10, 0.35),  # bajo techo: cuadrillas conocidas
        ("exterior", 0.10, 0.70),  # a cielo abierto: lo que falta cae en la época de lluvias
        ("suministro", 0.05, 0.70),  # fabricación e importación sin aviso: aduana, flete, fábrica
        ("suministro confirmado", 0.0, 0.15),  # el proveedor ya corrigió la fecha
        ("montaje", 0.10, 0.40),  # montaje del proveedor: pruebas y ajustes
    )

    def __post_init__(self) -> None:
        if self.corridas < 100:
            raise ValueError("el Monte Carlo necesita al menos 100 corridas")
        for _, opt, pes in self.pert:
            if not 0 <= opt < 1 or pes < 0:
                raise ValueError("el optimista va entre 0 y 1 y el pesimista no puede ser negativo")

    def de(self, tipo: str) -> tuple[float, float]:
        for nombre, opt, pes in self.pert:
            if nombre == tipo:
                return opt, pes
        raise KeyError(f"sin supuesto PERT para el tipo de partida {tipo!r}")


@dataclass(frozen=True)
class SupuestosDecision:
    """Las dos decisiones. **Supuestos**; el costo y el límite de acelerar cada partida, en ``red.py``."""

    # Renegociar el suministro del ascensor: adelantar el 50 % del saldo a cambio de
    # despacho prioritario y flete expreso. Gana semanas de entrega y cuesta más.
    renegociar_actividad: str = "A26"
    renegociar_semanas: float = 6.0
    renegociar_costo_bs: float = 95_000.0
    # Al acelerar se prueban grupos de hasta tantas partidas críticas a la vez (frentes en paralelo).
    max_frentes: int = 3

    def __post_init__(self) -> None:
        if self.renegociar_semanas < 0 or self.renegociar_costo_bs < 0:
            raise ValueError("la renegociación no puede ganar semanas negativas ni costar menos que cero")
        if not 1 <= self.max_frentes <= 4:
            raise ValueError("se aceleran entre 1 y 4 frentes a la vez")


@dataclass(frozen=True)
class SupuestosValidacion:
    """Semanas de corte en que se comparan los pronósticos con la obra simulada hasta el final."""

    cortes_obra: tuple[int, ...] = (10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65)
    cortes_replicas: tuple[int, ...] = (20, 30, 40, 50, 60)
    # La fórmula recomendada es la de menor error absoluto medio en estos cortes de las réplicas.
    cortes_eleccion: tuple[int, ...] = (30, 40, 50)
    corridas_montecarlo: int = 1000  # por réplica, para ver si el Monte Carlo está calibrado
    replicas: SupuestosReplicas = field(default_factory=SupuestosReplicas)

    def __post_init__(self) -> None:
        if not set(self.cortes_eleccion) <= set(self.cortes_replicas):
            raise ValueError("los cortes de elección tienen que estar entre los cortes de las réplicas")


@dataclass(frozen=True)
class SupuestosVerificacion:
    """Cuántos futuros de la obra del caso se simulan para comprobar cada decisión."""

    # La obra hasta el corte queda como fue; desde el corte, otra lluvia y otro rendimiento
    # en lo que no empezó. Cada futuro se simula con cada decisión (la misma suerte para todas).
    futuros: int = 300

    def __post_init__(self) -> None:
        if self.futuros < 10:
            raise ValueError("comprobar una decisión necesita al menos 10 futuros")


@dataclass(frozen=True)
class SupuestosAprendizaje:
    """El pronóstico que aprende del avance: sus hiperparámetros se eligen en obras de entrenamiento.

    Las obras de entrenamiento son otras que las de la validación (otro flujo del generador): lo
    que se mide en la validación queda fuera de muestra.
    """

    obras: int = 100
    # Grilla del desvío previo del logaritmo del rendimiento (cuánto puede alejarse del plan)
    # y del ruido de cada partida (cuánto dice una sola partida del rendimiento de la obra).
    previo: tuple[float, ...] = (0.03, 0.05, 0.08, 0.12)
    ruido: tuple[float, ...] = (0.06, 0.10, 0.15)
    # Grilla de la contracción del CPI de cada grupo de insumos hacia el CPI de la obra: Bs de
    # presupuesto «prestados» del CPI de la obra, como fracción del presupuesto del grupo.
    contraccion: tuple[float, ...] = (0.0, 0.02, 0.05, 0.1, 0.2, 0.5)
    # Cuantiles de la banda del pronóstico (predicción conforme con los errores de entrenamiento).
    banda: tuple[float, float] = (0.1, 0.9)

    def __post_init__(self) -> None:
        if self.obras < 5:
            raise ValueError("el entrenamiento necesita al menos 5 obras")
        if not 0 < self.banda[0] < 0.5 < self.banda[1] < 1:
            raise ValueError("la banda va de un cuantil bajo a uno alto, alrededor de la mediana")


@dataclass(frozen=True)
class SupuestosSensibilidad:
    """Cuánto se mueve cada supuesto de la decisión (uno a la vez). **Escenarios.**"""

    multiplicadores: tuple[float, ...] = (0.5, 0.75, 1.25, 1.5)
    multa: tuple[float, ...] = (0.0, 0.5, 1.5, 2.0)
    semanas_renegociacion: tuple[float, ...] = (2.0, 4.0, 8.0)
    # Los quiebres se buscan entre estos multiplicadores (fuera: "sin quiebre en un rango razonable").
    rango_quiebre: tuple[float, float] = (0.0, 3.0)


@dataclass(frozen=True)
class Parametros:
    """Un escenario completo. El rápido (pruebas y CI) usa menos réplicas y corridas."""

    semilla: int = SEMILLA
    inicio: dt.date = INICIO_OBRA
    corte: int = SEMANA_CORTE
    costo: SupuestosCosto = field(default_factory=SupuestosCosto)
    simulacion: SupuestosSimulacion = field(default_factory=SupuestosSimulacion)
    eventos: EventosObra = field(default_factory=EventosObra)
    riesgo: SupuestosRiesgo = field(default_factory=SupuestosRiesgo)
    decision: SupuestosDecision = field(default_factory=SupuestosDecision)
    validacion: SupuestosValidacion = field(default_factory=SupuestosValidacion)
    sensibilidad: SupuestosSensibilidad = field(default_factory=SupuestosSensibilidad)
    verificacion: SupuestosVerificacion = field(default_factory=SupuestosVerificacion)
    aprendizaje: SupuestosAprendizaje = field(default_factory=SupuestosAprendizaje)

    def __post_init__(self) -> None:
        if self.inicio.weekday() != 0:
            raise ValueError("la obra empieza un lunes")
        if self.corte < 5:
            raise ValueError("el corte tiene que dejar ver algunas semanas de avance")


def escenario_rapido(semilla: int = SEMILLA) -> Parametros:
    """Menos corridas y réplicas: la misma obra, pero las cifras de riesgo y validación cambian algo."""
    base = Parametros(semilla=semilla)
    return replace(
        base,
        riesgo=replace(base.riesgo, corridas=600),
        validacion=replace(
            base.validacion,
            corridas_montecarlo=200,
            replicas=replace(base.validacion.replicas, n=24),
        ),
        verificacion=replace(base.verificacion, futuros=40),
        aprendizaje=replace(base.aprendizaje, obras=16),
    )
