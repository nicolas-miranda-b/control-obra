"""Estilo común de las figuras y ayudas de texto que comparten ``reporte.py`` y ``galeria.py``."""

from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from obra.pipeline import Resultado
from obra.salidas import AVISO

# Paleta (ver docs/metodo.md): azul, naranja y aqua, en ese orden, validados para daltonismo
# (ΔE mínimo de 10,8 entre los pares con daltonismo; lo calcula tests/test_paleta.py). El naranja y el
# aqua no llegan a 3:1 sobre blanco: cada serie lleva además su marcador y su rótulo directo.
AZUL, NARANJA, AQUA = "#257de0", "#f47230", "#00b894"
TINTA, TINTA_2, GRILLA, EJE, SUPERFICIE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
GRIS_BASE = "#b8b8b8"

plt.rcParams.update(
    {
        # DejaVu Sans viene con matplotlib: la misma letra en Windows y en Linux.
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.edgecolor": EJE,
        "axes.labelcolor": TINTA_2,
        "axes.titlecolor": TINTA,
        "xtick.color": TINTA_2,
        "ytick.color": TINTA_2,
        "figure.facecolor": SUPERFICIE,
        "axes.facecolor": SUPERFICIE,
        "savefig.facecolor": SUPERFICIE,
    }
)


def nombre(res: Resultado, id: str) -> str:
    """El nombre de una partida en minúscula, para una frase: "contrapisos y carpetas (A19)"."""
    texto = res.red[id].nombre
    return f"{texto[0].lower()}{texto[1:]} ({id})"


def lista(items: list[str]) -> str:
    """["a", "b", "c"] -> "a, b y c"."""
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " y " + items[-1]


def fila(*celdas: str) -> str:
    return "| " + " | ".join(celdas) + " |"


def ejes_limpios(eje: Axes, lados: tuple[str, ...] = ("top", "right")) -> None:
    for lado in lados:
        eje.spines[lado].set_visible(False)


def pie(figura: Figure, *lineas: str, x: float = 0.03) -> None:
    for i, linea in enumerate(lineas):
        figura.text(x, 0.025 + 0.028 * (len(lineas) - 1 - i), linea, fontsize=7, color=TINTA_2)


def titulos(figura: Figure, titulo: str, subtitulo: str, alto: float = 0.94, ancho: int = 160) -> None:
    """Título (la conclusión) y subtítulo arriba a la izquierda; el subtítulo se parte en renglones."""
    figura.text(0.03, alto, titulo, fontsize=12, color=TINTA, weight="bold")
    renglones = "\n".join(textwrap.wrap(subtitulo, ancho))
    figura.text(0.03, alto - 0.025, renglones, fontsize=8.5, color=TINTA_2, va="top", linespacing=1.4)


def guardar(figura: Figure, ruta: Path) -> None:
    pie(figura, AVISO)
    figura.savefig(ruta, metadata={"Software": None})
    plt.close(figura)
