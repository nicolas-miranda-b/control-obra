"""La obra: un edificio de departamentos de planta baja y 8 pisos en Santa Cruz de la Sierra.

Unos 5.400 m² construidos (planta baja y 8 pisos de unos 600 m²), en 30 partidas típicas.
Cada partida lleva su presupuesto (costo directo, Bs), su duración en la línea base
(semanas), sus precedencias, la cuadrilla o el suministro que la marca, y lo que hace falta
para simular su avance y para acelerarla. **Todo es supuesto**: órdenes de magnitud para un
edificio de departamentos de calidad media en Santa Cruz (unos Bs 3.700 por m², alrededor de
US$ 530), no un presupuesto relevado.

Precedencias:

* ``FC`` (fin-comienzo): la partida empieza cuando termina la anterior, más el desfase.
* ``CC`` (comienzo-comienzo con desfase): la partida entra cuando la anterior lleva
  ``desfase`` semanas de trabajo, y no termina antes que ella. Es cómo se escalonan las
  cuadrillas en un mismo bloque de pisos: los plomeros entran dos semanas después de los
  albañiles y van detrás de ellos; no pueden terminar un piso que todavía no tiene muros.
  En el CPM son dos restricciones: inicio ≥ inicio de la anterior + desfase, y fin ≥ fin
  de la anterior.

El orden topológico de la red sale de networkx; el CPM es propio (``cpm.py``).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Literal

import networkx as nx

Tipo = Literal["FC", "CC"]
TIPOS: tuple[Tipo, ...] = ("FC", "CC")
NOMBRE_TIPO = {"FC": "fin-comienzo", "CC": "comienzo-comienzo"}


@dataclass(frozen=True)
class Vinculo:
    """Una precedencia: ``pred`` antes que la partida que la lleva."""

    pred: str
    tipo: Tipo = "FC"
    desfase: float = 0.0

    def __post_init__(self) -> None:
        if self.tipo not in TIPOS:
            raise ValueError(f"tipo de precedencia desconocido: {self.tipo!r}")
        if self.desfase < 0:
            raise ValueError("el desfase de una precedencia no puede ser negativo")


@dataclass(frozen=True)
class Actividad:
    """Una partida del presupuesto y del cronograma."""

    id: str
    nombre: str
    partida: str  # capítulo del presupuesto
    duracion: float  # semanas, línea base
    presupuesto: float  # Bs, costo directo
    predecesoras: tuple[Vinculo, ...]
    recurso: str  # la cuadrilla o el suministro que marca el ritmo
    riesgo: str = "interior"  # tipo de partida para el Monte Carlo (``SupuestosRiesgo.pert``)
    lluvia: float = 0.0  # exposición a la lluvia: 0 bajo techo, 1 a cielo abierto
    materiales: float = 0.5  # parte del costo que son materiales (el resto se paga por semana)
    grupo_costo: str = "local"  # "acero", "importado" o "local": a qué deriva de precios responde
    acortable: float = 0.0  # semanas que se le pueden sacar como máximo, acelerando
    costo_acelerar: float = 0.0  # Bs por semana que se le saca (segunda cuadrilla, horas extra)
    suministro: bool = False  # fabricación e importación: avanza con el calendario del proveedor
    puede_esperar: bool = False  # su suministro clave puede llegar tarde (réplicas)

    def __post_init__(self) -> None:
        if self.duracion <= 0 or self.presupuesto <= 0:
            raise ValueError(f"{self.id}: la duración y el presupuesto tienen que ser positivos")
        if not 0 <= self.lluvia <= 1 or not 0 <= self.materiales <= 1:
            raise ValueError(f"{self.id}: la exposición a la lluvia y los materiales son fracciones")
        if self.acortable < 0 or self.acortable >= self.duracion:
            raise ValueError(f"{self.id}: lo acortable va entre 0 y menos que la duración")
        if self.acortable > 0 and self.costo_acelerar <= 0:
            raise ValueError(f"{self.id}: acelerar cuesta algo")
        if self.grupo_costo not in ("acero", "importado", "local"):
            raise ValueError(f"{self.id}: grupo de costo desconocido {self.grupo_costo!r}")


def _a(
    id: str,
    nombre: str,
    partida: str,
    duracion: float,
    presupuesto: float,
    preds: Iterable[str | tuple[str, Tipo, float]],
    recurso: str,
    **resto: float | str | bool,
) -> Actividad:
    vinculos = tuple(Vinculo(p) if isinstance(p, str) else Vinculo(p[0], p[1], p[2]) for p in preds)
    return Actividad(id, nombre, partida, duracion, presupuesto, vinculos, recurso, **resto)  # type: ignore[arg-type]


# Presupuesto en Bs (costo directo), duración en semanas. Acelerar: semanas como máximo y Bs por semana.
OBRA: tuple[Actividad, ...] = (
    _a("A01", "Instalación de faenas y obrador", "Obras preliminares", 2, 260_000, [],
       "Cuadrilla de obra civil", lluvia=0.3, materiales=0.4, riesgo="exterior"),
    _a("A02", "Excavación y nivelación del terreno", "Movimiento de tierras", 3, 380_000, ["A01"],
       "Retroexcavadora y volquetas", lluvia=0.8, materiales=0.2, riesgo="exterior"),
    _a("A03", "Pilotes de hormigón armado", "Fundaciones", 5, 1_150_000, ["A02"],
       "Equipo de pilotaje", lluvia=0.6, materiales=0.55, grupo_costo="acero", riesgo="exterior"),
    _a("A04", "Cabezales y vigas de fundación", "Fundaciones", 3, 520_000, ["A03"],
       "Hormigón premezclado y acero", lluvia=0.5, materiales=0.6, grupo_costo="acero", riesgo="exterior"),
    _a("A05", "Estructura de planta baja", "Estructura", 4, 900_000, ["A04"],
       "Acero de construcción y encofrado", lluvia=0.4, materiales=0.6, grupo_costo="acero",
       riesgo="exterior", acortable=1, costo_acelerar=75_000, puede_esperar=True),
    _a("A06", "Estructura de los pisos 1 y 2", "Estructura", 5, 1_150_000, ["A05"],
       "Acero de construcción y encofrado", lluvia=0.4, materiales=0.6, grupo_costo="acero",
       riesgo="exterior", acortable=1, costo_acelerar=75_000, puede_esperar=True),
    _a("A07", "Estructura de los pisos 3 y 4", "Estructura", 5, 1_150_000, ["A06"],
       "Acero de construcción y encofrado", lluvia=0.4, materiales=0.6, grupo_costo="acero",
       riesgo="exterior", acortable=1, costo_acelerar=75_000, puede_esperar=True),
    _a("A08", "Estructura de los pisos 5 y 6", "Estructura", 5, 1_150_000, ["A07"],
       "Acero de construcción y encofrado", lluvia=0.4, materiales=0.6, grupo_costo="acero",
       riesgo="exterior", acortable=1, costo_acelerar=75_000, puede_esperar=True),
    _a("A09", "Estructura de los pisos 7 y 8 y losa de techo", "Estructura", 5, 1_250_000, ["A08"],
       "Acero de construcción y encofrado", lluvia=0.4, materiales=0.6, grupo_costo="acero",
       riesgo="exterior", acortable=1, costo_acelerar=75_000, puede_esperar=True),
    _a("A10", "Cubierta e impermeabilización del techo", "Cubierta", 3, 320_000, ["A09"],
       "Membrana asfáltica y cuadrilla de techado", lluvia=0.9, materiales=0.5, riesgo="exterior",
       acortable=1, costo_acelerar=50_000),
    _a("A11", "Mampostería de planta baja al piso 4", "Mampostería", 7, 780_000, ["A07"],
       "Ladrillo de 6 huecos y cuadrilla de albañiles", lluvia=0.1, materiales=0.5,
       acortable=2, costo_acelerar=55_000),
    _a("A12", "Mampostería de los pisos 5 a 8", "Mampostería", 6, 660_000, ["A09", "A11"],
       "Ladrillo de 6 huecos y cuadrilla de albañiles", lluvia=0.1, materiales=0.5,
       acortable=2, costo_acelerar=55_000),
    _a("A13", "Instalación sanitaria de planta baja al piso 4", "Instalaciones", 6, 560_000,
       [("A11", "CC", 2)], "Cuadrilla de plomeros", materiales=0.6, acortable=2, costo_acelerar=48_000),
    _a("A14", "Instalación eléctrica de planta baja al piso 4", "Instalaciones", 6, 520_000,
       [("A11", "CC", 3)], "Cuadrilla de electricistas", materiales=0.6, acortable=2, costo_acelerar=48_000),
    _a("A15", "Instalación sanitaria de los pisos 5 a 8", "Instalaciones", 6, 520_000,
       [("A12", "CC", 2), "A13"], "Cuadrilla de plomeros", materiales=0.6, acortable=2, costo_acelerar=48_000),
    _a("A16", "Instalación eléctrica de los pisos 5 a 8", "Instalaciones", 6, 480_000,
       [("A12", "CC", 3), "A14"], "Cuadrilla de electricistas", materiales=0.6, acortable=2, costo_acelerar=48_000),
    _a("A17", "Revoque interior de planta baja al piso 4", "Revoques", 6, 560_000, ["A13", "A14"],
       "Yeso y cuadrilla de revocadores", materiales=0.4, acortable=2, costo_acelerar=52_000),
    _a("A18", "Revoque interior de los pisos 5 a 8", "Revoques", 6, 520_000, ["A15", "A16", "A17"],
       "Yeso y cuadrilla de revocadores", materiales=0.4, acortable=2, costo_acelerar=52_000),
    _a("A19", "Contrapisos y carpetas", "Contrapisos", 7, 620_000, [("A18", "CC", 2), "A17"],
       "Cemento, arena y cuadrilla de albañiles", materiales=0.5, acortable=2, costo_acelerar=45_000),
    _a("A20", "Revoque y pintura de fachada", "Fachada", 8, 690_000, ["A12", "A10"],
       "Andamio y cuadrilla de fachada", lluvia=0.8, materiales=0.4, riesgo="exterior",
       acortable=2, costo_acelerar=60_000),
    _a("A21", "Carpintería de aluminio y vidrios", "Carpintería", 5, 1_050_000, ["A20"],
       "Perfiles de aluminio y vidrio templado importados", materiales=0.75, grupo_costo="importado",
       acortable=1, costo_acelerar=65_000, puede_esperar=True),
    _a("A22", "Pisos y revestimientos cerámicos", "Acabados", 8, 1_350_000, ["A19"],
       "Porcelanato importado y cuadrilla de colocadores", materiales=0.65, grupo_costo="importado",
       acortable=2, costo_acelerar=58_000, puede_esperar=True),
    _a("A23", "Carpintería de madera: puertas y muebles", "Carpintería", 4, 620_000, ["A22"],
       "Taller de carpintería", materiales=0.7, acortable=1, costo_acelerar=50_000),
    _a("A24", "Artefactos sanitarios y grifería", "Instalaciones", 3, 430_000, ["A22"],
       "Artefactos y grifería importados", materiales=0.8, grupo_costo="importado",
       acortable=1, costo_acelerar=42_000, puede_esperar=True),
    _a("A25", "Pintura interior", "Acabados", 5, 480_000, ["A22", "A21"],
       "Cuadrilla de pintores", materiales=0.35, acortable=2, costo_acelerar=46_000),
    _a("A26", "Ascensores: fabricación e importación", "Ascensor", 32, 760_000, ["A07"],
       "Dos ascensores de fabricante extranjero", materiales=1.0, grupo_costo="importado",
       riesgo="suministro", suministro=True),
    _a("A27", "Ascensores: montaje y puesta en marcha", "Ascensor", 7, 240_000, ["A26", "A12"],
       "Técnicos del proveedor del ascensor", materiales=0.2, riesgo="montaje",
       acortable=2, costo_acelerar=55_000),
    _a("A28", "Acometida eléctrica, tablero general y medidores", "Instalaciones", 3, 310_000, ["A16"],
       "Conexión de la distribuidora eléctrica", materiales=0.6, acortable=1, costo_acelerar=40_000),
    _a("A29", "Obras exteriores: veredas, cerco y jardín", "Obras exteriores", 4, 380_000, ["A20"],
       "Cuadrilla de obra civil y jardinería", lluvia=0.8, materiales=0.5, riesgo="exterior",
       acortable=1, costo_acelerar=45_000),
    _a("A30", "Limpieza final y entrega", "Limpieza final", 2, 120_000, ["A23", "A24", "A25", "A27", "A28", "A29"],
       "Cuadrilla de limpieza", materiales=0.1),
)  # fmt: skip


@dataclass(frozen=True)
class Arista:
    """Una precedencia con índices: ``i`` antes que ``j``."""

    i: int
    j: int
    tipo: Tipo
    desfase: float


class Red:
    """Una red de partidas validada (ids únicos, predecesoras que existen, sin ciclos), con su orden."""

    def __init__(self, actividades: Sequence[Actividad]) -> None:
        self.actividades: tuple[Actividad, ...] = tuple(actividades)
        self.ids: tuple[str, ...] = tuple(a.id for a in self.actividades)
        if len(set(self.ids)) != len(self.ids):
            raise ValueError("hay partidas con el mismo id")
        self.indice: dict[str, int] = {a: k for k, a in enumerate(self.ids)}
        grafo: nx.DiGraph[str] = nx.DiGraph()
        grafo.add_nodes_from(self.ids)
        aristas: list[Arista] = []
        for j, act in enumerate(self.actividades):
            for v in act.predecesoras:
                if v.pred not in self.indice:
                    raise ValueError(f"{act.id}: la predecesora {v.pred} no está en la red")
                if v.pred == act.id:
                    raise ValueError(f"{act.id}: una partida no puede precederse a sí misma")
                grafo.add_edge(v.pred, act.id)
                aristas.append(Arista(self.indice[v.pred], j, v.tipo, v.desfase))
        if not nx.is_directed_acyclic_graph(grafo):
            raise ValueError("la red tiene un ciclo: ninguna partida puede esperar a una que la espera")
        self.grafo = grafo
        self.aristas: tuple[Arista, ...] = tuple(aristas)
        # Orden topológico determinista: a igualdad, por id.
        self.orden: tuple[int, ...] = tuple(self.indice[a] for a in nx.lexicographical_topological_sort(grafo))
        entradas: list[list[int]] = [[] for _ in self.ids]
        salidas: list[list[int]] = [[] for _ in self.ids]
        for k, ar in enumerate(self.aristas):
            entradas[ar.j].append(k)
            salidas[ar.i].append(k)
        self.entradas: tuple[tuple[int, ...], ...] = tuple(tuple(e) for e in entradas)
        self.salidas: tuple[tuple[int, ...], ...] = tuple(tuple(s) for s in salidas)

    def __len__(self) -> int:
        return len(self.actividades)

    def __getitem__(self, id: str) -> Actividad:
        return self.actividades[self.indice[id]]

    @property
    def presupuesto_total(self) -> float:
        """BAC: la suma del presupuesto de las partidas (costo directo, Bs)."""
        return float(sum(a.presupuesto for a in self.actividades))

    def sub(self, ids: Iterable[str]) -> Red:
        """La red con solo esas partidas y las precedencias entre ellas (para replanificar)."""
        quedan = set(ids)
        actividades = [
            replace(a, predecesoras=tuple(v for v in a.predecesoras if v.pred in quedan))
            for a in self.actividades
            if a.id in quedan
        ]
        return Red(actividades)


def obra() -> Red:
    """La red del caso."""
    return Red(OBRA)
