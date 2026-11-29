"""La red de la obra: partidas, presupuesto y precedencias."""

from __future__ import annotations

from collections import defaultdict

import pytest

from obra.cpm import Programa
from obra.red import OBRA, Actividad, Red, Vinculo


def test_entre_25_y_35_partidas_con_ids_unicos(red: Red) -> None:
    assert 25 <= len(red) <= 35
    assert len(set(red.ids)) == len(red.ids)


def test_las_partidas_suman_el_presupuesto(red: Red) -> None:
    """La suma de las partidas es el BAC, y por capítulo también."""
    total = sum(a.presupuesto for a in OBRA)
    assert red.presupuesto_total == total == 19_880_000
    por_capitulo: dict[str, float] = defaultdict(float)
    for a in red.actividades:
        por_capitulo[a.partida] += a.presupuesto
    assert sum(por_capitulo.values()) == total
    # Las partidas típicas del edificio están todas.
    for capitulo in ("Movimiento de tierras", "Fundaciones", "Estructura", "Mampostería", "Instalaciones"):
        assert capitulo in por_capitulo
    for capitulo in ("Revoques", "Carpintería", "Acabados", "Ascensor", "Limpieza final"):
        assert capitulo in por_capitulo


def test_hay_comienzo_comienzo_con_desfase(red: Red) -> None:
    cc = [v for a in red.actividades for v in a.predecesoras if v.tipo == "CC"]
    assert cc
    assert all(v.desfase > 0 for v in cc)


def test_la_linea_base_dura_70_semanas(base: Programa) -> None:
    assert base.duracion == 70
    criticas = base.criticas
    assert criticas[0] == "A01"
    assert criticas[-1] == "A30"
    assert {"A05", "A06", "A07", "A08", "A09"} <= set(criticas)


def test_un_comienzo_comienzo_no_termina_antes_que_su_predecesora(red: Red, base: Programa) -> None:
    for j, a in enumerate(red.actividades):
        for v in a.predecesoras:
            i = red.indice[v.pred]
            if v.tipo == "CC":
                assert base.inicio_temprano[j] >= base.inicio_temprano[i] + v.desfase - 1e-9
                assert base.fin_temprano[j] >= base.fin_temprano[i] - 1e-9
            else:
                assert base.inicio_temprano[j] >= base.fin_temprano[i] + v.desfase - 1e-9


def test_un_ciclo_o_una_predecesora_que_no_existe_se_rechazan() -> None:
    a = Actividad("X", "x", "p", 1, 1, (Vinculo("Y"),), "r")
    b = Actividad("Y", "y", "p", 1, 1, (Vinculo("X"),), "r")
    with pytest.raises(ValueError, match="ciclo"):
        Red([a, b])
    with pytest.raises(ValueError, match="no está en la red"):
        Red([Actividad("X", "x", "p", 1, 1, (Vinculo("Z"),), "r")])
    with pytest.raises(ValueError, match="mismo id"):
        Red([Actividad("X", "x", "p", 1, 1, (), "r"), Actividad("X", "x", "p", 1, 1, (), "r")])


def test_los_datos_invalidos_se_rechazan() -> None:
    with pytest.raises(ValueError, match="desfase"):
        Vinculo("A", "CC", -1)
    with pytest.raises(ValueError, match="tipo"):
        Vinculo("A", "FF", 0)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="positivos"):
        Actividad("X", "x", "p", 0, 1, (), "r")
    with pytest.raises(ValueError, match="acortable"):
        Actividad("X", "x", "p", 2, 1, (), "r", acortable=2, costo_acelerar=1)
    with pytest.raises(ValueError, match="cuesta"):
        Actividad("X", "x", "p", 3, 1, (), "r", acortable=1)


def test_la_subred_deja_solo_las_precedencias_internas(red: Red) -> None:
    sub = red.sub(["A20", "A21", "A25", "A29"])
    assert sub.ids == ("A20", "A21", "A25", "A29")
    assert sub["A20"].predecesoras == ()  # A12 y A10 quedaron afuera
    assert [v.pred for v in sub["A25"].predecesoras] == ["A21"]
