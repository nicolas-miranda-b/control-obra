# Control de una obra: dónde intervenir para que no se disparen el costo ni el plazo

[![CI](https://github.com/nicolas-miranda-b/control-obra/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/control-obra/actions/workflows/ci.yml) · **Demo interactiva:** <https://nicolas-miranda-b.github.io/proyectos/obra/>

Un caso de decisión, no solo un tablero: un edificio de departamentos en Santa Cruz de la Sierra
(Bolivia), con su cronograma por el método de la ruta crítica, su avance medido con valor ganado y
*earned schedule*, dos decisiones que se pueden tomar a mitad de obra (acelerar partidas críticas o
renegociar un suministro) comparadas en costo final y fecha de entrega, un Monte Carlo que les pone
riesgo y con el que se elige hasta dónde acelerar, y una validación de los pronósticos contra la obra
simulada hasta el final.

> **Datos simulados.** La obra, su avance semana a semana, sus costos reales, la lluvia y los
> atrasos de los suministros son **simulados** con una semilla fija; el presupuesto, las
> duraciones, la fecha contractual, la multa, los gastos generales y lo que cuesta acelerar o
> renegociar son **supuestos** con nombre. No son datos de ningún cliente ni de ninguna empresa.

**Moneda y horizonte.** Todo en bolivianos (Bs); el presupuesto de las partidas es costo directo.
Horizonte **semanal**: el tiempo se cuenta en semanas de obra desde el lunes 23 de febrero de 2026, y
la semana *n* va del instante *n* − 1 al *n*.

**In English.** A construction project-control case for an 8-storey apartment building in Santa Cruz
de la Sierra, Bolivia. Thirty work packages with budget, duration and finish-to-start or lagged
start-to-start links feed a hand-written CPM (networkx only for the topological order). Weekly
progress and actual cost are simulated with a fixed seed (rain, crew productivity, price drift and a
late lift delivery). At the status date the case computes earned value (SPI, CPI, three EAC formulas)
and earned schedule, reschedules the remaining work with CPM, and compares two decisions — crashing
critical activities along a cost-time curve, or paying the lift supplier to expedite delivery — and
their combination, on expected final cost (direct cost, site overheads and delay penalties): a
5,000-run PERT Monte Carlo of the remaining work decides how far to crash, and gives the chance of
meeting the contract date and each activity's criticality index. Because the future is simulated,
the forecasts of the project as it stands (final cost, finish date and Monte Carlo coverage) are
validated against the simulated project run to the end and across 200 simulated projects; the
outcome of the decisions is not, because the simulator does not crash or renegotiate. `make
reproducir` regenerates every number, sentence and figure below.

<!-- cifras-ingles:inicio -->
**Recommendation** (seed 20261129; simulated progress, costs and delays; amounts in bolivianos): at week 40 (28 November 2026) the building is 3.8 weeks late and over budget (SPI 0.88, CPI 0.92). Doing nothing, it costs Bs 21.72 million in direct cost (EAC = BAC / CPI, the best formula in a 200-project validation) and finishes in week 78, 6 weeks past the contract date (week 72), because the lift supplier announced a late delivery. The best option, chosen by expected cost in a 5,000-run PERT Monte Carlo of the remaining work, is **renegotiating the lift delivery and crashing the finishing works**: it costs Bs 208,108, moves the scheduled completion to week 72 and lowers the expected final cost (direct cost, site overheads and delay penalties) from Bs 25,312,151 to Bs 24,979,691, saving Bs 332,460. It does not secure the contract date: the chance of meeting it is 6 %, with a median finish in week 74; what it cuts is the expected penalty.
<!-- cifras-ingles:fin -->

## La pregunta

Una constructora levanta un edificio de planta baja y 8 pisos. En la semana 40 de una obra
planificada en 70, con la fecha contractual en la 72, el directorio pregunta tres cosas: **¿cómo
vamos contra la línea base?, ¿cuánto va a costar al final y cuándo termina?, y ¿dónde intervenir:
acelerar una partida crítica o renegociar un suministro?** Gastar menos de lo previsto a la fecha no
es ahorrar si se hizo menos de lo previsto; acelerar una partida que no está en la ruta crítica no
adelanta nada; y adelantar una entrega puede ganar menos semanas de las que promete, si aparece otra
ruta crítica. Antes de pagar una segunda cuadrilla o un adelanto hay que saber cuánto vale cada
semana, qué la mueve y con qué riesgo.

## Recomendación

<!-- cifras:inicio -->
Semilla 20261129. Montos en **Bs**; tiempo en **semanas de obra** (horizonte semanal). **La obra, su avance, sus costos y sus atrasos son simulados; presupuesto, plazos, multa y costos de acelerar, supuestos.**

**Renegociar la entrega del ascensor y acelerar contrapisos y carpetas (A19) 2 semanas y pintura interior (A25) 0,5 semanas.** Cuesta Bs 208.108 (Bs 95.000 la renegociación y Bs 113.108 acelerar) y adelanta el fin del cronograma de la semana 78 a la **72** (la fecha contractual). Con el riesgo de lo que falta (Monte Carlo de 5.000 corridas), el costo final esperado baja de Bs 25.312.151 a **Bs 24.979.691**: **Bs 332.460 menos**, porque en promedio la obra termina 5,4 semanas antes (Bs 216.232 de gastos generales) y paga 5,4 semanas menos de multa (Bs 324.336). Termina a tiempo en el 6,2 % de las corridas, con la mediana en la semana 74: no asegura la fecha contractual, achica la multa esperada.

**Cómo va (semana 40, 28 de noviembre de 2026).** Va 3,8 semanas atrasada (earned schedule) y un 9,3 % por encima del presupuesto de lo hecho: **SPI 0,88 y CPI 0,92**. Hizo el 49,4 % de la obra (en Bs de presupuesto) cuando la línea base decía 56,3 %, y gastó Bs 10.721.574 en lo que estaba presupuestado en Bs 9.811.958.

**Cuánto va a costar y cuándo termina, sin decidir nada.** Costo directo final: **Bs 21,72 millones** (EAC 1 = BAC / CPI, la fórmula que mejor acierta en la validación), Bs 1.842.971 más que el presupuesto. Fin: **semana 78 (21 de agosto de 2027)** según earned schedule, 6 semanas después de la fecha contractual (semana 72); la replanificación CPM, que ya sabe del atraso del ascensor, da la semana 78. La ruta crítica de lo que falta es ascensores: fabricación e importación (A26), ascensores: montaje y puesta en marcha (A27) y limpieza final y entrega (A30).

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
| Ahorro esperado frente a no hacer nada | Bs 0 | Bs 85.380 | Bs 219.740 | Bs 332.460 |
| Costo final si todo sale según el cronograma | Bs 25.202.971 | Bs 25.112.971 | Bs 24.897.971 | Bs 24.811.079 |

**Por qué con riesgo.** El cronograma de cada partida es su duración más probable, no su mediana, y la cola del riesgo va hacia después: renegociar y acelerar termina a tiempo en el **6,2 %** de las corridas; la mediana y el P80 caen en la semana 74. Elegida solo con el cronograma, renegociar y acelerar pararía en Bs 87.641 de aceleración, con el cronograma en la semana 72 (justo la fecha contractual): costaría Bs 24.785.612 si todo saliera según lo más probable, pero cumpliría en el 2,4 % de las corridas y su costo esperado sería Bs 24.994.404, Bs 14.713 más que el de la recomendada. Llegar a un 80 % de probabilidad de cumplir cuesta Bs 323.138 de aceleración (cronograma en la semana 70) y sube el costo esperado Bs 47.110 sobre el óptimo: un seguro contra la multa.

**Qué la cambiaría.** El quiebre más cercano: si acelerar costara 2,23 veces lo supuesto (+123 %), conviene renegociar el ascensor sin acelerar. Además, si el proveedor del ascensor adelanta la entrega menos de 1,6 semanas (en vez de 6 semanas), conviene acelerar partidas críticas en lugar de renegociar y acelerar; si la multa fuera menor que Bs 4.819 por semana (es Bs 60.000), conviene renegociar el ascensor sin acelerar. Ningún otro supuesto la cambia en el rango probado (ver «Sensibilidad»).
<!-- cifras:fin -->

![Costo de adelantar cada semana y costo final esperado de cada opción](docs/img/decisiones.png)

A la izquierda, cada escalón es un tramo de la curva de aceleración: cuánto cuesta adelantar una
semana el fin del cronograma. La línea punteada es lo que ahorra esa semana si todo sale según el
cronograma (gastos generales y, si hay atraso, multa); cuando aparece una segunda ruta crítica hay
que acelerar dos frentes a la vez y el escalón salta. Con el riesgo, el cronograma que llega justo a
la fecha contractual paga multa en casi todas las corridas, así que la línea vertical, el punto de
menor costo esperado, puede quedar más allá de donde cruza la punteada. A la derecha, el costo final
esperado y la semana de fin del cronograma de las cuatro opciones.

## Recorrido de 3 minutos

1. **La respuesta (30 s).** Lee los dos primeros párrafos de [Recomendación](#recomendación): qué
   hacer, cuánto cuesta, cuántas semanas gana y cuánto ahorra.
2. **Dónde está el problema (30 s).** Mira el Gantt (`docs/img/gantt.png`): lo real contra la línea
   base y qué partidas mandan ahora en la fecha de fin.
3. **Cómo va la plata (30 s).** Mira la curva S (`docs/img/curva_s.png`): lo ganado, lo gastado y la
   proyección hasta el fin.
4. **Por qué esa decisión (30 s).** Mira la figura de arriba y lee el párrafo «Por qué».
5. **Con qué riesgo (30 s).** Mira el histograma del Monte Carlo (`docs/img/montecarlo.png`) y la
   criticidad (`docs/img/criticidad.png`).
6. **Cuánto creerle (30 s).** Mira la validación (`docs/img/validacion.png`): qué fórmula acierta
   contra la obra simulada hasta el final, y lee el párrafo de
   [Referencia sin valor ganado](#referencia-sin-valor-ganado-las-reglas-de-la-obra).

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
   de fin e índice de criticidad.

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

## Sensibilidad

Se mueve **un supuesto a la vez** y se vuelve a elegir entre las cuatro opciones por su costo final
esperado, con el punto de aceleración que mejor convenga en cada escenario: la multa por semana de
atraso (de ×0, sin multa, a ×2), los gastos generales por semana, el costo de acelerar todas las
partidas, el costo de renegociar y las semanas que de verdad gana la entrega si se renegocia (lo que
promete el proveedor es justo el dato menos seguro). Los **quiebres** dicen con qué valor otra opción
pasa a costar menos o deja de convenir acelerar: si acelerar no paga, «renegociar y acelerar» queda
igual a «renegociar» y la decisión cambia aunque las dos cuesten lo mismo.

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
- **Las decisiones no se validan contra la obra simulada.** El simulador no acelera ni renegocia: la
  validación mide los pronósticos de la obra tal como va (costo final, fecha y cobertura del Monte
  Carlo), no lo que pasaría al decidir. El ahorro esperado de la recomendada sale del CPM de lo que
  falta y del Monte Carlo; simular la obra con la decisión aplicada sería el paso siguiente.
- **El Monte Carlo trata a cada partida como independiente.** En la obra simulada hay un rendimiento
  común a todas (las mismas cuadrillas, la misma supervisión), así que la dispersión real es mayor:
  en la validación, la fecha real supera el P80 más veces que el 20 % que debería. Un factor común
  por corrida, calibrado con obras terminadas, lo corregiría.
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
  suministro): en la validación se queda corta a mitad de obra. El Monte Carlo los agrega como riesgo.
- **Sin flujo de caja ni costo financiero.** El adelanto al proveedor tiene un costo financiero que
  aquí va dentro del costo de renegociar; no hay curva de pagos, anticipos ni retenciones.
- **La sensibilidad mueve un supuesto a la vez**, no combinaciones.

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
make reproducir   # build + report + export-web, unos 15 segundos
make check        # ruff, formato, mypy estricto y pytest
```

| Comando | Qué escribe |
|---|---|
| `python -m obra build` | En `outputs/`: `actividades.csv`, `semanas.csv`, `decisiones.csv`, `aceleracion.csv`, `aceleracion_riesgo.csv`, `montecarlo.csv`, `criticidad.csv`, `validacion.csv`, `validacion_replicas.csv`, `sensibilidad.csv`, `quiebres.csv` y `resumen.json` |
| `python -m obra report` | `docs/img/*.png`, `outputs/reporte.md` y los bloques de cifras de este README |
| `python -m obra export-web` | `outputs/web/obra.json` para la página, y compara su forma con la documentada abajo |

Opciones útiles: `--semilla N` simula otra obra; `--corte N` mira la obra en otra semana; `--rapido`
usa 600 corridas y 24 obras en la validación (lo usan las pruebas). Con cualquiera de las tres, el
README, `outputs/` y `docs/img/` no se tocan: solo la corrida por defecto da sus cifras, y lo demás
va a `corridas/semilla-N_corte-M/` (fuera de git), salvo que se indique otra carpeta con
`--salidas`, `--figuras` o `--destino`.

Todo es determinista: misma semilla, mismas cifras, y dos corridas seguidas dan archivos idénticos.
La obra, el Monte Carlo y las réplicas usan generadores aparte derivados de la semilla, así que
cambiar el número de corridas no mueve la obra.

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
  `costo_esperado`: es la cifra que conviene mostrar.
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
                            en_rango: booleano }] }]
}

supuestos: [{ nombre: texto, valor: número | texto | [número], unidad, tipo, donde: texto }]
```

Para las tres vistas de la demo: el **Gantt** sale de `actividades` (barras de `inicio_base` a
`fin_base` y de `inicio` a `fin`, partidas con `critica`, el corte en `corte.semana`); la **curva S**,
de `semanas` (con `corte.semana` y `proyecto.semana_contractual` como líneas verticales); las
**decisiones**, de `decisiones.opciones` (fecha contra `costo_esperado`, `ahorro_esperado`,
`p_a_tiempo` y `cambios`) y, si se quiere mostrar la curva de aceleración, de
`decisiones.aceleracion`.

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
  pipeline.py     el cálculo completo, en orden
  salidas.py      archivos de outputs/
  reporte.py      figuras, reporte y bloques del README
  web.py          obra.json para la página y comparación de su forma
  forma_obra.txt  las rutas de claves de obra.json
  cli.py          python -m obra
tests/            pytest (la suite tarda unos 30 s)
docs/             método y figuras
outputs/          resultados de make reproducir (outputs/web/ es lo que lee la página)
```

## Licencia

Código y datos bajo licencia MIT (ver [`LICENSE`](LICENSE)), © 2026 Nicolás Miranda Bastos. Los
datos son simulados y los costos, supuestos: no hay datos de terceros.
