"""Línea de comandos: ``python -m obra {build,report,export-web}``.

Cada subcomando corre el cálculo completo (unos segundos, determinista con la semilla) y
escribe sus archivos, así ninguno depende de salidas viejas de otro.

Solo la corrida por defecto (semilla y corte por defecto, sin ``--rapido``) escribe en
``outputs/``, ``docs/img/`` y el README: con otra semilla, otro corte o ``--rapido``, lo que no se
indica con ``--salidas``, ``--figuras`` o ``--destino`` va a ``corridas/<semilla>_<corte>/``
(fuera de git), para no pisar las cifras versionadas.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from obra import __version__, config
from obra.config import Parametros, escenario_rapido
from obra.decisiones import NOMBRE
from obra.formato import bs, indice, millones, pct, semana_de
from obra.pipeline import Resultado, ejecutar
from obra.reporte import actualizar_readme, escribir_figuras, reporte_md
from obra.salidas import escribir_salidas
from obra.valor_ganado import NOMBRE_FORMULA
from obra.web import diferencias, exportar


def _argumentos() -> argparse.ArgumentParser:
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument("--semilla", type=int, default=config.SEMILLA, help="semilla de la simulación (%(default)s)")
    comun.add_argument("--corte", type=int, default=config.SEMANA_CORTE, help="semana de corte (%(default)s)")
    comun.add_argument(
        "--rapido",
        action="store_true",
        help="menos corridas y menos obras en la validación (pruebas); las cifras no son las del README",
    )

    parser = argparse.ArgumentParser(
        prog="python -m obra",
        description="Control de una obra en Santa Cruz de la Sierra: valor ganado, decisiones y riesgo "
        "(datos simulados).",
    )
    parser.add_argument("--version", action="version", version=f"obra {__version__}")
    sub = parser.add_subparsers(dest="comando", required=True)

    otra = f"; con otra semilla, otro corte o --rapido, {DIR_OTRAS}/<semilla>_<corte>/"
    build = sub.add_parser("build", parents=[comun], help="calcula todo y escribe outputs/")
    build.add_argument("--salidas", type=Path, help=f"carpeta de salida ({config.DIR_SALIDAS}{otra})")

    report = sub.add_parser("report", parents=[comun], help="figuras en docs/img/, outputs/reporte.md y el README")
    report.add_argument("--figuras", type=Path, help=f"carpeta de figuras ({config.DIR_FIGURAS}{otra})")
    report.add_argument("--salidas", type=Path, help=f"carpeta del reporte ({config.DIR_SALIDAS}{otra})")
    report.add_argument("--readme", type=Path, default=Path("README.md"), help="README con los bloques de cifras")

    web = sub.add_parser("export-web", parents=[comun], help="outputs/web/obra.json para la página")
    web.add_argument("--destino", type=Path, help=f"carpeta de salida ({config.DIR_WEB}{otra})")
    return parser


DIR_OTRAS = Path("corridas")  # las corridas que no son la del README (en .gitignore)


def carpeta(args: argparse.Namespace, opcion: str, por_defecto: Path, sub: str) -> Path:
    """La carpeta pedida con la opción; si no se pidió, la del repo o, si no es la corrida del README, otra."""
    pedida: Path | None = getattr(args, opcion)
    if pedida is not None:
        return pedida
    if _por_defecto(args):
        return por_defecto
    etiqueta = f"semilla-{args.semilla}_corte-{args.corte}" + ("_rapido" if args.rapido else "")
    return DIR_OTRAS / etiqueta / sub


def _por_defecto(args: argparse.Namespace) -> bool:
    """¿Es la corrida del README (semilla y corte por defecto, sin --rapido)?"""
    return not args.rapido and args.semilla == config.SEMILLA and args.corte == config.SEMANA_CORTE


def _correr(args: argparse.Namespace) -> Resultado:
    params = escenario_rapido(args.semilla) if args.rapido else Parametros(semilla=args.semilla)
    params = replace(params, corte=args.corte)
    inicio = time.perf_counter()
    res = ejecutar(params)
    ind, dec = res.indicadores, res.decisiones
    reco = dec.recomendada
    print(
        f"Obra (semilla {params.semilla}, corte en la semana {params.corte}"
        f"{', escenario rápido' if args.rapido else ''}): {len(res.red)} partidas, línea base de "
        f"{res.semana_base} semanas, contrato en la semana {res.contractual} ({time.perf_counter() - inicio:.1f} s)."
    )
    print(
        f"  Al corte: SPI {indice(ind.spi)}, CPI {indice(ind.cpi)}; EAC {millones(res.eac)} "
        f"({NOMBRE_FORMULA[res.formula]}); fin en la semana {semana_de(ind.ieac_t)} (earned schedule) "
        f"y {semana_de(res.replan.fin)} (CPM)."
    )
    print(
        f"  Recomendada: {NOMBRE[reco.id].lower()}, semana {reco.semana_fin}, costo final "
        f"{bs(dec.costo(reco).total)}; a tiempo en el {pct(res.riesgo.por_plan[reco.id].p_a_tiempo(res.contractual))} "
        "de las corridas."
    )
    return res


def build(args: argparse.Namespace) -> int:
    res = _correr(args)
    for ruta in escribir_salidas(res, carpeta(args, "salidas", config.DIR_SALIDAS, "outputs")):
        print(f"  {ruta}")
    return 0


def report(args: argparse.Namespace) -> int:
    res = _correr(args)
    dir_figuras = carpeta(args, "figuras", config.DIR_FIGURAS, "img")
    dir_salidas = carpeta(args, "salidas", config.DIR_SALIDAS, "outputs")
    figuras = escribir_figuras(res, dir_figuras)
    dir_salidas.mkdir(parents=True, exist_ok=True)
    ruta_md = dir_salidas / "reporte.md"
    raiz = dir_figuras if dir_figuras.is_absolute() else Path(os.path.relpath(dir_figuras, dir_salidas))
    ruta_md.write_text(reporte_md(res, figuras, raiz.as_posix()) + "\n", encoding="utf-8", newline="\n")
    for ruta in [*figuras, ruta_md]:
        print(f"  {ruta}")
    if not _por_defecto(args):
        print("  README sin tocar: solo la corrida por defecto da las cifras del README.")
    elif actualizar_readme(args.readme, res):
        print(f"  {args.readme} (bloques de cifras)")
    return 0


def export_web(args: argparse.Namespace) -> int:
    res = _correr(args)
    ruta, datos = exportar(res, carpeta(args, "destino", config.DIR_WEB, "web"))
    print(f"  {ruta}")
    problemas = diferencias(datos)
    if problemas:
        print("La forma del JSON no coincide con la documentada (src/obra/forma_obra.txt):", file=sys.stderr)
        for problema in problemas:
            print(f"  - {problema}", file=sys.stderr)
        return 1
    print("  Misma forma que la documentada en el README.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _argumentos().parse_args(argv)
    comandos = {"build": build, "report": report, "export-web": export_web}
    try:
        return comandos[args.comando](args)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
