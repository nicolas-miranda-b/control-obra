# Reporte de la obra

> Datos simulados con semilla fija: la obra, su avance, sus costos y sus atrasos. Presupuesto, plazos, multa y costos de acelerar: supuestos.

Generado por `python -m obra report`. Se regenera igual con `make reproducir`.

**Decisión: renegociar la entrega del ascensor y acelerar contrapisos y carpetas (A19) 2 semanas y pintura interior (A25) 0,5 semanas.** Cuesta Bs 208.108 y, aplicada a la obra simulada en 300 futuros desde la semana 40, ahorra **Bs 305.559** (IC 95 %: Bs 296.226 a Bs 314.892) frente a no hacer nada. El Monte Carlo PERT con que se eligió prometía Bs 332.460: un 9 % más, fuera de ese intervalo. No asegura el plazo. **Depende de que el proveedor cumpla:** si el proveedor adelanta la entrega menos de 2,1 de las 6 semanas negociadas, el plan ya pagado cuesta más que no hacer nada.

| A la semana 40 | Obra simulada (semilla 20261129); precios, plazos y multa, supuestos |
| --- | --- |
| Cómo va la obra | 3,8 semanas de atraso (earned schedule), **SPI 0,88 y CPI 0,92**; sin decidir nada termina en la semana 78, con el contrato en la 72 |
| Decisión y costo | Renegociar y acelerar: **Bs 208.108** (Bs 95.000 la renegociación y Bs 113.108 acelerar); el cronograma pasa de la semana 78 a la 72 |
| Ahorro frente a no hacer nada | **Bs 305.559** (IC 95 %: Bs 296.226 a Bs 314.892) en la obra simulada, donde es la más barata de las cuatro opciones en el 96 % de los futuros. El Monte Carlo prometía Bs 332.460: un 9 % más, fuera de ese intervalo |
| Probabilidad de cumplir el contrato | 6,2 % según el Monte Carlo y 22 % en la obra simulada: no asegura la fecha, achica la multa esperada |
| La semana siguiente | Hasta aquí, cada semana esperada que se gana cuesta como mucho Bs 64.873; la siguiente costaría Bs 111.695, más que los Bs 100.000 que vale como máximo una semana de atraso (gastos generales y multa) |
| Si el proveedor no cumple | El plan cuesta lo mismo (Bs 208.108) si el proveedor no cumple. Si el proveedor adelanta la entrega menos de 2,1 de las 6 semanas negociadas, **cuesta más que no hacer nada**; si no la adelanta nada, se pierden Bs 208.108. Con menos de 2,9 semanas, habría convenido acelerar partidas críticas sin renegociar |
| Qué la cambiaría | El quiebre más cercano: si acelerar costara 2,23 veces lo supuesto (+123 %), conviene renegociar el ascensor sin acelerar |

## Recomendación

Semilla 20261129. Montos en **Bs**; tiempo en **semanas de obra** (horizonte semanal). **La obra, su avance, sus costos y sus atrasos son simulados; presupuesto, plazos, multa y costos de acelerar, supuestos.**

**Renegociar la entrega del ascensor y acelerar contrapisos y carpetas (A19) 2 semanas y pintura interior (A25) 0,5 semanas.** Cuesta Bs 208.108 (Bs 95.000 la renegociación y Bs 113.108 acelerar) y adelanta el fin del cronograma de la semana 78 a la **72** (la fecha contractual). **Ahorra Bs 305.559 (IC 95 %: Bs 296.226 a Bs 314.892)** frente a no hacer nada: es el promedio de aplicarla a la obra simulada en 300 futuros desde la semana 40, donde es la más barata de las cuatro en el 96 % de los futuros y termina a tiempo en el 22 %. El Monte Carlo de 5.000 corridas con que se eligió prometía más: bajar el costo final esperado de Bs 25.312.151 a Bs 24.979.691, un ahorro de Bs 332.460 (un 9 % más, fuera de ese intervalo), porque en promedio la obra terminaría 5,4 semanas antes (Bs 216.232 de gastos generales) y pagaría 5,4 semanas menos de multa (Bs 324.336); en la simulación gana 5,1 semanas (ver «La decisión, simulada»). Según el Monte Carlo termina a tiempo en el 6,2 % de las corridas, con la mediana en la semana 74: no asegura la fecha contractual, achica la multa esperada. **Depende de que el proveedor cumpla:** si el proveedor adelanta la entrega menos de 2,1 de las 6 semanas negociadas, el plan ya pagado cuesta más que no hacer nada.

**Cómo va (semana 40, 28 de noviembre de 2026).** Va 3,8 semanas atrasada (earned schedule) y un 9,3 % por encima del presupuesto de lo hecho: **SPI 0,88 y CPI 0,92**. Hizo el 49,4 % de la obra (en Bs de presupuesto) cuando la línea base decía 56,3 %, y gastó Bs 10.721.574 en lo que estaba presupuestado en Bs 9.811.958.

**Cuánto va a costar y cuándo termina, sin decidir nada.** Costo directo final: **Bs 21,72 millones** (EAC 1 = BAC / CPI, la fórmula que mejor acierta en la validación), Bs 1.842.971 más que el presupuesto. Fin: **semana 78 (21 de agosto de 2027)** según earned schedule, 6 semanas después de la fecha contractual (semana 72); la replanificación CPM, que ya sabe del atraso del ascensor, da la semana 78. La ruta crítica de lo que falta es ascensores: fabricación e importación (A26), ascensores: montaje y puesta en marcha (A27) y limpieza final y entrega (A30). El pronóstico que aprende del avance (validado fuera de muestra, ver «Pronóstico que aprende») da la semana 78 y Bs 21,47 millones.

**Por qué.** **Acelerar sola** acorta ascensores: montaje y puesta en marcha (A27) 2 semanas por Bs 110.000 y lleva el fin del cronograma de 77,4 a 75,4 semanas: de la semana 78 a la 76. No da para más: la ruta crítica pasa por ascensores: fabricación e importación (A26) y limpieza final y entrega (A30), que no se aceleran: acelerando todo lo posible, el fin se adelanta como mucho 2 semanas. **Renegociar sola** cuesta Bs 95.000 y adelanta la entrega del ascensor 6 semanas, pero la obra gana 3,5 semanas (semana 74): aparece otra ruta crítica, la de contrapisos y carpetas (A19), pisos y revestimientos cerámicos (A22) y pintura interior (A25). **La combinación** renegocia y, con el ascensor fuera de la ruta crítica, acelera contrapisos y carpetas (A19) 2 semanas y pintura interior (A25) 0,5 semanas por Bs 113.108: el cronograma termina en la semana 72 (71,4), el punto de la curva de menor costo final esperado. Ahí deja de convenir: llevar el cronograma a la semana 71 costaría Bs 44.968 más (hay que acelerar pintura interior (A25) y ascensores: montaje y puesta en marcha (A27) a la vez) y bajaría los gastos generales y la multa esperados solo Bs 39.924.

**Las cuatro opciones, recalculando el CPM desde el corte y con el riesgo de lo que falta (Monte Carlo de 5.000 corridas):**

|  | No hacer nada | Acelerar partidas críticas | Renegociar el ascensor | **Renegociar y acelerar** |
| --- | ---: | ---: | ---: | ---: |
| Costo de la decisión | Bs 0 | Bs 110.000 | Bs 95.000 | Bs 208.108 |
| Semana de fin del cronograma | 78 | 76 | 74 | 72 |
| Fecha de fin del cronograma | 21 de agosto de 2027 | 7 de agosto de 2027 | 24 de julio de 2027 | 10 de julio de 2027 |
| Probabilidad de cumplir el contrato | 0,0 % | 0,0 % | 0,0 % | 6,2 % |
| Semana de fin: mediana y P80 | 79 y 80 | 77 y 78 | 76 y 77 | 74 y 74 |
| Costo directo (EAC + decisión) | Bs 21.722.971 | Bs 21.832.971 | Bs 21.817.971 | Bs 21.931.079 |
| Gastos generales esperados | Bs 3.163.672 | Bs 3.085.520 | Bs 3.037.776 | Bs 2.947.440 |
| Multa esperada | Bs 425.508 | Bs 308.280 | Bs 236.664 | Bs 101.172 |
| **Costo final esperado** | **Bs 25.312.151** | **Bs 25.226.771** | **Bs 25.092.411** | **Bs 24.979.691** |
| Ahorro esperado según el Monte Carlo | Bs 0 | Bs 85.380 | Bs 219.740 | Bs 332.460 |
| **Ahorro en la obra simulada, 300 futuros (IC 95 %)** | **—** | **Bs 86.000 (79.604 a 92.396)** | **Bs 169.333 (157.216 a 181.450)** | **Bs 305.559 (296.226 a 314.892)** |
| Costo final si todo sale según el cronograma | Bs 25.202.971 | Bs 25.112.971 | Bs 24.897.971 | Bs 24.811.079 |

**Por qué con riesgo.** El cronograma de cada partida es su duración más probable, no su mediana, y la cola del riesgo va hacia después: renegociar y acelerar termina a tiempo en el **6,2 %** de las corridas; la mediana y el P80 caen en la semana 74. Elegida solo con el cronograma, renegociar y acelerar pararía en Bs 87.641 de aceleración, con el cronograma en la semana 72 (justo la fecha contractual): costaría Bs 24.785.612 si todo saliera según lo más probable, pero cumpliría en el 2,4 % de las corridas y su costo esperado sería Bs 24.994.404, Bs 14.713 más que el de la recomendada. Llegar a un 80 % de probabilidad de cumplir cuesta Bs 323.138 de aceleración (cronograma en la semana 70) y sube el costo esperado Bs 47.110 sobre el óptimo: un seguro contra la multa.

**Qué la cambiaría.** El quiebre más cercano: si acelerar costara 2,23 veces lo supuesto (+123 %), conviene renegociar el ascensor sin acelerar. Además, con todo ya pagado, si el proveedor adelanta la entrega menos de 2,1 de las 6 semanas negociadas, la decisión cuesta más que no hacer nada; si antes de decidir se sabe que el proveedor adelanta la entrega menos de 1,6 semanas (en vez de 6 semanas), conviene acelerar partidas críticas en lugar de renegociar y acelerar; si la multa fuera menor que Bs 4.819 por semana (es Bs 60.000), conviene renegociar el ascensor sin acelerar. Ningún otro supuesto la cambia en el rango probado (ver «Sensibilidad»).

## Datos: qué es real, qué es supuesto y qué es simulado

| Pieza | Cifra | Origen |
| --- | --- | --- |
| Edificio | Planta baja y 8 pisos, unos 5.400 m² construidos, en Santa Cruz de la Sierra | **Supuesto** |
| Partidas, con presupuesto, duración y precedencias | 30, de obras preliminares a limpieza final | **Supuesto** (`red.py`) |
| Presupuesto de las partidas (BAC, costo directo) | Bs 19.880.000 (unos Bs 3.700 por m²) | **Supuesto** |
| Línea base del cronograma | 70 semanas, desde el lunes 23 de febrero de 2026 | **Supuesto**, CPM propio |
| Fecha contractual | Semana 72 (10 de julio de 2027) | **Supuesto** |
| Gastos generales | Bs 40.000 por semana | **Supuesto** |
| Multa por atraso | Bs 60.000 por semana después de la fecha contractual | **Supuesto** |
| Acelerar una partida | De Bs 40.000 a Bs 75.000 por semana, de 1 a 2 semanas por partida | **Supuesto** |
| Renegociar el ascensor | La entrega llega 6 semanas antes por Bs 95.000 | **Supuesto** |
| Lluvia hasta el corte | 8 de 40 semanas con lluvia que para la obra | **Simulado** |
| Rendimiento de la obra | Las partidas duran un 3 % más de lo planificado, más lo propio de cada una | **Simulado** |
| Sobrecostos de precios | 2 % en todo; 6 % más en lo que lleva acero y 4 % en lo importado | **Simulado** |
| Suministros que llegan tarde | El acero de los pisos 3 y 4 llega 1 semana tarde; el fabricante del ascensor avisa en la semana 33 que entrega 6 semanas tarde | **Simulado** |
| Avance y costo real de cada partida, semana a semana | Hasta el corte (semana 40) y, para validar, hasta el final (semana 78) | **Simulado** |
| Riesgo de lo que falta | Duraciones PERT por tipo de partida (interior, exterior, suministro, montaje) | **Supuesto** |
| Obras para validar | 200 obras simuladas con la misma red y otra suerte | **Simulado** |
| Multa, gastos generales, costos de acelerar y de renegociar | De ×0 a ×2 según el supuesto | **Escenario** (sensibilidad) |

## Cómo va contra la línea base

Al corte (semana 40, 28 de noviembre de 2026), en Bs de costo directo:

| Indicador | Valor | Qué dice |
| --- | ---: | --- |
| PV (valor planificado) | Bs 11.188.750 | lo que la línea base preveía hacer hasta la semana 40 |
| EV (valor ganado) | Bs 9.811.958 | lo hecho, a precio de presupuesto: 49,4 % de la obra |
| AC (costo real) | Bs 10.721.574 | lo gastado |
| CV = EV − AC | −Bs 909.616 | sobrecosto de lo hecho |
| SV = EV − PV | −Bs 1.376.792 | obra que falta hacer para estar al día |
| SPI = EV / PV | 0,88 | por cada Bs planificado se ganó eso |
| CPI = EV / AC | 0,92 | por cada Bs gastado se ganó eso |
| ES (earned schedule) | semana 36,2 | lo hecho es lo que la línea base preveía para esa semana: 3,8 semanas de atraso |
| SPI(t) = ES / AT | 0,91 | el SPI en tiempo: no vuelve a 1 al terminar |
| IEAC(t) = PD / SPI(t) | 77,3 semanas | fin proyectado: semana 78, 21 de agosto de 2027 |

Las tres fórmulas de EAC (costo directo final estimado), con lo que falta gastar (ETC = EAC − AC) y la diferencia con el presupuesto (VAC = BAC − EAC):

| Fórmula | Supone que | EAC | ETC | VAC |
| --- | --- | ---: | ---: | ---: |
| **EAC 1 = BAC / CPI** (recomendada) | lo que falta cuesta como lo hecho | Bs 21.722.971 | Bs 11.001.397 | −Bs 1.842.971 |
| EAC 2 = AC + (BAC − EV) | lo que falta cuesta lo presupuestado | Bs 20.789.616 | Bs 10.068.042 | −Bs 909.616 |
| EAC 3 = AC + (BAC − EV) / (CPI × SPI) | lo que falta cuesta como lo hecho y el atraso lo encarece | Bs 23.266.662 | Bs 12.545.088 | −Bs 3.386.662 |

**Cuál recomiendo y por qué: EAC 1 = BAC / CPI.** Es la de menor error en las 200 obras simuladas de la validación, en los cortes de las semanas 30, 40 y 50 (error absoluto medio 2,0 %, contra 3,3 % de la EAC 2, 10,0 % de la EAC 3). En las obras simuladas el sobrecosto no es un accidente de las primeras partidas: sale del rendimiento de las cuadrillas, de la lluvia y de los precios, y sigue en lo que falta. La EAC 2 supone que no se repite y se queda corta (sesgo −3,2 %); la EAC 3 cobra el atraso dos veces, porque el atraso ya está en el CPI (sesgo +9,9 %). La EAC 1 se pasa un poco (+1,3 %): las primeras partidas, a la intemperie y con acero, tuvieron más sobrecosto que el promedio de lo que falta. En la obra del caso, lo hecho va 9,3 % por encima del presupuesto y lo que faltaba terminó 4,0 % por encima: el sobrecosto siguió, pero menos que en lo hecho, y por eso en esta obra acierta mejor la regla (ver «Referencia sin valor ganado»).

## Las decisiones

Lo que cuesta el tiempo: una semana más de obra cuesta Bs 40.000 de gastos generales y, después de la semana 72, Bs 60.000 más de multa: Bs 100.000 por semana de atraso.

**Acelerar sin renegociar** (desde la semana 77,4; se puede ganar hasta 2 semanas):

| Tramo | Se acelera | Costo por semana ganada | Semanas ganadas | Costo acumulado | Fin | ¿Cambia la ruta crítica? |
| ---: | --- | ---: | ---: | ---: | ---: | :-: |
| 1 | ascensores: montaje y puesta en marcha (A27) | Bs 55.000 | 2,00 | Bs 110.000 | semana 75,45 | no |

**Acelerar después de renegociar** (desde la semana 73,9; se puede ganar hasta 4,5 semanas):

| Tramo | Se acelera | Costo por semana ganada | Semanas ganadas | Costo acumulado | Fin | ¿Cambia la ruta crítica? |
| ---: | --- | ---: | ---: | ---: | ---: | :-: |
| 1 | contrapisos y carpetas (A19) | Bs 45.000 | 2,00 | Bs 90.000 | semana 71,95 | no |
| 2 | pintura interior (A25) | Bs 46.000 | 2,50 | Bs 113.108 | semana 71,45 | sí |
| 3 | pintura interior (A25) y ascensores: montaje y puesta en marcha (A27) | Bs 101.000 | 3,00 | Bs 163.356 | semana 70,95 | sí |
| 4 | instalación eléctrica de los pisos 5 a 8 (A16) y ascensores: montaje y puesta en marcha (A27) | Bs 103.000 | 4,00 | Bs 266.356 | semana 69,95 | sí |
| 5 | pisos y revestimientos cerámicos (A22) y ascensores: montaje y puesta en marcha (A27) | Bs 113.000 | 4,50 | Bs 323.138 | semana 69,45 | no |

**Qué partidas cambian con cada decisión** (lo que le falta a cada una, en semanas de calendario):

| Decisión | Partida | Antes | Después | Costo |
| --- | --- | ---: | ---: | ---: |
| Acelerar partidas críticas | ascensores: montaje y puesta en marcha (A27) | 7,00 | 5,00 | Bs 110.000 |
| Renegociar el ascensor | ascensores: fabricación e importación (A26) | 28,45 | 22,45 | Bs 95.000 |
| **Renegociar y acelerar** | contrapisos y carpetas (A19) | 7,00 | 5,00 | Bs 90.000 |
| **Renegociar y acelerar** | pintura interior (A25) | 5,00 | 4,50 | Bs 23.108 |
| **Renegociar y acelerar** | ascensores: fabricación e importación (A26) | 28,45 | 22,45 | Bs 95.000 |

## Riesgo

| Decisión | A tiempo (semana ≤ 72) | P10 | Mediana | P80 | P90 |
| --- | ---: | ---: | ---: | ---: | ---: |
| No hacer nada | 0,0 % | semana 78 | semana 79 | semana 80 | semana 80 |
| Acelerar partidas críticas | 0,0 % | semana 76 | semana 77 | semana 78 | semana 78 |
| Renegociar el ascensor | 0,0 % | semana 75 | semana 76 | semana 77 | semana 77 |
| **Renegociar y acelerar** | 6,2 % | semana 73 | semana 74 | semana 74 | semana 75 |

**Índice de criticidad** (% de las corridas en que la partida es crítica), sin decidir y con «renegociar y acelerar»; solo las que lo son en al menos el 1 % de las corridas:

| Partida | Sin decidir | Renegociar y acelerar |
| --- | ---: | ---: |
| limpieza final y entrega (A30) | 100 % | 100 % |
| ascensores: fabricación e importación (A26) | 99 % | 36 % |
| ascensores: montaje y puesta en marcha (A27) | 99 % | 36 % |
| estructura de los pisos 7 y 8 y losa de techo (A09) | 1 % | 64 % |
| mampostería de los pisos 5 a 8 (A12) | 1 % | 64 % |
| revoque interior de los pisos 5 a 8 (A18) | 1 % | 63 % |
| contrapisos y carpetas (A19) | 1 % | 63 % |
| pisos y revestimientos cerámicos (A22) | 1 % | 63 % |
| instalación eléctrica de los pisos 5 a 8 (A16) | 1 % | 60 % |
| pintura interior (A25) | 1 % | 55 % |
| carpintería de madera: puertas y muebles (A23) | 0 % | 8 % |
| instalación sanitaria de los pisos 5 a 8 (A15) | 0 % | 3 % |

La obra simulada, sin decidir nada, termina en la semana 78: el percentil 2 del Monte Carlo de esa misma opción. El ascensor llegó en la fecha corregida y lo que siguió anduvo mejor que la mediana del riesgo. Es una sola obra: en las 200 de la validación, la fecha real queda por debajo de la mediana del Monte Carlo en el 50 % de los casos (ver «Validación»).

## Referencia sin valor ganado: las reglas de la obra

Las dos reglas: **«presupuesto + sobrecostos de hoy»** para el costo y **«proyección lineal del avance físico»** para la fecha.

|  | Regla de la obra | Valor ganado (BAC/CPI y earned schedule) | Lo que pasó (obra simulada) |
| --- | ---: | ---: | ---: |
| Costo directo final | Bs 20.789.616 | Bs 21.722.971 | Bs 21.190.910 |
| Error del costo | −1,9 % | +2,5 % |  |
| Fin de la obra | semana 82 | semana 78 | semana 78 |
| Error de la fecha | 3,9 semanas | 0,2 semanas |  |

La regla del costo, «presupuesto más los sobrecostos de hoy», con el sobrecosto medido contra lo ejecutado (Bs 909.616), es **la EAC 2** con otro nombre: supone que lo que falta cuesta lo presupuestado. Si el sobrecosto se mide contra lo que el flujo de caja preveía gastar a la fecha (−Bs 467.176), la obra parece ahorrar: gastó menos de lo previsto porque hizo menos de lo previsto, y el costo final saldría Bs 19.412.824, un −8,4 % contra lo que de verdad cuesta.

**Cuál acierta mejor y por qué.** En esta obra, a la semana 40, en el costo acierta mejor la regla (1,9 % de error contra 2,5 %); en la fecha, earned schedule (0,2 semanas de error contra 3,9). Una obra es un solo caso: en las 200 obras de la validación, la EAC recomendada se equivoca menos que la regla en el 67 % de los casos (cortes de las semanas 30, 40 y 50), y earned schedule menos que la proyección lineal en el 77 %. En promedio, la regla del costo se queda corta porque el sobrecosto de hoy se repite en lo que falta; la de la fecha exagera el atraso porque la curva S arranca lenta: en la primera mitad de la obra, el avance físico va por detrás del tiempo (en la semana 10 pronosticaba la semana 141).

## Validación

**La obra del caso**, simulada hasta el final: costo directo real Bs 21.190.910 y fin en la semana 78 (77,2). Error de cada pronóstico hecho en cada corte:

| Corte | Avance | EAC 1 | EAC 2 (regla) | EAC 3 | Earned schedule | CPM | Lineal (regla) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| semana 10 | 7 % | +8,7 % | −5,1 % | +35,1 % | 6,3 sem | −5,4 sem | 62,9 sem |
| semana 20 | 17 % | +7,4 % | −3,9 % | +21,9 % | 2,2 sem | −4,8 sem | 41,4 sem |
| semana 30 | 27 % | +5,6 % | −3,0 % | +24,0 % | 1,9 sem | −3,7 sem | 33,1 sem |
| semana 40 | 49 % | +2,5 % | −1,9 % | +9,8 % | 0,2 sem | 0,3 sem | 3,9 sem |
| semana 50 | 65 % | +1,2 % | −1,4 % | +5,1 % | 0,1 sem | 0,3 sem | 0,0 sem |
| semana 60 | 81 % | +1,0 % | −0,3 % | +2,6 % | −0,3 sem | 0,3 sem | −3,4 sem |

**200 obras simuladas** con la misma red y las mismas reglas, y otra suerte (lluvia, rendimiento, precios, el atraso del ascensor y las esperas de suministro). Error absoluto medio y, entre paréntesis, el sesgo (positivo: el pronóstico se pasa):

| Pronóstico | Semana 20 | Semana 30 | Semana 40 | Semana 50 | Semana 60 |
| --- | ---: | ---: | ---: | ---: | ---: |
| EAC 1 = BAC / CPI ← recomendada | 3,8 % (+3,3 %) | 3,0 % (+2,2 %) | 1,9 % (+1,1 %) | 1,2 % (+0,7 %) | 0,7 % (+0,5 %) |
| EAC 2 = AC + (BAC − EV) (la regla de la obra) | 5,3 % (−5,3 %) | 4,5 % (−4,4 %) | 3,2 % (−3,1 %) | 2,2 % (−2,1 %) | 1,2 % (−1,1 %) |
| EAC 3 = AC + (BAC − EV) / (CPI × SPI) | 16,1 % (+15,9 %) | 16,6 % (+16,3 %) | 8,9 % (+8,8 %) | 4,6 % (+4,5 %) | 2,8 % (+2,8 %) |
| Presupuesto + (AC − PV), sin valor ganado | 7,5 % (−7,5 %) | 9,2 % (−9,2 %) | 9,3 % (−9,3 %) | 8,2 % (−8,2 %) | 8,4 % (−8,4 %) |
| Earned schedule: PD / SPI(t) ← la mejor en la fecha | 3,2 sem (2,2) | 2,5 sem (1,1) | 2,1 sem (0,8) | 1,8 sem (0,7) | 2,0 sem (1,1) |
| Replanificación CPM desde el corte | 4,3 sem (−4,1) | 3,5 sem (−3,4) | 2,4 sem (−2,1) | 1,4 sem (−1,2) | 0,7 sem (−0,5) |
| Proyección lineal del avance físico (la regla de la obra) | 40,5 sem (40,5) | 29,6 sem (29,6) | 5,4 sem (5,0) | 1,8 sem (0,6) | 2,1 sem (−1,2) |

**Fecha.** Earned schedule acierta mejor en la mitad de la obra (error medio 2,1 semanas en las semanas 30, 40 y 50, contra 2,5 de la replanificación CPM). La CPM se queda corta (sesgo −2,1 semanas en la semana 40): replanifica lo que falta con las duraciones de la línea base y no ve los atrasos que todavía no pasaron; earned schedule extrapola el ritmo de toda la obra. Hacia el final, cuando queda poco por pasar, la CPM es la mejor. Por eso la fecha del caso se informa con las dos, y las decisiones se evalúan con la CPM (es la que sabe qué partida mueve qué) más el Monte Carlo, que le agrega lo que no ve.

**¿Está calibrado el Monte Carlo?** En la semana 40, la fecha real de cada obra quedó por debajo de su mediana en el 50 % de las obras (lo ideal: 50 %) y por debajo de su P80 en el 71 % (lo ideal: 80 %). El centro está bien; las colas son angostas, porque el Monte Carlo trata a cada partida como independiente y en la obra simulada hay un rendimiento común a todas (ver «Límites»).

## Sensibilidad

Moviendo un supuesto a la vez y eligiendo por costo final esperado, «renegociar y acelerar» gana **en 23 de los 24 escenarios**; en otro (multa por semana de atraso: Bs 0) deja de convenir acelerar y queda en «renegociar el ascensor», que cuesta lo mismo (ventaja de Bs 0). Costos finales esperados, en Bs:

| Supuesto | Valor | Gana | ¿Cambia? | Ventaja de la recomendada | No hacer nada | Acelerar partidas críticas | Renegociar el ascensor | Renegociar y acelerar |
| --- | ---: | --- | :-: | ---: | ---: | ---: | ---: | ---: |
| Multa por semana de atraso | Bs 0 | Renegociar el ascensor | **sí**, deja de acelerar | Bs 0 | Bs 24.886.643 | Bs 24.886.643 | Bs 24.855.747 | Bs 24.855.747 |
| Multa por semana de atraso | Bs 30.000 | Renegociar y acelerar | no | Bs 44.974 | Bs 25.099.397 | Bs 25.072.631 | Bs 24.974.079 | Bs 24.929.105 |
| Multa por semana de atraso | Bs 60.000 (caso base) | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.092.411 | Bs 24.979.691 |
| Multa por semana de atraso | Bs 90.000 | Renegociar y acelerar | no | Bs 188.472 | Bs 25.524.905 | Bs 25.380.911 | Bs 25.210.743 | Bs 25.022.271 |
| Multa por semana de atraso | Bs 120.000 | Renegociar y acelerar | no | Bs 290.844 | Bs 25.737.659 | Bs 25.535.051 | Bs 25.329.075 | Bs 25.038.231 |
| Gastos generales por semana | Bs 20.000 | Renegociar y acelerar | no | Bs 67.552 | Bs 23.730.315 | Bs 23.684.011 | Bs 23.573.523 | Bs 23.505.971 |
| Gastos generales por semana | Bs 30.000 | Renegociar y acelerar | no | Bs 90.136 | Bs 24.521.233 | Bs 24.455.391 | Bs 24.332.967 | Bs 24.242.831 |
| Gastos generales por semana | Bs 40.000 (caso base) | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.092.411 | Bs 24.979.691 |
| Gastos generales por semana | Bs 50.000 | Renegociar y acelerar | no | Bs 135.304 | Bs 26.103.069 | Bs 25.998.151 | Bs 25.851.855 | Bs 25.716.551 |
| Gastos generales por semana | Bs 60.000 | Renegociar y acelerar | no | Bs 160.896 | Bs 26.893.987 | Bs 26.769.531 | Bs 26.611.299 | Bs 26.450.403 |
| Costo de acelerar (todas las partidas) | ×0,50 | Renegociar y acelerar | no | Bs 227.179 | Bs 25.312.151 | Bs 25.171.771 | Bs 25.092.411 | Bs 24.865.232 |
| Costo de acelerar (todas las partidas) | ×0,75 | Renegociar y acelerar | no | Bs 151.343 | Bs 25.312.151 | Bs 25.199.271 | Bs 25.092.411 | Bs 24.941.068 |
| Costo de acelerar (todas las partidas) | ×1,00 (caso base) | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.092.411 | Bs 24.979.691 |
| Costo de acelerar (todas las partidas) | ×1,25 | Renegociar y acelerar | no | Bs 84.443 | Bs 25.312.151 | Bs 25.254.271 | Bs 25.092.411 | Bs 25.007.968 |
| Costo de acelerar (todas las partidas) | ×1,50 | Renegociar y acelerar | no | Bs 56.166 | Bs 25.312.151 | Bs 25.281.771 | Bs 25.092.411 | Bs 25.036.245 |
| Costo de renegociar el ascensor | Bs 47.500 | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.044.911 | Bs 24.932.191 |
| Costo de renegociar el ascensor | Bs 71.250 | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.068.661 | Bs 24.955.941 |
| Costo de renegociar el ascensor | Bs 95.000 (caso base) | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.092.411 | Bs 24.979.691 |
| Costo de renegociar el ascensor | Bs 118.750 | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.116.161 | Bs 25.003.441 |
| Costo de renegociar el ascensor | Bs 142.500 | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.139.911 | Bs 25.027.191 |
| Semanas que gana la entrega del ascensor | 2 semanas | Renegociar y acelerar | no | Bs 15.168 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.217.571 | Bs 25.202.403 |
| Semanas que gana la entrega del ascensor | 4 semanas | Renegociar y acelerar | no | Bs 26.392 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.111.411 | Bs 25.085.019 |
| Semanas que gana la entrega del ascensor | 6 semanas (caso base) | Renegociar y acelerar | no | Bs 112.720 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.092.411 | Bs 24.979.691 |
| Semanas que gana la entrega del ascensor | 8 semanas | Renegociar y acelerar | no | Bs 172.748 | Bs 25.312.151 | Bs 25.226.771 | Bs 25.091.971 | Bs 24.919.223 |

**Quiebres:** con qué valor otra opción pasa a costar menos que «renegociar y acelerar», o deja de convenir acelerar (buscados entre ×0,0 y ×3,0 del caso base; las semanas de la renegociación, hasta el doble).

| Supuesto | Hacia | Quiebre | Pasa a ganar |
| --- | --- | ---: | --- |
| Multa por semana de atraso | abajo | Bs 4.819 (×0,08) | Renegociar el ascensor sin acelerar |
| Multa por semana de atraso | arriba | sin quiebre en un rango razonable | — |
| Gastos generales por semana | abajo | sin quiebre en un rango razonable | — |
| Gastos generales por semana | arriba | sin quiebre en un rango razonable | — |
| Costo de acelerar (todas las partidas) | abajo | sin quiebre en un rango razonable | — |
| Costo de acelerar (todas las partidas) | arriba | ×2,23 | Renegociar el ascensor sin acelerar |
| Costo de renegociar el ascensor | abajo | sin quiebre en un rango razonable | — |
| Costo de renegociar el ascensor | arriba | sin quiebre en un rango razonable | — |
| Semanas que gana la entrega del ascensor | abajo | 1,6 semanas | Acelerar partidas críticas |
| Semanas que gana la entrega del ascensor | arriba | sin quiebre en un rango razonable | — |

**El quiebre más cercano:** si acelerar costara 2,23 veces lo supuesto (+123 %), conviene renegociar el ascensor sin acelerar.

**Con el plan ya pagado.** Los quiebres de arriba vuelven a elegir: suponen que el adelanto se conoce antes de decidir. El de la entrega se conoce después. El plan cuesta lo mismo (Bs 208.108) si el proveedor no cumple. Si el proveedor adelanta la entrega menos de 2,1 de las 6 semanas negociadas, **cuesta más que no hacer nada**; si no la adelanta nada, se pierden Bs 208.108. Con menos de 2,9 semanas, habría convenido acelerar partidas críticas sin renegociar. Medido en los mismos 300 futuros de la obra simulada, sin suponer devolución ni multa al proveedor:

| La entrega se adelanta | Ahorro frente a no hacer nada | Frente a acelerar partidas críticas sin renegociar |
| --- | ---: | ---: |
| 0 semanas | −Bs 208.108 | −Bs 294.108 |
| 1 semana | −Bs 108.108 | −Bs 194.108 |
| 2 semanas | −Bs 8.108 | −Bs 94.108 |
| 3 semanas | Bs 91.892 | Bs 5.892 |
| 4 semanas | Bs 189.892 | Bs 103.892 |
| 5 semanas | Bs 265.892 | Bs 179.892 |
| 6 semanas (lo negociado) | Bs 305.559 | Bs 219.559 |

## La decisión, simulada

La obra del caso, igual hasta la semana 40 y con otra suerte después (otra lluvia, otro rendimiento en lo que no empezó), **300 futuros**, cada uno simulado con cada opción y la misma suerte para todas. Ahorro frente a no hacer nada, en Bs, y probabilidad de cumplir el contrato:

| Opción | Costo de la decisión | Ahorro esperado: Monte Carlo | Ahorro simulado (IC 95 %) | A tiempo: Monte Carlo | A tiempo: simulado | Mediana de la semana de fin: MC / simulada |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No hacer nada | Bs 0 | Bs 0 | — | 0,0 % | 0,0 % | 79 / 78 |
| Acelerar partidas críticas | Bs 110.000 | Bs 85.380 | Bs 86.000 (79.604 a 92.396) | 0,0 % | 0,0 % | 77 / 76 |
| Renegociar el ascensor | Bs 95.000 | Bs 219.740 | Bs 169.333 (157.216 a 181.450) | 0,0 % | 0,0 % | 76 / 76 |
| **Renegociar y acelerar** | Bs 208.108 | Bs 332.460 | Bs 305.559 (296.226 a 314.892) | 6,2 % | 22,0 % | 74 / 73 |

**La recomendada también gana simulando:** «renegociar y acelerar» es la de menor costo esperado en la simulación y la más barata de las cuatro en el 96 % de los futuros; en las dos curvas de aceleración, el mejor punto simulado es el mismo que elige el Monte Carlo. En la fecha, el Monte Carlo es más pesimista que la obra simulada (sin decidir, mediana en la semana 79 contra la 78), así que la probabilidad de cumplir con la recomendada es 6 % en uno y 22 % en la otra.

**El Monte Carlo prometía más ahorro del que da la simulación.** Con la recomendada, Bs 332.460 contra Bs 305.559 (IC 95 %: Bs 296.226 a Bs 314.892): un 9 % más, fuera de ese intervalo. La diferencia está en las semanas que se ganan: el costo directo simulado es el mismo con y sin la decisión, y la recomendada gana 5,41 semanas de obra según el Monte Carlo y 5,14 en la simulación (una semana de atraso vale Bs 100.000 entre gastos generales y multa).

**De dónde sale.** Sin decidir, ascensores: fabricación e importación (A26) es crítica en el 99 % de las corridas y el Monte Carlo termina la obra, en promedio, 0,87 semanas después que la simulación; con la entrega renegociada lo es en el 1 %, manda otra ruta y el Monte Carlo termina 0,37 semanas después. La resta, 0,50 semanas, es lo que el Monte Carlo le atribuye de más a renegociar: sola, Bs 219.740 contra Bs 169.333 simulados. **Lo que se puede comprobar en el código:** a esa entrega, que el fabricante ya confirmó, el Monte Carlo le pone un rango PERT que le suma 0,71 semanas en promedio; en el simulador el ascensor llega en la fecha avisada, sin cola. Sin ese rango (las mismas decisiones y las mismas extracciones), el Monte Carlo prometería Bs 282.596 con la recomendada: por debajo del intervalo simulado. Ese rango explica el signo de la diferencia, no su tamaño: sin él, el Monte Carlo se pasa para el otro lado, y esa parte no está explicada. **Lo que no la explica:** escalar lo que no empezó por el rendimiento aprendido (×1,060). Con las mismas decisiones, el Monte Carlo prometería Bs 233.092, más lejos de lo simulado y para el otro lado (ver «Límites»).

## Frontera costo-plazo y riesgo por partida

Las decisiones **eficientes** (ninguna otra termina antes, en promedio, por lo mismo o menos), de la más barata a la más cara. El costo por semana es lo que se paga de más por cada semana esperada que se gana desde la anterior:

| Decisión | Costo de la decisión | Semana de fin esperada | A tiempo | Costo por semana ganada | Costo final esperado |
| --- | ---: | ---: | ---: | ---: | ---: |
| No hacer nada | Bs 0 | 79,09 | 0,0 % | — | Bs 25.312.151 |
| Acelerar sin renegociar | Bs 24.482 | 78,63 | 0,0 % | Bs 52.809 | Bs 25.290.274 |
| Acelerar sin renegociar | Bs 79.482 | 77,64 | 0,0 % | Bs 55.377 | Bs 25.245.954 |
| Renegociar y acelerar | Bs 95.000 | 75,94 | 0,0 % | Bs 9.179 | Bs 25.092.411 |
| Renegociar y acelerar | Bs 137.641 | 74,99 | 0,2 % | Bs 44.819 | Bs 25.039.912 |
| Renegociar y acelerar | Bs 182.641 | 74,09 | 2,4 % | Bs 49.713 | Bs 24.994.404 |
| Renegociar y acelerar | Bs 185.000 | 74,04 | 2,8 % | Bs 51.738 | Bs 24.992.203 |
| **Renegociar y acelerar (recomendada)** | Bs 208.108 | 73,69 | 6,2 % | Bs 64.873 | Bs 24.979.691 |
| Renegociar y acelerar | Bs 253.076 | 73,28 | 17,2 % | Bs 111.695 | Bs 24.984.735 |
| Renegociar y acelerar | Bs 258.356 | 73,25 | 18,8 % | Bs 153.485 | Bs 24.986.647 |
| Renegociar y acelerar | Bs 355.972 | 72,39 | 58,1 % | Bs 113.138 | Bs 25.006.311 |
| Renegociar y acelerar | Bs 361.356 | 72,35 | 59,5 % | Bs 148.741 | Bs 25.008.927 |
| Renegociar y acelerar | Bs 418.138 | 71,81 | 80,5 % | Bs 104.378 | Bs 25.026.801 |

Hasta la recomendada, cada semana esperada cuesta como mucho Bs 64.873; la siguiente cuesta Bs 111.695, más que los Bs 100.000 que vale como máximo una semana de atraso (gastos generales y multa), y su costo esperado sube. Las dominadas son las de acelerar sin renegociar más allá del primer tramo: renegociar gana más semanas por menos.

**Riesgo por partida.** El índice de criticidad dice en qué % de las corridas la partida está en la ruta crítica; el de sensibilidad (correlación de Spearman entre su duración y el fin de la obra), cuánto mueve la fecha. Una partida puede ser siempre crítica y mover poco (si casi no varía) o al revés. Las que más pesan:

| Partida | Criticidad sin decidir | Criticidad con la recomendada | Sensibilidad sin decidir | Sensibilidad con la recomendada |
| --- | ---: | ---: | ---: | ---: |
| pisos y revestimientos cerámicos (A22) | 1 % | 63 % | 0,02 | 0,48 |
| contrapisos y carpetas (A19) | 1 % | 63 % | 0,02 | 0,32 |
| ascensores: montaje y puesta en marcha (A27) | 99 % | 36 % | 0,71 | 0,31 |
| instalación eléctrica de los pisos 5 a 8 (A16) | 1 % | 60 % | −0,03 | 0,31 |
| pintura interior (A25) | 1 % | 55 % | −0,01 | 0,23 |
| ascensores: fabricación e importación (A26) | 99 % | 36 % | 0,62 | 0,21 |
| mampostería de los pisos 5 a 8 (A12) | 1 % | 64 % | 0,01 | 0,17 |
| limpieza final y entrega (A30) | 100 % | 100 % | 0,16 | 0,17 |
| revoque interior de los pisos 5 a 8 (A18) | 1 % | 63 % | 0,00 | 0,12 |
| estructura de los pisos 7 y 8 y losa de techo (A09) | 1 % | 64 % | 0,00 | 0,07 |

## Pronóstico que aprende

**En la semana 40** el pronóstico aprendió de 12 partidas empezadas que la obra rinde ×1,060 (lo que falta dura un 6,0 % más que lo planificado; desvío posterior del logaritmo 0,027). Con eso, **fin en la semana 78 (78,0)**, banda P10–P90 de la 76,0 a la 80,9; **costo directo final Bs 21.465.880** (P10–P90: Bs 21.197.244 a Bs 21.751.099). La obra simulada terminó en 77,2 y costó Bs 21.190.910: en este caso, a esta semana, earned schedule acierta mejor la fecha (0,2 semanas de error contra 0,8); la EAC por grupo, el costo (+1,3 % contra +2,5 % de la EAC 1). Una obra es un caso; lo que vale es la validación:

**Fuera de muestra:** 200 obras de validación que no se usaron para elegir τ = 0,08, σ = 0,10 ni κ = 0,05 (se eligieron en 100 obras de entrenamiento, con otro flujo del generador). Error absoluto medio y, entre paréntesis, el sesgo:

| Pronóstico | Semana 20 | Semana 30 | Semana 40 | Semana 50 | Semana 60 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Earned schedule | 3,2 sem (2,2) | 2,5 sem (1,1) | 2,1 sem (0,8) | 1,8 sem (0,7) | 2,0 sem (1,1) |
| Replanificación CPM | 4,3 sem (−4,1) | 3,5 sem (−3,4) | 2,4 sem (−2,1) | 1,4 sem (−1,2) | 0,7 sem (−0,5) |
| CPM que aprende el rendimiento (aprende) | 2,1 sem (−0,5) | 1,9 sem (−0,7) | 1,4 sem (−0,1) | 1,1 sem (0,3) | 0,5 sem (0,3) |
| EAC 1 = BAC / CPI | 3,8 % (+3,3 %) | 3,0 % (+2,2 %) | 1,9 % (+1,1 %) | 1,2 % (+0,7 %) | 0,7 % (+0,5 %) |
| EAC por grupo de insumos (aprende) | 4,2 % (+3,9 %) | 3,3 % (+3,0 %) | 1,0 % (+0,3 %) | 0,6 % (+0,1 %) | 0,3 % (+0,1 %) |

**Fecha.** En las semanas 30, 40 y 50, el error medio del que aprende es 1,45 semanas, contra 2,13 de earned schedule y 2,45 de la CPM, con un sesgo de −0,14 semanas (la CPM, −2,21): se equivoca menos que earned schedule en el 67 % de las obras y cortes. **Costo.** La EAC por grupo baja el error medio de 2,02 % a 1,61 % en esos cortes, pero en las semanas 20 y 30 es peor que la EAC 1: con poco avance en cada grupo, su CPI es más ruidoso que el de la obra entera.

**¿La banda cubre lo que dice?** La banda P10–P90 debería contener el valor real en el 80 % de las obras. En las de validación, la de la fecha lo contiene en el 83 %, 76 %, 76 %, 72 %, 78 % (semanas 20, 30, 40, 50 y 60) y la del costo en el 71 %, 68 %, 70 %, 72 %, 78 %: cerca de lo prometido, algo por debajo. La del Monte Carlo PERT, entre su P10 y su P90, contiene la fecha real en el 60 % de las obras (semana 40).

Las decisiones se siguen evaluando con la replanificación clásica y el Monte Carlo: sus rangos PERT ya tienen la cola del atraso, y escalar además lo que falta por el rendimiento aprendido lo cobraría dos veces. La comprobación por simulación (arriba) dice que esa cadena elige bien en este caso; qué decisión saldría escalando lo pendiente está medido en «Límites».

## Límites medidos: el ahorro del Monte Carlo y lo pendiente escalado

**Medido: el ahorro que prometía el Monte Carlo contra el simulado.** Bs 332.460 contra Bs 305.559 (IC 95 %: Bs 296.226 a Bs 314.892): un 9 % más, fuera de ese intervalo. Sin el rango PERT de la entrega confirmada (A26), que en el simulador no tiene cola, el Monte Carlo prometería Bs 282.596: por debajo del intervalo simulado. Ese rango explica el signo de la diferencia, no su tamaño: sin él, el Monte Carlo se pasa para el otro lado, y esa parte no está explicada (ver «La decisión, simulada»).

**Medido: ¿qué pasaría con la decisión si lo pendiente se escalara por el rendimiento observado?** Con lo que no empezó multiplicado por ×1,060 (el rendimiento aprendido en la semana 40; los suministros no se escalan) y la misma regla de decisión, gana la misma opción, «renegociar y acelerar», acelerando instalación eléctrica de los pisos 5 a 8 (A16) 0,9 semanas, contrapisos y carpetas (A19) 2 semanas y pintura interior (A25) 1,1 semanas: Bs 276.066 de decisión en vez de Bs 208.108. Aplicada a la obra simulada en los mismos 300 futuros, esa decisión ahorra Bs 298.734 frente a no hacer nada (IC 95 %: Bs 293.487 a Bs 303.982), Bs 6.825 menos que la recomendada (IC 95 % de la diferencia: Bs 182 a Bs 13.467), y termina a tiempo en el 54 % de los futuros contra el 22 %. Escalar no mejora el costo esperado en este caso; lo que compra es probabilidad de cumplir el contrato. Es la sensibilidad de un caso en una semana de corte, no de las obras de la validación, y las cifras del README no la usan: `replan.py` no escala lo pendiente y llevar el rendimiento observado a la decisión sigue pendiente.

## Figuras

![Gantt: línea base, real y proyectado, con la ruta crítica](../docs/img/gantt.png)

![Curva S: PV, EV y AC hasta el corte, y la proyección](../docs/img/curva_s.png)

![Costo de adelantar cada semana y costo final esperado de cada opción](../docs/img/decisiones.png)

![Monte Carlo: semana de fin sin decidir y con la decisión recomendada](../docs/img/montecarlo.png)

![Índice de criticidad de lo que falta](../docs/img/criticidad.png)

![Validación: error de cada pronóstico contra la obra simulada hasta el final](../docs/img/validacion.png)

![Sensibilidad de la decisión recomendada](../docs/img/sensibilidad.png)

![Frontera costo-plazo: cuánto cuesta cada semana esperada que se gana](../docs/img/frontera.png)

![La decisión comprobada simulando la obra en otros futuros](../docs/img/verificacion.png)

![De dónde sale el ahorro esperado de la decisión recomendada](../docs/img/cascada.png)

![El pronóstico de fin que aprende del avance, con su banda, contra earned schedule y la CPM](../docs/img/abanico.png)

![Riesgo por partida: índice de criticidad y de sensibilidad](../docs/img/riesgo_partidas.png)

