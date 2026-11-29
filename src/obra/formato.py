"""Cifras y fechas en español: punto de miles, coma decimal, "Bs" adelante y semanas de obra."""

from __future__ import annotations

import datetime as dt
import math

MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
MESES_EN = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def miles(valor: float) -> str:
    """1234567.8 -> "1.234.568"; los negativos llevan el signo menos tipográfico."""
    texto = f"{abs(round(valor)):,}".replace(",", ".")
    return f"−{texto}" if round(valor) < 0 else texto


def bs(valor: float) -> str:
    """1234567.8 -> "Bs 1.234.568"; -500 -> "−Bs 500"."""
    signo = "−" if round(valor) < 0 else ""
    return f"{signo}Bs {miles(abs(valor))}"


def millones(valor: float, decimales: int = 2) -> str:
    """19880000 -> "Bs 19,88 millones"."""
    signo = "−" if valor < 0 else ""
    return f"{signo}Bs {abs(valor) / 1e6:.{decimales}f} millones".replace(".", ",")


def decimal(valor: float, decimales: int = 1) -> str:
    """2.345 -> "2,3"; los negativos con el signo menos tipográfico."""
    texto = f"{abs(valor):.{decimales}f}".replace(".", ",")
    return f"−{texto}" if round(valor, decimales) < 0 else texto


def pct(fraccion: float, decimales: int = 1, signo: bool = False) -> str:
    """0.0751 -> "7,5 %"; con ``signo``, "+7,5 %" o "−7,5 %"."""
    texto = f"{abs(fraccion) * 100:.{decimales}f}".replace(".", ",")
    if signo:
        prefijo = "+" if round(fraccion * 100, decimales) >= 0 else "−"
        return f"{prefijo}{texto} %"
    return f"{'−' if round(fraccion * 100, decimales) < 0 else ''}{texto} %"


def indice(valor: float) -> str:
    """0.9234 -> "0,92" (SPI, CPI)."""
    return decimal(valor, 2)


def semana_de(t: float) -> int:
    """La semana de obra en que cae el instante ``t`` (en semanas desde el inicio).

    La semana n va de t = n − 1 a t = n: algo que termina en t = 73,2 termina en la
    semana 74; algo que termina justo en t = 70, en la semana 70.
    """
    return max(1, math.ceil(t - 1e-9))


def semanas(valor: float, decimales: int = 1) -> str:
    """2.0 -> "2 semanas"; 1.0 -> "1 semana"; 2.4 -> "2,4 semanas"."""
    if abs(valor - round(valor)) < 0.05:
        n = round(valor)
        return f"{miles(n)} {'semana' if abs(n) == 1 else 'semanas'}"
    return f"{decimal(valor, decimales)} semanas"


def sabado(inicio: dt.date, semana: int) -> dt.date:
    """El sábado (último día de trabajo) de la semana ``semana``; la obra empieza un lunes."""
    return inicio + dt.timedelta(days=7 * (semana - 1) + 5)


def fecha(dia: dt.date) -> str:
    """2027-07-17 -> "17 de julio de 2027"."""
    return f"{dia.day} de {MESES[dia.month - 1]} de {dia.year}"


def fecha_corta(dia: dt.date) -> str:
    """2027-07-17 -> "17-jul-2027"."""
    return f"{dia.day}-{MESES[dia.month - 1][:3]}-{dia.year}"


def fecha_en(dia: dt.date) -> str:
    """2027-07-17 -> "17 July 2027"."""
    return f"{dia.day} {MESES_EN[dia.month - 1]} {dia.year}"


def bs_en(valor: float) -> str:
    """1234567.8 -> "Bs 1,234,568"."""
    signo = "-" if round(valor) < 0 else ""
    return f"{signo}Bs {abs(round(valor)):,}"


def millones_en(valor: float, decimales: int = 2) -> str:
    """19880000 -> "Bs 19.88 million"."""
    return f"Bs {valor / 1e6:.{decimales}f} million"
