"""Exportación para la página: ``outputs/web/obra.json``.

La demo (https://nicolas-miranda-b.github.io/proyectos/obra/) dibuja un Gantt con la ruta
crítica, la curva S con la fecha de corte y las dos decisiones con su efecto en la fecha y el
costo. Este módulo escribe un solo JSON compacto y, al terminar, compara su estructura (claves
y tipos) con la forma documentada en el README (:data:`FORMA`): si una clave falta, sobra o
cambia de tipo, ``export-web`` falla.

Tiempos en semanas desde el inicio de obra (la semana n va de t = n − 1 a t = n; algo que
termina en t = 73,2 termina en la semana 74); montos en Bs enteros; fracciones entre 0 y 1.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from obra.config import Parametros
from obra.decisiones import Paso
from obra.formato import sabado, semana_de
from obra.linea_base import REGLA_COSTO, REGLA_FECHA
from obra.pipeline import Resultado
from obra.red import NOMBRE_TIPO
from obra.salidas import AVISO
from obra.sensibilidad import FACTORES, NOMBRE_FACTOR, UNIDAD_FACTOR
from obra.validacion import METODOS_COSTO, METODOS_FECHA, NOMBRE_METODO
from obra.valor_ganado import FORMULA_CORTA, FORMULAS, NOMBRE_FORMULA, SUPUESTO_FORMULA

ARCHIVO = "obra.json"
VERSION = 1


def _t(valor: float) -> float | None:
    """Un instante en semanas, con dos decimales (None si no aplica)."""
    return None if math.isnan(valor) else round(float(valor), 2)


def _f(valor: float) -> float:
    return round(float(valor), 4)


def _fecha(res: Resultado, semana: int) -> str:
    return sabado(res.params.inicio, semana).isoformat()


def actividades(res: Resultado) -> list[dict[str, Any]]:
    red, base, rp = res.red, res.base, res.replan
    inicio, fin = rp.fechas()
    costo = res.avance.costo_al(res.corte)
    salida = []
    for k, a in enumerate(red.actividades):
        pendiente = a.id in rp.pendiente.indice
        p = rp.programa.de(a.id) if pendiente else None
        estado = rp.estado(a.id)
        salida.append(
            {
                "id": a.id,
                "nombre": a.nombre,
                "partida": a.partida,
                "recurso": a.recurso,
                "predecesoras": [{"id": v.pred, "tipo": v.tipo, "desfase": v.desfase} for v in a.predecesoras],
                "inicio_base": _t(base.inicio_temprano[k]),
                "fin_base": _t(base.fin_temprano[k]),
                "holgura_base": _t(base.holgura_total[k]),
                "critica_base": bool(base.critica[k]),
                "inicio": _t(inicio[k]),
                "fin": _t(fin[k]),
                "inicio_es": "proyectado" if estado == "sin empezar" else "real",
                "fin_es": "real" if estado == "terminada" else "proyectado",
                "holgura": _t(p["ht"]) if p else None,
                "holgura_libre": _t(p["hl"]) if p else None,
                "critica": bool(p is not None and p["ht"] <= 1e-6),
                "presupuesto": round(a.presupuesto),
                "avance": _f(rp.progreso[k]),
                "costo_real": round(float(costo[k])),
                "estado": estado,
            }
        )
    return salida


def semanas(res: Resultado) -> list[dict[str, Any]]:
    semanas_p, ev_p, ac_p = res.proyeccion
    proy = {int(s): (ev, ac) for s, ev, ac in zip(semanas_p, ev_p, ac_p, strict=True)}
    ultima = max(len(res.pv) - 1, int(semanas_p[-1]))
    return [
        {
            "semana": t,
            "pv": round(float(res.pv[min(t, len(res.pv) - 1)])),
            "ev": round(float(res.ev[t])) if t <= res.corte else None,
            "ac": round(float(res.ac[t])) if t <= res.corte else None,
            "ev_proyectado": round(float(proy[t][0])) if t in proy else None,
            "ac_proyectado": round(float(proy[t][1])) if t in proy else None,
        }
        for t in range(ultima + 1)
    ]


def indicadores(res: Resultado) -> dict[str, Any]:
    ind = res.indicadores
    return {
        "bac": round(ind.bac),
        "pv": round(ind.pv),
        "ev": round(ind.ev),
        "ac": round(ind.ac),
        "cv": round(ind.cv),
        "sv": round(ind.sv),
        "spi": _f(ind.spi),
        "cpi": _f(ind.cpi),
        "eac": [
            {
                "id": f,
                "formula": FORMULA_CORTA[f],
                "nombre": NOMBRE_FORMULA[f],
                "supuesto": SUPUESTO_FORMULA[f],
                "valor": round(ind.eac[f]),
                "etc": round(ind.etc[f]),
                "vac": round(ind.vac[f]),
            }
            for f in FORMULAS
        ],
        "eac_recomendada": res.formula,
        "vac": round(ind.vac[res.formula]),
        "es": {
            "es": _t(ind.es),
            "at": ind.semana,
            "spi_t": _f(ind.spi_t),
            "ieac_t": _t(ind.ieac_t),
            "atraso": _t(ind.atraso_es),
            "semana_fin": semana_de(ind.ieac_t),
            "fecha_fin": _fecha(res, semana_de(ind.ieac_t)),
        },
        "cpm": {
            "fin": _t(res.replan.fin),
            "semana_fin": semana_de(res.replan.fin),
            "fecha_fin": _fecha(res, semana_de(res.replan.fin)),
        },
        "fecha_recomendada": res.validacion.fecha_elegida,
    }


def _tramo(paso: Paso) -> dict[str, Any]:
    return {
        "semanas": _t(paso.semanas),
        "costo": round(paso.costo),
        "costo_semana": round(paso.marginal),
        "partidas": list(paso.partidas),
        "fin": _t(paso.fin),
        "cambia_ruta": paso.cambia_ruta,
    }


def decisiones(res: Resultado) -> dict[str, Any]:
    dec = res.decisiones
    nada = dec.plan("nada")
    total_nada = dec.costo(nada).total
    esperado_nada = dec.esperado(nada).total
    opciones = []
    for plan in dec.planes:
        cf = dec.costo(plan)
        c = res.riesgo.por_plan[plan.id]
        opciones.append(
            {
                "id": plan.id,
                "nombre": plan.nombre,
                "disponible": plan.disponible,
                "costo_final": round(cf.total),
                "costo_directo": round(cf.directo),
                "costo_extra": round(plan.costo_extra),
                "gastos_generales": round(cf.gastos_generales),
                "multa": round(cf.multa),
                "fin": _t(plan.fin),
                "semana_fin": plan.semana_fin,
                "fecha_fin": _fecha(res, plan.semana_fin),
                "semanas_ganadas": nada.semana_fin - plan.semana_fin,
                "ahorro": round(total_nada - cf.total),
                "p_a_tiempo": _f(c.p_a_tiempo(res.contractual)),
                "p50": _t(c.percentil(0.5)),
                "p80": _t(c.percentil(0.8)),
                "costo_esperado": round(dec.esperado(plan).total),
                "ahorro_esperado": round(esperado_nada - dec.esperado(plan).total),
                "ruta_critica": list(plan.programa.criticas),
                "cambios": [
                    {
                        "id": ch.id,
                        "nombre": res.red[ch.id].nombre,
                        "como": ch.como,
                        "antes": _t(ch.antes),
                        "despues": _t(ch.despues),
                        "costo": round(ch.costo),
                    }
                    for ch in plan.cambios
                ],
            }
        )
    con_riesgo: dict[str, Any] = {"acelerar": None, "combinar": None}
    for nombre, curva in res.curvas_riesgo.items():
        objetivo = curva.para(res.params.riesgo.objetivo)
        con_riesgo[nombre] = {
            "optimo": {
                "fin": _t(curva.optimo.fin),
                "costo_acelerar": round(curva.optimo.costo_acelerar),
                "p_a_tiempo": _f(curva.optimo.p_a_tiempo),
                "costo_esperado": round(curva.optimo.costo_esperado),
            },
            "objetivo": None
            if objetivo is None
            else {
                "fin": _t(objetivo.fin),
                "costo_acelerar": round(objetivo.costo_acelerar),
                "p_a_tiempo": _f(objetivo.p_a_tiempo),
                "costo_esperado": round(objetivo.costo_esperado),
            },
        }
    return {
        "recomendada": dec.recomendada.id,
        "semana_contractual": res.contractual,
        "valor_semana": {"gastos_generales": round(res.valor.gastos_generales), "multa": round(res.valor.multa)},
        "renegociar": {
            "id": dec.renegociar_actividad,
            "semanas": _t(dec.renegociar_semanas),
            "costo": round(res.params.decision.renegociar_costo_bs),
        },
        "opciones": opciones,
        "aceleracion": {
            "acelerar": [_tramo(p) for p in dec.curva_acelerar.pasos],
            "combinar": [_tramo(p) for p in dec.curva_combinar.pasos],
        },
        "con_riesgo": {"probabilidad_objetivo": res.params.riesgo.objetivo, **con_riesgo},
    }


def montecarlo(res: Resultado) -> dict[str, Any]:
    rg = res.riesgo
    semanas_h, conteos = rg.histograma()
    reco = res.decisiones.recomendada.id
    nada, rec = rg.por_plan["nada"], rg.por_plan[reco]
    return {
        "corridas": rg.corridas,
        "semilla": res.params.semilla,
        "semana_contractual": res.contractual,
        "histograma": {"semanas": semanas_h, "conteos": conteos},
        "p_a_tiempo": {p: _f(c.p_a_tiempo(res.contractual)) for p, c in rg.por_plan.items()},
        "p50": {p: _t(c.percentil(0.5)) for p, c in rg.por_plan.items()},
        "p80": {p: _t(c.percentil(0.8)) for p, c in rg.por_plan.items()},
        "criticidad": [
            {"id": a.id, "nombre": a.nombre, "nada": _f(nada.criticidad[k]), "recomendada": _f(rec.criticidad[k])}
            for k, a in enumerate(res.replan.pendiente.actividades)
        ],
        "percentil_real": _f(res.percentil_real),
    }


def linea_base(res: Resultado) -> dict[str, Any]:
    lb, ind, av = res.linea_base, res.indicadores, res.avance
    return {
        "costo": {
            "regla": REGLA_COSTO,
            "valor": round(lb.costo_regla),
            "sin_valor_ganado": round(lb.costo_sin_valor_ganado),
            "eac": round(res.eac),
            "real": round(av.costo_final),
        },
        "fecha": {
            "regla": REGLA_FECHA,
            "fin": _t(lb.fecha_regla),
            "earned_schedule": _t(ind.ieac_t),
            "cpm": _t(res.replan.fin),
            "real": _t(av.fin_obra),
        },
    }


def validacion(res: Resultado) -> dict[str, Any]:
    vo, vr = res.validacion_obra, res.validacion
    return {
        "obra": {
            "costo_real": round(vo.costo_real),
            "fin_real": _t(vo.fin_real),
            "cortes": [
                {
                    "corte": p.corte,
                    "avance": _f(p.avance),
                    "costo": {m: round(p.costo[m]) for m in METODOS_COSTO},
                    "fin": {m: _t(p.fecha[m]) for m in METODOS_FECHA},
                }
                for p in vo.pronosticos
            ],
        },
        "replicas": {
            "n": vr.n,
            "cortes": list(vr.cortes),
            "costo": [
                {
                    "id": m,
                    "nombre": NOMBRE_METODO[m],
                    "error": [_f(vr.mape(m, (c,))) for c in vr.cortes],
                    "sesgo": [_f(vr.sesgo_costo(m, (c,))) for c in vr.cortes],
                }
                for m in METODOS_COSTO
            ],
            "fecha": [
                {
                    "id": m,
                    "nombre": NOMBRE_METODO[m],
                    "error": [_t(vr.mae(m, (c,))) for c in vr.cortes],
                    "sesgo": [_t(vr.sesgo_fecha(m, (c,))) for c in vr.cortes],
                }
                for m in METODOS_FECHA
            ],
            "cobertura_p50": _f(vr.cobertura(0.5)),
            "cobertura_p80": _f(vr.cobertura(0.8)),
        },
        "formula_elegida": vr.formula_elegida,
        "fecha_elegida": vr.fecha_elegida,
    }


def sensibilidad(res: Resultado) -> dict[str, Any]:
    s = res.sensibilidad
    return {
        "recomendada": s.recomendada,
        "factores": [
            {
                "id": f,
                "nombre": NOMBRE_FACTOR[f],
                "unidad": UNIDAD_FACTOR[f],
                "valores": [
                    {
                        "mult": _f(e.multiplicador),
                        "valor": round(e.valor, 2),
                        "ganador": e.ganador,
                        "ventaja": round(e.ventaja),
                    }
                    for e in s.de(f)
                ],
                "quiebres": [
                    {
                        "lado": q.lado,
                        "rival": q.rival,
                        "mult": None if q.multiplicador is None else _f(q.multiplicador),
                        "valor": None if q.valor is None else round(q.valor, 2),
                        "en_rango": q.en_rango,
                    }
                    for q in s.quiebres
                    if q.factor == f
                ],
            }
            for f in FACTORES
            if s.de(f)
        ],
    }


def supuestos(params: Parametros, res: Resultado) -> list[dict[str, Any]]:
    c, d, e = params.costo, params.decision, params.eventos
    acelerables = [a for a in res.red.actividades if a.acortable > 0]
    return [
        {
            "nombre": "Presupuesto de las partidas (BAC, costo directo)",
            "valor": round(res.red.presupuesto_total),
            "unidad": "Bs",
            "tipo": "supuesto",
            "donde": "red.py: OBRA",
        },
        {
            "nombre": "Partidas de la obra",
            "valor": len(res.red),
            "unidad": "partidas",
            "tipo": "supuesto",
            "donde": "red.py: OBRA",
        },
        {
            "nombre": "Duración de la línea base del cronograma",
            "valor": res.semana_base,
            "unidad": "semanas",
            "tipo": "supuesto",
            "donde": "red.py: OBRA",
        },
        {
            "nombre": "Fecha contractual",
            "valor": res.contractual,
            "unidad": "semana",
            "tipo": "supuesto",
            "donde": "config.py: SupuestosCosto.holgura_contractual_sem",
        },
        {
            "nombre": "Inicio de obra",
            "valor": params.inicio.isoformat(),
            "unidad": "fecha",
            "tipo": "supuesto",
            "donde": "config.py: INICIO_OBRA",
        },
        {
            "nombre": "Semana de corte",
            "valor": params.corte,
            "unidad": "semana",
            "tipo": "escenario",
            "donde": "config.py: SEMANA_CORTE",
        },
        {
            "nombre": "Gastos generales",
            "valor": round(c.gastos_generales_bs_sem),
            "unidad": "Bs por semana",
            "tipo": "supuesto",
            "donde": "config.py: SupuestosCosto",
        },
        {
            "nombre": "Multa por atraso",
            "valor": round(c.multa_bs_sem),
            "unidad": "Bs por semana de atraso",
            "tipo": "supuesto",
            "donde": "config.py: SupuestosCosto",
        },
        {
            "nombre": "Costo de acelerar una partida",
            "valor": [
                round(min(a.costo_acelerar for a in acelerables)),
                round(max(a.costo_acelerar for a in acelerables)),
            ],
            "unidad": "Bs por semana (mínimo y máximo)",
            "tipo": "supuesto",
            "donde": "red.py: costo_acelerar",
        },
        {
            "nombre": "Semanas que gana la entrega al renegociar",
            "valor": d.renegociar_semanas,
            "unidad": "semanas",
            "tipo": "supuesto",
            "donde": "config.py: SupuestosDecision",
        },
        {
            "nombre": "Costo de renegociar el ascensor",
            "valor": round(d.renegociar_costo_bs),
            "unidad": "Bs",
            "tipo": "supuesto",
            "donde": "config.py: SupuestosDecision",
        },
        {
            "nombre": "Rendimiento de la obra (duración real / planificada)",
            "valor": e.productividad_comun,
            "unidad": "factor",
            "tipo": "simulado",
            "donde": "config.py: EventosObra",
        },
        {
            "nombre": "Sobrecosto común, del acero y de lo importado",
            "valor": [e.sobrecosto_comun, e.sobrecosto_acero, e.sobrecosto_importado],
            "unidad": "fracción",
            "tipo": "simulado",
            "donde": "config.py: EventosObra",
        },
        {
            "nombre": "Atraso del ascensor",
            "valor": e.atraso_ascensor_sem,
            "unidad": "semanas",
            "tipo": "simulado",
            "donde": "config.py: EventosObra",
        },
        {
            "nombre": "Semana del aviso del atraso",
            "valor": e.aviso_ascensor_semana,
            "unidad": "semana",
            "tipo": "simulado",
            "donde": "config.py: EventosObra",
        },
        {
            "nombre": "Probabilidad de lluvia por mes (ene a dic)",
            "valor": list(params.simulacion.prob_lluvia),
            "unidad": "fracción de semanas",
            "tipo": "simulado",
            "donde": "config.py: SupuestosSimulacion",
        },
        {
            "nombre": "Corridas del Monte Carlo",
            "valor": params.riesgo.corridas,
            "unidad": "corridas",
            "tipo": "método",
            "donde": "config.py: SupuestosRiesgo",
        },
        {
            "nombre": "Optimista y pesimista PERT por tipo de partida",
            "valor": "; ".join(f"{tipo}: −{opt:.0%} / +{pes:.0%}" for tipo, opt, pes in params.riesgo.pert),
            "unidad": "fracción de lo que falta",
            "tipo": "supuesto",
            "donde": "config.py: SupuestosRiesgo",
        },
        {
            "nombre": "Obras simuladas para validar",
            "valor": params.validacion.replicas.n,
            "unidad": "obras",
            "tipo": "simulado",
            "donde": "config.py: SupuestosReplicas",
        },
    ]


def obra_json(res: Resultado) -> dict[str, Any]:
    """El JSON que consume la página. Su forma está en el README y en :data:`FORMA`."""
    ind = res.indicadores
    return {
        "version": VERSION,
        "aviso": AVISO,
        "unidades": {
            "moneda": "Bs",
            "tiempo": "semanas desde el inicio de obra; la semana n va de t = n − 1 a t = n",
            "horizonte": "semanal",
        },
        "proyecto": {
            "nombre": "Edificio de departamentos de planta baja y 8 pisos",
            "ciudad": "Santa Cruz de la Sierra, Bolivia",
            "inicio": res.params.inicio.isoformat(),
            "semanas_base": res.semana_base,
            "semana_contractual": res.contractual,
            "fecha_contractual": _fecha(res, res.contractual),
            "bac": round(ind.bac),
            "partidas": len(res.red),
        },
        "corte": {
            "semana": res.corte,
            "fecha": _fecha(res, res.corte),
            "avance_fisico": _f(ind.avance_fisico),
            "avance_planificado": _f(ind.avance_plan),
        },
        "actividades": actividades(res),
        "tipos_precedencia": NOMBRE_TIPO,
        "ruta_critica": list(res.replan.programa.criticas),
        "ruta_critica_base": list(res.base.criticas),
        "semanas": semanas(res),
        "indicadores": indicadores(res),
        "decisiones": decisiones(res),
        "montecarlo": montecarlo(res),
        "linea_base": linea_base(res),
        "validacion": validacion(res),
        "sensibilidad": sensibilidad(res),
        "supuestos": supuestos(res.params, res),
    }


def estructura(valor: Any) -> Any:
    """Forma de un valor JSON: claves de los objetos y tipo de las hojas (las listas juntan sus formas)."""
    if isinstance(valor, dict):
        return {clave: estructura(v) for clave, v in valor.items()}
    if isinstance(valor, list):
        formas: list[Any] = []
        for v in valor:
            forma = estructura(v)
            if forma not in formas:
                formas.append(forma)
        return formas
    if isinstance(valor, bool):
        return "booleano"
    if isinstance(valor, int | float):
        return "número"
    if valor is None:
        return "nulo"
    return "texto"


def rutas(valor: Any, ruta: str = "$") -> set[str]:
    """Todas las rutas de claves de un JSON: ``$.actividades[].id`` (en las listas se juntan sus elementos)."""
    salida = {ruta}
    if isinstance(valor, dict):
        for clave, v in valor.items():
            salida |= rutas(v, f"{ruta}.{clave}")
    elif isinstance(valor, list):
        for v in valor:
            salida |= rutas(v, f"{ruta}[]")
    return salida


def vacias(valor: Any, ruta: str = "$") -> set[str]:
    """Las rutas que valen ``null`` o una lista vacía: lo que cuelga de ellas puede faltar."""
    if valor is None or valor == []:
        return {ruta}
    salida: set[str] = set()
    if isinstance(valor, dict):
        for clave, v in valor.items():
            salida |= vacias(v, f"{ruta}.{clave}")
    elif isinstance(valor, list):
        for v in valor:
            salida |= vacias(v, f"{ruta}[]")
    return salida


# Las rutas de claves que la página puede usar. Si cambian, se actualiza el README («Para el
# desarrollador de la página») y esta lista; ``export-web`` y las pruebas fallan si no coinciden.
FORMA_ARCHIVO = Path(__file__).with_name("forma_obra.txt")


def forma_esperada() -> set[str]:
    return {linea.strip() for linea in FORMA_ARCHIVO.read_text(encoding="utf-8").splitlines() if linea.strip()}


def diferencias(datos: dict[str, Any]) -> list[str]:
    """Rutas que faltan o sobran respecto de la forma documentada.

    Lo que cuelga de un valor ``null`` o de una lista vacía puede faltar (por ejemplo, el punto
    de aceleración que llega al 80 % cuando ninguno llega).
    """
    reales, esperadas, nulas = rutas(datos), forma_esperada(), vacias(datos)
    faltan = [r for r in sorted(esperadas - reales) if not any(r.startswith((f"{n}.", f"{n}[]")) for n in nulas)]
    return [f"falta {r}" for r in faltan] + [f"sobra {r}" for r in sorted(reales - esperadas)]


def exportar(res: Resultado, destino: Path) -> tuple[Path, dict[str, Any]]:
    destino.mkdir(parents=True, exist_ok=True)
    datos = obra_json(res)
    ruta = destino / ARCHIVO
    ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return ruta, datos
