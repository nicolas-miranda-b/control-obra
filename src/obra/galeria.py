"""Figuras y bloques del README de los métodos nuevos, y el contraste entre el Monte Carlo y la simulación.

* ``frontera.png``: la frontera costo-plazo, con lo que cuesta cada semana esperada que se gana;
* ``verificacion.png``: el ahorro de cada punto de las curvas de aceleración, según el Monte Carlo
  y simulando la obra con la decisión aplicada;
* ``cascada.png``: de dónde sale el ahorro esperado de la recomendada;
* ``abanico.png``: el pronóstico de fin que aprende, corte por corte, con su banda, y su error
  fuera de muestra contra earned schedule y la CPM;
* ``riesgo_partidas.png``: índice de criticidad y de sensibilidad de cada partida pendiente.
"""

from __future__ import annotations

import itertools
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MultipleLocator

from obra.brecha import Brecha
from obra.decisiones import NOMBRE, Plan
from obra.estilo import (
    AQUA,
    AZUL,
    EJE,
    GRILLA,
    NARANJA,
    SUPERFICIE,
    TINTA,
    TINTA_2,
    ejes_limpios,
    fila,
    guardar,
    lista,
    nombre,
    titulos,
)
from obra.formato import bs, decimal, miles, pct, semana_de, semanas
from obra.frontera import PuntoFrontera
from obra.pipeline import Resultado
from obra.validacion import APRENDE_COSTO, APRENDE_FECHA
from obra.valor_ganado import NOMBRE_FORMULA
from obra.verificacion import Diferencia, diferencia

FIGURAS = ("frontera.png", "verificacion.png", "cascada.png", "abanico.png", "riesgo_partidas.png")
TITULOS = {
    "frontera.png": "Frontera costo-plazo: cuánto cuesta cada semana esperada que se gana",
    "verificacion.png": "La decisión comprobada simulando la obra en otros futuros",
    "cascada.png": "De dónde sale el ahorro esperado de la decisión recomendada",
    "abanico.png": "El pronóstico de fin que aprende del avance, con su banda, contra earned schedule y la CPM",
    "riesgo_partidas.png": "Riesgo por partida: índice de criticidad y de sensibilidad",
}
MARCADOR = {"acelerar": "^", "combinar": "s"}
COLOR_CURVA = {"acelerar": AQUA, "combinar": NARANJA}
NOMBRE_CURVA = {"acelerar": "Acelerar sin renegociar", "combinar": "Renegociar y acelerar"}
METODOS_FECHA_NUEVOS = ("es", "cpm", APRENDE_FECHA)
NOMBRE_CORTO = {
    **NOMBRE_FORMULA,
    "es": "Earned schedule",
    "cpm": "Replanificación CPM",
    APRENDE_FECHA: "CPM que aprende el rendimiento",
    APRENDE_COSTO: "EAC por grupo de insumos",
}


def _miles_bs(v: float) -> str:
    return f"Bs {miles(v / 1e3)} mil"


# --------------------------------------------------------------------------- #
# Cifras que comparten las figuras, el README y el JSON
# --------------------------------------------------------------------------- #


def eficientes(res: Resultado) -> list[PuntoFrontera]:
    """Los puntos eficientes de la frontera, del más barato al más caro."""
    return sorted((p for p in res.frontera if p.eficiente), key=lambda p: p.costo_decision)


def tramos_frontera(res: Resultado) -> tuple[float | None, float | None]:
    """El mayor costo por semana hasta la recomendada (incluida) y el del tramo siguiente."""
    puntos = eficientes(res)
    reco = next((i for i, p in enumerate(puntos) if p.recomendado), None)
    if reco is None:
        return None, None
    hasta = [p.costo_semana for p in puntos[: reco + 1] if p.costo_semana is not None]
    siguiente = puntos[reco + 1].costo_semana if reco + 1 < len(puntos) else None
    return (max(hasta) if hasta else None), siguiente


def ahorro_simulado(res: Resultado, curva: str, i: int) -> Diferencia:
    v = res.verificacion
    return diferencia(v.planes["nada"].costo, v.curvas[curva][i].costo)


def ahorro_montecarlo(res: Resultado, curva: str, i: int) -> float:
    nada = res.curvas_riesgo["acelerar"].puntos[0].costo_esperado
    return nada - res.curvas_riesgo[curva].puntos[i].costo_esperado


def contra_simulado(b: Brecha) -> str:
    """ "un 9 % más, fuera de ese intervalo": el ahorro del Monte Carlo frente al simulado y su intervalo."""
    lado = "más" if b.exceso >= 0 else "menos"
    return f"un {pct(abs(b.exceso), 0)} {lado}, {'dentro' if b.dentro else 'fuera'} de ese intervalo"


def acelera(res: Resultado, plan: Plan) -> str:
    """ "contrapisos y carpetas (A19) 1,9 semanas": lo que acelera un plan."""
    return lista([f"{nombre(res, c.id)} {semanas(c.antes - c.despues)}" for c in plan.cambios if c.como == "acelerar"])


def cascada(res: Resultado) -> list[tuple[str, float]]:
    """Del costo final esperado de no hacer nada al de la recomendada, paso por paso (Bs)."""
    dec = res.decisiones
    reco, nada = dec.recomendada, dec.plan("nada")
    e_reco, e_nada = dec.esperado(reco), dec.esperado(nada)
    return [
        ("gastos_generales", e_reco.gastos_generales - e_nada.gastos_generales),
        ("multa", e_reco.multa - e_nada.multa),
        ("renegociar", reco.costo_renegociar),
        ("acelerar", reco.costo_acelerar),
    ]


NOMBRE_PASO = {
    "gastos_generales": "Gastos generales\nesperados",
    "multa": "Multa\nesperada",
    "renegociar": "Renegociar\nel ascensor",
    "acelerar": "Acelerar",
}


def banda(res: Resultado, corte: int, fin: float, costo: float) -> tuple[tuple[float, ...], tuple[float, ...]]:
    return res.ajuste.banda_fecha(corte, fin), res.ajuste.banda_costo(corte, costo)


def filas_riesgo(res: Resultado, umbral: float = 0.01, umbral_sens: float = 0.05) -> list[int]:
    """Las pendientes que pesan en el riesgo, ordenadas por su sensibilidad con la recomendada."""
    reco = res.decisiones.recomendada.id
    crit_n, crit_r = res.riesgo.por_plan["nada"].criticidad, res.riesgo.por_plan[reco].criticidad
    sens_n, sens_r = res.sensibilidad_partidas["nada"], res.sensibilidad_partidas[reco]
    filas = [
        k
        for k in range(len(res.replan.pendiente))
        if max(crit_n[k], crit_r[k]) >= umbral or max(abs(sens_n[k]), abs(sens_r[k])) >= umbral_sens
    ]
    return sorted(filas, key=lambda k: (-round(float(sens_r[k]), 6), -round(float(sens_n[k]), 6), k))


# --------------------------------------------------------------------------- #
# Figuras
# --------------------------------------------------------------------------- #


def figura_frontera(res: Resultado, ruta: Path) -> None:
    figura, eje = plt.subplots(figsize=(10.5, 5.4), dpi=150)
    figura.subplots_adjust(left=0.09, right=0.97, top=0.76, bottom=0.14)
    puntos = res.frontera
    linea = eficientes(res)
    eje.plot(
        [p.semanas for p in linea], [p.costo_decision / 1e3 for p in linea], color=TINTA_2, linewidth=1.2, zorder=1
    )
    for curva in ("acelerar", "combinar"):
        sub = [p for p in puntos if p.curva == curva]
        if not sub:
            continue
        for p in sub:
            eje.plot(
                p.semanas,
                p.costo_decision / 1e3,
                marker=MARCADOR[curva],
                markersize=8,
                color=COLOR_CURVA[curva],
                markerfacecolor=COLOR_CURVA[curva] if p.eficiente else SUPERFICIE,
                markeredgecolor=COLOR_CURVA[curva] if not p.eficiente else SUPERFICIE,
                markeredgewidth=1.2,
                linestyle="none",
                zorder=3,
            )
    for a, b in itertools.pairwise(linea):
        if b.costo_semana is None or a.semanas - b.semanas < 0.35:
            continue
        eje.text(
            (a.semanas + b.semanas) / 2 + 0.08,
            (a.costo_decision + b.costo_decision) / 2e3,
            miles(b.costo_semana / 1e3),
            fontsize=6.8,
            color=TINTA_2,
            ha="left",
            va="center",
        )
    reco = next((p for p in puntos if p.recomendado), None)
    if reco is not None:
        eje.plot(
            reco.semanas,
            reco.costo_decision / 1e3,
            marker="o",
            markersize=17,
            markerfacecolor="none",
            markeredgecolor=TINTA,
            markeredgewidth=1.3,
            zorder=4,
        )
        eje.annotate(
            f"Recomendada: {_miles_bs(reco.costo_decision)}\nsemana esperada {decimal(reco.semanas, 1)}, "
            f"a tiempo en el {pct(reco.p_a_tiempo, 0)}",
            xy=(reco.semanas, reco.costo_decision / 1e3),
            xytext=(reco.semanas + 1.6, reco.costo_decision / 1e3 + 95),
            fontsize=8,
            color=TINTA,
            arrowprops={"arrowstyle": "-", "color": TINTA_2, "linewidth": 0.8},
        )
    nada = next(p for p in puntos if p.curva == "acelerar" and p.costo_decision == 0)
    eje.annotate(
        "No hacer nada",
        xy=(nada.semanas, 0),
        xytext=(nada.semanas - 0.2, 40),
        fontsize=8,
        color=TINTA,
        ha="right",
        arrowprops={"arrowstyle": "-", "color": TINTA_2, "linewidth": 0.8},
    )
    eje.axvline(res.contractual, color=TINTA, linewidth=1.0, linestyle=(0, (1, 1.5)))
    tope_y = max(p.costo_decision for p in puntos) / 1e3 * 1.12
    eje.text(
        res.contractual + 0.08,
        tope_y * 0.97,
        f"contrato:\nsemana {res.contractual}",
        fontsize=7.8,
        color=TINTA,
        va="top",
        ha="right",
    )
    eje.set_ylim(-15, tope_y)
    eje.set_xlim(min(min(p.semanas for p in puntos), res.contractual) - 0.6, max(p.semanas for p in puntos) + 0.6)
    eje.invert_xaxis()
    eje.xaxis.set_major_locator(MultipleLocator(1))
    eje.set_xlabel("Semana de fin esperada (media del Monte Carlo); a la derecha, antes")
    eje.set_ylabel("Costo de la decisión (miles de Bs)")
    eje.yaxis.set_major_formatter(FuncFormatter(lambda v, _: miles(v)))
    eje.grid(color=GRILLA, linewidth=0.6)
    eje.set_axisbelow(True)
    ejes_limpios(eje)
    hasta, siguiente = tramos_frontera(res)
    valor = res.valor.gastos_generales + res.valor.multa
    if hasta is not None and siguiente is not None:
        titulo = (
            f"Hasta la recomendada, cada semana esperada cuesta como mucho {_miles_bs(hasta)}; "
            f"la siguiente, {_miles_bs(siguiente)}"
        )
    else:
        titulo = "La frontera costo-plazo de lo que falta"
    titulos(
        figura,
        titulo,
        f"Una semana de atraso vale {bs(valor)} (gastos generales y multa). Llenos: decisiones eficientes (ninguna "
        "otra termina antes por lo mismo o menos); vacíos: dominadas. Rótulos: miles de Bs por semana esperada ganada.",
    )
    leyenda = [
        Line2D([], [], marker=MARCADOR[c], color=COLOR_CURVA[c], linestyle="none", markersize=7, label=NOMBRE_CURVA[c])
        for c in ("acelerar", "combinar")
    ] + [Line2D([], [], color=TINTA_2, linewidth=1.2, label="Frontera eficiente")]
    figura.legend(handles=leyenda, loc="upper left", bbox_to_anchor=(0.025, 0.845), ncol=3, frameon=False, fontsize=8)
    guardar(figura, ruta)


def figura_verificacion(res: Resultado, ruta: Path) -> None:
    v = res.verificacion
    curvas = [c for c in ("acelerar", "combinar") if c in v.curvas]
    figura, ejes = plt.subplots(1, len(curvas), figsize=(10.5, 4.9), dpi=150, sharey=True, squeeze=False)
    figura.subplots_adjust(left=0.09, right=0.98, top=0.7, bottom=0.15, wspace=0.08)
    reco = res.decisiones.recomendada.id
    for eje, curva in zip(ejes[0], curvas, strict=True):
        sims = v.curvas[curva]
        x = np.array([s.costo_decision for s in sims]) / 1e3
        mc = np.array([ahorro_montecarlo(res, curva, i) for i in range(len(sims))]) / 1e3
        dif = [ahorro_simulado(res, curva, i) for i in range(len(sims))]
        sim = np.array([d.media for d in dif]) / 1e3
        err = np.array([1.96 * d.error for d in dif]) / 1e3
        eje.plot(
            x,
            mc,
            color=AZUL,
            marker="o",
            linewidth=1.8,
            markersize=6,
            markeredgecolor=SUPERFICIE,
            label="Monte Carlo PERT (con el que se decide)",
        )
        eje.errorbar(
            x,
            sim,
            yerr=err,
            color=NARANJA,
            marker="s",
            linewidth=1.8,
            markersize=6,
            markeredgecolor=SUPERFICIE,
            capsize=2.5,
            label=f"Obra simulada en {miles(v.futuros)} futuros (± IC 95 %)",
        )
        curva_reco = "acelerar" if reco in ("nada", "acelerar") else "combinar"
        elegido = v.planes[reco] if curva == curva_reco else None
        if elegido is not None:
            eje.axvline(elegido.costo_decision / 1e3, color=TINTA, linewidth=1.0, linestyle=(0, (1, 1.5)))
            eje.text(
                elegido.costo_decision / 1e3 + 4,
                float(np.min(np.r_[mc, sim])) - 25,
                "recomendada",
                fontsize=7.8,
                color=TINTA,
            )
        mejor = v.optimo(curva)
        eje.plot(
            mejor.costo_decision / 1e3,
            diferencia(v.planes["nada"].costo, mejor.costo).media / 1e3,
            marker="*",
            markersize=13,
            color=NARANJA,
            markeredgecolor=TINTA,
            markeredgewidth=0.6,
            linestyle="none",
            zorder=5,
        )
        eje.axhline(0, color=TINTA, linewidth=0.9)
        eje.set_title(NOMBRE_CURVA[curva], fontsize=9.5, loc="left", color=TINTA, weight="bold")
        eje.set_xlabel("Costo de la decisión (miles de Bs)")
        eje.xaxis.set_major_formatter(FuncFormatter(lambda val, _: miles(val)))
        eje.grid(color=GRILLA, linewidth=0.6)
        eje.set_axisbelow(True)
        ejes_limpios(eje)
    ejes[0][0].set_ylabel("Ahorro esperado frente a no hacer nada\n(miles de Bs)")
    ejes[0][0].yaxis.set_major_formatter(FuncFormatter(lambda val, _: miles(val)))
    b = res.brecha
    ahorro = v.ahorro(reco)
    bajo, alto = ahorro.intervalo
    promesa = (
        "el Monte Carlo coincide"
        if b.dentro
        else f"el Monte Carlo prometía un {pct(abs(b.exceso), 0)} {'más' if b.exceso >= 0 else 'menos'}"
    )
    titulo = (
        f"«{NOMBRE[reco]}» también gana simulada; {promesa}"
        if v.gana
        else f"Simulada en {miles(v.futuros)} futuros, gana «{NOMBRE[v.mejor].lower()}», no la recomendada"
    )
    titulos(
        figura,
        titulo,
        f"Ahorro de la recomendada frente a no hacer nada: {bs(ahorro.media)} aplicándola a la obra simulada en "
        f"{miles(v.futuros)} futuros (IC 95 %: {bs(bajo)} a {bs(alto)}) y {bs(b.montecarlo)} según el Monte Carlo con "
        f"que se eligió; es la más barata en el {pct(v.frecuencia_mejor(), 0)} de los futuros. Estrella: el mejor "
        "punto simulado.",
    )
    handles, labels = ejes[0][0].get_legend_handles_labels()
    figura.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.025, 0.83), ncol=2, frameon=False, fontsize=8)
    guardar(figura, ruta)


def figura_cascada(res: Resultado, ruta: Path) -> None:
    pasos = cascada(res)
    reco = res.decisiones.recomendada.id
    v = res.verificacion
    total = sum(x for _, x in pasos)
    figura, eje = plt.subplots(figsize=(10.5, 4.8), dpi=150)
    figura.subplots_adjust(left=0.1, right=0.97, top=0.76, bottom=0.17)
    acumulado = 0.0
    rotulos = []
    for i, (paso, valor) in enumerate(pasos):
        color = AZUL if valor < 0 else NARANJA
        eje.bar(i, valor / 1e3, bottom=acumulado / 1e3, width=0.6, color=color, edgecolor=SUPERFICIE, linewidth=1.0)
        y = (acumulado + valor) / 1e3
        eje.text(
            i,
            y + (-14 if valor < 0 else 6),
            ("+" if valor > 0 else "") + miles(valor / 1e3),
            ha="center",
            va="top" if valor < 0 else "bottom",
            fontsize=8.5,
            color=TINTA,
        )
        if i < len(pasos) - 1:
            eje.plot([i + 0.3, i + 0.7], [(acumulado + valor) / 1e3] * 2, color=EJE, linewidth=0.8)
        acumulado += valor
        rotulos.append(NOMBRE_PASO[paso])
    n = len(pasos)
    eje.plot([n - 1 + 0.3, n - 0.3], [acumulado / 1e3] * 2, color=EJE, linewidth=0.8)
    eje.bar(n, total / 1e3, width=0.6, color=TINTA_2, edgecolor=SUPERFICIE, linewidth=1.0)
    eje.text(n, total / 1e3 - 14, miles(total / 1e3), ha="center", va="top", fontsize=8.5, color=TINTA, weight="bold")
    rotulos.append("Diferencia\n(Monte Carlo)")
    if reco in v.planes:
        sim = -v.ahorro(reco).media
        error = 1.96 * v.ahorro(reco).error
        eje.bar(n + 1, sim / 1e3, width=0.6, facecolor=SUPERFICIE, edgecolor=TINTA_2, hatch="////", linewidth=0.9)
        eje.errorbar(n + 1, sim / 1e3, yerr=error / 1e3, color=TINTA, capsize=3, linewidth=1.0)
        eje.text(
            n + 1, sim / 1e3 - error / 1e3 - 12, miles(sim / 1e3), ha="center", va="top", fontsize=8.5, color=TINTA
        )
        rotulos.append(f"Diferencia\n(simulada, {miles(v.futuros)} futuros)")
    eje.axhline(0, color=TINTA, linewidth=0.9)
    eje.set_xticks(range(len(rotulos)), rotulos)
    eje.tick_params(axis="x", length=0, labelsize=8, colors=TINTA)
    eje.set_ylabel("Diferencia con no hacer nada (miles de Bs)")
    eje.yaxis.set_major_formatter(FuncFormatter(lambda val, _: miles(val)))
    minimo = min(0.0, *(np.cumsum([x for _, x in pasos]) / 1e3), total / 1e3)
    eje.set_ylim(minimo * 1.25 - 20, max(60.0, max(np.cumsum([x for _, x in pasos]) / 1e3) + 60))
    eje.grid(axis="y", color=GRILLA, linewidth=0.6)
    eje.set_axisbelow(True)
    ejes_limpios(eje, ("top", "right", "bottom"))
    paga = sum(x for _, x in pasos if x > 0)
    evita = -sum(x for _, x in pasos if x < 0)
    titulos(
        figura,
        f"«{NOMBRE[reco]}» paga {_miles_bs(paga)} y evita {_miles_bs(evita)} de gastos generales y multa esperados",
        f"Costo final esperado frente a no hacer nada (Monte Carlo de {miles(res.riesgo.corridas)} corridas); azul: "
        "lo que baja, naranja: lo que sube. A la derecha, la misma diferencia simulando la obra con la decisión.",
    )
    guardar(figura, ruta)


def figura_abanico(res: Resultado, ruta: Path) -> None:
    vo, vr, ajuste = res.validacion_obra, res.validacion, res.ajuste
    figura, (izq, der) = plt.subplots(1, 2, figsize=(10.5, 4.9), dpi=150, gridspec_kw={"width_ratios": [1.25, 1]})
    figura.subplots_adjust(left=0.07, right=0.98, top=0.74, bottom=0.16, wspace=0.2)
    cortes = [p.corte for p in res.aprende if vo.en(p.corte) is not None]
    puntos = [p for p in res.aprende if p.corte in cortes]
    fechas = {p.corte: p.fecha for p in vo.pronosticos}
    bandas = np.array([ajuste.banda_fecha(p.corte, p.fin) for p in puntos])
    q_bajo, q_alto = (decimal(q * 100, 0) for q in ajuste.banda)
    izq.fill_between(
        cortes, bandas[:, 0], bandas[:, 2], color=AZUL, alpha=0.16, linewidth=0, label=f"Banda P{q_bajo}–P{q_alto}"
    )
    izq.plot(
        cortes,
        [p.fin for p in puntos],
        color=AZUL,
        marker="o",
        linewidth=1.8,
        markersize=5,
        markeredgecolor=SUPERFICIE,
        label=NOMBRE_CORTO[APRENDE_FECHA],
    )
    for m, color, marcador in (("es", NARANJA, "s"), ("cpm", AQUA, "^")):
        izq.plot(
            cortes,
            [fechas[c][m] for c in cortes],
            color=color,
            marker=marcador,
            linewidth=1.4,
            markersize=5,
            markeredgecolor=SUPERFICIE,
            label=NOMBRE_CORTO[m],
        )
    izq.axhline(vo.fin_real, color=TINTA, linewidth=1.0)
    izq.text(cortes[0], vo.fin_real - 0.3, f"fin real: {decimal(vo.fin_real, 1)}", va="top", fontsize=7.8, color=TINTA)
    izq.axhline(res.contractual, color=TINTA, linewidth=0.9, linestyle=(0, (1, 1.5)))
    izq.text(cortes[0], res.contractual + 0.25, f"contrato: {res.contractual}", fontsize=7.8, color=TINTA)
    izq.axvline(res.corte, color=TINTA_2, linewidth=0.9, linestyle=(0, (4, 2)))
    izq.set_ylim(min(res.contractual, float(np.min(bandas[:, 0]))) - 1.5, float(np.max(bandas[:, 2])) + 2.5)
    izq.set_xlabel("Semana de corte (cuándo se pronostica)")
    izq.set_ylabel("Fin de la obra pronosticado (semanas)")
    izq.set_title("La obra del caso", fontsize=9.5, loc="left", color=TINTA, weight="bold")
    izq.legend(loc="upper right", frameon=False, fontsize=7.6)
    for m, color, marcador in ((APRENDE_FECHA, AZUL, "o"), ("es", NARANJA, "s"), ("cpm", AQUA, "^")):
        der.plot(
            vr.cortes,
            [vr.mae(m, (c,)) for c in vr.cortes],
            color=color,
            marker=marcador,
            linewidth=1.8,
            markersize=6,
            markeredgecolor=SUPERFICIE,
            label=NOMBRE_CORTO[m],
        )
    der.set_ylim(0, None)
    der.set_xlabel("Semana de corte")
    der.set_ylabel("Error absoluto medio (semanas)")
    der.set_title(
        f"{vr.n} obras de validación (fuera de muestra)", fontsize=9.5, loc="left", color=TINTA, weight="bold"
    )
    der.legend(loc="upper right", frameon=False, fontsize=7.6)
    for eje in (izq, der):
        eje.xaxis.set_major_locator(MultipleLocator(10))
        eje.yaxis.set_major_locator(MultipleLocator(1 if eje is der else 2))
        eje.yaxis.set_major_formatter(FuncFormatter(lambda val, _: decimal(val, 0)))
        eje.grid(color=GRILLA, linewidth=0.6)
        eje.set_axisbelow(True)
        ejes_limpios(eje)
    e = {m: vr.mae(m, vr.cortes_eleccion) for m in METODOS_FECHA_NUEVOS}
    mejor = min(e, key=lambda m: (round(e[m], 6), METODOS_FECHA_NUEVOS.index(m)))
    titulo = (
        f"Aprender el rendimiento de la obra baja el error de la fecha de {decimal(e['es'], 1)} a "
        f"{decimal(e[APRENDE_FECHA], 1)} semanas"
        if mejor == APRENDE_FECHA
        else f"El pronóstico que aprende no le gana a {NOMBRE_CORTO[mejor].lower()} en la fecha"
    )
    titulos(
        figura,
        titulo,
        f"Error absoluto medio en las semanas {lista([str(c) for c in vr.cortes_eleccion])} de {vr.n} obras que no se "
        f"usaron para ajustarlo (earned schedule, la mejor fórmula clásica: {decimal(e['es'], 1)}; CPM: "
        f"{decimal(e['cpm'], 1)}). La banda sale de los errores en {miles(ajuste.obras)} obras de entrenamiento.",
    )
    guardar(figura, ruta)


def figura_riesgo_partidas(res: Resultado, ruta: Path) -> None:
    reco = res.decisiones.recomendada.id
    rp = res.replan
    filas = filas_riesgo(res)
    crit = {p: res.riesgo.por_plan[p].criticidad for p in ("nada", reco)}
    sens = res.sensibilidad_partidas
    alto = 1.6 + 0.34 * len(filas) + 0.9
    figura, (izq, der) = plt.subplots(1, 2, figsize=(10.5, alto), dpi=150, sharey=True)
    figura.subplots_adjust(left=0.3, right=0.97, top=1 - 1.45 / alto, bottom=0.55 / alto + 0.06, wspace=0.08)
    y = np.arange(len(filas))[::-1]
    series = [("nada", AZUL, "o", "Sin decidir nada")]
    if reco != "nada":
        series.append((reco, NARANJA, "s", NOMBRE[reco]))
    for eje, datos, escala in ((izq, crit, 100.0), (der, sens, 1.0)):
        for yi, k in zip(y, filas, strict=True):
            valores = [float(datos[p][k]) * escala for p, *_ in series]
            eje.plot([min(valores), max(valores)], [yi, yi], color=EJE, linewidth=1.2, zorder=1)
        for p, color, marcador, rotulo in series:
            eje.plot(
                [float(datos[p][k]) * escala for k in filas],
                y,
                marker=marcador,
                color=color,
                linestyle="none",
                markersize=7,
                markeredgecolor=SUPERFICIE,
                markeredgewidth=0.8,
                label=rotulo,
                zorder=3,
            )
        eje.grid(axis="x", color=GRILLA, linewidth=0.6)
        eje.set_axisbelow(True)
        ejes_limpios(eje, ("top", "right", "left"))
        eje.tick_params(axis="y", length=0)
    izq.set_yticks(y, [f"{rp.pendiente.ids[k]}  {rp.pendiente.actividades[k].nombre}" for k in filas])
    izq.tick_params(axis="y", labelsize=8, colors=TINTA)
    izq.set_xlim(-4, 104)
    izq.set_xlabel("Índice de criticidad: % de corridas en que es crítica")
    izq.set_title("¿Cuántas veces está en la ruta crítica?", fontsize=9.5, loc="left", color=TINTA, weight="bold")
    der.set_xlim(-0.12, 1.0)
    der.axvline(0, color=TINTA_2, linewidth=0.8)
    der.set_xlabel("Índice de sensibilidad: correlación de Spearman con el fin")
    der.xaxis.set_major_formatter(FuncFormatter(lambda val, _: decimal(val, 1)))
    der.set_title("¿Cuánto mueve la fecha de fin?", fontsize=9.5, loc="left", color=TINTA, weight="bold")
    k_n = int(np.argmax(sens["nada"]))
    k_r = int(np.argmax(sens[reco]))
    titulo = (
        f"Con la decisión, lo que más mueve el fin pasa de {rp.pendiente.ids[k_n]} a {rp.pendiente.ids[k_r]}"
        if k_n != k_r
        else f"{rp.pendiente.ids[k_n]} es la partida que más mueve el fin, decidan lo que decidan"
    )
    figura.text(0.03, 1 - 0.32 / alto, titulo, fontsize=12, color=TINTA, weight="bold")
    figura.text(
        0.03,
        1 - 0.6 / alto,
        f"Monte Carlo de {miles(res.riesgo.corridas)} corridas desde la semana {res.corte}. Sensibilidad: cuánto se "
        "ordena el fin de la obra con la duración de la partida (0: nada; 1: la decide).",
        fontsize=8.5,
        color=TINTA_2,
    )
    handles, labels = izq.get_legend_handles_labels()
    figura.legend(
        handles, labels, loc="upper left", bbox_to_anchor=(0.025, 1 - 0.75 / alto), ncol=2, frameon=False, fontsize=8
    )
    guardar(figura, ruta)


def escribir(res: Resultado, directorio: Path) -> list[Path]:
    rutas = [directorio / n for n in FIGURAS]
    figura_frontera(res, rutas[0])
    figura_verificacion(res, rutas[1])
    figura_cascada(res, rutas[2])
    figura_abanico(res, rutas[3])
    figura_riesgo_partidas(res, rutas[4])
    return rutas


# --------------------------------------------------------------------------- #
# Bloques del README
# --------------------------------------------------------------------------- #


def bloque_verificacion(res: Resultado) -> str:
    v, dec = res.verificacion, res.decisiones
    nada_mc = dec.esperado(dec.plan("nada")).total
    filas = [
        f"La obra del caso, igual hasta la semana {res.corte} y con otra suerte después (otra lluvia, otro rendimiento "
        f"en lo que no empezó), **{miles(v.futuros)} futuros**, cada uno simulado con cada opción y la misma suerte "
        "para todas. Ahorro frente a no hacer nada, en Bs, y probabilidad de cumplir el contrato:",
        "",
        fila(
            "Opción",
            "Costo de la decisión",
            "Ahorro esperado: Monte Carlo",
            "Ahorro simulado (IC 95 %)",
            "A tiempo: Monte Carlo",
            "A tiempo: simulado",
            "Mediana de la semana de fin: MC / simulada",
        ),
        fila("---", "---:", "---:", "---:", "---:", "---:", "---:"),
    ]
    for plan in dec.planes:
        if plan.id not in v.planes:
            continue
        s, c = v.planes[plan.id], res.riesgo.por_plan[plan.id]
        a = v.ahorro(plan.id) if plan.id != "nada" else None
        filas.append(
            fila(
                f"**{plan.nombre}**" if plan.id == dec.recomendada.id else plan.nombre,
                bs(plan.costo_extra),
                bs(nada_mc - dec.esperado(plan).total),
                "—" if a is None else f"{bs(a.media)} ({miles(a.intervalo[0])} a {miles(a.intervalo[1])})",
                pct(c.p_a_tiempo(res.contractual)),
                pct(s.p_a_tiempo(res.contractual)),
                f"{semana_de(c.percentil(0.5))} / {semana_de(s.percentil(0.5))}",
            )
        )
    reco = dec.recomendada.id
    distintos = []
    for curva in v.curvas:
        mejor_sim = v.optimo(curva)
        _, extra = dec.curva(curva)
        if abs(mejor_sim.costo_decision - (extra + res.curvas_riesgo[curva].optimo.costo_acelerar)) >= 1:
            distintos.append(
                f"en «{NOMBRE_CURVA[curva].lower()}» el mejor punto simulado cuesta {bs(mejor_sim.costo_decision)} "
                "de decisión, no lo que elige el Monte Carlo"
            )
    optimos = (
        lista(distintos)
        if distintos
        else "en las dos curvas de aceleración, el mejor punto simulado es el mismo que elige el Monte Carlo"
    )
    filas += [
        "",
        (
            f"**La recomendada también gana simulando:** «{NOMBRE[reco].lower()}» es la de menor costo esperado en la "
            f"simulación y la más barata de las cuatro en el {pct(v.frecuencia_mejor(), 0)} de los futuros; "
            if v.gana
            else f"**La simulación elige otra:** «{NOMBRE[v.mejor].lower()}»; "
        )
        + optimos
        + ". "
        + _frase_pesimismo(res),
        *parrafos_brecha(res),
    ]
    return "\n".join(filas)


def _frase_pesimismo(res: Resultado) -> str:
    """Si el Monte Carlo es más pesimista u optimista que la obra simulada en la fecha, y qué cambia eso."""
    v, dec = res.verificacion, res.decisiones
    reco = dec.recomendada.id
    mc, sim = res.riesgo.por_plan["nada"].percentil(0.5), v.planes["nada"].percentil(0.5)
    if abs(mc - sim) < 0.5:
        return "El Monte Carlo y la obra simulada coinciden en la fecha mediana."
    return (
        f"En la fecha, el Monte Carlo es {'más pesimista' if mc > sim else 'más optimista'} que la obra simulada "
        f"(sin decidir, mediana en la semana {semana_de(mc)} contra la {semana_de(sim)}), así que la probabilidad de "
        f"cumplir con la recomendada es {pct(res.riesgo.por_plan[reco].p_a_tiempo(res.contractual), 0)} en uno y "
        f"{pct(v.planes[reco].p_a_tiempo(res.contractual), 0)} en la otra."
    )


def _despues(semanas_de_mas: float) -> str:
    """ "0,87 semanas después" (o "antes"): cuánto más tarde termina el Monte Carlo que la simulación."""
    return f"{decimal(abs(semanas_de_mas), 2)} semanas {'después' if semanas_de_mas >= 0 else 'antes'}"


def _veredicto_cola(b: Brecha) -> str:
    """Qué dice del ahorro del Monte Carlo quitarle el rango PERT a la entrega confirmada."""
    bajo, alto = b.simulado.intervalo
    sin = b.sin_cola[b.plan]
    if bajo <= sin <= alto:
        return "dentro del intervalo simulado, así que ese rango explica la diferencia"
    antes, ahora = b.montecarlo - b.simulado.media, sin - b.simulado.media
    donde = "por debajo" if ahora < 0 else "por encima"
    if antes * ahora < 0:
        return (
            f"{donde} del intervalo simulado. Ese rango explica el signo de la diferencia, no su tamaño: sin él, el "
            "Monte Carlo se pasa para el otro lado, y esa parte no está explicada"
        )
    if abs(ahora) < abs(antes):
        return (
            f"todavía {donde} del intervalo simulado: ese rango explica una parte de la diferencia y el resto no está "
            "explicado"
        )
    return (
        f"{donde} del intervalo simulado y más lejos que antes: ese rango no explica la diferencia, que queda sin "
        "explicar"
    )


def parrafos_brecha(res: Resultado) -> list[str]:
    """Por qué el ahorro del Monte Carlo no es el simulado: lo que se midió y lo que queda sin explicar."""
    b, v, dec = res.brecha, res.verificacion, res.decisiones
    if b.plan == "nada":
        return []
    bajo, alto = b.simulado.intervalo
    vale = res.valor.gastos_generales + res.valor.multa
    titulo = (
        "El ahorro del Monte Carlo y el simulado son compatibles."
        if b.dentro
        else f"El Monte Carlo prometía {'más' if b.exceso >= 0 else 'menos'} ahorro del que da la simulación."
    )
    directo = (
        "el costo directo simulado es el mismo con y sin la decisión"
        if abs(b.directo) < 0.5
        else f"el costo directo simulado cambia {bs(b.directo)} con la decisión"
    )
    salida = [
        "",
        f"**{titulo}** Con la recomendada, {bs(b.montecarlo)} "
        f"contra {bs(b.simulado.media)} (IC 95 %: {bs(bajo)} a {bs(alto)}): {contra_simulado(b)}. La diferencia está "
        f"en las semanas que se ganan: {directo}, y la recomendada gana {decimal(b.semanas_montecarlo, 2)} semanas de "
        f"obra según el Monte Carlo y {decimal(b.semanas_simuladas, 2)} en la simulación (una semana de atraso vale "
        f"{bs(vale)} entre gastos generales y multa).",
    ]
    if b.suministro is None:
        salida[-1] += " No se probó ninguna explicación: al corte no hay una entrega confirmada pendiente."
        return salida
    k = res.replan.pendiente.indice[b.suministro]
    texto = f"**De dónde sale.** Sin decidir, {nombre(res, b.suministro)} es crítica en el "
    texto += (
        f"{pct(res.riesgo.por_plan['nada'].criticidad[k], 0)} de las corridas y el Monte Carlo termina la obra, en "
        f"promedio, {_despues(b.sesgo_fin('nada'))} que la simulación"
    )
    if "renegociar" in b.fin_montecarlo and "renegociar" in v.planes:
        resta = b.sesgo_fin("nada") - b.sesgo_fin("renegociar")
        mc_renegociar = dec.esperado(dec.plan("nada")).total - dec.esperado(dec.plan("renegociar")).total
        texto += (
            f"; con la entrega renegociada lo es en el {pct(res.riesgo.por_plan['renegociar'].criticidad[k], 0)}, "
            f"manda otra ruta y el Monte Carlo termina {_despues(b.sesgo_fin('renegociar'))}. La resta, "
            f"{decimal(abs(resta), 2)} semanas, es lo que el Monte Carlo le atribuye de "
            f"{'más' if resta >= 0 else 'menos'} a renegociar: sola, {bs(mc_renegociar)} contra "
            f"{bs(v.ahorro('renegociar').media)} simulados"
        )
    texto += (
        f". **Lo que se puede comprobar en el código:** a esa entrega, que el fabricante ya confirmó, el Monte Carlo "
        f"le pone un rango PERT que le suma {decimal(b.cola, 2)} semanas en promedio; en el simulador el ascensor "
        "llega en la fecha avisada, sin cola. Sin ese rango (las mismas decisiones y las mismas extracciones), el "
        f"Monte Carlo prometería {bs(b.sin_cola[b.plan])} con la recomendada: {_veredicto_cola(b)}. "
    )
    escalado = b.escalado[b.plan]
    acerca = abs(escalado - b.simulado.media) < abs(b.montecarlo - b.simulado.media)
    texto += (
        f"**Lo que {'la explicaría en parte' if acerca else 'no la explica'}:** escalar lo que no empezó por el "
        f"rendimiento aprendido (×{decimal(res.escalada.factor, 3)}). Con las mismas decisiones, el Monte Carlo "
        f"prometería {bs(escalado)}, {'más cerca' if acerca else 'más lejos'} de lo simulado"
        + ("" if acerca or (escalado - b.simulado.media) * b.exceso >= 0 else " y para el otro lado")
        + " (ver «Límites»)."
    )
    return [*salida, "", texto]


def bloque_frontera(res: Resultado) -> str:
    puntos = eficientes(res)
    hasta, siguiente = tramos_frontera(res)
    filas = [
        "Las decisiones **eficientes** (ninguna otra termina antes, en promedio, por lo mismo o menos), de la más "
        "barata a la más cara. El costo por semana es lo que se paga de más por cada semana esperada que se gana "
        "desde la anterior:",
        "",
        fila(
            "Decisión",
            "Costo de la decisión",
            "Semana de fin esperada",
            "A tiempo",
            "Costo por semana ganada",
            "Costo final esperado",
        ),
        fila("---", "---:", "---:", "---:", "---:", "---:"),
    ]
    for p in puntos:
        etiqueta = "No hacer nada" if p.costo_decision == 0 else NOMBRE_CURVA[p.curva]
        if p.recomendado:
            etiqueta = f"**{etiqueta} (recomendada)**"
        filas.append(
            fila(
                etiqueta,
                bs(p.costo_decision),
                decimal(p.semanas, 2),
                pct(p.p_a_tiempo),
                "—" if p.costo_semana is None else bs(p.costo_semana),
                bs(p.costo_esperado),
            )
        )
    valor = res.valor.gastos_generales + res.valor.multa
    if hasta is not None and siguiente is not None:
        filas += [
            "",
            f"Hasta la recomendada, cada semana esperada cuesta como mucho {bs(hasta)}; la siguiente cuesta "
            f"{bs(siguiente)}, {'más' if siguiente > valor else 'menos'} que los {bs(valor)} que vale como máximo una "
            "semana de atraso (gastos generales y multa), y su costo esperado sube. Las dominadas son las de acelerar "
            "sin renegociar más allá del primer tramo: renegociar gana más semanas por menos.",
        ]
    reco = res.decisiones.recomendada.id
    rp = res.replan
    crit_n, crit_r = res.riesgo.por_plan["nada"].criticidad, res.riesgo.por_plan[reco].criticidad
    sens_n, sens_r = res.sensibilidad_partidas["nada"], res.sensibilidad_partidas[reco]
    filas += [
        "",
        "**Riesgo por partida.** El índice de criticidad dice en qué % de las corridas la partida está en la ruta "
        "crítica; el de sensibilidad (correlación de Spearman entre su duración y el fin de la obra), cuánto mueve la "
        "fecha. Una partida puede ser siempre crítica y mover poco (si casi no varía) o al revés. Las que más pesan:",
        "",
        fila(
            "Partida",
            "Criticidad sin decidir",
            "Criticidad con la recomendada",
            "Sensibilidad sin decidir",
            "Sensibilidad con la recomendada",
        ),
        fila("---", "---:", "---:", "---:", "---:"),
    ]
    for k in filas_riesgo(res)[:10]:
        filas.append(
            fila(
                nombre(res, rp.pendiente.ids[k]),
                pct(crit_n[k], 0),
                pct(crit_r[k], 0),
                decimal(sens_n[k], 2),
                decimal(sens_r[k], 2),
            )
        )
    return "\n".join(filas)


def bloque_limites(res: Resultado) -> str:
    """Lo medido de «Límites»: cuánto promete de más el Monte Carlo y la decisión con lo pendiente escalado."""
    b = res.brecha
    if b.plan == "nada":
        return bloque_escalado(res)
    bajo, alto = b.simulado.intervalo
    texto = (
        f"**Medido: el ahorro que prometía el Monte Carlo contra el simulado.** {bs(b.montecarlo)} contra "
        f"{bs(b.simulado.media)} (IC 95 %: {bs(bajo)} a {bs(alto)}): {contra_simulado(b)}."
    )
    if b.suministro is not None:
        texto += (
            f" Sin el rango PERT de la entrega confirmada ({b.suministro}), que en el simulador no tiene cola, el "
            f"Monte Carlo prometería {bs(b.sin_cola[b.plan])}: {_veredicto_cola(b)} (ver «La decisión, simulada»)."
        )
    return "\n".join([texto, "", bloque_escalado(res)])


def bloque_escalado(res: Resultado) -> str:
    """La sensibilidad de «Límites»: la decisión con lo que no empezó escalado por el rendimiento aprendido."""
    e, dec, v = res.escalada, res.decisiones, res.verificacion
    nueva, caso = e.decisiones.recomendada, dec.recomendada
    bajo, alto = e.ahorro.intervalo
    v_bajo, v_alto = e.ventaja.intervalo
    p_nueva = e.simulada.p_a_tiempo(res.contractual)
    p_caso = v.planes[caso.id].p_a_tiempo(res.contractual)
    texto = (
        "**Medido: ¿qué pasaría con la decisión si lo pendiente se escalara por el rendimiento observado?** Con lo "
        f"que no empezó multiplicado por ×{decimal(e.factor, 3)} (el rendimiento aprendido en la semana {res.corte}; "
        "los suministros no se escalan) y la misma regla de decisión, "
        + (
            f"gana la misma opción, «{NOMBRE[nueva.id].lower()}»"
            if e.misma_opcion
            else f"gana otra opción: «{NOMBRE[nueva.id].lower()}» en vez de «{NOMBRE[caso.id].lower()}»"
        )
    )
    if nueva.costo_acelerar > 0:
        texto += f", acelerando {acelera(res, nueva)}"
    texto += (
        f": {bs(nueva.costo_extra)} de decisión en vez de {bs(caso.costo_extra)}. Aplicada a la obra simulada en los "
        f"mismos {miles(v.futuros)} futuros, esa decisión ahorra {bs(e.ahorro.media)} frente a no hacer nada (IC 95 %: "
        f"{bs(bajo)} a {bs(alto)})"
    )
    if v_bajo > 0:
        texto += (
            f", {bs(e.ventaja.media)} menos que la recomendada (IC 95 % de la diferencia: {bs(v_bajo)} a {bs(v_alto)})"
        )
        cierre = "Escalar no mejora el costo esperado en este caso"
    elif v_alto < 0:
        texto += (
            f", {bs(-e.ventaja.media)} más que la recomendada (IC 95 % de la diferencia: {bs(-v_alto)} a {bs(-v_bajo)})"
        )
        cierre = "En este caso, escalar habría elegido mejor"
    else:
        texto += (
            f": la diferencia con la recomendada ({bs(abs(e.ventaja.media))} a favor de "
            f"{'la recomendada' if e.ventaja.media >= 0 else 'la escalada'}; IC 95 %: {bs(v_bajo)} a {bs(v_alto)}) no "
            "se distingue de cero"
        )
        cierre = "En costo esperado, escalar da lo mismo en este caso"
    texto += f", y termina a tiempo en el {pct(p_nueva, 0)} de los futuros contra el {pct(p_caso, 0)}. {cierre}"
    if p_nueva > p_caso + 0.005:
        texto += "; lo que compra es probabilidad de cumplir el contrato"
    return (
        texto + ". Es la sensibilidad de un caso en una semana de corte, no de las obras de la validación, y las "
        "cifras del README no la usan: `replan.py` no escala lo pendiente y llevar el rendimiento observado a la "
        "decisión sigue pendiente."
    )


def _en_el_caso(res: Resultado) -> str:
    """En la obra del caso, al corte: quién acierta mejor la fecha y el costo, el que aprende o el clásico."""
    vo, p = res.validacion_obra, res.aprende_corte
    pr = vo.en(p.corte)
    if pr is None:
        return "."
    e_es, e_ap = pr.fecha["es"] - vo.fin_real, p.fin - vo.fin_real
    c_eac, c_ap = pr.costo[res.formula] / vo.costo_real - 1, p.costo / vo.costo_real - 1
    fecha = (
        f"el que aprende acierta mejor la fecha ({decimal(e_ap, 1)} semanas de error contra {decimal(e_es, 1)} de "
        "earned schedule)"
        if abs(e_ap) < abs(e_es)
        else f"earned schedule acierta mejor la fecha ({decimal(e_es, 1)} semanas de error contra {decimal(e_ap, 1)})"
    )
    costo = (
        f"la EAC por grupo, el costo ({pct(c_ap, 1, signo=True)} contra {pct(c_eac, 1, signo=True)} de la "
        f"{NOMBRE_FORMULA[res.formula].split(' =')[0]})"
        if abs(c_ap) < abs(c_eac)
        else f"la {NOMBRE_FORMULA[res.formula].split(' =')[0]}, el costo ({pct(c_eac, 1, signo=True)} contra "
        f"{pct(c_ap, 1, signo=True)})"
    )
    return f": en este caso, a esta semana, {fecha}; {costo}."


def bloque_aprende(res: Resultado) -> str:
    vr, vo, aj = res.validacion, res.validacion_obra, res.ajuste
    p = res.aprende_corte
    (f_bajo, _, f_alto), (c_bajo, _, c_alto) = banda(res, p.corte, p.fin, p.costo)
    q_bajo, q_alto = (decimal(q * 100, 0) for q in aj.banda)
    elec = vr.cortes_eleccion
    e_fecha = {m: vr.mae(m, elec) for m in METODOS_FECHA_NUEVOS}
    e_costo = {m: vr.mape(m, elec) for m in (res.formula, APRENDE_COSTO)}
    pierde_costo = [c for c in vr.cortes if vr.mape(APRENDE_COSTO, (c,)) > vr.mape(res.formula, (c,))]
    filas = [
        f"**En la semana {p.corte}** el pronóstico aprendió de {p.n} partidas empezadas que la obra rinde "
        f"×{decimal(p.rendimiento, 3)} (lo que falta dura un {pct(p.rendimiento - 1, 1)} más que lo planificado; "
        f"desvío posterior del logaritmo {decimal(p.desvio, 3)}). Con eso, **fin en la semana {semana_de(p.fin)} "
        f"({decimal(p.fin, 1)})**, banda P{q_bajo}–P{q_alto} de la {decimal(f_bajo, 1)} a la {decimal(f_alto, 1)}; "
        f"**costo directo final {bs(p.costo)}** (P{q_bajo}–P{q_alto}: {bs(c_bajo)} a {bs(c_alto)}). La obra simulada "
        f"terminó en {decimal(vo.fin_real, 1)} y costó {bs(vo.costo_real)}"
        + _en_el_caso(res)
        + " Una obra es un caso; lo que vale es la validación:",
        "",
        f"**Fuera de muestra:** {vr.n} obras de validación que no se usaron para elegir τ = {decimal(aj.previo, 2)}, "
        f"σ = {decimal(aj.ruido, 2)} ni κ = {decimal(aj.contraccion, 2)} (se eligieron en {miles(aj.obras)} obras de "
        "entrenamiento, con otro flujo del generador). Error absoluto medio y, entre paréntesis, el sesgo:",
        "",
        fila("Pronóstico", *[f"Semana {c}" for c in vr.cortes]),
        fila("---", *["---:"] * len(vr.cortes)),
    ]
    for m in METODOS_FECHA_NUEVOS:
        filas.append(
            fila(
                NOMBRE_CORTO[m] + (" (aprende)" if m == APRENDE_FECHA else ""),
                *[f"{decimal(vr.mae(m, (c,)), 1)} sem ({decimal(vr.sesgo_fecha(m, (c,)), 1)})" for c in vr.cortes],
            )
        )
    for m in (res.formula, APRENDE_COSTO):
        filas.append(
            fila(
                NOMBRE_CORTO[m] + (" (aprende)" if m == APRENDE_COSTO else ""),
                *[f"{pct(vr.mape(m, (c,)))} ({pct(vr.sesgo_costo(m, (c,)), signo=True)})" for c in vr.cortes],
            )
        )
    filas += [
        "",
        f"**Fecha.** En las semanas {lista([str(c) for c in elec])}, el error medio del que aprende es "
        f"{decimal(e_fecha[APRENDE_FECHA], 2)} semanas, contra {decimal(e_fecha['es'], 2)} de earned schedule y "
        f"{decimal(e_fecha['cpm'], 2)} de la CPM, con un sesgo de {decimal(vr.sesgo_fecha(APRENDE_FECHA, elec), 2)} "
        f"semanas (la CPM, {decimal(vr.sesgo_fecha('cpm', elec), 2)}): se equivoca menos que earned "
        f"schedule en el {pct(vr.gana(APRENDE_FECHA, 'es', elec, fecha=True), 0)} de las obras y cortes. "
        f"**Costo.** La EAC por grupo {'baja' if e_costo[APRENDE_COSTO] < e_costo[res.formula] else 'sube'} el error "
        f"medio de {pct(e_costo[res.formula], 2)} a "
        f"{pct(e_costo[APRENDE_COSTO], 2)} en esos cortes"
        + (
            f", pero en las semanas {lista([str(c) for c in pierde_costo])} es peor que la EAC 1: con poco "
            "avance en cada grupo, su CPI es más ruidoso que el de la obra entera."
            if pierde_costo
            else "."
        ),
        "",
        f"**¿La banda cubre lo que dice?** La banda P{q_bajo}–P{q_alto} debería contener el valor real en el "
        f"{pct(aj.banda[1] - aj.banda[0], 0)} de las obras. En las de validación, la de la fecha lo contiene en el "
        + ", ".join(f"{pct(vr.cobertura_banda(aj, c), 0)}" for c in vr.cortes)
        + f" (semanas {lista([str(c) for c in vr.cortes])}) y la del costo en el "
        + ", ".join(f"{pct(vr.cobertura_banda(aj, c, costo=True), 0)}" for c in vr.cortes)
        + ": cerca de lo prometido, algo por debajo"
        + f". La del Monte Carlo PERT, entre su P{q_bajo} y su P{q_alto}, contiene la fecha real en el "
        f"{pct(vr.cobertura_entre(*aj.banda), 0)} de las obras (semana {vr.corte_riesgo}).",
        "",
        "Las decisiones se siguen evaluando con la replanificación clásica y el Monte Carlo: sus rangos PERT ya "
        "tienen la cola del atraso, y escalar además lo que falta por el rendimiento aprendido lo cobraría dos veces. "
        "La comprobación por simulación (arriba) dice que esa cadena elige bien en este caso; qué decisión saldría "
        "escalando lo pendiente está medido en «Límites».",
    ]
    return "\n".join(filas)
