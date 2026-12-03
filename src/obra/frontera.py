"""La frontera costo-plazo: cuánto cuesta cada semana esperada que se gana.

Cada punto de las dos curvas de aceleración (sin renegociar y después de renegociar) es una
decisión posible: lo que cuesta decidir (renegociar más acelerar) y, con el Monte Carlo, las
semanas de obra esperadas, la probabilidad de cumplir el contrato y el costo final esperado.

Un punto es **eficiente** (de Pareto) si ningún otro termina antes, en promedio, por lo mismo o
menos. La frontera son los eficientes, del más barato al más caro; entre dos seguidos, el
**costo por semana ganada** es lo que se paga de más dividido por las semanas esperadas que se
ganan. Mientras ese costo sea menor que lo que vale una semana (gastos generales y, si hay
atraso, la multa esperada que se evita), conviene seguir: el punto de menor costo final esperado
es donde deja de convenir, y es la decisión recomendada.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from obra.decisiones import Decisiones
from obra.montecarlo import CurvaRiesgo

TOLERANCIA = 1e-6


@dataclass(frozen=True)
class PuntoFrontera:
    curva: str  # "acelerar" (sin renegociar) o "combinar" (después de renegociar)
    costo_decision: float  # renegociar + acelerar, Bs
    fin_cpm: float  # fin del cronograma
    semanas: float  # semanas de obra esperadas (Monte Carlo)
    p_a_tiempo: float
    p50: float
    costo_esperado: float  # costo final esperado, Bs
    eficiente: bool = False
    costo_semana: float | None = None  # Bs por semana esperada ganada desde el eficiente anterior
    recomendado: bool = False


def frontera(dec: Decisiones, curvas: dict[str, CurvaRiesgo]) -> tuple[PuntoFrontera, ...]:
    """Todos los puntos de las curvas, marcando los eficientes, su costo por semana y el recomendado."""
    reco = dec.recomendada.id
    curva_reco = "acelerar" if reco in ("nada", "acelerar") else "combinar"
    puntos: list[PuntoFrontera] = []
    for nombre, riesgo in curvas.items():
        curva, extra = dec.curva(nombre)
        elegido = None
        if nombre == curva_reco:
            elegido = dec.punto(nombre) if reco in ("acelerar", "combinar") else curva.inicio
        for p, r in zip(curva.candidatos, riesgo.puntos, strict=True):
            puntos.append(
                PuntoFrontera(
                    curva=nombre,
                    costo_decision=extra + p.costo,
                    fin_cpm=p.fin,
                    semanas=p.semanas,
                    p_a_tiempo=r.p_a_tiempo,
                    p50=r.p50,
                    costo_esperado=r.costo_esperado,
                    recomendado=p is elegido,
                )
            )
    orden = sorted(range(len(puntos)), key=lambda i: (puntos[i].costo_decision, puntos[i].semanas, i))
    salida = list(puntos)
    anterior: PuntoFrontera | None = None
    for i in orden:
        q = puntos[i]
        if anterior is not None and q.semanas >= anterior.semanas - TOLERANCIA:
            continue  # cuesta lo mismo o más y no termina antes: dominado
        costo_semana = (
            None if anterior is None else (q.costo_decision - anterior.costo_decision) / (anterior.semanas - q.semanas)
        )
        salida[i] = replace(q, eficiente=True, costo_semana=costo_semana)
        anterior = salida[i]
    return tuple(salida)
