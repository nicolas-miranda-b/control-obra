# Control de una obra: dónde intervenir para que no se disparen el costo ni el plazo

[![CI](https://github.com/nicolas-miranda-b/control-obra/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/control-obra/actions/workflows/ci.yml) · **Demo interactiva:** <https://nicolas-miranda-b.github.io/proyectos/obra/>

Un edificio de planta baja y 8 pisos en Santa Cruz de la Sierra (Bolivia) llega a la semana 40 de 70
atrasado y sobre el presupuesto, con el ascensor demorado y la fecha contractual en la semana 72.
**¿Conviene acelerar partidas críticas, renegociar la entrega del ascensor, las dos cosas o ninguna?**
Caso de portafolio con **datos simulados** y supuestos con nombre; cada cifra sale del código.

<!-- cifras-titular:inicio -->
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
<!-- cifras-titular:fin -->

![La decisión comprobada simulando la obra en otros futuros](docs/img/verificacion.png)

Cada punto es una decisión posible: cuánto cuesta y cuánto ahorra frente a no hacer nada. En azul,
lo que promete el Monte Carlo PERT con que se elige; en naranja, lo que ahorra esa misma decisión
aplicada a la obra simulada, con su intervalo de 95 %. La línea punteada es la recomendada y la
estrella, el mejor punto simulado. El ahorro que se informa primero es el naranja; de dónde sale la
distancia entre las dos curvas, y qué parte queda sin explicar, está en
[La decisión, simulada](#la-decisión-simulada).

> **Datos simulados.** La obra, su avance semana a semana, sus costos reales, la lluvia y los
> atrasos de los suministros son **simulados** con una semilla fija; el presupuesto, las
> duraciones, la fecha contractual, la multa, los gastos generales y lo que cuesta acelerar o
> renegociar son **supuestos** con nombre. No son datos de ningún cliente ni de ninguna empresa.
> Montos en bolivianos (Bs), con el presupuesto de las partidas como costo directo; tiempo en
> semanas de obra desde el lunes 23 de febrero de 2026 (la semana *n* va del instante *n* − 1 al *n*).

<!-- cifras-ingles:inicio -->
**In English.** A project-control case for an 8-storey apartment building in Santa Cruz de la Sierra, Bolivia. Progress, costs and delays are simulated (seed 20261129); prices, deadlines and penalties are named assumptions; amounts in bolivianos (Bs). At week 40 (28 November 2026) the building is 3.8 weeks late and over budget (SPI 0.88, CPI 0.92); doing nothing, it costs Bs 21.72 million in direct cost and finishes in week 78, 6 weeks past the contract date. **Decision: renegotiating the lift delivery and crashing the finishing works**, for Bs 208,108. Applied to the simulated project in 300 alternative futures, it saves **Bs 305,559** against doing nothing (95 % CI Bs 296,226 to Bs 314,892) and is the cheapest of the four options in 96 % of them. The 5,000-run PERT Monte Carlo that chose it promised Bs 332,460, 9 % more and outside that interval. It does not secure the contract date: the chance of meeting it is 6 % by the Monte Carlo and 22 % simulated. It depends on the supplier: once paid, the plan costs more than doing nothing if the lift arrives less than 2.1 weeks early instead of the 6 agreed.
<!-- cifras-ingles:fin -->

Method: a hand-written CPM, earned value and earned schedule, time-cost crashing and a PERT Monte
Carlo with common random numbers that picks the decision; then three checks: the decision applied
to the simulated project in alternative futures, a cost-time Pareto frontier, and a forecast that
learns the project's productivity, scored out of sample. `make reproducir` regenerates every number,
sentence and figure. The rest of this page is in Spanish.

## La pregunta

El directorio pregunta tres cosas: **¿cómo vamos contra la línea base?, ¿cuánto va a costar al final
y cuándo termina?, y ¿dónde intervenir?** Gastar menos de lo previsto a la fecha no es ahorrar si se
hizo menos de lo previsto; acelerar una partida que no está en la ruta crítica no adelanta nada; y
adelantar una entrega puede ganar menos semanas de las que promete, si aparece otra ruta crítica.
Antes de pagar una segunda cuadrilla o un adelanto hay que saber cuánto vale cada semana, qué la
mueve y con qué riesgo.

**Cómo está hecho.** CPM propio, valor ganado con *earned schedule*, curva tiempo-costo para
acelerar y un Monte Carlo PERT que elige por costo final esperado; después, tres comprobaciones: la
decisión aplicada a la obra simulada en otros futuros, la frontera costo-plazo y un pronóstico que
aprende del avance, validado fuera de muestra. Qué se compara contra qué, en
[Qué técnica y por qué](#qué-técnica-y-por-qué); las fórmulas, en [`docs/metodo.md`](docs/metodo.md).

## Recomendación

<!-- cifras:inicio -->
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
<!-- cifras:fin -->

![Costo de adelantar cada semana y costo final esperado de cada opción](docs/img/decisiones.png)

A la izquierda, cada escalón es un tramo de la curva de aceleración: cuánto cuesta adelantar una
semana el fin del cronograma. La línea punteada es lo que ahorra esa semana si todo sale según el
cronograma (gastos generales y, si hay atraso, multa); cuando aparece una segunda ruta crítica hay
que acelerar dos frentes a la vez y el escalón salta. Con el riesgo, el cronograma que llega justo a
la fecha contractual paga multa en casi todas las corridas, así que la línea vertical, el punto de
menor costo esperado, puede quedar más allá de donde cruza la punteada. A la derecha, el costo final
esperado y la semana de fin del cronograma de las cuatro opciones.

## Qué técnica y por qué

| Técnica | Para qué | Contra qué se compara |
|---|---|---|
| CPM propio, vectorizado en lotes | Ruta crítica, holguras y el efecto de cada decisión en la fecha | Red de manual (prueba) |
| Valor ganado y *earned schedule* | Cómo va la obra y tres fórmulas de costo final | Las reglas de una obra sin valor ganado |
| Curva tiempo-costo (*crashing*) codiciosa | Qué partidas acelerar y cuánto cuesta cada semana | Búsqueda exhaustiva en una red chica (prueba) |
| Monte Carlo PERT con números aleatorios comunes | Costo final esperado de cada decisión: es el que elige | El cronograma solo (elegiría otro punto, más caro) |
| **Simulación de la decisión** en 300 futuros | Comprobar que la elegida gana en el mundo que genera la obra | La predicción del Monte Carlo |
| **Frontera de Pareto** costo-plazo | Cuánto cuesta cada semana esperada y dónde deja de convenir | Lo que vale una semana (gastos generales y multa) |
| **Índice de sensibilidad** (Spearman) | Qué partida mueve la fecha, no solo cuál es crítica | El índice de criticidad |
| **Rendimiento aprendido** (normal-normal) y **CPI por grupo** (*partial pooling*) | Pronóstico de fecha y costo que aprende del avance | Earned schedule, la CPM y la EAC 1, fuera de muestra |
| **Predicción conforme** | Banda del pronóstico con la cobertura que promete | La banda del Monte Carlo PERT |

## Recorrido de 3 minutos

Cada figura aparece una sola vez, en su sección; este recorrido es el índice.

1. **La respuesta (30 s).** La tabla de apertura: qué hacer, cuánto cuesta, cuánto ahorra y con qué
   probabilidad cumple el contrato.
2. **Dónde está el problema (30 s).** El Gantt, en [Método](#método): lo real contra la línea base y
   qué partidas mandan ahora en la fecha de fin.
3. **Cómo va la plata (30 s).** La curva S, en [Cómo va contra la línea base](#cómo-va-contra-la-línea-base):
   lo ganado, lo gastado y la proyección hasta el fin.
4. **Por qué esa decisión (30 s).** El párrafo «Por qué» de [Recomendación](#recomendación) y su
   figura, y la [frontera costo-plazo](#frontera-costo-plazo-y-riesgo-por-partida): cuánto cuesta
   cada semana que se gana y dónde deja de convenir.
5. **Con qué riesgo (30 s).** El histograma del Monte Carlo y la criticidad, en
   [Riesgo de lo que falta](#riesgo-de-lo-que-falta).
6. **Cuánto creerle (30 s).** La figura de apertura y [La decisión, simulada](#la-decisión-simulada):
   si la recomendada gana también en la obra simulada y cuánto se cumple de lo que prometía el Monte
   Carlo. Y [Pronóstico que aprende](#pronóstico-que-aprende): el error de la fecha, medido fuera de
   muestra.

## Datos y licencias

<!-- cifras-datos:inicio -->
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
<!-- cifras-datos:fin -->

- **Supuesto:** el edificio, sus 30 partidas (presupuesto, duración, precedencias, cuadrilla o
  suministro clave, cuánto se pueden acelerar y a qué costo) en [`src/obra/red.py`](src/obra/red.py),
  y la fecha contractual, los gastos generales, la multa, la renegociación y los rangos PERT en
  [`src/obra/config.py`](src/obra/config.py). Son **órdenes de magnitud para un edificio de
  departamentos de calidad media en Santa Cruz, no un presupuesto relevado**: hay que confirmarlos
  con el presupuesto de obra, el contrato y los proveedores antes de usar una cifra en Bs.
- **Simulado:** todo lo que en una obra real se mide (avance físico y costo real de cada partida,
  semana a semana; lluvia; atrasos de suministro). Las reglas están en `simulacion.py` y los
  eventos de la obra del caso tienen nombre en `config.py` (`EventosObra`): el acero de los pisos 3 y
  4 llega una semana tarde y el fabricante del ascensor avisa en la semana 33 que entrega 6 semanas
  tarde. Como el futuro también es simulado, se puede validar contra él; no dice nada sobre ninguna
  obra real.
- **Escenario:** los valores que mueve la sensibilidad (`SupuestosSensibilidad`).

No hay datos de terceros: todo el repositorio, código y datos, va bajo la licencia MIT.

## Método

1. **La obra y su línea base.** Treinta partidas, de la instalación de faenas a la limpieza final,
   con presupuesto en Bs, duración en semanas y precedencias **fin-comienzo** o **comienzo-comienzo
   con desfase**. El comienzo-comienzo es cómo se escalonan las cuadrillas en un mismo bloque de
   pisos: los plomeros entran dos semanas después que los albañiles y van detrás de ellos, sin
   terminar antes que ellos (son dos restricciones: inicio ≥ inicio de la anterior + desfase, y fin ≥
   fin de la anterior). Un **CPM propio** sobre el grafo (networkx solo da el orden topológico) calcula
   inicio y fin tempranos y tardíos, holgura total y libre y la ruta crítica: 70 semanas.
2. **La obra simulada.** Cada semana, cada partida avanza a su ritmo (rendimiento de la obra y de
   la partida, menos lo que se pierde por lluvia si está a la intemperie) y gasta materiales según
   el avance y mano de obra por semana en obra. Nada empieza antes que sus predecesoras y el avance
   nunca baja. Se simula hasta el final; el caso mira solo hasta la semana 40.
3. **Valor ganado al corte.** PV, EV y AC acumulados por semana; SPI y CPI; tres EAC con su ETC y su
   VAC; y la fecha por *earned schedule* (ES, SPI(t) e IEAC(t)).
4. **Replanificación desde el corte.** El CPM de lo que falta: lo terminado sale, lo que está en curso
   sigue al ritmo que lleva, el ascensor llega cuando dijo el fabricante y lo que no empezó dura lo
   planificado. Da la fecha de fin, la holgura de cada partida y la nueva ruta crítica.
5. **Las dos decisiones**, recalculando el CPM desde el corte: **acelerar** por la curva tiempo-costo
   (siempre la combinación de partidas críticas más barata por semana que adelanta) hasta el punto de
   menor costo final esperado, y **renegociar** el ascensor (la entrega llega antes y la partida
   cuesta más). Y la combinación. Gana la opción de menor costo final esperado.
6. **Riesgo.** Monte Carlo de 5.000 corridas con duraciones PERT (beta) en lo que falta, con las
   mismas extracciones para cada decisión y para cada punto de las curvas de aceleración: costo
   esperado (el que elige en el paso 5), probabilidad de cumplir el contrato, percentiles de la fecha
   de fin e índices de criticidad y de sensibilidad de cada partida.
7. **La decisión, simulada.** Cada punto de las curvas de aceleración se aplica a la obra simulada
   (que puede acelerar partidas y adelantar la entrega del ascensor) en 300 futuros desde el corte,
   con la misma suerte para todas las opciones. El ahorro que se informa primero es el simulado, con
   su intervalo; el del Monte Carlo queda al lado, y la diferencia entre los dos se descompone.
8. **La frontera costo-plazo**: las decisiones eficientes y cuánto cuesta cada semana esperada.
9. **El pronóstico que aprende**: el rendimiento de la obra y el CPI de cada grupo de insumos,
   aprendidos de lo hecho, con hiperparámetros elegidos en 100 obras de entrenamiento y una banda
   por predicción conforme; se mide en las 200 obras de validación.

Las fórmulas, con el lugar del código donde está cada una, en [`docs/metodo.md`](docs/metodo.md).

![Gantt: línea base, real y proyectado, con la ruta crítica](docs/img/gantt.png)

En gris, la línea base; en color lleno, lo real hasta el corte; rayado, lo proyectado desde el
corte; en naranja, la ruta crítica de lo que falta. La rayita después de cada barra es su holgura
total: cuánto se puede atrasar sin mover el fin de la obra.

### Cómo va contra la línea base

<!-- cifras-estado:inicio -->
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
<!-- cifras-estado:fin -->

![Curva S: PV, EV y AC hasta el corte, y la proyección](docs/img/curva_s.png)

### Las decisiones, tramo por tramo

<!-- cifras-decisiones:inicio -->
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
<!-- cifras-decisiones:fin -->

### Riesgo de lo que falta

<!-- cifras-riesgo:inicio -->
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
<!-- cifras-riesgo:fin -->

![Monte Carlo: semana de fin sin decidir y con la decisión recomendada](docs/img/montecarlo.png)

![Índice de criticidad de lo que falta](docs/img/criticidad.png)

## Frontera costo-plazo y riesgo por partida

<!-- cifras-frontera:inicio -->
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
<!-- cifras-frontera:fin -->

![Frontera costo-plazo](docs/img/frontera.png)

![Riesgo por partida: criticidad y sensibilidad](docs/img/riesgo_partidas.png)

## Referencia sin valor ganado: las reglas de la obra

¿Hace falta el valor ganado? Una obra que no lo usa estima el final con dos reglas: **«el costo
final es el presupuesto más los sobrecostos de hoy»** y **«si a la semana 40 va por la mitad,
termina en la 80»** (la proyección lineal del avance físico). Se comparan con la EAC recomendada y
con *earned schedule*, en la obra del caso y en las obras de la validación.

<!-- cifras-linea-base:inicio -->
Las dos reglas: **«presupuesto + sobrecostos de hoy»** para el costo y **«proyección lineal del avance físico»** para la fecha.

|  | Regla de la obra | Valor ganado (BAC/CPI y earned schedule) | Lo que pasó (obra simulada) |
| --- | ---: | ---: | ---: |
| Costo directo final | Bs 20.789.616 | Bs 21.722.971 | Bs 21.190.910 |
| Error del costo | −1,9 % | +2,5 % |  |
| Fin de la obra | semana 82 | semana 78 | semana 78 |
| Error de la fecha | 3,9 semanas | 0,2 semanas |  |

La regla del costo, «presupuesto más los sobrecostos de hoy», con el sobrecosto medido contra lo ejecutado (Bs 909.616), es **la EAC 2** con otro nombre: supone que lo que falta cuesta lo presupuestado. Si el sobrecosto se mide contra lo que el flujo de caja preveía gastar a la fecha (−Bs 467.176), la obra parece ahorrar: gastó menos de lo previsto porque hizo menos de lo previsto, y el costo final saldría Bs 19.412.824, un −8,4 % contra lo que de verdad cuesta.

**Cuál acierta mejor y por qué.** En esta obra, a la semana 40, en el costo acierta mejor la regla (1,9 % de error contra 2,5 %); en la fecha, earned schedule (0,2 semanas de error contra 3,9). Una obra es un solo caso: en las 200 obras de la validación, la EAC recomendada se equivoca menos que la regla en el 67 % de los casos (cortes de las semanas 30, 40 y 50), y earned schedule menos que la proyección lineal en el 77 %. En promedio, la regla del costo se queda corta porque el sobrecosto de hoy se repite en lo que falta; la de la fecha exagera el atraso porque la curva S arranca lenta: en la primera mitad de la obra, el avance físico va por detrás del tiempo (en la semana 10 pronosticaba la semana 141).
<!-- cifras-linea-base:fin -->

## Validación

Como el futuro es simulado, la verdad se conoce: la obra se simula hasta el final y en cada semana de
corte se pronostica con lo que se sabía ese día. Una sola obra es un solo caso, así que la misma
comparación se repite en 200 obras simuladas con la misma red y las mismas reglas, y otra suerte.

<!-- cifras-validacion:inicio -->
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
<!-- cifras-validacion:fin -->

![Validación: error de cada pronóstico contra la obra simulada hasta el final](docs/img/validacion.png)

## La decisión, simulada

El Monte Carlo elige la decisión, pero no es el mundo que genera la obra: usa rangos PERT supuestos
por tipo de partida y el CPM de lo que falta. Como la obra es simulada, la decisión se puede aplicar
a ella: la obra queda como fue hasta el corte y desde ahí se sortean otros futuros (otra lluvia,
otro rendimiento en lo que no empezó). En cada futuro, acelerar multiplica el ritmo de las partidas
aceleradas y renegociar adelanta la entrega del ascensor; el costo directo sale de la simulación y
se le suman la prima de la decisión, los gastos generales y la multa de la semana en que termina.
La figura es la de apertura. El Monte Carlo y la simulación no dan el mismo ahorro: abajo se mide
cuánto difieren y se prueban dos explicaciones volviendo a correr el Monte Carlo con las mismas
decisiones (`src/obra/brecha.py`).

<!-- cifras-verificacion:inicio -->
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
<!-- cifras-verificacion:fin -->

![De dónde sale el ahorro esperado de la decisión recomendada](docs/img/cascada.png)

## Pronóstico que aprende

Earned schedule extrapola el ritmo de toda la obra y la replanificación CPM deja lo que no empezó con
la duración de la línea base. El pronóstico que aprende usa lo que ya pasó, partida por partida:
estima el rendimiento común de la obra con un previo centrado en el plan (cuantas más partidas
empezadas, más le cree a los datos) y escala con él lo que falta; y divide lo que falta de cada
grupo de insumos (acero, importado, local) por el CPI de ese grupo, contraído hacia el de la obra.
La banda sale de los errores en obras de entrenamiento, corte por corte (predicción conforme).

<!-- cifras-aprende:inicio -->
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
<!-- cifras-aprende:fin -->

![El pronóstico de fin que aprende, con su banda](docs/img/abanico.png)

## Sensibilidad

Se mueve **un supuesto a la vez** y se vuelve a elegir entre las cuatro opciones por su costo final
esperado, con el punto de aceleración que mejor convenga en cada escenario: la multa por semana de
atraso (de ×0, sin multa, a ×2), los gastos generales por semana, el costo de acelerar todas las
partidas, el costo de renegociar y las semanas que de verdad gana la entrega si se renegocia (lo que
promete el proveedor es justo el dato menos seguro). Los **quiebres** dicen con qué valor otra opción
pasa a costar menos o deja de convenir acelerar: si acelerar no paga, «renegociar y acelerar» queda
igual a «renegociar» y la decisión cambia aunque las dos cuesten lo mismo.

Volver a elegir supone que el supuesto se conoce antes de decidir. Lo que adelanta el proveedor se
conoce después de pagar, así que se mide también con el **plan fijo**: se paga todo lo decidido y la
entrega se adelanta menos semanas que las negociadas. Ese quiebre entra en la lista con los demás y
en el veredicto.

<!-- cifras-sensibilidad:inicio -->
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
<!-- cifras-sensibilidad:fin -->

![Sensibilidad de la decisión recomendada](docs/img/sensibilidad.png)

## Límites

- **La obra es inventada y los costos son supuestos.** Las cifras en Bs muestran el orden de
  magnitud del método, no el mercado de la construcción en Santa Cruz.
- **La fórmula de EAC que gana depende de cómo se simuló la obra.** En la simulación, el sobrecosto
  sale sobre todo de causas que siguen (rendimiento, lluvia, precios), y por eso gana BAC / CPI. En
  una constructora real hay que validar con sus obras terminadas: si sus sobrecostos son accidentes
  que no se repiten, la regla de la obra (EAC 2) puede ser mejor.
- **Las decisiones se eligen con el riesgo, y heredan sus límites.** El CPM usa la duración más
  probable de cada partida; con la cola de la beta PERT a la derecha, la mediana del Monte Carlo cae
  después, y una decisión que llega «justo» a la fecha contractual en el cronograma tiene pocas
  chances de cumplirla. Por eso el punto de aceleración se elige por costo final esperado con el
  Monte Carlo, que tiene los dos límites que siguen.
- **La decisión se comprueba contra el mismo mundo que generó la obra.** Simular cada opción en
  otros futuros dice si la cadena CPM + Monte Carlo elige bien bajo las reglas del simulador, no si
  esas reglas son las de una obra real: en el simulador, acelerar multiplica el ritmo sin estorbos
  entre cuadrillas y la renegociación cumple las semanas prometidas (qué pasa si no las cumple, con
  el plan ya pagado, está medido en «Sensibilidad»). La comprobación es de la
  obra del caso en su semana de corte, no de las 200 obras de la validación.
- **El Monte Carlo trata a cada partida como independiente.** En la obra simulada hay un rendimiento
  común a todas (las mismas cuadrillas, la misma supervisión), así que la dispersión real es mayor:
  en la validación, la fecha real supera el P80 más veces que el 20 % que debería. La banda del
  pronóstico que aprende (predicción conforme) cubre mejor, pero es una banda de la fecha sin
  decidir: no sirve para comparar decisiones, que se siguen eligiendo con el Monte Carlo.
- **El pronóstico que aprende no separa la lluvia del rendimiento.** Lo que se atrasó la estructura
  en la época de lluvias se le carga también a lo interior, y la EAC por grupo usa el CPI de la obra
  para un grupo que todavía no empezó (por eso pierde contra la EAC 1 en los primeros cortes). No
  reemplaza a la replanificación en las decisiones: escalar lo que falta y además sumarle la cola
  PERT cobraría el atraso dos veces.
- **El riesgo y las réplicas se ajustaron juntos, una vez.** Los rangos PERT (sobre todo la cola de
  lo exterior y la de un suministro sin aviso, y el tipo «suministro confirmado») y la frecuencia de
  los atrasos del ascensor en las réplicas se fijaron mirando la cobertura del Monte Carlo en la
  validación: es calibrar contra el mismo mundo simulado que después se usa para medirlo. Con datos
  reales, los rangos se calibran con unas obras terminadas y se validan con otras.
- **Avance lineal en todas las partidas.** El valor ganado de cada partida es su presupuesto por su
  avance físico, también en los suministros, que en la práctica se miden por hitos (anticipo,
  embarque, entrega).
- **Acelerar tiene costo lineal y un tope fijo por partida**, sin rendimientos decrecientes ni
  límites de espacio en obra (dos cuadrillas en el mismo piso se estorban). La aceleración se busca
  con una regla codiciosa (la combinación más barata por tramo, de hasta 3 frentes), no con un
  óptimo global de programación lineal; en una red chica de prueba da lo mismo que la búsqueda
  exhaustiva, pero en la obra entera no está probado que sea el óptimo.
- **La replanificación no inventa atrasos** que todavía no pasaron (lluvias futuras, esperas de
  suministro) ni escala lo que no empezó por el rendimiento observado: en la validación se queda
  corta a mitad de obra. El Monte Carlo los agrega como riesgo, y el pronóstico que aprende corrige
  la fecha que se informa (ver «Pronóstico que aprende»), **no la decisión**: `replan.py`, con el
  que se decide, sigue sin escalar lo pendiente. Qué pasaría si lo hiciera está medido al final de
  esta sección, como sensibilidad.
- **El ahorro del Monte Carlo no es el simulado.** El titular informa el simulado, con su
  intervalo, y el del Monte Carlo al lado. Cuánto difieren y qué parte de la diferencia está
  explicada se mide en cada corrida: al final de esta sección y en «La decisión, simulada».
- **Sin flujo de caja ni costo financiero.** El adelanto al proveedor tiene un costo financiero que
  aquí va dentro del costo de renegociar; no hay curva de pagos, anticipos ni retenciones.
- **La sensibilidad mueve un supuesto a la vez**, no combinaciones.
- **El plan fijo no lleva probabilidades.** Dice cuánto se pierde si el proveedor adelanta menos,
  no qué tan probable es que pase, y no cuenta lo que se recupere con una cláusula de devolución o
  de multa al proveedor.

<!-- cifras-limites:inicio -->
**Medido: el ahorro que prometía el Monte Carlo contra el simulado.** Bs 332.460 contra Bs 305.559 (IC 95 %: Bs 296.226 a Bs 314.892): un 9 % más, fuera de ese intervalo. Sin el rango PERT de la entrega confirmada (A26), que en el simulador no tiene cola, el Monte Carlo prometería Bs 282.596: por debajo del intervalo simulado. Ese rango explica el signo de la diferencia, no su tamaño: sin él, el Monte Carlo se pasa para el otro lado, y esa parte no está explicada (ver «La decisión, simulada»).

**Medido: ¿qué pasaría con la decisión si lo pendiente se escalara por el rendimiento observado?** Con lo que no empezó multiplicado por ×1,060 (el rendimiento aprendido en la semana 40; los suministros no se escalan) y la misma regla de decisión, gana la misma opción, «renegociar y acelerar», acelerando instalación eléctrica de los pisos 5 a 8 (A16) 0,9 semanas, contrapisos y carpetas (A19) 2 semanas y pintura interior (A25) 1,1 semanas: Bs 276.066 de decisión en vez de Bs 208.108. Aplicada a la obra simulada en los mismos 300 futuros, esa decisión ahorra Bs 298.734 frente a no hacer nada (IC 95 %: Bs 293.487 a Bs 303.982), Bs 6.825 menos que la recomendada (IC 95 % de la diferencia: Bs 182 a Bs 13.467), y termina a tiempo en el 54 % de los futuros contra el 22 %. Escalar no mejora el costo esperado en este caso; lo que compra es probabilidad de cumplir el contrato. Es la sensibilidad de un caso en una semana de corte, no de las obras de la validación, y las cifras del README no la usan: `replan.py` no escala lo pendiente y llevar el rendimiento observado a la decisión sigue pendiente.
<!-- cifras-limites:fin -->

## Qué haría falta con datos de una obra real

| Pieza | Fuente real |
|---|---|
| Partidas, presupuesto y precedencias | El presupuesto de obra por ítem (cómputos y precios unitarios) y el cronograma contractual (MS Project, Primavera o planilla), con sus vínculos y desfases. |
| Avance físico | Las planillas de avance o certificados de obra por ítem y por semana, medidos por el residente o la supervisión. |
| Costo real | La contabilidad de obra por ítem: compras de materiales, planillas de mano de obra, alquiler de equipos, subcontratos. |
| Gastos generales y multa | El estado de resultados de la obra (dirección técnica, obrador, seguros) y el contrato (multa por día de atraso, tope, fecha contractual y prórrogas). |
| Lluvia | Registros del SENAMHI para Santa Cruz y el libro de órdenes de la obra (días perdidos por lluvia). |
| Suministros | Órdenes de compra con fecha comprometida y fecha real de entrega de los proveedores clave (acero, aluminio, ascensores, porcelanato). |
| Costo de acelerar | Cotizaciones de cuadrillas adicionales y horas extra por partida, y el límite físico de cuántas caben por piso. |
| Riesgo | Duraciones reales contra planificadas de obras terminadas de la constructora, para calibrar los rangos PERT y la correlación entre partidas. |

Con eso el método es el mismo: CPM para la línea base y la replanificación, valor ganado y earned
schedule para el estado, la fórmula de EAC elegida con las obras terminadas de la constructora (no
con simulaciones), la curva tiempo-costo para acelerar donde rinde y el Monte Carlo para decir con
qué probabilidad se cumple.

## Cómo reproducir

Python 3.12.

```bash
git clone https://github.com/nicolas-miranda-b/control-obra
cd control-obra
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
make reproducir   # build + report + export-web, alrededor de un minuto
make check        # ruff, formato, mypy estricto y pytest
```

| Comando | Qué escribe |
|---|---|
| `python -m obra build` | En `outputs/`: `actividades.csv`, `semanas.csv`, `decisiones.csv`, `aceleracion.csv`, `aceleracion_riesgo.csv`, `montecarlo.csv`, `criticidad.csv`, `validacion.csv`, `validacion_replicas.csv`, `sensibilidad.csv`, `quiebres.csv`, `plan_fijo.csv`, `frontera.csv`, `verificacion.csv`, `aprende.csv`, `aprende_validacion.csv`, `riesgo_partidas.csv` y `resumen.json` |
| `python -m obra report` | `docs/img/*.png`, `outputs/reporte.md` y los bloques de cifras de este README |
| `python -m obra export-web` | `outputs/web/obra.json` para la página, y compara su forma con la documentada abajo |

Opciones útiles: `--semilla N` simula otra obra; `--corte N` mira la obra en otra semana; `--rapido`
usa 600 corridas, 24 obras en la validación, 16 de entrenamiento y 40 futuros (lo usan las pruebas). Con cualquiera de las tres, el
README, `outputs/` y `docs/img/` no se tocan: solo la corrida por defecto da sus cifras, y lo demás
va a `corridas/semilla-N_corte-M/` (fuera de git), salvo que se indique otra carpeta con
`--salidas`, `--figuras` o `--destino`.

Todo es determinista: misma semilla, mismas cifras, y dos corridas seguidas dan archivos idénticos.
La obra, el Monte Carlo, las réplicas, los futuros de la decisión y las obras de entrenamiento usan
generadores aparte derivados de la semilla, así que cambiar el número de corridas no mueve la obra.

## Para el desarrollador de la página

`export-web` escribe **un solo archivo**, `outputs/web/obra.json` (JSON compacto, UTF-8), y falla si
su forma no es esta (la lista de rutas está en `src/obra/forma_obra.txt`). Convenciones:

- **Tiempo:** semanas desde el inicio de obra (número, dos decimales). La semana *n* va de *n* − 1 a
  *n*; para dibujar una barra se usa `inicio` y `fin` tal cual. Una fecha de calendario: el sábado de
  la semana *n* es `proyecto.inicio` + 7(*n* − 1) + 5 días (o usar las `fecha_*` ya calculadas).
- **Montos:** Bs enteros. **Fracciones** (avance, probabilidades, índices): entre 0 y 1, cuatro
  decimales.
- **Costo final:** `costo_final` (y su desglose) es el de **si todo sale según el cronograma**;
  `costo_esperado` y `ahorro_esperado`, los del Monte Carlo. La recomendada es la de menor
  `costo_esperado`: con eso se elige.
- **El ahorro que conviene mostrar primero** es el simulado, con su intervalo:
  `titular.ahorro_simulado` y `titular.ahorro_ic95`. El del Monte Carlo (`titular.ahorro_montecarlo`,
  igual a `ahorro_esperado` de la recomendada) va al lado como «lo que prometía», con
  `titular.exceso_montecarlo` y `titular.montecarlo_en_ic`.
- Lo que no aplica es `null` (la holgura de una partida terminada, el EV después del corte).

```text
version: 1
aviso: texto                                  # «datos simulados…», para mostrar en la demo
unidades: { moneda: "Bs", tiempo: texto, horizonte: "semanal" }

proyecto: {
  nombre, ciudad: texto, inicio: "AAAA-MM-DD" (lunes de la semana 1),
  semanas_base: entero (70), semana_contractual: entero (72), fecha_contractual: "AAAA-MM-DD",
  bac: entero (Bs), partidas: entero (30)
}
corte: { semana: entero (40), fecha: "AAAA-MM-DD", avance_fisico, avance_planificado: fracción }

actividades: [{                               # 30, en orden de id (A01 … A30)
  id: "A01", nombre, partida (capítulo del presupuesto), recurso (cuadrilla o suministro): texto,
  predecesoras: [{ id: texto, tipo: "FC" | "CC", desfase: semanas }],
  inicio_base, fin_base: semanas,             # línea base (CPM)
  holgura_base: semanas, critica_base: booleano,
  inicio, fin: semanas,                       # reales o proyectados (replanificación desde el corte)
  inicio_es, fin_es: "real" | "proyectado",
  holgura, holgura_libre: semanas | null,     # de la replanificación; null si está terminada
  critica: booleano,                          # en la ruta crítica de lo que falta
  presupuesto: entero, costo_real: entero,    # costo real al corte
  avance: fracción,                           # avance físico al corte
  estado: "terminada" | "en curso" | "sin empezar"
}]
tipos_precedencia: { FC: "fin-comienzo", CC: "comienzo-comienzo" }
ruta_critica: [id]                            # de lo que falta, en orden topológico
ruta_critica_base: [id]

semanas: [{                                   # de la 0 al fin proyectado, acumulado en Bs
  semana: entero, pv: entero,
  ev, ac: entero | null,                      # reales, hasta el corte
  ev_proyectado, ac_proyectado: entero | null # desde el corte hasta el fin
}]

indicadores: {
  bac, pv, ev, ac, cv, sv: entero, spi, cpi: número,
  eac: [{ id: "cpi" | "presupuesto" | "cpi_spi", formula, nombre, supuesto: texto,
          valor, etc, vac: entero }],
  eac_recomendada: id, vac: entero (de la recomendada),
  es: { es: semanas, at: entero, spi_t: número, ieac_t: semanas, atraso: semanas,
        semana_fin: entero, fecha_fin: "AAAA-MM-DD" },
  cpm: { fin: semanas, semana_fin: entero, fecha_fin: "AAAA-MM-DD" },
  fecha_recomendada: "es" | "cpm" | "lineal"  # la que mejor acierta en la validación
}

decisiones: {
  recomendada: "nada" | "acelerar" | "renegociar" | "combinar",
  semana_contractual: entero,
  valor_semana: { gastos_generales, multa: entero },   # Bs por semana
  renegociar: { id: "A26", semanas: semanas que gana la entrega, costo: entero },
  opciones: [{                                # las cuatro, en ese orden
    id, nombre: texto, disponible: booleano,
    costo_final, costo_directo, costo_extra, gastos_generales, multa: entero,
    fin: semanas, semana_fin: entero, fecha_fin: "AAAA-MM-DD",
    semanas_ganadas: entero, ahorro: entero,  # frente a no hacer nada, con el cronograma
    p_a_tiempo: fracción, p50, p80: semanas, costo_esperado: entero,   # Monte Carlo
    ahorro_esperado: entero,                  # frente a no hacer nada, con el Monte Carlo
    ruta_critica: [id],
    cambios: [{ id, nombre, como: "acelerar" | "renegociar",
                antes, despues: semanas que le faltan, costo: entero }]
  }],
  aceleracion: {                              # curvas tiempo-costo (el primer tramo es el punto de partida)
    acelerar: [Tramo], combinar: [Tramo]
  },
  con_riesgo: {
    probabilidad_objetivo: fracción (0,8),
    acelerar, combinar: null | {
      optimo:   PuntoRiesgo,                  # menor costo esperado en la curva
      objetivo: PuntoRiesgo | null            # el primero que llega a probabilidad_objetivo
    }
  }
}
Tramo: { semanas: ganadas acumuladas, costo: entero acumulado, costo_semana: entero,
         partidas: [id], fin: semanas, cambia_ruta: booleano }
PuntoRiesgo: { fin: semanas (cronograma), costo_acelerar: entero, p_a_tiempo: fracción,
               costo_esperado: entero }

montecarlo: {
  corridas: entero, semilla: entero, semana_contractual: entero,
  histograma: { semanas: [entero], conteos: { nada, acelerar, renegociar, combinar: [entero] } },
  p_a_tiempo, p50, p80: { nada, acelerar, renegociar, combinar: número },
  criticidad: [{ id, nombre, nada, recomendada: fracción }],   # solo las pendientes
  percentil_real: fracción                    # dónde cae la fecha real simulada (sin decidir)
}

linea_base: {
  costo: { regla: texto, valor, sin_valor_ganado, eac, real: entero },
  fecha: { regla: texto, fin, earned_schedule, cpm, real: semanas }
}

validacion: {
  obra: { costo_real: entero, fin_real: semanas,
          cortes: [{ corte: entero, avance: fracción,
                     costo: { cpi, presupuesto, cpi_spi, sin_valor_ganado: entero },
                     fin: { es, cpm, lineal: semanas } }] },
  replicas: { n: entero, cortes: [entero],
              costo: [{ id, nombre, error: [fracción], sesgo: [fracción] }],   # uno por corte
              fecha: [{ id, nombre, error: [semanas], sesgo: [semanas] }],
              cobertura_p50, cobertura_p80: fracción },
  formula_elegida: id de eac, fecha_elegida: "es" | "cpm" | "lineal"
}

sensibilidad: {
  recomendada: id,
  factores: [{ id, nombre, unidad: texto,
               valores: [{ mult, valor: número, ganador: id, ventaja: entero }],
               quiebres: [{ lado: "abajo" | "arriba", rival: id | null, mult, valor: número | null,
                            en_rango: booleano }] }],
  # Agregado en diciembre de 2026: la recomendada ya pagada, con la entrega adelantada menos de lo negociado
  plan_fijo: null | {                         # null si la recomendada no renegocia
    actividad: id, negociadas: semanas, costo: entero,     # lo que se paga aunque no se cumpla
    alternativa: id | null,                   # la mejor opción simulada que no renegocia
    quiebre: semanas | null,                  # por debajo, cuesta más que no hacer nada
    quiebre_alternativa: semanas | null,      # por debajo, habría convenido la alternativa
    casos: [{ semanas, ahorro: entero, ahorro_ic95: [entero, entero],   # frente a no hacer nada
              ventaja_alternativa: entero | null }] }                   # frente a la alternativa
}

supuestos: [{ nombre: texto, valor: número | texto | [número], unidad, tipo, donde: texto }]

# Agregado en diciembre de 2026 (claves nuevas; las de arriba no cambian)
verificacion: {                               # la decisión aplicada a la obra simulada en otros futuros
  futuros: entero (300), recomendada, mejor_simulada: id, gana: booleano,
  frecuencia_mejor: fracción,                 # futuros en que la recomendada es la más barata
  opciones: [{ id, costo_decision, costo_esperado_simulado, ahorro_simulado, ahorro_montecarlo: entero,
               ahorro_ic95: [entero, entero], p_a_tiempo_simulado, p_a_tiempo_montecarlo: fracción,
               p50_simulado, p80_simulado: semanas }],
  histograma: { semanas: [entero], conteos: { nada, acelerar, renegociar, combinar: [entero] } }
}
frontera: {
  valor_semana: entero,                       # gastos generales + multa de una semana de atraso
  puntos: [{ curva: "acelerar" | "combinar", costo_decision: entero, fin_cpm, semanas_esperadas, p50: semanas,
             p_a_tiempo: fracción, costo_esperado: entero, eficiente, recomendado: booleano,
             costo_semana: entero | null,     # Bs por semana esperada desde el eficiente anterior
             ahorro_simulado, ahorro_simulado_error: entero }]   # frente a no hacer nada, simulado
}
cascada: [{ paso: "gastos_generales" | "multa" | "renegociar" | "acelerar", valor: entero }]
riesgo_partidas: [{ id, nombre, criticidad_nada, criticidad_recomendada,
                    sensibilidad_nada, sensibilidad_recomendada: número }]   # sensibilidad: Spearman, −1 a 1
aprende: {
  hiperparametros: { previo, ruido, contraccion: número, obras_entrenamiento: entero },
  banda: [fracción, fracción] (0,1 y 0,9), real: { fin: semanas, costo: entero },
  abanico: [{ corte, partidas: entero, rendimiento: número, fin, fin_bajo, fin_medio, fin_alto: semanas,
              costo, costo_bajo, costo_medio, costo_alto: entero,
              es, cpm: semanas | null, eac: entero | null }],   # los clásicos en el mismo corte
  validacion: { n: entero, cortes: [entero],
                fecha: [{ id: "es" | "cpm" | "aprende", nombre, error, sesgo: [semanas] }],
                costo: [{ id: "cpi" | "grupos", nombre, error, sesgo: [fracción] }],
                cobertura_fecha, cobertura_costo: [fracción], cobertura_montecarlo: fracción }
}

# Agregado el 3 de diciembre de 2026 (claves nuevas en la raíz; las de arriba no cambian)
titular: {                                    # las cifras de apertura, de la recomendada
  decision: id, costo_decision: entero,
  ahorro_simulado: entero, ahorro_ic95: [entero, entero],   # frente a no hacer nada, en la obra simulada
  ahorro_montecarlo: entero,                  # lo que prometía el Monte Carlo (= ahorro_esperado)
  exceso_montecarlo: fracción,                # ahorro_montecarlo / ahorro_simulado − 1
  montecarlo_en_ic: booleano,                 # ¿el del Monte Carlo cae dentro de ahorro_ic95?
  frecuencia_mejor, p_a_tiempo_montecarlo, p_a_tiempo_simulado: fracción,
  atraso: semanas (earned schedule), spi, cpi: número,
  semana_fin_sin_decidir, semana_fin: entero, # del cronograma, sin decidir y con la recomendada
  semana_siguiente: { costo_hasta, costo: entero | null,   # Bs por semana esperada: hasta la recomendada y la siguiente
                      valor: entero },        # lo que vale como máximo una semana de atraso
  quiebre: null | { factor: id, nombre: texto, lado: "abajo" | "arriba", rival: id | null,
                    mult, valor: número | null }           # el quiebre más cercano; factor puede ser semanas_plan_fijo
}
brecha: {                                     # por qué el ahorro del Monte Carlo no es el simulado
  semanas_montecarlo, semanas_simuladas: semanas que gana la recomendada (medias),
  costo_directo: entero,                      # costo directo simulado de la recomendada menos el de no hacer nada
  fin_medio: [{ id, montecarlo, simulado: semanas }],      # fin medio de cada opción en los dos mundos
  suministro: id | null, cola_suministro: semanas,         # la entrega confirmada y lo que le suma su rango PERT
  ahorro_sin_cola: entero,                    # el del Monte Carlo sin ese rango (mismas decisiones)
  ahorro_escalado: entero                     # y con lo no empezado escalado por el rendimiento aprendido
}
escalado: {                                   # sensibilidad: decidir con lo no empezado escalado
  factor: número, recomendada: id, misma_opcion: booleano, costo_decision: entero,
  cambios: [{ id, nombre, como, antes, despues, costo }],  # como en decisiones.opciones[].cambios
  ahorro_simulado: entero, ahorro_ic95: [entero, entero],  # de esa decisión, en los mismos futuros
  diferencia: entero, diferencia_ic95: [entero, entero],   # lo que ahorra de menos que la recomendada
  p_a_tiempo_simulado: fracción
}
```

Para las tres vistas de la demo: el **Gantt** sale de `actividades` (barras de `inicio_base` a
`fin_base` y de `inicio` a `fin`, partidas con `critica`, el corte en `corte.semana`); la **curva S**,
de `semanas` (con `corte.semana` y `proyecto.semana_contractual` como líneas verticales); las
**decisiones**, de `decisiones.opciones` (fecha contra `costo_esperado`, `ahorro_esperado`,
`p_a_tiempo` y `cambios`) y, si se quiere mostrar la curva de aceleración, de
`decisiones.aceleracion`. Para las vistas nuevas: la **frontera** (`frontera.puntos`, x =
`semanas_esperadas`, y = `costo_decision`, con `costo_semana` al pasar el mouse y el ahorro
simulado al lado del esperado), la **comprobación** (`verificacion.opciones` e
`verificacion.histograma`), la **cascada** (`cascada`), el **abanico** del pronóstico
(`aprende.abanico`, banda de `fin_bajo` a `fin_alto`) y el **riesgo por partida**
(`riesgo_partidas`). Para la cabecera de la demo, `titular`: la decisión, su costo, el ahorro
simulado con el intervalo y, al lado, lo que prometía el Monte Carlo; `brecha` y `escalado` sirven
para una nota «cuánto creerle» (dos barras por opción con `brecha.fin_medio`, y la decisión
alternativa de `escalado` contra la recomendada).

## Estructura

```
src/obra/
  config.py       parámetros y supuestos con nombre (costos, simulación, eventos, riesgo, validación)
  red.py          las 30 partidas: presupuesto, duración, precedencias y datos para acelerar
  cpm.py          CPM propio, vectorizado en lotes (holgura total y libre, ruta crítica)
  simulacion.py   la obra simulada semana a semana (avance, costo, lluvia, suministros)
  valor_ganado.py PV, EV, AC, índices, las tres EAC y earned schedule
  replan.py       replanificación desde el corte y curva S proyectada
  decisiones.py   curva de aceleración, renegociación, combinación y costo final
  montecarlo.py   Monte Carlo PERT, criticidad y riesgo de cada punto de aceleración
  linea_base.py   las reglas de la obra
  validacion.py   la obra hasta el final y las obras de la validación
  sensibilidad.py un supuesto a la vez y quiebres
  entrega.py      el plan ya pagado, si el proveedor adelanta la entrega menos de lo negociado
  verificacion.py cada decisión aplicada a la obra simulada en otros futuros
  brecha.py       el ahorro del Monte Carlo contra el simulado, y la decisión con lo pendiente escalado
  frontera.py     la frontera costo-plazo y el costo de cada semana
  aprende.py      el pronóstico que aprende: rendimiento, CPI por grupo y banda conforme
  pipeline.py     el cálculo completo, en orden
  salidas.py      archivos de outputs/
  reporte.py      figuras, reporte y bloques del README
  galeria.py      las figuras y los bloques de los métodos nuevos
  estilo.py       paleta, letra y ayudas comunes de las figuras
  web.py          obra.json para la página y comparación de su forma
  forma_obra.txt  las rutas de claves de obra.json
  cli.py          python -m obra
tests/            pytest (la suite tarda unos dos minutos)
docs/             método y figuras
outputs/          resultados de make reproducir (outputs/web/ es lo que lee la página)
```

## Licencia

Código y datos bajo licencia MIT (ver [`LICENSE`](LICENSE)), © 2026 Nicolás Miranda Bastos. Los
datos son simulados y los costos, supuestos: no hay datos de terceros.
