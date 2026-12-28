"""Figuras (matplotlib) y reporte en Markdown con las cifras de una corrida.

``python -m obra report`` escribe:

* ``docs/img/gantt.png``: línea base contra lo real y lo proyectado, con la ruta crítica;
* ``docs/img/curva_s.png``: PV, EV y AC hasta el corte, y la proyección;
* ``docs/img/decisiones.png``: el costo de acelerar por semana y las cuatro opciones;
* ``docs/img/montecarlo.png``: histograma de la semana de fin, sin decidir y con la recomendada;
* ``docs/img/criticidad.png``: índice de criticidad de lo que falta;
* ``docs/img/validacion.png``: error de cada pronóstico contra la obra simulada hasta el final;
* ``docs/img/sensibilidad.png``: tornado de la ventaja de la decisión recomendada;
* ``outputs/reporte.md`` y los bloques de cifras del ``README.md`` (entre las marcas
  ``<!-- cifras... -->``): el titular de apertura, la recomendación y uno por sección.

Ninguna cifra ni frase de los bloques está escrita a mano: salen de la corrida.
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MultipleLocator

from obra import galeria
from obra.decisiones import NOMBRE, Curva, Plan, Punto
from obra.estilo import AQUA, AZUL, EJE, GRILLA, GRIS_BASE, NARANJA, SUPERFICIE, TINTA, TINTA_2, lista, nombre, titulos
from obra.estilo import ejes_limpios as _ejes_limpios
from obra.estilo import fila as _fila
from obra.estilo import pie as _pie
from obra.formato import (
    bs,
    bs_en,
    decimal,
    fecha,
    fecha_en,
    indice,
    miles,
    millones,
    millones_en,
    pct,
    sabado,
    semana_de,
    semanas,
)
from obra.linea_base import REGLA_COSTO, REGLA_FECHA
from obra.montecarlo import PuntoRiesgo
from obra.pipeline import Resultado
from obra.replan import entrega_conocida
from obra.salidas import AVISO
from obra.sensibilidad import FACTOR_PLAN_FIJO, FACTORES, NOMBRE_FACTOR, Escenario, Quiebre, extremos
from obra.validacion import METODOS_COSTO, METODOS_FECHA, NOMBRE_METODO
from obra.valor_ganado import FORMULA_CORTA, FORMULAS, NOMBRE_FORMULA, SUPUESTO_FORMULA

MARCA_INICIO, MARCA_FIN = "<!-- cifras:inicio -->", "<!-- cifras:fin -->"
FIGURAS = (
    "gantt.png",
    "curva_s.png",
    "decisiones.png",
    "montecarlo.png",
    "criticidad.png",
    "validacion.png",
    "sensibilidad.png",
    *galeria.FIGURAS,
)
# Bloques del README: el principal (la recomendación), el titular de apertura y uno por sección con cifras.
BLOQUES = (
    "",
    "titular",
    "ingles",
    "datos",
    "estado",
    "decisiones",
    "riesgo",
    "linea-base",
    "validacion",
    "sensibilidad",
    "verificacion",
    "frontera",
    "aprende",
    "limites",
)
COLOR_PLAN = {"nada": AZUL, "acelerar": AQUA, "renegociar": TINTA_2, "combinar": NARANJA}

# --------------------------------------------------------------------------- #
# Ayudas de texto
# --------------------------------------------------------------------------- #


def dia_semana(res: Resultado, semana: int) -> str:
    return fecha(sabado(res.params.inicio, semana))


def _sem(n: int) -> str:
    return f"semana {n}"


def _guardar(figura: Figure, ruta: Path) -> None:
    figura.savefig(ruta, metadata={"Software": None})
    plt.close(figura)


# --------------------------------------------------------------------------- #
# Figuras
# --------------------------------------------------------------------------- #


def figura_gantt(res: Resultado, ruta: Path) -> None:
    """Línea base contra lo real hasta el corte y lo proyectado, con la ruta crítica de lo que falta."""
    red, base, rp = res.red, res.base, res.replan
    inicio, fin = rp.fechas()
    n = len(red)
    figura = plt.figure(figsize=(10.5, 9.6), dpi=150)
    eje = figura.add_axes((0.31, 0.1, 0.66, 0.76))
    corte = res.corte
    for fila, a in enumerate(red.actividades):
        y = n - 1 - fila
        k = red.indice[a.id]
        eje.barh(y + 0.27, base.duraciones[k], left=base.inicio_temprano[k], height=0.18, color=GRIS_BASE, linewidth=0)
        pendiente = a.id in rp.pendiente.indice
        critica = pendiente and rp.programa.de(a.id)["ht"] <= 1e-6
        color = NARANJA if critica else AZUL
        real_fin = min(fin[k], corte) if not math.isnan(inicio[k]) and inicio[k] < corte else math.nan
        if not math.isnan(real_fin) and real_fin > inicio[k]:
            eje.barh(y - 0.06, real_fin - inicio[k], left=inicio[k], height=0.42, color=color, linewidth=0)
        desde = max(inicio[k], corte) if pendiente else math.nan
        if pendiente and fin[k] > desde:
            eje.barh(
                y - 0.06,
                fin[k] - desde,
                left=desde,
                height=0.42,
                facecolor=SUPERFICIE,
                edgecolor=color,
                hatch="//////",
                linewidth=0.8,
            )
            holgura = rp.programa.de(a.id)["ht"]
            if holgura > 0.05:
                eje.plot([fin[k], fin[k] + holgura], [y - 0.06, y - 0.06], color=TINTA_2, linewidth=0.8)
                eje.plot([fin[k] + holgura] * 2, [y - 0.2, y + 0.08], color=TINTA_2, linewidth=0.8)
        rotulo = f"{a.id}  {a.nombre}"
        if len(rotulo) > 56:
            rotulo = rotulo[:54] + "…"
        eje.text(
            -1.2,
            y,
            rotulo,
            ha="right",
            va="center",
            fontsize=7.6,
            color=TINTA,
            weight="bold" if critica else "normal",
        )
    tope = max(float(np.nanmax(fin)), base.duracion, res.contractual) + 3
    for x, texto, estilo, lado in (
        (corte, f"corte: semana {corte} ", (0, (4, 2)), "right"),
        (res.contractual, f"contrato: semana {res.contractual} ", (0, (1, 1.5)), "right"),
    ):
        eje.axvline(x, color=TINTA, linewidth=1.0, linestyle=estilo, zorder=0)
        eje.text(x, n - 0.1, texto, ha=lado, va="bottom", fontsize=7.8, color=TINTA)
    eje.set_xlim(0, tope)
    eje.set_ylim(-0.8, n + 0.6)
    eje.set_yticks([])
    eje.xaxis.set_major_locator(MultipleLocator(5))
    eje.set_xlabel("Semana de obra")
    eje.grid(axis="x", color=GRILLA, linewidth=0.6)
    eje.set_axisbelow(True)
    _ejes_limpios(eje, ("top", "right", "left"))
    plan = res.decisiones.plan("nada")
    atraso = plan.semana_fin - res.contractual
    titulo = (
        f"Sin decidir nada, la obra termina en la semana {plan.semana_fin}, {semanas(atraso)} después del contrato"
        if atraso > 0
        else f"Sin decidir nada, la obra termina en la semana {plan.semana_fin}, dentro del contrato"
    )
    figura.text(0.03, 0.965, titulo, fontsize=12, color=TINTA, weight="bold")
    criticas = list(rp.programa.criticas)
    figura.text(
        0.03,
        0.94,
        f"Replanificado en la semana {corte}. Ruta crítica de lo que falta (en naranja y negrita): "
        + ", ".join(criticas)
        + ".",
        fontsize=8.5,
        color=TINTA_2,
    )
    leyenda = [
        Patch(facecolor=GRIS_BASE, label="Línea base"),
        Patch(facecolor=AZUL, label="Real hasta el corte"),
        Patch(facecolor=SUPERFICIE, edgecolor=AZUL, hatch="//////", label="Proyectado"),
        Patch(facecolor=NARANJA, label="Ruta crítica (real y proyectada)"),
        Line2D([], [], color=TINTA_2, linewidth=0.8, label="Holgura total"),
    ]
    figura.legend(
        handles=leyenda,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.93),
        ncol=5,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handlelength=1.6,
        columnspacing=1.4,
    )
    _pie(figura, AVISO)
    _guardar(figura, ruta)


def figura_curva_s(res: Resultado, ruta: Path) -> None:
    """PV, EV y AC acumulados hasta el corte, y la proyección de EV y AC hasta el fin."""
    ind = res.indicadores
    semanas_p, ev_p, ac_p = res.proyeccion
    figura, eje = plt.subplots(figsize=(10.5, 5.6), dpi=150)
    figura.subplots_adjust(left=0.08, right=0.79, top=0.8, bottom=0.15)
    t_plan = np.arange(len(res.pv))
    t_real = np.arange(res.corte + 1)
    eje.plot(t_plan, res.pv / 1e6, color=GRIS_BASE, linewidth=2.2, solid_capstyle="round")
    eje.plot(t_real, res.ev / 1e6, color=AZUL, linewidth=2.0, marker="o", markevery=[res.corte], markersize=5)
    eje.plot(t_real, res.ac / 1e6, color=NARANJA, linewidth=2.0, marker="s", markevery=[res.corte], markersize=5)
    eje.plot(semanas_p, ev_p / 1e6, color=AZUL, linewidth=1.6, linestyle=(0, (4, 2)))
    eje.plot(semanas_p, ac_p / 1e6, color=NARANJA, linewidth=1.6, linestyle=(0, (4, 2)))
    fin_x = float(semanas_p[-1])
    eje.axhline(ind.bac / 1e6, color=EJE, linewidth=0.8, zorder=0)
    eje.text(1, ind.bac / 1e6 + 0.25, f"Presupuesto (BAC): {millones(ind.bac)}", fontsize=8, color=TINTA_2)
    eje.axvline(res.corte, color=TINTA, linewidth=1.0, linestyle=(0, (4, 2)))
    eje.text(
        res.corte - 0.8,
        float(res.pv[-1]) / 1e6 * 0.78,
        f"Corte, semana {res.corte}\nSPI {indice(ind.spi)} · CPI {indice(ind.cpi)}\n"
        f"atraso {semanas(ind.atraso_es)} (earned schedule)",
        ha="right",
        fontsize=8,
        color=TINTA,
        bbox={"boxstyle": "round,pad=0.35", "fc": SUPERFICIE, "ec": EJE},
    )
    eje.axvline(res.contractual, color=TINTA, linewidth=1.0, linestyle=(0, (1, 1.5)))
    eje.text(res.contractual + 0.4, 1.0, f"contrato:\nsemana {res.contractual}", fontsize=7.8, color=TINTA)
    rotulos = [
        (len(res.pv) - 1, float(res.pv[-1]) / 1e6, f"PV: fin en la semana {res.semana_base}", TINTA_2),
        (fin_x, float(ac_p[-1]) / 1e6, f"AC: EAC {millones(res.eac)}", TINTA),
        (fin_x, float(ev_p[-1]) / 1e6, f"EV: fin en la semana {semana_de(res.replan.fin)}", TINTA),
    ]
    rotulos.sort(key=lambda r: r[1])
    ultimo = -math.inf
    for x, y, texto, color in rotulos:
        y_texto = max(y, ultimo + 1.05)
        eje.annotate(
            texto,
            (x, y),
            xytext=(fin_x + 1.2, y_texto),
            fontsize=8,
            color=color,
            va="center",
            arrowprops={"arrowstyle": "-", "color": EJE, "linewidth": 0.7},
            annotation_clip=False,
        )
        ultimo = y_texto
    eje.set_xlim(0, fin_x + 0.5)
    eje.set_ylim(0, max(float(ac_p[-1]), ind.bac) / 1e6 * 1.08)
    eje.xaxis.set_major_locator(MultipleLocator(10))
    eje.set_xlabel("Semana de obra")
    eje.set_ylabel("Millones de Bs acumulados (costo directo)")
    eje.yaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal(v, 0)))
    eje.grid(color=GRILLA, linewidth=0.6)
    eje.set_axisbelow(True)
    _ejes_limpios(eje)
    figura.text(
        0.03,
        0.94,
        f"A la semana {res.corte} se ganó {millones(ind.ev)} de obra y se gastaron {millones(ind.ac)}",
        fontsize=12,
        color=TINTA,
        weight="bold",
    )
    figura.text(
        0.03,
        0.895,
        f"La línea base preveía {millones(ind.pv)} a esta altura. Gris: plan; azul: lo ganado; naranja: lo gastado; "
        f"rayado: proyección con {FORMULA_CORTA[res.formula]} y la replanificación CPM.",
        fontsize=8.5,
        color=TINTA_2,
    )
    leyenda = [
        Line2D([], [], color=GRIS_BASE, linewidth=2.2, label="PV (plan)"),
        Line2D([], [], color=AZUL, linewidth=2.0, marker="o", markersize=5, label="EV (ganado)"),
        Line2D([], [], color=NARANJA, linewidth=2.0, marker="s", markersize=5, label="AC (gastado)"),
        Line2D([], [], color=TINTA_2, linewidth=1.6, linestyle=(0, (4, 2)), label="Proyección"),
    ]
    figura.legend(handles=leyenda, loc="upper left", bbox_to_anchor=(0.025, 0.875), ncol=4, frameon=False, fontsize=8)
    _pie(figura, AVISO)
    _guardar(figura, ruta)


def _escalones(eje: Axes, curva: Curva, color: str, marcador: str, etiqueta: str) -> None:
    for a, b in zip(curva.pasos[:-1], curva.pasos[1:], strict=True):
        eje.plot([a.fin, b.fin], [b.marginal / 1e3] * 2, color=color, linewidth=2.2, solid_capstyle="butt")
        eje.plot(
            [(a.fin + b.fin) / 2],
            [b.marginal / 1e3],
            marker=marcador,
            color=color,
            markersize=6,
            markeredgecolor=SUPERFICIE,
            markeredgewidth=1.0,
        )
    eje.plot([], [], color=color, linewidth=2.2, marker=marcador, markersize=6, label=etiqueta)


def figura_decisiones(res: Resultado, ruta: Path) -> None:
    """Izquierda: cuánto cuesta cada semana que se adelanta. Derecha: costo final y semana de fin de cada opción."""
    dec, valor = res.decisiones, res.valor
    figura, (izq, der) = plt.subplots(1, 2, figsize=(10.5, 4.8), dpi=150, gridspec_kw={"width_ratios": [1.15, 1]})
    figura.subplots_adjust(left=0.08, right=0.97, top=0.76, bottom=0.17, wspace=0.28)
    _escalones(izq, dec.curva_acelerar, AQUA, "^", "Acelerar sin renegociar")
    _escalones(izq, dec.curva_combinar, NARANJA, "s", "Acelerar después de renegociar")
    con_multa = valor.gastos_generales + valor.multa
    todos = [p for c in (dec.curva_acelerar, dec.curva_combinar) for p in c.pasos]
    tarde, temprano = max(p.fin for p in todos) + 0.6, min(p.fin for p in todos) - 0.6
    # Lo que ahorra adelantar una semana: gastos generales y, mientras hay atraso, la multa.
    izq.plot([tarde, valor.contractual, valor.contractual, temprano],
             [con_multa / 1e3, con_multa / 1e3, valor.gastos_generales / 1e3, valor.gastos_generales / 1e3],
             color=TINTA_2, linewidth=1.1, linestyle=(0, (4, 2)))  # fmt: skip
    izq.text(tarde - 0.15, con_multa / 1e3 + 2.5, f"lo que ahorra una semana con atraso: {bs(con_multa)}",
             fontsize=7.6, color=TINTA_2)  # fmt: skip
    izq.text(valor.contractual - 0.15, valor.gastos_generales / 1e3 - 7, f"sin atraso: {bs(valor.gastos_generales)}",
             fontsize=7.6, color=TINTA_2)  # fmt: skip
    izq.axvline(valor.contractual, color=TINTA, linewidth=1.0, linestyle=(0, (1, 1.5)))
    izq.text(valor.contractual, 1.0, f" contrato: semana {valor.contractual}", fontsize=7.6, color=TINTA,
             transform=izq.get_xaxis_transform(), va="top", ha="left")  # fmt: skip
    elegida = dec.recomendada
    if elegida.costo_acelerar > 0:
        izq.axvline(elegida.fin, color=NARANJA, linewidth=1.4, linestyle=(0, (3, 2)))
        # Entre las dos líneas de lo que ahorra una semana, donde no hay escalones.
        izq.text(elegida.fin, (valor.gastos_generales + con_multa) / 2e3,
                 f" punto elegido: {decimal(elegida.fin, 1)}\n (menor costo esperado)",
                 fontsize=7.6, color=TINTA, va="center", ha="left")  # fmt: skip
    izq.set_xlim(tarde, temprano)
    izq.set_ylim(0, max(max(p.marginal for p in todos) / 1e3, con_multa / 1e3) * 1.18)
    izq.set_xlabel("Fin de la obra (semana), de más tarde a más temprano")
    izq.set_ylabel("Miles de Bs por semana que se adelanta")
    izq.grid(color=GRILLA, linewidth=0.6)
    izq.set_axisbelow(True)
    _ejes_limpios(izq)
    izq.legend(loc="lower left", frameon=False, fontsize=7.8)
    izq.set_title("Cuánto cuesta adelantar cada semana", fontsize=9.5, loc="left", color=TINTA, weight="bold")

    reco = dec.recomendada
    xs, ys = [], []
    for plan in dec.planes:
        if not plan.disponible:
            continue
        total = dec.esperado(plan).total / 1e6
        xs.append(plan.semana_fin)
        ys.append(total)
        es_reco = plan.id == reco.id
        der.scatter(
            plan.semana_fin,
            total,
            s=70 if es_reco else 48,
            color=NARANJA if es_reco else AZUL,
            marker="D" if es_reco else "o",
            edgecolors=SUPERFICIE,
            linewidths=1.2,
            zorder=3,
        )
        der.annotate(
            f"{plan.nombre}\n{bs(dec.esperado(plan).total)}",
            (plan.semana_fin, total),
            xytext=(7, 0),
            textcoords="offset points",
            fontsize=7.8,
            color=TINTA,
            va="center",
            weight="bold" if es_reco else "normal",
        )
    der.axvline(valor.contractual, color=TINTA, linewidth=1.0, linestyle=(0, (1, 1.5)))
    der.set_xlim(min(xs) - 1.5, max(xs) + 5.5)
    rango = max(ys) - min(ys)
    der.set_ylim(min(ys) - 0.25 * rango - 0.02, max(ys) + 0.25 * rango + 0.02)
    der.xaxis.set_major_locator(MultipleLocator(1))
    der.yaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal(v, 2)))
    der.set_xlabel("Semana de fin del cronograma (desde el corte)")
    der.set_ylabel("Costo final esperado, millones de Bs")
    der.grid(color=GRILLA, linewidth=0.6)
    der.set_axisbelow(True)
    _ejes_limpios(der)
    der.set_title("Costo final esperado y fin de cada opción", fontsize=9.5, loc="left", color=TINTA, weight="bold")
    ahorro = dec.esperado(dec.plan("nada")).total - dec.esperado(reco).total
    simulado = (
        f" Aplicada a la obra simulada en {miles(res.verificacion.futuros)} futuros, ahorra {_ahorro_simulado(res)}."
        if reco.id != "nada"
        else ""
    )
    titulos(
        figura,
        f"{reco.nombre}: cronograma en la semana {reco.semana_fin} y {bs(ahorro)} de ahorro según el Monte Carlo",
        "Costo final esperado = costo directo (EAC) + costo de la decisión + gastos generales y multa esperados con "
        "el riesgo de lo que falta (Monte Carlo)." + simulado,
    )
    _pie(figura, AVISO)
    _guardar(figura, ruta)


def figura_montecarlo(res: Resultado, ruta: Path) -> None:
    rg = res.riesgo
    reco = res.decisiones.recomendada.id
    semanas_h, conteos = rg.histograma()
    figura, eje = plt.subplots(figsize=(10.5, 4.6), dpi=150)
    figura.subplots_adjust(left=0.08, right=0.97, top=0.76, bottom=0.17)
    x = np.array(semanas_h, dtype=float)
    series = [("nada", AZUL, -0.21, "Sin decidir nada")]
    if reco != "nada":
        series.append((reco, NARANJA, 0.21, NOMBRE[reco]))
    ancho = 0.4 if len(series) == 2 else 0.7
    for plan, color, desplazamiento, rotulo in series:
        porcentaje = np.array(conteos[plan]) / rg.corridas * 100
        c = rg.por_plan[plan]
        eje.bar(
            x + (desplazamiento if len(series) == 2 else 0),
            porcentaje,
            width=ancho,
            color=color,
            edgecolor=SUPERFICIE,
            linewidth=1.0,
            label=f"{rotulo}: a tiempo {pct(c.p_a_tiempo(res.contractual), 0)}, "
            f"mediana semana {semana_de(c.percentil(0.5))}, P80 semana {semana_de(c.percentil(0.8))}",
        )
    eje.axvline(res.contractual + 0.5, color=TINTA, linewidth=1.0, linestyle=(0, (1, 1.5)))
    eje.text(
        res.contractual + 0.4,
        eje.get_ylim()[1] * 0.97,
        f"contrato: semana {res.contractual} ",
        ha="right",
        va="top",
        fontsize=7.8,
        color=TINTA,
    )
    # La obra simulada hasta el final (sin decidir): una flecha a la barra de su semana.
    real = semana_de(res.avance.fin_obra)
    alto_real = max((conteos["nada"][semanas_h.index(real)] if real in semanas_h else 0) / rg.corridas * 100, 0.0)
    eje.annotate(
        f"la obra simulada, sin decidir,\ntermina en la semana {real}",
        xy=(real - (0.21 if len(series) == 2 else 0.0), alto_real + 0.8),
        xytext=(real + 1.2, alto_real + 9),
        fontsize=7.6,
        color=TINTA_2,
        arrowprops={"arrowstyle": "->", "color": TINTA_2, "linewidth": 0.8},
    )
    usadas = [s for i, s in enumerate(semanas_h) if any(conteos[p][i] for p, *_ in series)]
    eje.set_xlim(min(usadas[0], res.contractual) - 0.8, max(usadas[-1], real + 3) + 0.8)
    eje.xaxis.set_major_locator(MultipleLocator(1))
    eje.set_xlabel("Semana de fin de la obra")
    eje.set_ylabel("% de las corridas")
    eje.grid(axis="y", color=GRILLA, linewidth=0.6)
    eje.set_axisbelow(True)
    _ejes_limpios(eje)
    eje.legend(loc="upper right", frameon=False, fontsize=8, bbox_to_anchor=(1.0, 1.22))
    c_reco = rg.por_plan[reco]
    figura.text(
        0.03,
        0.94,
        f"Con el riesgo de lo que falta, {NOMBRE[reco].lower()} cumple el contrato en el "
        f"{pct(c_reco.p_a_tiempo(res.contractual), 0)} de las corridas",
        fontsize=12,
        color=TINTA,
        weight="bold",
    )
    figura.text(
        0.03,
        0.885,
        f"Monte Carlo de {miles(rg.corridas)} corridas: duraciones PERT (beta) en lo que falta desde la semana "
        f"{res.corte}, con las mismas extracciones para las dos series.",
        fontsize=8.5,
        color=TINTA_2,
    )
    _pie(figura, AVISO)
    _guardar(figura, ruta)


def figura_criticidad(res: Resultado, ruta: Path) -> None:
    rg, rp = res.riesgo, res.replan
    reco = res.decisiones.recomendada.id
    nada, rec = rg.por_plan["nada"].criticidad, rg.por_plan[reco].criticidad
    filas = [k for k in range(len(rp.pendiente)) if max(nada[k], rec[k]) >= 0.005]
    filas.sort(key=lambda k: (max(nada[k], rec[k]), nada[k]))
    figura, eje = plt.subplots(figsize=(10.5, 0.9 + 0.36 * len(filas) + 1.2), dpi=150)
    figura.subplots_adjust(left=0.33, right=0.95, top=1 - 1.05 / (0.9 + 0.36 * len(filas) + 1.2), bottom=0.12)
    y = np.arange(len(filas))
    for desplazamiento, valores, color, rotulo in (
        (0.19, nada, AZUL, "Sin decidir nada"),
        (-0.19, rec, NARANJA, NOMBRE[reco]),
    ):
        v = np.array([valores[k] for k in filas]) * 100
        eje.barh(y + desplazamiento, v, height=0.36, color=color, edgecolor=SUPERFICIE, linewidth=1.0, label=rotulo)
        for yi, vi in zip(y, v, strict=True):
            eje.text(vi + 0.8, yi + desplazamiento, f"{decimal(vi, 0)} %", va="center", fontsize=7.2, color=TINTA)
    eje.set_yticks(y, [f"{rp.pendiente.ids[k]}  {rp.pendiente.actividades[k].nombre}" for k in filas])
    eje.tick_params(axis="y", length=0, labelsize=8, colors=TINTA)
    eje.set_xlim(0, 112)
    eje.xaxis.set_major_locator(MultipleLocator(20))
    eje.set_xlabel("Índice de criticidad: % de las corridas en que la partida es crítica")
    eje.grid(axis="x", color=GRILLA, linewidth=0.6)
    eje.set_axisbelow(True)
    _ejes_limpios(eje, ("top", "right", "left"))
    eje.legend(loc="lower right", frameon=False, fontsize=8)
    alto = figura.get_figheight()
    figura.text(0.03, 1 - 0.32 / alto, _titulo_criticidad(res), fontsize=12, color=TINTA, weight="bold")
    figura.text(
        0.03,
        1 - 0.58 / alto,
        f"Monte Carlo de {miles(rg.corridas)} corridas desde la semana {res.corte}; solo las partidas que son críticas "
        "en al menos el 0,5 % de las corridas.",
        fontsize=8.5,
        color=TINTA_2,
    )
    _pie(figura, AVISO)
    _guardar(figura, ruta)


def _titulo_criticidad(res: Resultado) -> str:
    """El cambio más grande de criticidad entre no decidir y la decisión recomendada, en una frase."""
    rg, rp = res.riesgo, res.replan
    reco = res.decisiones.recomendada.id
    nada, rec = rg.por_plan["nada"].criticidad, rg.por_plan[reco].criticidad
    if reco == "nada":
        k = int(np.argmax(nada))
        return f"{rp.pendiente.actividades[k].nombre}: crítica en el {pct(nada[k], 0)} de las corridas"
    baja = int(np.argmin(rec - nada))
    return (
        f"Con «{NOMBRE[reco].lower()}», {rp.pendiente.ids[baja]} es crítica en el {pct(rec[baja], 0)} de las "
        f"corridas (sin decidir, en el {pct(nada[baja], 0)})"
    )


def figura_validacion(res: Resultado, ruta: Path) -> None:
    vo = res.validacion_obra
    cortes = np.array([p.corte for p in vo.pronosticos])
    figura, (izq, der) = plt.subplots(1, 2, figsize=(10.5, 4.6), dpi=150)
    figura.subplots_adjust(left=0.07, right=0.98, top=0.76, bottom=0.17, wspace=0.22)
    estilos = [(AZUL, "o"), (NARANJA, "s"), (AQUA, "^")]
    rotulos_costo = {
        "cpi": "EAC 1: BAC / CPI",
        "presupuesto": "EAC 2: la regla de la obra",
        "cpi_spi": "EAC 3: CPI × SPI",
    }
    for (color, marcador), m in zip(estilos, FORMULAS, strict=True):
        izq.plot(
            cortes,
            vo.error_costo(m) * 100,
            color=color,
            marker=marcador,
            linewidth=1.8,
            markersize=6,
            markeredgecolor=SUPERFICIE,
            label=rotulos_costo[m],
        )
    izq.axhline(0, color=TINTA, linewidth=0.9)
    izq.set_ylabel("Error del costo final pronosticado (%)")
    izq.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{decimal(v, 0)} %"))
    izq.set_title("Costo final", fontsize=9.5, loc="left", color=TINTA, weight="bold")
    rotulos_fecha = {"es": "Earned schedule", "cpm": "Replanificación CPM", "lineal": "La regla: avance lineal"}
    tope = 12.0
    for (color, marcador), m in zip(estilos, METODOS_FECHA, strict=True):
        error = vo.error_fecha(m)
        recortado = np.clip(error, -tope, tope)
        der.plot(
            cortes,
            recortado,
            color=color,
            marker=marcador,
            linewidth=1.8,
            markersize=6,
            markeredgecolor=SUPERFICIE,
            label=rotulos_fecha[m],
        )
        for c, e in zip(cortes, error, strict=True):
            if abs(e) > tope:
                der.text(
                    c,
                    math.copysign(tope, e) + (0.4 if e > 0 else -1.0),
                    f"{decimal(e, 0)}",
                    ha="center",
                    fontsize=7,
                    color=TINTA,
                )
    der.axhline(0, color=TINTA, linewidth=0.9)
    der.set_ylim(-tope - 1.5, tope + 1.8)
    der.set_ylabel("Error de la fecha de fin (semanas)")
    der.set_title(
        f"Fecha de fin (recortado a ±{decimal(tope, 0)} semanas)", fontsize=9.5, loc="left", color=TINTA, weight="bold"
    )
    for eje in (izq, der):
        eje.axvline(res.corte, color=TINTA_2, linewidth=0.9, linestyle=(0, (4, 2)))
        eje.set_xlabel("Semana de corte")
        eje.xaxis.set_major_locator(MultipleLocator(5))
        eje.grid(color=GRILLA, linewidth=0.6)
        eje.set_axisbelow(True)
        _ejes_limpios(eje)
        eje.legend(loc="upper right", frameon=False, fontsize=7.8)
    figura.text(
        0.03,
        0.94,
        f"Contra la obra simulada hasta el final: {bs(vo.costo_real)} y semana {semana_de(vo.fin_real)}",
        fontsize=12,
        color=TINTA,
        weight="bold",
    )
    figura.text(
        0.03,
        0.885,
        "Cada punto es un pronóstico hecho con lo que se sabía en esa semana; arriba de 0, el pronóstico se pasa. "
        f"Línea gris: el corte del caso (semana {res.corte}).",
        fontsize=8.5,
        color=TINTA_2,
    )
    _pie(figura, AVISO)
    _guardar(figura, ruta)


def figura_sensibilidad(res: Resultado, ruta: Path) -> None:
    sens = res.sensibilidad
    filas = extremos(sens)
    base = next(e for e in sens.escenarios if math.isclose(e.multiplicador, 1.0)).ventaja / 1e3
    filas.sort(key=lambda f: abs(f[2].ventaja - f[1].ventaja))
    figura, eje = plt.subplots(figsize=(10.5, 4.4), dpi=150)
    figura.subplots_adjust(left=0.3, right=0.95, top=0.74, bottom=0.17)
    valores = [e.ventaja / 1e3 for _, bajo, alto in filas for e in (bajo, alto)]
    izquierda, derecha = min([*valores, 0.0, base]), max([*valores, base])
    margen = 0.45 * (derecha - izquierda)
    for y, (factor, bajo, alto) in enumerate(filas):
        if abs(bajo.ventaja - alto.ventaja) < 1 and abs(bajo.ventaja / 1e3 - base) < 1e-3:
            eje.text(base + 0.012 * (derecha - izquierda + 2 * margen), y,
                     f"igual de {_valor_escenario(bajo)} a {_valor_escenario(alto)}\n(las dos mejores opciones "
                     "renegocian)", va="center", fontsize=7.4, color=TINTA)  # fmt: skip
            continue
        for e, color in ((bajo, AZUL), (alto, NARANJA)):
            v = e.ventaja / 1e3
            eje.barh(y, v - base, left=base, height=0.5, color=color, edgecolor=SUPERFICIE, linewidth=1.0)
            derecha_de_base = v >= base
            eje.text(
                v + (0.012 if derecha_de_base else -0.012) * (derecha - izquierda + 2 * margen),
                y,
                f"{_valor_escenario(e)}: {miles(v)}"
                + (
                    ""
                    if not e.cambia
                    else "\n(deja de acelerar)"
                    if e.empata
                    else f"\n(gana {NOMBRE[e.ganador].lower()})"
                ),
                ha="left" if derecha_de_base else "right",
                va="center",
                fontsize=7.4,
                color=TINTA,
            )
        del factor
    eje.axvline(base, color=TINTA, linewidth=1.0)
    eje.axvline(0, color=TINTA_2, linewidth=1.0, linestyle=(0, (3, 2)))
    eje.text(0, -0.85, "por debajo de 0 gana otra opción ", ha="right", fontsize=7.5, color=TINTA_2)
    eje.text(
        base,
        len(filas) - 0.4,
        f"caso base: {miles(base)}",
        ha="center",
        fontsize=7.5,
        color=TINTA,
        bbox={"boxstyle": "round,pad=0.2", "fc": SUPERFICIE, "ec": "none"},
    )
    eje.set_xlim(izquierda - margen, derecha + margen)
    eje.set_ylim(-1.0, len(filas) - 0.1)
    eje.set_yticks(range(len(filas)), [NOMBRE_FACTOR[f] for f, _, _ in filas])
    eje.tick_params(axis="y", length=0, labelsize=8.5, colors=TINTA)
    eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _: miles(v)))
    eje.set_xlabel(f"Miles de Bs: cuánto menos cuesta «{NOMBRE[sens.recomendada].lower()}» que la mejor otra opción")
    eje.grid(axis="x", color=GRILLA, linewidth=0.6)
    eje.set_axisbelow(True)
    _ejes_limpios(eje, ("top", "right", "left"))
    cambios = sens.cambios
    titulo = (
        f"{NOMBRE[sens.recomendada]} gana con cada supuesto movido"
        if cambios == 0
        else f"{NOMBRE[sens.recomendada]} gana en {len(sens.escenarios) - cambios} de {len(sens.escenarios)} escenarios"
    )
    figura.text(0.03, 0.94, titulo, fontsize=12, color=TINTA, weight="bold")
    figura.text(
        0.03,
        0.885,
        "Un supuesto a la vez, por costo final esperado, con el punto de aceleración que mejor convenga en cada "
        "escenario.",
        fontsize=8.5,
        color=TINTA_2,
    )
    leyenda = [Patch(facecolor=AZUL, label="Valor bajo del supuesto"), Patch(facecolor=NARANJA, label="Valor alto")]
    figura.legend(handles=leyenda, loc="upper left", bbox_to_anchor=(0.025, 0.87), ncol=2, frameon=False, fontsize=8)
    _pie(figura, AVISO)
    _guardar(figura, ruta)


def _valor_escenario(e: Escenario) -> str:
    if e.factor == "semanas_renegociacion":
        return semanas(e.valor)
    if e.factor == "costo_acelerar":
        return f"×{decimal(e.multiplicador, 2)}"
    return bs(e.valor)


def escribir_figuras(res: Resultado, directorio: Path) -> list[Path]:
    directorio.mkdir(parents=True, exist_ok=True)
    rutas = [directorio / nombre for nombre in FIGURAS]
    figura_gantt(res, rutas[0])
    figura_curva_s(res, rutas[1])
    figura_decisiones(res, rutas[2])
    figura_montecarlo(res, rutas[3])
    figura_criticidad(res, rutas[4])
    figura_validacion(res, rutas[5])
    figura_sensibilidad(res, rutas[6])
    galeria.escribir(res, directorio)
    return rutas


# --------------------------------------------------------------------------- #
# Texto
# --------------------------------------------------------------------------- #


def semana_siguiente(res: Resultado, curva: Curva, punto: Punto) -> tuple[Punto, list[str]] | None:
    """El punto de la curva que termina el cronograma una semana antes que ``punto``, y qué partidas acelera además.

    Es el más barato que llega a esa semana (el cruce de la semana entera). Lo que cuesta pasar de
    uno a otro es la diferencia de sus costos acumulados: puede combinar varios tramos.
    """
    siguiente = curva.con_fin(float(semana_de(punto.fin) - 1))
    if siguiente is None:
        return None
    ids = res.replan.pendiente.ids
    mas = [ids[k] for k in np.nonzero(punto.duraciones - siguiente.duraciones > 1e-6)[0]]
    return siguiente, mas


def _riesgo_de(res: Resultado, plan: str, punto: Punto) -> PuntoRiesgo:
    """El Monte Carlo de un punto de la curva de «acelerar» o «combinar»."""
    curva, _ = res.decisiones.curva(plan)
    k = next(i for i, p in enumerate(curva.candidatos) if p is punto)
    return res.curvas_riesgo[plan].puntos[k]


def _acelera(res: Resultado, plan: Plan) -> str:
    """ "contrapisos y carpetas (A19) 1,9 semanas": lo que acelera un plan."""
    return galeria.acelera(res, plan)


def _accion(res: Resultado, plan: Plan) -> str:
    """Lo que hace una opción, en una frase sin punto: "Renegociar la entrega del ascensor y acelerar …"."""
    return {
        "nada": "No hacer nada",
        "acelerar": f"Acelerar {_acelera(res, plan)}",
        "renegociar": "Renegociar la entrega del ascensor",
        "combinar": f"Renegociar la entrega del ascensor y acelerar {_acelera(res, plan)}",
    }[plan.id]


def _ahorro_simulado(res: Resultado, negrita: bool = False) -> str:
    """ "Bs 305.559 (IC 95 %: Bs 296.226 a Bs 314.892)": el ahorro de la recomendada en la obra simulada."""
    a = res.brecha.simulado
    bajo, alto = a.intervalo
    media = f"**{bs(a.media)}**" if negrita else bs(a.media)
    return f"{media} (IC 95 %: {bs(bajo)} a {bs(alto)})"


def _condicion(res: Resultado) -> str:
    """La condición del veredicto: cuánto tiene que cumplir el proveedor para que el plan pagado no pierda."""
    p = res.sensibilidad.plan_fijo
    if p is None or p.quiebre is None:
        return ""
    return (
        f" **Depende de que el proveedor cumpla:** si {_entrega_corta(res, p.quiebre)}, el plan ya pagado cuesta más "
        "que no hacer nada."
    )


def bloque_titular(res: Resultado) -> str:
    """La apertura del README: la decisión en una frase y una tabla con las seis cifras que la sostienen."""
    dec, ind, v, b = res.decisiones, res.indicadores, res.verificacion, res.brecha
    reco, nada = dec.recomendada, dec.plan("nada")
    estado = (
        f"{semanas(ind.atraso_es)} de atraso (earned schedule), **SPI {indice(ind.spi)} y CPI {indice(ind.cpi)}**; sin "
        f"decidir nada termina en la semana {nada.semana_fin}, con el contrato en la {res.contractual}"
    )
    cabecera = [
        _fila(
            f"A la semana {res.corte}",
            f"Obra simulada (semilla {res.params.semilla}); precios, plazos y multa, supuestos",
        ),
        _fila("---", "---"),
        _fila("Cómo va la obra", estado),
    ]
    if reco.id == "nada":
        return "\n".join(
            [
                "**Decisión: no hacer nada.** Ninguna de las dos decisiones paga lo que cuesta: cada semana que "
                "adelantan cuesta más de lo que ahorra.",
                "",
                *cabecera,
            ]
        )
    c, s = res.riesgo.por_plan[reco.id], v.planes[reco.id]
    p_mc, p_sim = c.p_a_tiempo(res.contractual), s.p_a_tiempo(res.contractual)
    partes = [
        p
        for p in (
            f"{bs(reco.costo_renegociar)} la renegociación" if reco.costo_renegociar > 0 else "",
            f"{bs(reco.costo_acelerar)} acelerar" if reco.costo_acelerar > 0 else "",
        )
        if p
    ]
    filas = [
        *cabecera,
        _fila(
            "Decisión y costo",
            f"{NOMBRE[reco.id]}: **{bs(reco.costo_extra)}**"
            + (f" ({lista(partes)})" if len(partes) > 1 else "")
            + f"; el cronograma pasa de la semana {nada.semana_fin} a la {reco.semana_fin}",
        ),
        _fila(
            "Ahorro frente a no hacer nada",
            f"{_ahorro_simulado(res, negrita=True)} en la obra simulada, "
            + (
                f"donde es la más barata de las cuatro opciones en el {pct(v.frecuencia_mejor(), 0)} de los futuros"
                if v.gana
                else f"donde la más barata es «{NOMBRE[v.mejor].lower()}», no esta"
            )
            + f". El Monte Carlo prometía {bs(b.montecarlo)}: {galeria.contra_simulado(b)}",
        ),
        _fila(
            "Probabilidad de cumplir el contrato",
            f"{pct(p_mc)} según el Monte Carlo y {pct(p_sim, 0)} en la obra simulada"
            + (": no asegura la fecha, achica la multa esperada" if max(p_mc, p_sim) < 0.5 else ""),
        ),
    ]
    hasta, siguiente = galeria.tramos_frontera(res)
    if hasta is not None and siguiente is not None:
        vale = res.valor.gastos_generales + res.valor.multa
        filas.append(
            _fila(
                "La semana siguiente",
                f"Hasta aquí, cada semana esperada que se gana cuesta como mucho {bs(hasta)}; la siguiente costaría "
                f"{bs(siguiente)}, {'más' if siguiente > vale else 'menos'} que los {bs(vale)} que vale como máximo "
                "una semana de atraso (gastos generales y multa)",
            )
        )
    if incumple := _si_no_cumple(res):
        filas.append(_fila("Si el proveedor no cumple", incumple))
    cercano = _quiebre_cercano(res)
    filas.append(
        _fila(
            "Qué la cambiaría",
            f"El quiebre más cercano: {texto_quiebre(res, cercano)}"
            if cercano is not None
            else "Ningún supuesto la cambia en el rango probado",
        )
    )
    return "\n".join(
        [
            f"**Decisión: {_accion(res, reco)[0].lower()}{_accion(res, reco)[1:]}.** Cuesta {bs(reco.costo_extra)} y, "
            f"aplicada a la obra simulada en {miles(v.futuros)} futuros desde la semana {res.corte}, ahorra "
            f"{_ahorro_simulado(res, negrita=True)} frente a no hacer nada. El Monte Carlo PERT con que se eligió "
            f"prometía {bs(b.montecarlo)}: {galeria.contra_simulado(b)}."
            + ("" if v.gana else f" **Ojo:** simulada, la opción más barata es «{NOMBRE[v.mejor].lower()}».")
            + (" No asegura el plazo." if max(p_mc, p_sim) < 0.5 else "")
            + _condicion(res),
            "",
            *filas,
        ]
    )


def por_que(res: Resultado) -> str:
    """El párrafo «por qué esta decisión», generado."""
    dec, valor = res.decisiones, res.valor
    nada, acel, reneg, comb = (dec.plan(i) for i in ("nada", "acelerar", "renegociar", "combinar"))
    partes = []
    criticas = list(nada.programa.criticas)
    no_acelerables = [i for i in criticas if res.red[i].acortable == 0]
    if acel.semana_fin < nada.semana_fin:
        texto = (
            f"**Acelerar sola** acorta {_acelera(res, acel)} por {bs(acel.costo_acelerar)} y lleva el fin del "
            f"cronograma de {decimal(nada.fin, 1)} a {decimal(acel.fin, 1)} semanas: de la semana {nada.semana_fin} "
            f"a la {acel.semana_fin}."
        )
    else:
        texto = "**Acelerar sola** no conviene: ninguna semana que se gana paga lo que cuesta."
    if no_acelerables and dec.curva_acelerar.maximo < nada.fin - res.contractual:
        verbo = "se acelera" if len(no_acelerables) == 1 else "se aceleran"
        texto += (
            f" No da para más: la ruta crítica pasa por {lista([nombre(res, i) for i in no_acelerables])}, que no "
            f"{verbo}: acelerando todo lo posible, el fin se adelanta como mucho {semanas(dec.curva_acelerar.maximo)}."
        )
    partes.append(texto)
    if reneg.disponible:
        gana_entrega = dec.renegociar_semanas
        gana_obra = nada.fin - reneg.fin
        texto = (
            f"**Renegociar sola** cuesta {bs(reneg.costo_renegociar)} y adelanta la entrega del ascensor "
            f"{semanas(gana_entrega)}, pero la obra gana {semanas(gana_obra)} (semana {reneg.semana_fin})"
        )
        nuevas = [i for i in reneg.programa.criticas if i not in nada.programa.criticas]
        if gana_obra < gana_entrega - 0.05 and nuevas:
            texto += f": aparece otra ruta crítica, la de {lista([nombre(res, i) for i in nuevas[-3:]])}."
        else:
            texto += "."
        partes.append(texto)
        if comb.costo_acelerar > 0:
            punto = dec.punto("combinar")
            texto = (
                f"**La combinación** renegocia y, con el ascensor fuera de la ruta crítica, acelera "
                f"{_acelera(res, comb)} por {bs(comb.costo_acelerar)}: el cronograma termina en la semana "
                f"{comb.semana_fin} ({decimal(comb.fin, 1)}), el punto de la curva de menor costo final esperado."
            )
            siguiente = semana_siguiente(res, dec.curva_combinar, punto)
            if siguiente is not None:
                sig, grupo = siguiente
                costo_mas = sig.costo - punto.costo
                ahorra = punto.esperado(valor) - sig.esperado(valor)
                como = (
                    f"hay que acelerar {lista([nombre(res, i) for i in grupo])} a la vez"
                    if len(grupo) > 1
                    else f"acelerando {nombre(res, grupo[0])}"
                )
                if costo_mas > ahorra:
                    texto += (
                        f" Ahí deja de convenir: llevar el cronograma a la semana {semana_de(sig.fin)} costaría "
                        f"{bs(costo_mas)} más ({como}) y bajaría los gastos generales y la multa esperados solo "
                        f"{bs(ahorra)}."
                    )
            partes.append(texto)
    return " ".join(partes)


def _quiebres_en_rango(res: Resultado) -> list[Quiebre]:
    """Los quiebres dentro del rango, del más cercano al caso base al más lejano (en escala logarítmica)."""
    return res.sensibilidad.en_rango()


def _quiebre_cercano(res: Resultado) -> Quiebre | None:
    validos = _quiebres_en_rango(res)
    return validos[0] if validos else None


def _quien_acierta(res: Resultado) -> str:
    """Quién acertó mejor en la obra del caso, al corte: la regla o el valor ganado, en costo y en fecha."""
    lb, ind, av = res.linea_base, res.indicadores, res.avance
    regla_c, eac_c = abs(lb.costo_regla / av.costo_final - 1), abs(res.eac / av.costo_final - 1)
    regla_f, es_f = abs(lb.fecha_regla - av.fin_obra), abs(ind.ieac_t - av.fin_obra)
    costo = (
        f"en el costo acierta mejor la regla ({pct(regla_c)} de error contra {pct(eac_c)})"
        if regla_c < eac_c
        else f"en el costo acierta mejor el valor ganado ({pct(eac_c)} de error contra {pct(regla_c)})"
    )
    fecha_txt = (
        f"en la fecha, la regla ({decimal(regla_f, 1)} semanas de error contra {decimal(es_f, 1)})"
        if regla_f < es_f
        else f"en la fecha, earned schedule ({decimal(es_f, 1)} semanas de error contra {decimal(regla_f, 1)})"
    )
    return f"En esta obra, a la semana {res.corte}, {costo}; {fecha_txt}."


def nombre_rival(recomendada: str, rival: str | None) -> str:
    """El nombre de la opción que pasa a ganar; si es la recomendada sin acelerar, lo dice."""
    if recomendada == "combinar" and rival == "renegociar":
        return "Renegociar el ascensor sin acelerar"
    if recomendada == "acelerar" and rival == "nada":
        return "No hacer nada (deja de convenir acelerar)"
    return NOMBRE[rival or "nada"]


def _entrega_corta(res: Resultado, valor: float) -> str:
    """ "el proveedor adelanta la entrega menos de 2,1 de las 6 semanas negociadas"."""
    p = res.sensibilidad.plan_fijo
    negociadas = p.negociadas if p is not None else res.params.decision.renegociar_semanas
    return f"el proveedor adelanta la entrega menos de {decimal(valor, 1)} de las {semanas(negociadas)} negociadas"


def _si_no_cumple(res: Resultado) -> str:
    """Lo que pasa con el plan ya pagado si la entrega se adelanta menos de lo negociado; vacío si no renegocia."""
    p = res.sensibilidad.plan_fijo
    if p is None:
        return ""
    peor = p.casos[0]
    if p.quiebre is None:
        fin = (
            f"aunque la entrega no se adelante nada, ahorra {bs(peor.ahorro.media)} frente a no hacer nada"
            if peor.ahorro.media > 0
            else "cuesta más que no hacer nada aunque el proveedor cumpla"
        )
        return f"El plan cuesta lo mismo ({bs(p.costo)}) si el proveedor no cumple; {fin}"
    texto = (
        f"El plan cuesta lo mismo ({bs(p.costo)}) si el proveedor no cumple. Si {_entrega_corta(res, p.quiebre)}, "
        f"**cuesta más que no hacer nada**; si no la adelanta nada, se pierden {bs(-peor.ahorro.media)}"
    )
    if p.alternativa is not None and p.quiebre_alternativa is not None:
        texto += (
            f". Con menos de {semanas(p.quiebre_alternativa)}, habría convenido {NOMBRE[p.alternativa].lower()} sin "
            "renegociar"
        )
    return texto


def tabla_plan_fijo(res: Resultado) -> list[str]:
    p = res.sensibilidad.plan_fijo
    if p is None:
        return []
    filas = [
        "",
        f"**Con el plan ya pagado.** Los quiebres de arriba vuelven a elegir: suponen que el adelanto se conoce antes "
        f"de decidir. El de la entrega se conoce después. {_si_no_cumple(res)}. Medido en los mismos "
        f"{miles(res.verificacion.futuros)} futuros de la obra simulada, sin suponer devolución ni multa al proveedor:",
        "",
        _fila(
            "La entrega se adelanta",
            "Ahorro frente a no hacer nada",
            *([f"Frente a {NOMBRE[p.alternativa].lower()} sin renegociar"] if p.alternativa else []),
        ),
        _fila("---", "---:", *(["---:"] if p.alternativa else [])),
    ]
    for c in p.casos:
        filas.append(
            _fila(
                semanas(c.semanas) + (" (lo negociado)" if c is p.casos[-1] else ""),
                bs(c.ahorro.media),
                *([bs(c.ventaja_alternativa.media)] if c.ventaja_alternativa is not None else []),
            )
        )
    return filas


def texto_quiebre(res: Resultado, q: Quiebre) -> str:
    reco = NOMBRE[res.sensibilidad.recomendada].lower()
    rival = nombre_rival(res.sensibilidad.recomendada, q.rival).lower()
    if q.factor == FACTOR_PLAN_FIJO and res.sensibilidad.plan_fijo is not None:
        return f"con todo ya pagado, si {_entrega_corta(res, q.valor or 0.0)}, la decisión cuesta más que no hacer nada"
    if q.factor == "semanas_renegociacion":
        return (
            f"si antes de decidir se sabe que el proveedor adelanta la entrega menos de {semanas(q.valor or 0.0)} "
            f"(en vez de {semanas(res.params.decision.renegociar_semanas)}), conviene {rival} en lugar de {reco}"
        )
    if q.factor == "multa":
        return (
            f"si la multa fuera menor que {bs(q.valor or 0.0)} por semana (es {bs(res.valor.multa)}), conviene {rival}"
        )
    if q.factor == "gastos_generales":
        lado = "menores" if q.lado == "abajo" else "mayores"
        return f"si los gastos generales fueran {lado} que {bs(q.valor or 0.0)} por semana, conviene {rival}"
    if q.factor == "costo_acelerar":
        return (
            f"si acelerar costara {decimal(q.valor or 0.0, 2)} veces lo supuesto "
            f"({'+' if (q.valor or 0) >= 1 else '−'}{decimal(abs((q.valor or 0) - 1) * 100, 0)} %), conviene {rival}"
        )
    lado = "menos" if q.lado == "abajo" else "más"
    return f"si renegociar costara {lado} de {bs(q.valor or 0.0)}, conviene {rival}"


def tabla_opciones(res: Resultado) -> str:
    dec = res.decisiones
    planes = [p for p in dec.planes if p.disponible]
    reco = dec.recomendada.id
    esp = {p.id: dec.esperado(p) for p in planes}
    total_nada = dec.esperado(dec.plan("nada")).total
    rg = res.riesgo.por_plan
    cab = ["", *[f"**{p.nombre}**" if p.id == reco else p.nombre for p in planes]]
    filas = [_fila(*cab), _fila("---", *["---:"] * len(planes))]

    def fila(titulo: str, valores: list[str], negrita: bool = False) -> None:
        if negrita:
            filas.append(_fila(f"**{titulo}**", *[f"**{v}**" for v in valores]))
        else:
            filas.append(_fila(titulo, *valores))

    fila("Costo de la decisión", [bs(p.costo_extra) for p in planes])
    fila("Semana de fin del cronograma", [str(p.semana_fin) for p in planes])
    fila("Fecha de fin del cronograma", [dia_semana(res, p.semana_fin) for p in planes])
    fila("Probabilidad de cumplir el contrato", [pct(rg[p.id].p_a_tiempo(res.contractual)) for p in planes])
    fila(
        "Semana de fin: mediana y P80",
        [f"{semana_de(rg[p.id].percentil(0.5))} y {semana_de(rg[p.id].percentil(0.8))}" for p in planes],
    )
    fila("Costo directo (EAC + decisión)", [bs(esp[p.id].directo) for p in planes])
    fila("Gastos generales esperados", [bs(esp[p.id].gastos_generales) for p in planes])
    fila("Multa esperada", [bs(esp[p.id].multa) for p in planes])
    fila("Costo final esperado", [bs(esp[p.id].total) for p in planes], negrita=True)
    fila("Ahorro esperado según el Monte Carlo", [bs(total_nada - esp[p.id].total) for p in planes])
    v = res.verificacion
    simulados = []
    for p in planes:
        if p.id == "nada" or p.id not in v.planes:
            simulados.append("—")
        else:
            a = v.ahorro(p.id)
            simulados.append(f"{bs(a.media)} ({miles(a.intervalo[0])} a {miles(a.intervalo[1])})")
    fila(f"Ahorro en la obra simulada, {miles(v.futuros)} futuros (IC 95 %)", simulados, negrita=True)
    fila("Costo final si todo sale según el cronograma", [bs(dec.costo(p).total) for p in planes])
    return "\n".join(filas)


def _riesgo_frase(res: Resultado) -> str:
    """Por qué se elige con el Monte Carlo: qué se elegiría con el cronograma solo y cuánto costaría."""
    dec = res.decisiones
    reco = dec.recomendada
    c = res.riesgo.por_plan[reco.id]
    p = c.p_a_tiempo(res.contractual)
    p50, p80 = semana_de(c.percentil(0.5)), semana_de(c.percentil(0.8))
    texto = (
        "El cronograma de cada partida es su duración más probable, no su mediana, y la cola del riesgo va hacia "
        f"después: {NOMBRE[reco.id].lower()} termina a tiempo en el **{pct(p)}** de las corridas; "
        + (
            f"la mediana y el P80 caen en la semana {p50}"
            if p50 == p80
            else f"la mediana es la semana {p50} y el P80, la {p80}"
        )
        + "."
    )
    curva = res.curvas_riesgo.get(reco.id)
    if curva is not None:
        elegido, ref = dec.punto(reco.id), dec.cronograma(reco.id)
        if ref is not elegido:
            r_ref = _riesgo_de(res, reco.id, ref)
            _, extra = dec.curva(reco.id)
            semana_ref = semana_de(ref.fin)
            texto += (
                f" Elegida solo con el cronograma, {NOMBRE[reco.id].lower()} pararía en {bs(ref.costo)} de "
                "aceleración, "
                f"con el cronograma en la semana {semana_ref}"
                + (" (justo la fecha contractual)" if semana_ref == res.contractual else "")
                + f": costaría {bs(dec.eac + extra + ref.costo + res.valor.tiempo(ref.fin))} si todo saliera según lo "
                f"más probable, pero cumpliría en el {pct(r_ref.p_a_tiempo)} de las corridas y su costo esperado sería "
                f"{bs(dec.esperado_de(reco.id, ref))}, {bs(dec.esperado_de(reco.id, ref) - dec.esperado(reco).total)} "
                "más que el de la recomendada."
            )
        else:
            texto += " Con el cronograma solo se elegiría el mismo punto de aceleración."
        objetivo = res.params.riesgo.objetivo
        texto += " " + _meta(objetivo, curva.para(objetivo), curva.optimo)
    return texto


def _meta(objetivo: float, meta: PuntoRiesgo | None, opt: PuntoRiesgo) -> str:
    if meta is None:
        return f"Ni acelerando todo lo posible se llega a un {pct(objetivo, 0)} de probabilidad de cumplir."
    return (
        f"Llegar a un {pct(objetivo, 0)} de probabilidad de cumplir cuesta {bs(meta.costo_acelerar)} de aceleración "
        f"(cronograma en la semana {semana_de(meta.fin)}) y sube el costo esperado "
        f"{bs(meta.costo_esperado - opt.costo_esperado)} sobre el óptimo: un seguro contra la multa."
    )


def bloque_recomendacion(res: Resultado) -> str:
    dec, ind, v, b = res.decisiones, res.indicadores, res.verificacion, res.brecha
    reco = dec.recomendada
    nada = dec.plan("nada")
    e_reco, e_nada = dec.esperado(reco), dec.esperado(nada)
    ahorro = e_nada.total - e_reco.total
    c = res.riesgo.por_plan[reco.id]
    p = c.p_a_tiempo(res.contractual)
    titular = (
        "**No conviene ninguna de las dos decisiones**: cada semana que adelantan cuesta más de lo que ahorra."
        if reco.id == "nada"
        else f"**{_accion(res, reco)}.**"
    )
    gg_ahorro = e_nada.gastos_generales - e_reco.gastos_generales
    multa_ahorro = e_nada.multa - e_reco.multa
    lineas = [
        f"Semilla {res.params.semilla}. Montos en **Bs**; tiempo en **semanas de obra** (horizonte semanal). "
        "**La obra, su avance, sus costos y sus atrasos son simulados; presupuesto, plazos, multa y costos de "
        "acelerar, supuestos.**",
        "",
    ]
    if reco.id != "nada":
        lineas.append(
            f"{titular} Cuesta {bs(reco.costo_extra)}"
            + (
                f" ({bs(reco.costo_renegociar)} la renegociación y {bs(reco.costo_acelerar)} acelerar)"
                if reco.costo_renegociar > 0 and reco.costo_acelerar > 0
                else ""
            )
            + f" y adelanta el fin del cronograma de la semana {nada.semana_fin} a la **{reco.semana_fin}**"
            + (" (la fecha contractual)" if reco.semana_fin == res.contractual else "")
            + f". **Ahorra {_ahorro_simulado(res)}** frente a no hacer nada: es el promedio de aplicarla a la obra "
            f"simulada en {miles(v.futuros)} futuros desde la semana {res.corte}, donde "
            + (
                f"es la más barata de las cuatro en el {pct(v.frecuencia_mejor(), 0)} de los futuros"
                if v.gana
                else f"la más barata es «{NOMBRE[v.mejor].lower()}», no esta"
            )
            + f" y termina a tiempo en el {pct(v.planes[reco.id].p_a_tiempo(res.contractual), 0)}. El Monte Carlo de "
            f"{miles(res.riesgo.corridas)} corridas con que se eligió prometía {'más' if b.exceso >= 0 else 'menos'}: "
            f"bajar el costo final esperado de {bs(e_nada.total)} a {bs(e_reco.total)}, un ahorro de {bs(ahorro)} "
            f"({galeria.contra_simulado(b)}), porque en promedio la obra terminaría "
            f"{semanas(e_nada.semanas - e_reco.semanas)} antes ({bs(gg_ahorro)} de gastos generales)"
            + (
                f" y pagaría {semanas(e_nada.atraso - e_reco.atraso)} menos de multa ({bs(multa_ahorro)})"
                if multa_ahorro > 0.5
                else ""
            )
            + f"; en la simulación gana {semanas(b.semanas_simuladas)} (ver «La decisión, simulada»). Según el Monte "
            f"Carlo termina a tiempo en el {pct(p)} de las corridas, con la mediana en la semana "
            f"{semana_de(c.percentil(0.5))}"
            + (": no asegura la fecha contractual, achica la multa esperada." if p < 0.5 else ".")
            + _condicion(res)
        )
    else:
        lineas.append(titular)
    lineas += [
        "",
        f"**Cómo va (semana {res.corte}, {dia_semana(res, res.corte)}).** Va {semanas(ind.atraso_es)} atrasada "
        f"(earned schedule) y un {pct(1 / ind.cpi - 1)} por encima del presupuesto de lo hecho: **SPI "
        f"{indice(ind.spi)} y CPI {indice(ind.cpi)}**. Hizo el {pct(ind.avance_fisico)} de la obra (en Bs de "
        f"presupuesto) cuando la línea base decía {pct(ind.avance_plan)}, y gastó {bs(ind.ac)} en lo que estaba "
        f"presupuestado en {bs(ind.ev)}.",
        "",
        f"**Cuánto va a costar y cuándo termina, sin decidir nada.** Costo directo final: **{millones(res.eac)}** "
        f"({NOMBRE_FORMULA[res.formula]}, la fórmula que mejor acierta en la validación), {bs(-ind.vac[res.formula])} "
        f"más que el presupuesto. Fin: **semana {semana_de(ind.ieac_t)} ({dia_semana(res, semana_de(ind.ieac_t))})** "
        f"según earned schedule, {semanas(semana_de(ind.ieac_t) - res.contractual)} después de la fecha contractual "
        f"(semana {res.contractual}); la replanificación CPM, que ya sabe del atraso del ascensor, da la semana "
        f"{semana_de(res.replan.fin)}. La ruta crítica de lo que falta es "
        f"{lista([nombre(res, i) for i in res.replan.programa.criticas])}. El pronóstico que aprende del avance "
        f"(validado fuera de muestra, ver «Pronóstico que aprende») da la semana {semana_de(res.aprende_corte.fin)} y "
        f"{millones(res.aprende_corte.costo)}.",
        "",
        f"**Por qué.** {por_que(res)}",
        "",
        f"**Las cuatro opciones, recalculando el CPM desde el corte y con el riesgo de lo que falta (Monte Carlo de "
        f"{miles(res.riesgo.corridas)} corridas):**",
        "",
        tabla_opciones(res),
        "",
        f"**Por qué con riesgo.** {_riesgo_frase(res)}",
    ]
    quiebres = _quiebres_en_rango(res)
    if quiebres:
        otros = [texto_quiebre(res, q) for q in quiebres[1:]]
        lineas += [
            "",
            f"**Qué la cambiaría.** El quiebre más cercano: {texto_quiebre(res, quiebres[0])}"
            + (f". Además, {'; '.join(otros)}" if otros else "")
            + ". Ningún otro supuesto la cambia en el rango probado (ver «Sensibilidad»).",
        ]
    return "\n".join(lineas)


def bloque_datos(res: Resultado) -> str:
    p, red, ind = res.params, res.red, res.indicadores
    e = p.eventos
    acelerables = [a for a in red.actividades if a.acortable > 0]
    lluvia_hasta = res.avance.lluvia[: res.corte]
    filas = [
        _fila("Pieza", "Cifra", "Origen"),
        _fila("---", "---", "---"),
        _fila(
            "Edificio", "Planta baja y 8 pisos, unos 5.400 m² construidos, en Santa Cruz de la Sierra", "**Supuesto**"
        ),
        _fila(
            "Partidas, con presupuesto, duración y precedencias",
            f"{len(red)}, de obras preliminares a limpieza final",
            "**Supuesto** (`red.py`)",
        ),
        _fila(
            "Presupuesto de las partidas (BAC, costo directo)", f"{bs(ind.bac)} (unos Bs 3.700 por m²)", "**Supuesto**"
        ),
        _fila(
            "Línea base del cronograma",
            f"{res.semana_base} semanas, desde el lunes {fecha(p.inicio)}",
            "**Supuesto**, CPM propio",
        ),
        _fila("Fecha contractual", f"Semana {res.contractual} ({dia_semana(res, res.contractual)})", "**Supuesto**"),
        _fila("Gastos generales", f"{bs(p.costo.gastos_generales_bs_sem)} por semana", "**Supuesto**"),
        _fila(
            "Multa por atraso", f"{bs(p.costo.multa_bs_sem)} por semana después de la fecha contractual", "**Supuesto**"
        ),
        _fila(
            "Acelerar una partida",
            f"De {bs(min(a.costo_acelerar for a in acelerables))} a "
            f"{bs(max(a.costo_acelerar for a in acelerables))} por semana, de 1 a 2 semanas por partida",
            "**Supuesto**",
        ),
        _fila(
            "Renegociar el ascensor",
            f"La entrega llega {semanas(p.decision.renegociar_semanas)} antes por {bs(p.decision.renegociar_costo_bs)}",
            "**Supuesto**",
        ),
        _fila(
            "Lluvia hasta el corte",
            f"{int((lluvia_hasta > 0).sum())} de {res.corte} semanas con lluvia que para la obra",
            "**Simulado**",
        ),
        _fila(
            "Rendimiento de la obra",
            f"Las partidas duran un {pct(e.productividad_comun - 1, 0)} más de lo planificado, "
            "más lo propio de cada una",
            "**Simulado**",
        ),
        _fila(
            "Sobrecostos de precios",
            f"{pct(e.sobrecosto_comun, 0)} en todo; {pct(e.sobrecosto_acero, 0)} más en lo que lleva acero y "
            f"{pct(e.sobrecosto_importado, 0)} en lo importado",
            "**Simulado**",
        ),
        _fila(
            "Suministros que llegan tarde",
            f"El acero de los pisos 3 y 4 llega {semanas(dict(e.esperas).get('A07', 0.0))} tarde; el fabricante "
            f"del ascensor avisa en la semana {e.aviso_ascensor_semana} que entrega "
            f"{semanas(e.atraso_ascensor_sem)} tarde",
            "**Simulado**",
        ),
        _fila(
            "Avance y costo real de cada partida, semana a semana",
            f"Hasta el corte (semana {res.corte}) y, para validar, hasta el final "
            f"(semana {semana_de(res.avance.fin_obra)})",
            "**Simulado**",
        ),
        _fila(
            "Riesgo de lo que falta",
            "Duraciones PERT por tipo de partida (interior, exterior, suministro, montaje)",
            "**Supuesto**",
        ),
        _fila(
            "Obras para validar", f"{res.validacion.n} obras simuladas con la misma red y otra suerte", "**Simulado**"
        ),
        _fila(
            "Multa, gastos generales, costos de acelerar y de renegociar",
            "De ×0 a ×2 según el supuesto",
            "**Escenario** (sensibilidad)",
        ),
    ]
    return "\n".join(filas)


def bloque_estado(res: Resultado) -> str:
    ind = res.indicadores
    filas = [
        f"Al corte (semana {res.corte}, {dia_semana(res, res.corte)}), en Bs de costo directo:",
        "",
        _fila("Indicador", "Valor", "Qué dice"),
        _fila("---", "---:", "---"),
        _fila("PV (valor planificado)", bs(ind.pv), f"lo que la línea base preveía hacer hasta la semana {res.corte}"),
        _fila(
            "EV (valor ganado)", bs(ind.ev), f"lo hecho, a precio de presupuesto: {pct(ind.avance_fisico)} de la obra"
        ),
        _fila("AC (costo real)", bs(ind.ac), "lo gastado"),
        _fila("CV = EV − AC", bs(ind.cv), "sobrecosto de lo hecho" if ind.cv < 0 else "ahorro en lo hecho"),
        _fila("SV = EV − PV", bs(ind.sv), "obra que falta hacer para estar al día" if ind.sv < 0 else "adelanto"),
        _fila("SPI = EV / PV", indice(ind.spi), "por cada Bs planificado se ganó eso"),
        _fila("CPI = EV / AC", indice(ind.cpi), "por cada Bs gastado se ganó eso"),
        _fila(
            "ES (earned schedule)",
            f"semana {decimal(ind.es, 1)}",
            f"lo hecho es lo que la línea base preveía para esa semana: {semanas(ind.atraso_es)} de atraso",
        ),
        _fila("SPI(t) = ES / AT", indice(ind.spi_t), "el SPI en tiempo: no vuelve a 1 al terminar"),
        _fila(
            "IEAC(t) = PD / SPI(t)",
            f"{decimal(ind.ieac_t, 1)} semanas",
            f"fin proyectado: semana {semana_de(ind.ieac_t)}, {dia_semana(res, semana_de(ind.ieac_t))}",
        ),
        "",
        "Las tres fórmulas de EAC (costo directo final estimado), con lo que falta gastar (ETC = EAC − AC) y la "
        "diferencia con el presupuesto (VAC = BAC − EAC):",
        "",
        _fila("Fórmula", "Supone que", "EAC", "ETC", "VAC"),
        _fila("---", "---", "---:", "---:", "---:"),
    ]
    for f in FORMULAS:
        marca = " (recomendada)" if f == res.formula else ""
        filas.append(
            _fila(
                f"**{NOMBRE_FORMULA[f]}**{marca}" if marca else NOMBRE_FORMULA[f],
                SUPUESTO_FORMULA[f],
                bs(ind.eac[f]),
                bs(ind.etc[f]),
                bs(ind.vac[f]),
            )
        )
    v = res.validacion
    filas += [
        "",
        f"**Cuál recomiendo y por qué: {NOMBRE_FORMULA[res.formula]}.** Es la de menor error en las {v.n} obras "
        f"simuladas de la validación, en los cortes de las semanas {lista([str(c) for c in v.cortes_eleccion])} "
        f"(error absoluto medio {pct(v.mape(res.formula, v.cortes_eleccion))}, contra "
        + ", ".join(
            f"{pct(v.mape(f, v.cortes_eleccion))} de la {NOMBRE_FORMULA[f].split(' =')[0]}"
            for f in FORMULAS
            if f != res.formula
        )
        + "). "
        + _por_que_formula(res),
    ]
    return "\n".join(filas)


def _por_que_formula(res: Resultado) -> str:
    v = res.validacion
    c = v.cortes_eleccion
    sesgos = {f: v.sesgo_costo(f, c) for f in FORMULAS}
    partes = []
    if res.formula == "cpi":
        partes.append(
            "En las obras simuladas el sobrecosto no es un accidente de las primeras partidas: sale del rendimiento "
            "de las cuadrillas, de la lluvia y de los precios, y sigue en lo que falta. La EAC 2 supone que no se "
            f"repite y se queda corta (sesgo {pct(sesgos['presupuesto'], signo=True)}); la EAC 3 cobra el atraso dos "
            f"veces, porque el atraso ya está en el CPI (sesgo {pct(sesgos['cpi_spi'], signo=True)}). La EAC 1 se "
            f"pasa un poco ({pct(sesgos['cpi'], signo=True)}): las primeras partidas, a la intemperie y con acero, "
            "tuvieron más sobrecosto que el promedio de lo que falta."
        )
        partes.append(_sobrecosto_del_caso(res))
    else:
        partes.append(
            f"Sesgos en esos cortes: EAC 1 {pct(sesgos['cpi'], signo=True)}, "
            f"EAC 2 {pct(sesgos['presupuesto'], signo=True)} "
            f"y EAC 3 {pct(sesgos['cpi_spi'], signo=True)}."
        )
    return " ".join(partes)


def _sobrecosto_del_caso(res: Resultado) -> str:
    """El sobrecosto de lo hecho y el de lo que faltaba, en la obra del caso simulada hasta el final."""
    ind, av, lb = res.indicadores, res.avance, res.linea_base
    hecho = 1 / ind.cpi - 1
    falta = (av.costo_final - ind.ac) / (ind.bac - ind.ev) - 1
    texto = (
        f"En la obra del caso, lo hecho va {pct(hecho)} por encima del presupuesto y lo que faltaba terminó "
        f"{pct(falta, signo=falta < 0)} {'por encima' if falta >= 0 else 'por debajo'}"
    )
    regla_mejor = abs(lb.costo_regla / av.costo_final - 1) < abs(res.eac / av.costo_final - 1)
    if 0 <= falta < hecho and regla_mejor:
        return texto + (
            ": el sobrecosto siguió, pero menos que en lo hecho, y por eso en esta obra acierta mejor la regla (ver "
            "«Referencia sin valor ganado»)."
        )
    return texto + "."


def bloque_decisiones(res: Resultado) -> str:
    dec, valor = res.decisiones, res.valor
    filas = [
        f"Lo que cuesta el tiempo: una semana más de obra cuesta {bs(valor.gastos_generales)} de gastos generales y, "
        f"después de la semana {valor.contractual}, {bs(valor.multa)} más de multa: "
        f"{bs(valor.gastos_generales + valor.multa)} "
        "por semana de atraso.",
        "",
    ]
    for titulo, curva, desde in (
        ("Acelerar sin renegociar", dec.curva_acelerar, dec.plan("nada")),
        ("Acelerar después de renegociar", dec.curva_combinar, dec.plan("renegociar")),
    ):
        if curva is dec.curva_combinar and not dec.plan("renegociar").disponible:
            continue
        filas += [
            f"**{titulo}** (desde la semana {decimal(desde.fin, 1)}; se puede ganar hasta {semanas(curva.maximo)}):",
            "",
            _fila(
                "Tramo",
                "Se acelera",
                "Costo por semana ganada",
                "Semanas ganadas",
                "Costo acumulado",
                "Fin",
                "¿Cambia la ruta crítica?",
            ),
            _fila("---:", "---", "---:", "---:", "---:", "---:", ":-:"),
        ]
        for k, paso in enumerate(curva.pasos[1:], start=1):
            filas.append(
                _fila(
                    str(k),
                    lista([nombre(res, i) for i in paso.partidas]),
                    bs(paso.marginal),
                    decimal(paso.semanas, 2),
                    bs(paso.costo),
                    f"semana {decimal(paso.fin, 2)}",
                    "sí" if paso.cambia_ruta else "no",
                )
            )
        filas.append("")
    reco = dec.recomendada
    filas.append("**Qué partidas cambian con cada decisión** (lo que le falta a cada una, en semanas de calendario):")
    filas += [
        "",
        _fila("Decisión", "Partida", "Antes", "Después", "Costo"),
        _fila("---", "---", "---:", "---:", "---:"),
    ]
    for plan in dec.planes:
        for c in plan.cambios:
            filas.append(
                _fila(
                    f"**{plan.nombre}**" if plan.id == reco.id else plan.nombre,
                    nombre(res, c.id),
                    decimal(c.antes, 2),
                    decimal(c.despues, 2),
                    bs(c.costo),
                )
            )
    return "\n".join(filas)


def bloque_riesgo(res: Resultado) -> str:
    rg, rp = res.riesgo, res.replan
    reco = res.decisiones.recomendada.id
    filas = [
        _fila("Decisión", "A tiempo (semana ≤ " + str(res.contractual) + ")", "P10", "Mediana", "P80", "P90"),
        _fila("---", "---:", "---:", "---:", "---:", "---:"),
    ]
    for plan in res.decisiones.planes:
        if not plan.disponible:
            continue
        c = rg.por_plan[plan.id]
        filas.append(
            _fila(
                f"**{plan.nombre}**" if plan.id == reco else plan.nombre,
                pct(c.p_a_tiempo(res.contractual)),
                *[f"semana {semana_de(c.percentil(q))}" for q in (0.1, 0.5, 0.8, 0.9)],
            )
        )
    nada, rec = rg.por_plan["nada"].criticidad, rg.por_plan[reco].criticidad
    orden = sorted(range(len(rp.pendiente)), key=lambda k: (-max(nada[k], rec[k]), rp.pendiente.ids[k]))
    filas += [
        "",
        f"**Índice de criticidad** (% de las corridas en que la partida es crítica), sin decidir y con "
        f"«{NOMBRE[reco].lower()}»; solo las que lo son en al menos el 1 % de las corridas:",
        "",
        _fila("Partida", "Sin decidir", NOMBRE[reco]),
        _fila("---", "---:", "---:"),
    ]
    for k in orden:
        if max(nada[k], rec[k]) < 0.01:
            continue
        filas.append(_fila(nombre(res, rp.pendiente.ids[k]), pct(nada[k], 0), pct(rec[k], 0)))
    filas += [
        "",
        f"La obra simulada, sin decidir nada, termina en la semana {semana_de(res.avance.fin_obra)}: el percentil "
        f"{decimal(res.percentil_real * 100, 0)} del Monte Carlo de esa misma opción. "
        + (
            f"{_ascensor_a_tiempo(res)} anduvo mejor que la mediana del riesgo. Es una "
            f"sola obra: en las {res.validacion.n} de la validación, la fecha real queda por debajo de la mediana del "
            f"Monte Carlo en el {pct(res.validacion.cobertura(0.5), 0)} de los casos (ver «Validación»)."
            if res.percentil_real < 0.3
            else "Cae dentro de lo esperable."
        ),
    ]
    return "\n".join(filas)


def _ascensor_a_tiempo(res: Resultado) -> str:
    """«El ascensor llegó en la fecha corregida y lo que siguió» o «Lo que siguió al corte», según la obra."""
    actividad = res.params.decision.renegociar_actividad
    k = res.red.indice[actividad]
    pendiente = actividad in res.replan.pendiente.indice
    if pendiente and abs(float(res.avance.fin[k]) - entrega_conocida(res.avance, res.corte, k)) < 0.05:
        return "El ascensor llegó en la fecha corregida y lo que siguió"
    return "Lo que siguió al corte"


def bloque_linea_base(res: Resultado) -> str:
    lb, ind, av = res.linea_base, res.indicadores, res.avance
    vo, vr = res.validacion_obra, res.validacion

    def error(x: float, real: float) -> float:
        return x / real - 1

    filas = [
        f"Las dos reglas: **«{REGLA_COSTO}»** para el costo y **«{REGLA_FECHA}»** para la fecha.",
        "",
        _fila(
            "",
            "Regla de la obra",
            f"Valor ganado ({FORMULA_CORTA[res.formula]} y earned schedule)",
            "Lo que pasó (obra simulada)",
        ),
        _fila("---", "---:", "---:", "---:"),
        _fila("Costo directo final", bs(lb.costo_regla), bs(res.eac), bs(av.costo_final)),
        _fila(
            "Error del costo",
            pct(error(lb.costo_regla, av.costo_final), signo=True),
            pct(error(res.eac, av.costo_final), signo=True),
            "",
        ),
        _fila(
            "Fin de la obra",
            f"semana {semana_de(lb.fecha_regla)}",
            f"semana {semana_de(ind.ieac_t)}",
            f"semana {semana_de(av.fin_obra)}",
        ),
        _fila(
            "Error de la fecha",
            f"{decimal(lb.fecha_regla - av.fin_obra, 1)} semanas",
            f"{decimal(ind.ieac_t - av.fin_obra, 1)} semanas",
            "",
        ),
        "",
        f"La regla del costo, «presupuesto más los sobrecostos de hoy», con el sobrecosto medido contra lo ejecutado "
        f"({bs(lb.sobrecosto_hoy)}), es **la EAC 2** con otro nombre: supone que lo que falta cuesta lo presupuestado. "
        "Si el sobrecosto se mide contra lo que el flujo de caja preveía gastar a la fecha "
        f"({bs(lb.desvio_contra_flujo)}), "
        f"la obra parece {'ahorrar' if lb.desvio_contra_flujo < 0 else 'gastar de más'}: gastó menos de lo previsto "
        f"porque hizo menos de lo previsto, y el costo final saldría {bs(lb.costo_sin_valor_ganado)}, un "
        f"{pct(error(lb.costo_sin_valor_ganado, av.costo_final), signo=True)} contra lo que de verdad cuesta.",
        "",
        f"**Cuál acierta mejor y por qué.** {_quien_acierta(res)} Una obra es un solo caso: en las {vr.n} obras de "
        "la validación, la EAC recomendada se equivoca menos que la regla en el "
        f"{pct(vr.gana(res.formula, 'presupuesto', vr.cortes_eleccion), 0)} de los casos (cortes de las semanas "
        f"{lista([str(c) for c in vr.cortes_eleccion])}), y earned schedule menos que la proyección lineal en el "
        f"{pct(vr.gana('es', 'lineal', vr.cortes_eleccion, fecha=True), 0)}. En promedio, la regla del costo se queda "
        "corta porque el sobrecosto de hoy se repite en lo que falta; la de la fecha exagera el atraso porque la "
        "curva S arranca lenta: en la primera mitad de la obra, el avance físico va por detrás del tiempo"
        + (
            f" (en la semana {vo.pronosticos[0].corte} pronosticaba la semana "
            f"{semana_de(vo.pronosticos[0].fecha['lineal'])})."
            if vo.pronosticos
            else "."
        ),
    ]
    return "\n".join(filas)


def bloque_validacion(res: Resultado) -> str:
    vo, vr = res.validacion_obra, res.validacion
    cortes_obra = [p for p in vo.pronosticos if p.corte % 10 == 0 or p.corte == res.corte]
    filas = [
        f"**La obra del caso**, simulada hasta el final: costo directo real {bs(vo.costo_real)} y fin en la semana "
        f"{semana_de(vo.fin_real)} ({decimal(vo.fin_real, 1)}). Error de cada pronóstico hecho en cada corte:",
        "",
        _fila("Corte", "Avance", "EAC 1", "EAC 2 (regla)", "EAC 3", "Earned schedule", "CPM", "Lineal (regla)"),
        _fila("---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:"),
    ]
    for p in cortes_obra:
        filas.append(
            _fila(
                f"semana {p.corte}",
                pct(p.avance, 0),
                *[pct(p.costo[m] / vo.costo_real - 1, signo=True) for m in FORMULAS],
                *[f"{decimal(p.fecha[m] - vo.fin_real, 1)} sem" for m in METODOS_FECHA],
            )
        )
    filas += [
        "",
        f"**{vr.n} obras simuladas** con la misma red y las mismas reglas, y otra suerte (lluvia, rendimiento, "
        f"precios, el atraso del ascensor y las esperas de suministro). Error absoluto medio y, entre paréntesis, "
        "el sesgo (positivo: el pronóstico se pasa):",
        "",
        _fila("Pronóstico", *[f"Semana {c}" for c in vr.cortes]),
        _fila("---", *["---:"] * len(vr.cortes)),
    ]
    for m in METODOS_COSTO:
        filas.append(
            _fila(
                NOMBRE_METODO[m] + (" ← recomendada" if m == res.formula else ""),
                *[f"{pct(vr.mape(m, (c,)))} ({pct(vr.sesgo_costo(m, (c,)), signo=True)})" for c in vr.cortes],
            )
        )
    for m in METODOS_FECHA:
        filas.append(
            _fila(
                NOMBRE_METODO[m] + (" ← la mejor en la fecha" if m == vr.fecha_elegida else ""),
                *[f"{decimal(vr.mae(m, (c,)), 1)} sem ({decimal(vr.sesgo_fecha(m, (c,)), 1)})" for c in vr.cortes],
            )
        )
    filas += [
        "",
        f"**Fecha.** Earned schedule acierta mejor en la mitad de la obra (error medio "
        f"{decimal(vr.mae('es', vr.cortes_eleccion), 1)} semanas en las semanas "
        f"{lista([str(c) for c in vr.cortes_eleccion])}, "
        f"contra {decimal(vr.mae('cpm', vr.cortes_eleccion), 1)} de la replanificación CPM). La CPM se queda corta "
        f"(sesgo {decimal(vr.sesgo_fecha('cpm', (vr.corte_cercano(res.corte),)), 1)} semanas en la semana "
        f"{vr.corte_cercano(res.corte)}): "
        "replanifica lo que "
        "falta con las duraciones de la línea base y no ve los atrasos que todavía no pasaron; earned schedule "
        "extrapola el ritmo de toda la obra. Hacia el final, cuando queda poco por pasar, la CPM es la mejor. Por eso "
        "la fecha del caso se informa con las dos, y las decisiones se evalúan con la CPM (es la que sabe qué "
        "partida mueve qué) más el Monte Carlo, que le agrega lo que no ve.",
        "",
        f"**¿Está calibrado el Monte Carlo?** En la semana {vr.corte_riesgo}, la fecha real de cada obra quedó por "
        f"debajo de su mediana en el {pct(vr.cobertura(0.5), 0)} de las obras (lo ideal: 50 %) y por debajo de su "
        f"P80 en el {pct(vr.cobertura(0.8), 0)} (lo ideal: 80 %). "
        + (
            "El centro está bien; las colas son angostas, porque el Monte Carlo trata a cada partida como "
            "independiente y en la obra simulada hay un rendimiento común a todas (ver «Límites»)."
            if vr.cobertura(0.8) < 0.75 and abs(vr.cobertura(0.5) - 0.5) < 0.08
            else "Está razonablemente calibrado."
        ),
    ]
    return "\n".join(filas)


def _ganador(res: Resultado, e: Escenario) -> str:
    return NOMBRE[e.ganador]


def bloque_sensibilidad(res: Resultado) -> str:
    sens = res.sensibilidad
    reco = NOMBRE[sens.recomendada]
    cambios = sens.cambios
    empates = [e for e in sens.escenarios if e.empata]
    resumen = (
        f"Moviendo un supuesto a la vez y eligiendo por costo final esperado, «{reco.lower()}» gana **en "
        f"{len(sens.escenarios) - cambios} de los {len(sens.escenarios)} escenarios**"
    )
    if empates:
        resumen += (
            f"; en {'otro' if len(empates) == 1 else f'otros {len(empates)}'} ("
            + "; ".join(f"{NOMBRE_FACTOR[e.factor].lower()}: {_valor_escenario(e)}" for e in empates)
            + ") deja de convenir acelerar y queda en «"
            + "», «".join(sorted({NOMBRE[e.ganador].lower() for e in empates}))
            + "», que cuesta lo mismo (ventaja de Bs 0)"
        )
    filas = [
        resumen + ". Costos finales esperados, en Bs:",
        "",
        _fila(
            "Supuesto",
            "Valor",
            "Gana",
            "¿Cambia?",
            "Ventaja de la recomendada",
            *[NOMBRE[p] for p in ("nada", "acelerar", "renegociar", "combinar")],
        ),
        _fila("---", "---:", "---", ":-:", "---:", "---:", "---:", "---:", "---:"),
    ]
    for e in sens.escenarios:
        filas.append(
            _fila(
                NOMBRE_FACTOR[e.factor],
                _valor_escenario(e) + (" (caso base)" if math.isclose(e.multiplicador, 1.0) else ""),
                _ganador(res, e),
                "**sí**, deja de acelerar" if e.empata else "**sí**" if e.cambia else "no",
                bs(e.ventaja),
                *[bs(e.totales[p]) if p in e.totales else "—" for p in ("nada", "acelerar", "renegociar", "combinar")],
            )
        )
    filas += [
        "",
        f"**Quiebres:** con qué valor otra opción pasa a costar menos que «{reco.lower()}», o deja de convenir "
        "acelerar (buscados entre "
        f"×{decimal(sens.rango[0], 1)} y ×{decimal(sens.rango[1], 1)} del caso base; las semanas de la "
        "renegociación, hasta el doble).",
        "",
        _fila("Supuesto", "Hacia", "Quiebre", "Pasa a ganar"),
        _fila("---", "---", "---:", "---"),
    ]
    for factor in FACTORES:
        for q in [q for q in sens.quiebres if q.factor == factor]:
            if q.en_rango and q.valor is not None:
                if factor == "semanas_renegociacion":
                    valor = semanas(q.valor)
                elif factor == "costo_acelerar":
                    valor = f"×{decimal(q.valor, 2)}"
                else:
                    valor = f"{bs(q.valor)} (×{decimal(q.multiplicador or 0.0, 2)})"
                filas.append(_fila(NOMBRE_FACTOR[factor], q.lado, valor, nombre_rival(sens.recomendada, q.rival)))
            else:
                filas.append(_fila(NOMBRE_FACTOR[factor], q.lado, "sin quiebre en un rango razonable", "—"))
    cercano = _quiebre_cercano(res)
    if cercano is not None:
        filas += ["", f"**El quiebre más cercano:** {texto_quiebre(res, cercano)}."]
    filas += tabla_plan_fijo(res)
    return "\n".join(filas)


def bloque_ingles(res: Resultado) -> str:
    dec, ind = res.decisiones, res.indicadores
    reco, nada = dec.recomendada, dec.plan("nada")
    e_reco, e_nada = dec.esperado(reco), dec.esperado(nada)
    nombres_en = {
        "nada": "doing nothing",
        "acelerar": "crashing critical activities",
        "renegociar": "renegotiating the lift delivery",
        "combinar": "renegotiating the lift delivery and crashing the finishing works",
    }
    estado = (
        f"**In English.** A project-control case for an 8-storey apartment building in Santa Cruz de la Sierra, "
        f"Bolivia. Progress, costs and delays are simulated (seed {res.params.semilla}); prices, deadlines and "
        f"penalties are named assumptions; amounts in bolivianos (Bs). At week {res.corte} "
        f"({fecha_en(sabado(res.params.inicio, res.corte))}) the building is {ind.atraso_es:.1f} weeks late and over "
        f"budget (SPI {ind.spi:.2f}, CPI {ind.cpi:.2f}); doing nothing, it costs {millones_en(res.eac)} in direct cost "
        f"and finishes in week {nada.semana_fin}, {nada.semana_fin - res.contractual} weeks past the contract date."
    )
    if reco.id == "nada":
        return estado + " **Decision: do nothing**: neither option pays for itself."
    v, b, fijo = res.verificacion, res.brecha, res.sensibilidad.plan_fijo
    a = b.simulado
    c, s = res.riesgo.por_plan[reco.id], v.planes[reco.id]
    p_mc, p_sim = c.p_a_tiempo(res.contractual), s.p_a_tiempo(res.contractual)
    veredicto = (
        f"is the cheapest of the four options in {v.frecuencia_mejor() * 100:.0f} % of them"
        if v.gana
        else f"is beaten by {NOMBRE[v.mejor].lower()}"
    )
    return (
        f"{estado} **Decision: {nombres_en[reco.id]}**, for {bs_en(reco.costo_extra)}. Applied to the simulated "
        f"project in {v.futuros} alternative futures, it saves **{bs_en(a.media)}** against doing nothing (95 % CI "
        f"{bs_en(a.intervalo[0])} to {bs_en(a.intervalo[1])}) and {veredicto}. The {res.riesgo.corridas:,}-run PERT "
        f"Monte Carlo that chose it promised {bs_en(e_nada.total - e_reco.total)}, {abs(b.exceso) * 100:.0f} % "
        f"{'more' if b.exceso >= 0 else 'less'} and {'inside' if b.dentro else 'outside'} that interval. "
        + ("It does not secure the contract date: the" if max(p_mc, p_sim) < 0.5 else "The")
        + f" chance of meeting it is {p_mc * 100:.0f} % by the Monte Carlo and {p_sim * 100:.0f} % simulated."
        + (
            f" It depends on the supplier: once paid, the plan costs more than doing nothing if the lift arrives less "
            f"than {fijo.quiebre:.1f} weeks early instead of the {fijo.negociadas:.0f} agreed."
            if fijo is not None and fijo.quiebre is not None
            else ""
        )
    )


def bloques(res: Resultado) -> dict[str, str]:
    """Contenido de cada bloque del README, por nombre (el principal es ""), en el orden de ``BLOQUES``."""
    contenido = {
        "": bloque_recomendacion(res),
        "titular": bloque_titular(res),
        "ingles": bloque_ingles(res),
        "datos": bloque_datos(res),
        "estado": bloque_estado(res),
        "decisiones": bloque_decisiones(res),
        "riesgo": bloque_riesgo(res),
        "linea-base": bloque_linea_base(res),
        "validacion": bloque_validacion(res),
        "sensibilidad": bloque_sensibilidad(res),
        "verificacion": galeria.bloque_verificacion(res),
        "frontera": galeria.bloque_frontera(res),
        "aprende": galeria.bloque_aprende(res),
        "limites": galeria.bloque_limites(res),
    }
    return {nombre: contenido[nombre] for nombre in BLOQUES}


def marcas(nombre: str) -> tuple[str, str]:
    """Marcas de un bloque del README: ``<!-- cifras:inicio -->`` o ``<!-- cifras-datos:inicio -->``."""
    if not nombre:
        return MARCA_INICIO, MARCA_FIN
    return f"<!-- cifras-{nombre}:inicio -->", f"<!-- cifras-{nombre}:fin -->"


TITULOS_FIGURAS = {
    "gantt.png": "Gantt: línea base, real y proyectado, con la ruta crítica",
    "curva_s.png": "Curva S: PV, EV y AC hasta el corte, y la proyección",
    "decisiones.png": "Costo de adelantar cada semana y costo final esperado de cada opción",
    "montecarlo.png": "Monte Carlo: semana de fin sin decidir y con la decisión recomendada",
    "criticidad.png": "Índice de criticidad de lo que falta",
    "validacion.png": "Validación: error de cada pronóstico contra la obra simulada hasta el final",
    "sensibilidad.png": "Sensibilidad de la decisión recomendada",
    **galeria.TITULOS,
}


def reporte_md(res: Resultado, figuras: list[Path], raiz_figuras: str) -> str:
    contenido = bloques(res)
    lineas = [
        "# Reporte de la obra",
        "",
        f"> {AVISO}",
        "",
        "Generado por `python -m obra report`. Se regenera igual con `make reproducir`.",
        "",
        contenido["titular"],
        "",
        "## Recomendación",
        "",
        contenido[""],
        "",
        "## Datos: qué es real, qué es supuesto y qué es simulado",
        "",
        contenido["datos"],
        "",
        "## Cómo va contra la línea base",
        "",
        contenido["estado"],
        "",
        "## Las decisiones",
        "",
        contenido["decisiones"],
        "",
        "## Riesgo",
        "",
        contenido["riesgo"],
        "",
        "## Referencia sin valor ganado: las reglas de la obra",
        "",
        contenido["linea-base"],
        "",
        "## Validación",
        "",
        contenido["validacion"],
        "",
        "## Sensibilidad",
        "",
        contenido["sensibilidad"],
        "",
        "## La decisión, simulada",
        "",
        contenido["verificacion"],
        "",
        "## Frontera costo-plazo y riesgo por partida",
        "",
        contenido["frontera"],
        "",
        "## Pronóstico que aprende",
        "",
        contenido["aprende"],
        "",
        "## Límites medidos: el ahorro del Monte Carlo y lo pendiente escalado",
        "",
        contenido["limites"],
        "",
        "## Figuras",
        "",
    ]
    for ruta in figuras:
        lineas += [f"![{TITULOS_FIGURAS[ruta.name]}]({raiz_figuras}/{ruta.name})", ""]
    return "\n".join(lineas)


def actualizar_readme(ruta: Path, res: Resultado) -> bool:
    """Reemplaza los bloques de cifras del README. Devuelve False si no encuentra el principal.

    Cada bloque va entre sus marcas (:func:`marcas`); los que no están en el README se saltean.
    """
    if not ruta.exists():
        return False
    texto = ruta.read_text(encoding="utf-8")
    nuevo = texto
    encontrado = False
    for nombre_bloque, contenido in bloques(res).items():
        inicio_m, fin_m = marcas(nombre_bloque)
        inicio, fin = nuevo.find(inicio_m), nuevo.find(fin_m)
        if inicio < 0 or fin < inicio:
            continue
        encontrado = encontrado or nombre_bloque == ""
        nuevo = nuevo[: inicio + len(inicio_m)] + "\n" + contenido + "\n" + nuevo[fin:]
    if not encontrado:
        return False
    if nuevo != texto:
        ruta.write_text(nuevo, encoding="utf-8", newline="\n")
    return True
