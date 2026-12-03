"""La línea de comandos de punta a punta, en el escenario rápido."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from obra.cli import main
from obra.pipeline import Resultado
from obra.reporte import BLOQUES, FIGURAS, actualizar_readme, marcas


def test_build_escribe_las_salidas(tmp_path: Path) -> None:
    assert main(["build", "--rapido", "--salidas", str(tmp_path)]) == 0
    nombres = (
        "actividades.csv",
        "semanas.csv",
        "decisiones.csv",
        "aceleracion.csv",
        "aceleracion_riesgo.csv",
        "montecarlo.csv",
        "criticidad.csv",
        "validacion.csv",
        "validacion_replicas.csv",
        "sensibilidad.csv",
        "quiebres.csv",
        "resumen.json",
    )
    for nombre in nombres:
        assert (tmp_path / nombre).stat().st_size > 0
    with (tmp_path / "actividades.csv").open(encoding="utf-8-sig") as archivo:  # con BOM, para Excel
        actividades = list(csv.DictReader(archivo))
    assert len(actividades) == 30
    assert sum(int(a["presupuesto_bs"]) for a in actividades) == 19_880_000
    resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    assert resumen["unidades"]["horizonte"] == "semanal"
    assert resumen["corte"]["semana"] == 40
    assert (tmp_path / "decisiones.csv").read_bytes()[:3] == b"\xef\xbb\xbf"
    with (tmp_path / "decisiones.csv").open(encoding="utf-8-sig") as archivo:
        decisiones = list(csv.DictReader(archivo))
    assert [d["id"] for d in decisiones] == ["nada", "acelerar", "renegociar", "combinar"]
    assert resumen["decisiones"]["recomendada"] == min(decisiones, key=lambda d: int(d["costo_esperado_bs"]))["id"]


def test_otra_corrida_no_pisa_las_salidas_del_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Con --rapido (u otra semilla u otro corte) y sin carpetas, nada va a outputs/ ni a docs/img/."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "README.md").write_text("<!-- cifras:inicio -->\n<!-- cifras:fin -->\n", encoding="utf-8")
    for comando in ("build", "report", "export-web"):
        assert main([comando, "--rapido", "--semilla", "7"]) == 0
    otra = tmp_path / "corridas" / "semilla-7_corte-40_rapido"
    assert (otra / "outputs" / "resumen.json").exists()
    assert (otra / "img" / "gantt.png").exists()
    assert (otra / "web" / "obra.json").exists()
    assert not (tmp_path / "outputs").exists()
    assert not (tmp_path / "docs").exists()
    # El reporte enlaza las figuras de su propia corrida.
    assert "](../img/gantt.png)" in (otra / "outputs" / "reporte.md").read_text(encoding="utf-8")


def test_report_escribe_figuras_y_no_toca_el_readme(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("<!-- cifras:inicio -->\n<!-- cifras:fin -->\n", encoding="utf-8")
    argumentos = ["report", "--rapido", "--figuras", str(tmp_path / "img"), "--salidas", str(tmp_path)]
    assert main([*argumentos, "--readme", str(readme)]) == 0
    for nombre in FIGURAS:
        assert (tmp_path / "img" / nombre).read_bytes()[:4] == b"\x89PNG"
    reporte = (tmp_path / "reporte.md").read_text(encoding="utf-8")
    for texto in ("SPI", "EAC 1 = BAC / CPI", "Quiebres", "Índice de criticidad", "obras simuladas"):
        assert texto in reporte
    assert readme.read_text(encoding="utf-8") == "<!-- cifras:inicio -->\n<!-- cifras:fin -->\n"


def test_export_web_compara_la_forma(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["export-web", "--rapido", "--destino", str(tmp_path)]) == 0
    assert "Misma forma" in capsys.readouterr().out
    datos = json.loads((tmp_path / "obra.json").read_text(encoding="utf-8"))
    assert len(datos["actividades"]) == 30


def test_un_corte_fuera_de_la_obra_es_un_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", "--rapido", "--corte", "200", "--salidas", "/nonexistent"]) == 2
    assert "corte" in capsys.readouterr().err


def test_readme_con_todos_los_bloques(tmp_path: Path, resultado: Resultado) -> None:
    """``actualizar_readme`` reemplaza cada bloque entre sus marcas y deja el resto igual."""
    partes = ["# Título", ""]
    for nombre in BLOQUES:
        inicio, fin = marcas(nombre)
        partes += [f"## {nombre or 'principal'}", inicio, "viejo", fin, "texto a mano", ""]
    readme = tmp_path / "README.md"
    readme.write_text("\n".join(partes), encoding="utf-8")
    assert actualizar_readme(readme, resultado)
    texto = readme.read_text(encoding="utf-8")
    assert "viejo" not in texto
    assert texto.count("texto a mano") == len(BLOQUES)
    assert "Cómo va" in texto
    assert "In English" in texto
    assert "**Decisión: " in texto
    # Sin el bloque principal no se toca nada.
    otro = tmp_path / "OTRO.md"
    otro.write_text("<!-- cifras-datos:inicio -->\nviejo\n<!-- cifras-datos:fin -->\n", encoding="utf-8")
    assert not actualizar_readme(otro, resultado)
    assert "viejo" in otro.read_text(encoding="utf-8")
