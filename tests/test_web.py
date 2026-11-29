"""El JSON de la página: su forma es la documentada y sus cifras cuadran entre sí."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from obra.pipeline import Resultado
from obra.web import diferencias, forma_esperada, obra_json, rutas

README = Path(__file__).resolve().parents[1] / "README.md"


@pytest.fixture(scope="module")
def datos(resultado: Resultado) -> dict[str, Any]:
    return obra_json(resultado)


def test_la_forma_es_la_documentada(datos: dict[str, Any]) -> None:
    assert diferencias(datos) == []
    # Una clave de más o de menos se detecta.
    otro = dict(datos)
    otro["clave_nueva"] = 1
    assert diferencias(otro) == ["sobra $.clave_nueva"]
    del otro["clave_nueva"]
    del otro["corte"]
    assert "falta $.corte" in diferencias(otro)


def test_el_readme_documenta_cada_clave() -> None:
    """Cada clave de la forma aparece en la sección «Para el desarrollador de la página» del README."""
    texto = README.read_text(encoding="utf-8")
    seccion = texto[texto.index("## Para el desarrollador de la página") :]
    for ruta in forma_esperada():
        ultima = re.split(r"[.\[\]]+", ruta.rstrip("[]"))[-1]
        if ultima in ("$", "") or ultima in ("nada", "acelerar", "renegociar", "combinar", "FC", "CC"):
            continue
        assert re.search(rf"\b{re.escape(ultima)}\b", seccion), ruta


def test_las_cifras_cuadran(resultado: Resultado, datos: dict[str, Any]) -> None:
    actividades = datos["actividades"]
    assert len(actividades) == datos["proyecto"]["partidas"] == 30
    assert sum(a["presupuesto"] for a in actividades) == datos["proyecto"]["bac"] == datos["indicadores"]["bac"]
    semanas = datos["semanas"]
    assert [s["semana"] for s in semanas] == list(range(len(semanas)))
    pv = [s["pv"] for s in semanas]
    assert pv == sorted(pv)
    corte = datos["corte"]["semana"]
    assert semanas[corte]["ev"] == datos["indicadores"]["ev"]
    assert semanas[corte]["ac"] == datos["indicadores"]["ac"]
    assert semanas[corte + 1]["ev"] is None
    assert semanas[-1]["ev_proyectado"] == datos["proyecto"]["bac"]
    for a in actividades:
        assert a["inicio_base"] <= a["fin_base"]
        assert a["estado"] in ("terminada", "en curso", "sin empezar")
        assert (a["holgura"] is None) == (a["estado"] == "terminada")
        if a["estado"] != "sin empezar":
            assert a["inicio"] < corte
    criticas = {a["id"] for a in actividades if a["critica"]}
    assert criticas == set(datos["ruta_critica"])
    opciones = {o["id"]: o for o in datos["decisiones"]["opciones"]}
    reco = datos["decisiones"]["recomendada"]
    # La recomendada es la de menor costo final esperado (Monte Carlo), no la del cronograma solo.
    assert opciones[reco]["costo_esperado"] == min(o["costo_esperado"] for o in opciones.values())
    for o in opciones.values():
        assert o["ahorro_esperado"] == opciones["nada"]["costo_esperado"] - o["costo_esperado"]
    assert sum(datos["montecarlo"]["histograma"]["conteos"]["nada"]) == datos["montecarlo"]["corridas"]
    assert rutas(datos) <= forma_esperada()
