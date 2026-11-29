"""Fixtures compartidas. La corrida rápida (menos réplicas y corridas) se calcula una vez por sesión."""

from __future__ import annotations

import numpy as np
import pytest

from obra.config import FLUJO_OBRA, Parametros, escenario_rapido
from obra.cpm import Programa, calcular
from obra.pipeline import Resultado, ejecutar
from obra.red import Red, obra
from obra.simulacion import Avance, eventos_del_caso, simular


@pytest.fixture(scope="session")
def red() -> Red:
    return obra()


@pytest.fixture(scope="session")
def base(red: Red) -> Programa:
    return calcular(red)


@pytest.fixture(scope="session")
def params() -> Parametros:
    return escenario_rapido()


@pytest.fixture(scope="session")
def avance(red: Red, params: Parametros) -> Avance:
    """La obra del caso simulada hasta el final (la misma que usa el pipeline)."""
    rng = np.random.default_rng([params.semilla, FLUJO_OBRA])
    return simular(red, params.simulacion, eventos_del_caso(params.eventos), params.inicio, rng)


@pytest.fixture(scope="session")
def resultado(params: Parametros) -> Resultado:
    return ejecutar(params)
