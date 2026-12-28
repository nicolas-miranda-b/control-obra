"""Archivos de ``outputs/``: tablas CSV y un resumen JSON de la corrida.

Montos en Bs (enteros), tiempos en semanas desde el inicio de obra (con dos decimales: la
semana n va de t = n − 1 a t = n) y fracciones con cuatro decimales.
"""

from __future__ import annotations

import csv
import json
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from obra.decisiones import IDS, Plan
from obra.formato import sabado, semana_de
from obra.pipeline import Resultado
from obra.sensibilidad import NOMBRE_FACTOR, UNIDAD_FACTOR
from obra.validacion import APRENDE_COSTO, APRENDE_FECHA, METODOS_COSTO, METODOS_FECHA
from obra.verificacion import diferencia

AVISO = (
    "Datos simulados con semilla fija: la obra, su avance, sus costos y sus atrasos. "
    "Presupuesto, plazos, multa y costos de acelerar: supuestos."
)


def r2(valor: float) -> float | None:
    """Dos decimales; NaN (lo que no aplica) sale como vacío."""
    return None if math.isnan(valor) else round(float(valor), 2)


def r4(valor: float) -> float | None:
    return None if math.isnan(valor) else round(float(valor), 4)


def predecesoras(res: Resultado, id: str) -> str:
    """ "A11 CC+2; A13": las precedencias en texto."""
    partes = []
    for v in res.red[id].predecesoras:
        if v.tipo == "FC" and v.desfase == 0:
            partes.append(v.pred)
        else:
            partes.append(f"{v.pred} {v.tipo}+{v.desfase:g}")
    return "; ".join(partes)


def filas_actividades(res: Resultado) -> list[dict[str, Any]]:
    red, base, rp = res.red, res.base, res.replan
    inicio, fin = rp.fechas()
    plan = res.decisiones.recomendada
    _, fin_d = rp.fechas(plan.programa)
    criticidad = dict(zip(rp.pendiente.ids, res.riesgo.por_plan["nada"].criticidad, strict=True))
    criticidad_d = dict(zip(rp.pendiente.ids, res.riesgo.por_plan[plan.id].criticidad, strict=True))
    costo = res.avance.costo_al(res.corte)
    filas = []
    for k, a in enumerate(red.actividades):
        pendiente = a.id in rp.pendiente.indice
        p = rp.programa.de(a.id) if pendiente else None
        filas.append(
            {
                "id": a.id,
                "nombre": a.nombre,
                "partida": a.partida,
                "recurso": a.recurso,
                "predecesoras": predecesoras(res, a.id),
                "presupuesto_bs": round(a.presupuesto),
                "duracion_base": r2(a.duracion),
                "inicio_base": r2(base.inicio_temprano[k]),
                "fin_base": r2(base.fin_temprano[k]),
                "holgura_total_base": r2(base.holgura_total[k]),
                "holgura_libre_base": r2(base.holgura_libre[k]),
                "critica_base": bool(base.critica[k]),
                "estado_al_corte": rp.estado(a.id),
                "avance_al_corte": r4(rp.progreso[k]),
                "costo_real_al_corte_bs": round(float(costo[k])),
                "inicio": r2(inicio[k]),
                "fin": r2(fin[k]),
                "holgura_total": r2(p["ht"]) if p else None,
                "holgura_libre": r2(p["hl"]) if p else None,
                "critica": bool(p is not None and p["ht"] <= 1e-6),
                "criticidad": r4(criticidad[a.id]) if pendiente else None,
                f"fin_{plan.id}": r2(fin_d[k]),
                f"criticidad_{plan.id}": r4(criticidad_d[a.id]) if pendiente else None,
                "acortable_sem": r2(a.acortable),
                "costo_acelerar_bs_sem": round(a.costo_acelerar),
            }
        )
    return filas


def filas_semanas(res: Resultado) -> list[dict[str, Any]]:
    semanas_p, ev_p, ac_p = res.proyeccion
    proy_ev = {int(s): v for s, v in zip(semanas_p, ev_p, strict=True)}
    proy_ac = {int(s): v for s, v in zip(semanas_p, ac_p, strict=True)}
    ultima = max(len(res.pv) - 1, int(semanas_p[-1]))
    filas = []
    for t in range(ultima + 1):
        filas.append(
            {
                "semana": t,
                "sabado": sabado(res.params.inicio, t).isoformat() if t >= 1 else res.params.inicio.isoformat(),
                "pv_bs": round(float(res.pv[min(t, len(res.pv) - 1)])),
                "ev_bs": round(float(res.ev[t])) if t <= res.corte else None,
                "ac_bs": round(float(res.ac[t])) if t <= res.corte else None,
                "ev_proyectado_bs": round(float(proy_ev[t])) if t in proy_ev else None,
                "ac_proyectado_bs": round(float(proy_ac[t])) if t in proy_ac else None,
                "lluvia": r4(res.avance.lluvia[t - 1]) if 1 <= t <= res.corte else None,
            }
        )
    return filas


def resumen_plan(res: Resultado, plan: Plan) -> dict[str, Any]:
    dec = res.decisiones
    cf = dec.costo(plan)
    c = res.riesgo.por_plan[plan.id]
    return {
        "id": plan.id,
        "nombre": plan.nombre,
        "disponible": plan.disponible,
        "fin": r2(plan.fin),
        "semana_fin": plan.semana_fin,
        "fecha_fin": sabado(res.params.inicio, plan.semana_fin).isoformat(),
        "semanas_atraso": cf.semanas_atraso,
        "costo_acelerar_bs": round(plan.costo_acelerar),
        "costo_renegociar_bs": round(plan.costo_renegociar),
        "costo_directo_bs": round(cf.directo),
        "gastos_generales_bs": round(cf.gastos_generales),
        "multa_bs": round(cf.multa),
        "costo_final_bs": round(cf.total),
        "p_a_tiempo": r4(c.p_a_tiempo(res.contractual)),
        "p50_fin": r2(c.percentil(0.5)),
        "p80_fin": r2(c.percentil(0.8)),
        "costo_esperado_bs": round(dec.esperado(plan).total),
        "ahorro_esperado_bs": round(dec.esperado(dec.plan("nada")).total - dec.esperado(plan).total),
        "criticas": list(plan.programa.criticas),
        "cambios": [
            {
                "id": ch.id,
                "como": ch.como,
                "antes_sem": r2(ch.antes),
                "despues_sem": r2(ch.despues),
                "costo_bs": round(ch.costo),
            }
            for ch in plan.cambios
        ],
    }


def filas_decisiones(res: Resultado) -> list[dict[str, Any]]:
    filas = []
    for plan in res.decisiones.planes:
        r = resumen_plan(res, plan)
        r["criticas"] = " ".join(r["criticas"])
        r["cambios"] = "; ".join(
            f"{c['id']} {c['como']}: {c['antes_sem']} → {c['despues_sem']} sem (Bs {c['costo_bs']})"
            for c in r["cambios"]
        )
        filas.append(r)
    return filas


def filas_aceleracion(res: Resultado) -> list[dict[str, Any]]:
    filas = []
    for nombre, curva in (("acelerar", res.decisiones.curva_acelerar), ("combinar", res.decisiones.curva_combinar)):
        for k, paso in enumerate(curva.pasos):
            filas.append(
                {
                    "curva": nombre,
                    "tramo": k,
                    "partidas": " ".join(paso.partidas),
                    "semanas_ganadas": r2(paso.semanas),
                    "costo_acumulado_bs": round(paso.costo),
                    "costo_por_semana_bs": round(paso.marginal),
                    "fin": r2(paso.fin),
                    "semana_fin": semana_de(paso.fin),
                    "cambia_ruta": paso.cambia_ruta,
                    "criticas": " ".join(paso.criticas),
                }
            )
    return filas


def filas_riesgo(res: Resultado) -> list[dict[str, Any]]:
    filas = []
    for nombre, curva in res.curvas_riesgo.items():
        for p in curva.puntos:
            filas.append(
                {
                    "curva": nombre,
                    "fin_cpm": r2(p.fin),
                    "costo_acelerar_bs": round(p.costo_acelerar),
                    "p_a_tiempo": r4(p.p_a_tiempo),
                    "p50_fin": r2(p.p50),
                    "p80_fin": r2(p.p80),
                    "costo_esperado_bs": round(p.costo_esperado),
                }
            )
    return filas


def filas_histograma(res: Resultado) -> list[dict[str, Any]]:
    semanas, conteos = res.riesgo.histograma()
    return [{"semana": s, **{p: conteos[p][i] for p in conteos}} for i, s in enumerate(semanas)]


def filas_criticidad(res: Resultado) -> list[dict[str, Any]]:
    rp = res.replan
    filas = []
    for k, a in enumerate(rp.pendiente.actividades):
        filas.append(
            {
                "id": a.id,
                "nombre": a.nombre,
                **{f"criticidad_{p}": r4(c.criticidad[k]) for p, c in res.riesgo.por_plan.items()},
            }
        )
    return filas


def filas_validacion(res: Resultado) -> list[dict[str, Any]]:
    v = res.validacion_obra
    filas = []
    for p in v.pronosticos:
        fila: dict[str, Any] = {
            "corte": p.corte,
            "avance_fisico": r4(p.avance),
            "avance_planificado": r4(p.avance_plan),
            "spi": r4(p.spi),
            "cpi": r4(p.cpi),
            "spi_t": r4(p.spi_t),
        }
        for m in METODOS_COSTO:
            fila[f"costo_{m}_bs"] = round(p.costo[m])
            fila[f"error_{m}"] = r4(p.costo[m] / v.costo_real - 1)
        for m in METODOS_FECHA:
            fila[f"fin_{m}"] = r2(p.fecha[m])
            fila[f"error_{m}_sem"] = r2(p.fecha[m] - v.fin_real)
        fila["costo_real_bs"] = round(v.costo_real)
        fila["fin_real"] = r2(v.fin_real)
        filas.append(fila)
    return filas


def filas_replicas(res: Resultado) -> list[dict[str, Any]]:
    v = res.validacion
    filas = []
    for m in METODOS_COSTO:
        for c in v.cortes:
            filas.append(
                {
                    "metodo": m,
                    "que": "costo",
                    "corte": c,
                    "error_absoluto_medio": r4(v.mape(m, (c,))),
                    "sesgo": r4(v.sesgo_costo(m, (c,))),
                    "unidad": "fracción del costo real",
                }
            )
    for m in METODOS_FECHA:
        for c in v.cortes:
            filas.append(
                {
                    "metodo": m,
                    "que": "fecha",
                    "corte": c,
                    "error_absoluto_medio": r2(v.mae(m, (c,))),
                    "sesgo": r2(v.sesgo_fecha(m, (c,))),
                    "unidad": "semanas",
                }
            )
    return filas


def filas_sensibilidad(res: Resultado) -> list[dict[str, Any]]:
    filas = []
    for e in res.sensibilidad.escenarios:
        filas.append(
            {
                "factor": e.factor,
                "nombre": NOMBRE_FACTOR[e.factor],
                "multiplicador": r4(e.multiplicador),
                "valor": r2(e.valor),
                "unidad": UNIDAD_FACTOR[e.factor],
                "ganador": e.ganador,
                "cambia": e.cambia,
                "ventaja_bs": round(e.ventaja),
                **{f"costo_{p}_bs": round(e.totales[p]) if p in e.totales else None for p in IDS},
            }
        )
    return filas


def filas_quiebres(res: Resultado) -> list[dict[str, Any]]:
    return [
        {
            "factor": q.factor,
            "nombre": NOMBRE_FACTOR[q.factor],
            "lado": q.lado,
            "rival": q.rival,
            "multiplicador": r4(q.multiplicador) if q.multiplicador is not None else None,
            "valor": r2(q.valor) if q.valor is not None else None,
            "unidad": UNIDAD_FACTOR[q.factor],
            "en_rango": q.en_rango,
        }
        for q in res.sensibilidad.todos
    ]


def filas_plan_fijo(res: Resultado) -> list[dict[str, Any]]:
    """El plan ya pagado, con la entrega adelantada de 0 semanas a las negociadas (vacío si no renegocia)."""
    p = res.sensibilidad.plan_fijo
    if p is None:
        return []
    return [
        {
            "semanas_de_adelanto": r2(c.semanas),
            "costo_pagado_bs": round(p.costo),
            "ahorro_contra_no_hacer_nada_bs": round(c.ahorro.media),
            "ic95_bajo_bs": round(c.ahorro.intervalo[0]),
            "ic95_alto_bs": round(c.ahorro.intervalo[1]),
            "alternativa": p.alternativa,
            "ventaja_contra_alternativa_bs": None
            if c.ventaja_alternativa is None
            else round(c.ventaja_alternativa.media),
        }
        for c in p.casos
    ]


def resumen_plan_fijo(res: Resultado) -> dict[str, Any] | None:
    p = res.sensibilidad.plan_fijo
    if p is None:
        return None
    return {
        "semanas_negociadas": r2(p.negociadas),
        "costo_pagado_bs": round(p.costo),
        "quiebre_semanas": None if p.quiebre is None else r2(p.quiebre),
        "alternativa": p.alternativa,
        "quiebre_alternativa_semanas": None if p.quiebre_alternativa is None else r2(p.quiebre_alternativa),
    }


def filas_frontera(res: Resultado) -> list[dict[str, Any]]:
    v = res.verificacion
    filas = []
    indices = {"acelerar": 0, "combinar": 0}
    for p in res.frontera:
        sim = v.curvas[p.curva][indices[p.curva]]
        indices[p.curva] += 1
        a = diferencia(v.planes["nada"].costo, sim.costo)
        filas.append(
            {
                "curva": p.curva,
                "costo_decision_bs": round(p.costo_decision),
                "fin_cpm": r2(p.fin_cpm),
                "semanas_esperadas": r2(p.semanas),
                "p_a_tiempo": r4(p.p_a_tiempo),
                "p50_fin": r2(p.p50),
                "costo_esperado_bs": round(p.costo_esperado),
                "eficiente": p.eficiente,
                "costo_por_semana_bs": None if p.costo_semana is None else round(p.costo_semana),
                "recomendado": p.recomendado,
                "ahorro_simulado_bs": round(a.media),
                "error_estandar_bs": round(a.error),
                "p_a_tiempo_simulado": r4(sim.p_a_tiempo(res.contractual)),
            }
        )
    return filas


def filas_verificacion(res: Resultado) -> list[dict[str, Any]]:
    v, dec = res.verificacion, res.decisiones
    nada_mc = dec.esperado(dec.plan("nada")).total
    filas = []
    for plan in dec.planes:
        if plan.id not in v.planes:
            continue
        s, c = v.planes[plan.id], res.riesgo.por_plan[plan.id]
        a = v.ahorro(plan.id)
        filas.append(
            {
                "id": plan.id,
                "costo_decision_bs": round(plan.costo_extra),
                "ahorro_montecarlo_bs": round(nada_mc - dec.esperado(plan).total),
                "ahorro_simulado_bs": round(a.media),
                "ic95_bajo_bs": round(a.intervalo[0]),
                "ic95_alto_bs": round(a.intervalo[1]),
                "costo_esperado_simulado_bs": round(s.esperado()),
                "p_a_tiempo_montecarlo": r4(c.p_a_tiempo(res.contractual)),
                "p_a_tiempo_simulado": r4(s.p_a_tiempo(res.contractual)),
                "p50_fin_montecarlo": r2(c.percentil(0.5)),
                "p50_fin_simulado": r2(s.percentil(0.5)),
                "futuros": v.futuros,
            }
        )
    return filas


def filas_aprende(res: Resultado) -> list[dict[str, Any]]:
    aj = res.ajuste
    clasicos = {p.corte: p for p in res.validacion_obra.pronosticos}
    filas = []
    for p in res.aprende:
        f = aj.banda_fecha(p.corte, p.fin)
        c = aj.banda_costo(p.corte, p.costo)
        clasico = clasicos.get(p.corte)
        filas.append(
            {
                "corte": p.corte,
                "partidas_observadas": p.n,
                "rendimiento": r4(p.rendimiento),
                "desvio_log": r4(p.desvio),
                "fin": r2(p.fin),
                "fin_bajo": r2(f[0]),
                "fin_medio": r2(f[1]),
                "fin_alto": r2(f[2]),
                "fin_es": r2(clasico.fecha["es"]) if clasico else None,
                "fin_cpm": r2(clasico.fecha["cpm"]) if clasico else None,
                "costo_bs": round(p.costo),
                "costo_bajo_bs": round(c[0]),
                "costo_medio_bs": round(c[1]),
                "costo_alto_bs": round(c[2]),
                "eac_bs": round(clasico.costo[res.formula]) if clasico else None,
                "fin_real": r2(res.validacion_obra.fin_real),
                "costo_real_bs": round(res.validacion_obra.costo_real),
            }
        )
    return filas


def filas_aprende_validacion(res: Resultado) -> list[dict[str, Any]]:
    v, aj = res.validacion, res.ajuste
    filas = []
    for m in ("es", "cpm", APRENDE_FECHA):
        for c in v.cortes:
            filas.append(
                {
                    "metodo": m,
                    "que": "fecha",
                    "corte": c,
                    "error_absoluto_medio": r2(v.mae(m, (c,))),
                    "sesgo": r2(v.sesgo_fecha(m, (c,))),
                    "cobertura_banda": r4(v.cobertura_banda(aj, c)) if m == APRENDE_FECHA else None,
                }
            )
    for m in (res.formula, APRENDE_COSTO):
        for c in v.cortes:
            filas.append(
                {
                    "metodo": m,
                    "que": "costo",
                    "corte": c,
                    "error_absoluto_medio": r4(v.mape(m, (c,))),
                    "sesgo": r4(v.sesgo_costo(m, (c,))),
                    "cobertura_banda": r4(v.cobertura_banda(aj, c, costo=True)) if m == APRENDE_COSTO else None,
                }
            )
    return filas


def filas_riesgo_partidas(res: Resultado) -> list[dict[str, Any]]:
    reco = res.decisiones.recomendada.id
    crit_n, crit_r = res.riesgo.por_plan["nada"].criticidad, res.riesgo.por_plan[reco].criticidad
    sens_n, sens_r = res.sensibilidad_partidas["nada"], res.sensibilidad_partidas[reco]
    return [
        {
            "id": a.id,
            "nombre": a.nombre,
            "criticidad_nada": r4(crit_n[k]),
            f"criticidad_{reco}": r4(crit_r[k]),
            "sensibilidad_nada": r4(sens_n[k]),
            f"sensibilidad_{reco}": r4(sens_r[k]),
        }
        for k, a in enumerate(res.replan.pendiente.actividades)
    ]


def resumen(res: Resultado) -> dict[str, Any]:
    """Las cifras principales de la corrida."""
    ind, lb, v, dec = res.indicadores, res.linea_base, res.validacion, res.decisiones
    reco = dec.recomendada
    return {
        "aviso": AVISO,
        "unidades": {
            "moneda": "Bs",
            "tiempo": "semanas desde el inicio de obra (la semana n va de t = n − 1 a t = n)",
            "horizonte": "semanal",
        },
        "semilla": res.params.semilla,
        "obra": {
            "partidas": len(res.red),
            "bac_bs": round(ind.bac),
            "inicio": res.params.inicio.isoformat(),
            "semanas_linea_base": res.semana_base,
            "semana_contractual": res.contractual,
            "gastos_generales_bs_sem": round(res.valor.gastos_generales),
            "multa_bs_sem": round(res.valor.multa),
        },
        "corte": {
            "semana": res.corte,
            "fecha": sabado(res.params.inicio, res.corte).isoformat(),
            "pv_bs": round(ind.pv),
            "ev_bs": round(ind.ev),
            "ac_bs": round(ind.ac),
            "cv_bs": round(ind.cv),
            "sv_bs": round(ind.sv),
            "spi": r4(ind.spi),
            "cpi": r4(ind.cpi),
            "es": r2(ind.es),
            "spi_t": r4(ind.spi_t),
            "ieac_t": r2(ind.ieac_t),
            "avance_fisico": r4(ind.avance_fisico),
            "avance_planificado": r4(ind.avance_plan),
            "eac_bs": {f: round(x) for f, x in ind.eac.items()},
            "etc_bs": {f: round(x) for f, x in ind.etc.items()},
            "vac_bs": {f: round(x) for f, x in ind.vac.items()},
            "eac_recomendada": res.formula,
            "fin_cpm": r2(res.replan.fin),
            "criticas": list(res.replan.programa.criticas),
        },
        "decisiones": {
            "recomendada": reco.id,
            "planes": [resumen_plan(res, p) for p in dec.planes],
        },
        "plan_fijo": resumen_plan_fijo(res),
        "linea_base": {
            "costo_regla_bs": round(lb.costo_regla),
            "costo_sin_valor_ganado_bs": round(lb.costo_sin_valor_ganado),
            "fin_regla": r2(lb.fecha_regla),
        },
        "validacion": {
            "replicas": v.n,
            "formula_elegida": v.formula_elegida,
            "fecha_elegida": v.fecha_elegida,
            "cobertura_p50": r4(v.cobertura(0.5)),
            "cobertura_p80": r4(v.cobertura(0.8)),
            "obra_costo_real_bs": round(res.avance.costo_final),
            "obra_fin_real": r2(res.avance.fin_obra),
            "obra_percentil_montecarlo": r4(res.percentil_real),
        },
        "aprende": {
            "previo": res.ajuste.previo,
            "ruido": res.ajuste.ruido,
            "contraccion": res.ajuste.contraccion,
            "obras_entrenamiento": res.ajuste.obras,
            "rendimiento_al_corte": r4(res.aprende_corte.rendimiento),
            "fin_al_corte": r2(res.aprende_corte.fin),
            "costo_al_corte_bs": round(res.aprende_corte.costo),
            "error_fecha_eleccion": {
                m: r2(res.validacion.mae(m, res.validacion.cortes_eleccion)) for m in ("es", "cpm", APRENDE_FECHA)
            },
            "error_costo_eleccion": {
                m: r4(res.validacion.mape(m, res.validacion.cortes_eleccion)) for m in (res.formula, APRENDE_COSTO)
            },
        },
        "verificacion": {
            "futuros": res.verificacion.futuros,
            "mejor_simulada": res.verificacion.mejor,
            "gana_la_recomendada": res.verificacion.gana,
            "frecuencia_mejor": r4(res.verificacion.frecuencia_mejor()),
            "ahorro_simulado_bs": round(res.verificacion.ahorro(reco.id).media),
        },
        "brecha": {
            "ahorro_montecarlo_bs": round(res.brecha.montecarlo),
            "ahorro_simulado_bs": round(res.brecha.simulado.media),
            "ahorro_simulado_ic95_bs": [round(x) for x in res.brecha.simulado.intervalo],
            "exceso_montecarlo": r4(res.brecha.exceso),
            "montecarlo_en_ic": res.brecha.dentro,
            "semanas_montecarlo": r4(res.brecha.semanas_montecarlo),
            "semanas_simuladas": r4(res.brecha.semanas_simuladas),
            "costo_directo_bs": round(res.brecha.directo),
            "fin_medio_montecarlo": {p: r4(x) for p, x in res.brecha.fin_montecarlo.items()},
            "fin_medio_simulado": {p: r4(x) for p, x in res.brecha.fin_simulado.items()},
            "suministro_confirmado": res.brecha.suministro,
            "cola_suministro_sem": r4(res.brecha.cola),
            "ahorro_sin_cola_bs": {p: round(x) for p, x in res.brecha.sin_cola.items()},
            "ahorro_escalado_bs": {p: round(x) for p, x in res.brecha.escalado.items()},
        },
        "escalada": {
            "factor": r4(res.escalada.factor),
            "recomendada": res.escalada.decisiones.recomendada.id,
            "misma_opcion": res.escalada.misma_opcion,
            "costo_decision_bs": round(res.escalada.decisiones.recomendada.costo_extra),
            "ahorro_simulado_bs": round(res.escalada.ahorro.media),
            "ahorro_simulado_ic95_bs": [round(x) for x in res.escalada.ahorro.intervalo],
            "diferencia_con_recomendada_bs": round(res.escalada.ventaja.media),
            "diferencia_ic95_bs": [round(x) for x in res.escalada.ventaja.intervalo],
            "p_a_tiempo_simulado": r4(res.escalada.simulada.p_a_tiempo(res.contractual)),
        },
    }


def _csv(ruta: Path, filas: Sequence[dict[str, Any]]) -> Path:
    # Con BOM: así Excel en español abre el CSV como UTF-8 y no rompe las tildes.
    with ruta.open("w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator="\n")
        escritor.writeheader()
        for fila in filas:
            escritor.writerow({k: "" if v is None else v for k, v in fila.items()})
    return ruta


def escribir_salidas(res: Resultado, directorio: Path) -> list[Path]:
    directorio.mkdir(parents=True, exist_ok=True)
    rutas = [
        _csv(directorio / "actividades.csv", filas_actividades(res)),
        _csv(directorio / "semanas.csv", filas_semanas(res)),
        _csv(directorio / "decisiones.csv", filas_decisiones(res)),
        _csv(directorio / "aceleracion.csv", filas_aceleracion(res)),
        _csv(directorio / "aceleracion_riesgo.csv", filas_riesgo(res)),
        _csv(directorio / "montecarlo.csv", filas_histograma(res)),
        _csv(directorio / "criticidad.csv", filas_criticidad(res)),
        _csv(directorio / "validacion.csv", filas_validacion(res)),
        _csv(directorio / "validacion_replicas.csv", filas_replicas(res)),
        _csv(directorio / "sensibilidad.csv", filas_sensibilidad(res)),
        _csv(directorio / "quiebres.csv", filas_quiebres(res)),
        _csv(directorio / "frontera.csv", filas_frontera(res)),
        _csv(directorio / "verificacion.csv", filas_verificacion(res)),
        _csv(directorio / "aprende.csv", filas_aprende(res)),
        _csv(directorio / "aprende_validacion.csv", filas_aprende_validacion(res)),
        _csv(directorio / "riesgo_partidas.csv", filas_riesgo_partidas(res)),
    ]
    if filas := filas_plan_fijo(res):  # sin renegociación no hay plan que incumplir
        rutas.append(_csv(directorio / "plan_fijo.csv", filas))
    ruta = directorio / "resumen.json"
    ruta.write_text(json.dumps(resumen(res), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    rutas.append(ruta)
    return rutas
