"""Misma semilla, mismo resultado; otra semilla, otra obra."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from obra.cli import main
from obra.config import escenario_rapido
from obra.pipeline import Resultado, ejecutar
from obra.salidas import resumen
from obra.web import obra_json


def test_dos_corridas_con_la_misma_semilla_dan_lo_mismo(resultado: Resultado) -> None:
    otra = ejecutar(escenario_rapido())
    np.testing.assert_array_equal(otra.avance.progreso, resultado.avance.progreso)
    np.testing.assert_array_equal(otra.riesgo.por_plan["nada"].fin, resultado.riesgo.por_plan["nada"].fin)
    assert json.dumps(obra_json(otra)) == json.dumps(obra_json(resultado))
    assert json.dumps(resumen(otra)) == json.dumps(resumen(resultado))


def test_build_dos_veces_da_archivos_identicos(tmp_path: Path) -> None:
    for carpeta in ("a", "b"):
        assert main(["build", "--rapido", "--salidas", str(tmp_path / carpeta)]) == 0
    archivos = sorted(p.name for p in (tmp_path / "a").iterdir())
    assert "resumen.json" in archivos
    for nombre in archivos:
        assert (tmp_path / "a" / nombre).read_bytes() == (tmp_path / "b" / nombre).read_bytes(), nombre


def test_otra_semilla_cambia_la_obra(resultado: Resultado) -> None:
    otra = ejecutar(escenario_rapido(semilla=1))
    assert otra.red.ids == resultado.red.ids  # la red es la misma
    assert otra.base.duracion == resultado.base.duracion
    assert not np.array_equal(otra.avance.lluvia, resultado.avance.lluvia)
    assert otra.avance.costo_final != resultado.avance.costo_final
