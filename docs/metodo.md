# Método

Cómo calcula el caso cada número, con las fórmulas y dónde está cada una en el código. Los valores
son los de `src/obra/config.py` (supuestos y reglas de la simulación) y `src/obra/red.py` (las
partidas).

**Supuesto:** el presupuesto, las duraciones y las precedencias de las partidas, la fecha
contractual, los gastos generales, la multa, lo que cuesta acelerar y renegociar, y los rangos PERT.
**Simulado, con semilla:** el avance y el costo real de cada partida semana a semana, la lluvia, los
atrasos de suministro y las obras de la validación. **Escenario:** lo que mueve la sensibilidad.

**Unidades:** montos en Bs (costo directo, salvo donde se suman gastos generales y multa); tiempo en
semanas desde el inicio de obra. La semana *n* va de *t* = *n* − 1 a *t* = *n*: algo que termina en
*t* = 73,2 termina en la semana 74. La obra empieza el lunes 23 de febrero de 2026 y la semana *n*
termina el sábado 23-feb-2026 + 7(*n* − 1) + 5 días.

Notación: *i* y *j* son partidas, *d* su duración, *l* el desfase de una precedencia, *t* el tiempo.

## 1. La obra y su línea base (`red.py`, `cpm.py`)

Un edificio de departamentos de planta baja y 8 pisos (unos 5.400 m² construidos), en 30 partidas.
Cada partida lleva presupuesto (Bs), duración (semanas), precedencias, la cuadrilla o el suministro
que marca su ritmo, su exposición a la lluvia, la parte de su costo que son materiales, a qué deriva
de precios responde (acero, importado o local) y cuánto se puede acelerar y a qué costo.

Dos tipos de precedencia:

- **Fin-comienzo (FC):** la sucesora empieza cuando termina la predecesora, más el desfase.
- **Comienzo-comienzo con desfase (CC):** la sucesora entra cuando la predecesora lleva *l* semanas
  de trabajo, y no termina antes que ella. Es cómo se escalonan las cuadrillas en un mismo bloque de
  pisos: los plomeros entran dos semanas después que los albañiles y van detrás de ellos. Lo usan
  las instalaciones (detrás de la mampostería) y los contrapisos (detrás del revoque).

**CPM, pasada hacia adelante** (inicio y fin tempranos, en orden topológico; el orden sale de
`networkx.lexicographical_topological_sort`, el cálculo es propio):

```math
IT_j = \max\Big(p_j,\ \max_{i \xrightarrow{FC} j} (FT_i + l_{ij}),\ \max_{i \xrightarrow{CC} j} \big(IT_i + l_{ij},\ FT_i - d_j\big)\Big)
\qquad FT_j = IT_j + d_j \qquad T = \max_j FT_j
```

*p_j* es un piso (al replanificar, la semana de corte; en la línea base, 0).

**Pasada hacia atrás** (fin e inicio tardíos):

```math
FA_i = \min\Big(T,\ \min_{i \xrightarrow{FC} j} (IA_j - l_{ij}),\ \min_{i \xrightarrow{CC} j} \big(IA_j - l_{ij} + d_i,\ FA_j\big)\Big)
\qquad IA_i = FA_i - d_i
```

**Holguras.** Total: $HT_i = IA_i - IT_i$ (cuánto se puede atrasar sin mover el fin de la obra).
Libre: cuánto se puede atrasar sin mover el inicio temprano de ninguna sucesora,

```math
HL_i = \min\Big(\min_{i \xrightarrow{FC} j} (IT_j - l_{ij} - FT_i),\ \min_{i \xrightarrow{CC} j} \big(IT_j - l_{ij} - IT_i,\ FT_j - FT_i\big)\Big)
```

y $T - FT_i$ si no tiene sucesoras. Una partida es **crítica** si $HT_i = 0$ (tolerancia 10⁻⁶ semanas).

El cálculo está vectorizado: las duraciones pueden venir en un lote (una fila por corrida del Monte
Carlo o por combinación de partidas que se prueba al acelerar) y cada pasada recorre las partidas una
vez, con numpy sobre las filas. `tests/test_cpm.py` lo prueba con la red de manual de una casa de 14
actividades (44 semanas, ruta crítica A-B-C-E-F-J-L-N, holguras D 4, G 4, H 4, I 2, K 1 y M 4), con
una red comienzo-comienzo calculada a mano y comparando el lote con el cálculo fila por fila.

## 2. La obra simulada (`simulacion.py`)

En una obra real es lo que se mide. Aquí, semana a semana y en orden topológico:

- **Inicio.** Una partida está lista cuando sus FC terminaron (más el desfase) y sus CC llevan el
  desfase de trabajo hecho; empieza en ese instante, dentro de la semana, más la espera de su
  suministro si la hay.
- **Ritmo** (semanas de trabajo planificado por semana de calendario), con $f_j$ el factor de
  duración de la partida y $L_t$ la fracción de la semana perdida por lluvia:

```math
r_{jt} = \frac{1 - e_j\, L_t}{f_j} \qquad f_j = F \cdot \exp(\varepsilon_j),\ \varepsilon_j \sim \mathcal{N}(0;\ 0{,}06)
\qquad L_t = \begin{cases} U(0{,}2;\ 0{,}6) & \text{con probabilidad } q_{\text{mes}(t)} \\ 0 & \text{si no} \end{cases}
```

  *e_j* es la exposición a la lluvia (0 bajo techo, 1 a cielo abierto), *F* el rendimiento común de
  la obra (1,03 en el caso) y *q* la probabilidad de lluvia del mes (de 0,05 en julio a 0,60 en
  enero). Un comienzo-comienzo nunca va más adelantado que su predecesora (en fracción hecha).
- **Suministro.** La fabricación del ascensor avanza con el calendario del proveedor (ritmo 1). Si
  avisa un atraso de *a* semanas, desde el aviso lo que falta se estira hasta la nueva fecha:
  $r = (d - w)/(\text{entrega} - t)$, con *w* el trabajo hecho.
- **Costo.** Los materiales se pagan según el avance y la mano de obra por cada semana en obra:

```math
\Delta AC_{jt} = B_j\, c_j \left( m_j\, \frac{\Delta w_{jt}}{d_j} + (1 - m_j)\, \frac{\Delta t^{\text{obra}}_{jt}}{d_j} \right)
\qquad c_j = (1 + s)(1 + s_{\text{grupo}(j)})\, \exp(\eta_j),\ \eta_j \sim \mathcal{N}(0;\ 0{,}03)
```

  con $B_j$ el presupuesto, $m_j$ la parte de materiales, *s* el sobrecosto común (2 %) y
  $s_{\text{grupo}}$ el del acero (6 %) o lo importado (4 %). Si llueve o la partida va lenta, la
  cuadrilla está más semanas en obra y cuesta más: el atraso también es sobrecosto.

Sin lluvia, sin atrasos y sin sobrecostos, la obra simulada es exactamente la línea base
(`tests/test_simulacion.py`). Las pruebas también comprueban que el avance nunca baja, llega como
máximo a 100 % y que nada empieza antes que sus predecesoras.

## 3. Valor ganado y earned schedule (`valor_ganado.py`)

Cada partida reparte su presupuesto en línea recta entre su inicio y su fin tempranos de la línea
base. Al final de la semana *t*:

```math
PV_t = \sum_j B_j\, \operatorname{clip}\!\Big(\frac{t - IT_j}{d_j}, 0, 1\Big)
\qquad EV_t = \sum_j B_j\, p_{jt}
\qquad AC_t = \sum_j \text{costo real}_{jt}
```

```math
CV = EV - AC \qquad SV = EV - PV \qquad SPI = \frac{EV}{PV} \qquad CPI = \frac{EV}{AC}
```

**Tres EAC** (costo directo final estimado), con $ETC = EAC - AC$ y $VAC = BAC - EAC$:

| Fórmula | Supone que |
|---|---|
| $EAC_1 = BAC / CPI$ | lo que falta cuesta como lo hecho |
| $EAC_2 = AC + (BAC - EV)$ | lo que falta cuesta lo presupuestado |
| $EAC_3 = AC + (BAC - EV)/(CPI \cdot SPI)$ | lo que falta cuesta como lo hecho y el atraso lo encarece |

Se recomienda la de menor error absoluto medio en la validación (paso 9), en los cortes de las
semanas 30, 40 y 50.

**Earned schedule** (Lipke, 2003). Con *C* la última semana en que $PV_C \le EV$:

```math
ES = C + \frac{EV - PV_C}{PV_{C+1} - PV_C}
\qquad SPI(t) = \frac{ES}{AT}
\qquad IEAC(t) = \frac{PD}{SPI(t)}
```

*AT* es la semana de corte y *PD* la duración planificada (70 semanas). A diferencia del SPI en Bs,
que vuelve a 1 al terminar la obra aunque termine tarde, $SPI(t)$ sigue midiendo el atraso.

## 4. Replanificación desde el corte (`replan.py`)

El CPM de lo que falta, con lo que la obra sabe en la semana de corte:

- las partidas terminadas salen de la red;
- una partida en curso empieza en el corte con lo que le falta al ritmo que lleva,
  $(1 - p)\, d \cdot \frac{t_{\text{transcurrido}}}{p\, d}$, acotado entre 0,7 y 2 veces el
  planificado (con menos del 15 % hecho o menos de una semana en obra, el ritmo planificado);
- un suministro en curso termina en la fecha de entrega que conoce la obra (la corregida, si el
  fabricante ya avisó);
- lo que no empezó dura lo de la línea base;
- un comienzo-comienzo con la predecesora en curso espera solo el desfase que le falta, al ritmo de
  la predecesora; si la predecesora se acelera, el desfase se acorta en proporción.

La **curva S proyectada** reparte lo que falta de cada partida en línea recta entre su inicio y su
fin replanificados (EV proyectado); el AC proyectado suma $ETC/(BAC - EV)$ Bs por cada Bs de
presupuesto ganado, con la EAC recomendada, y termina en esa EAC.

## 5. Lo que cuesta el tiempo y el costo final (`decisiones.py`)

```math
\text{costo final} = EAC + \text{costo de la decisión} + G \cdot S + M \cdot \max(0,\ S - S_c)
```

*S* es la semana de fin, $S_c$ la contractual (72: la línea base de 70 más 2 de colchón), *G* los
gastos generales (Bs 40.000 por semana) y *M* la multa (Bs 60.000 por semana de atraso). Una semana
menos de obra ahorra $G + M$ si la obra está atrasada y solo *G* si no.

Con el cronograma (la duración más probable de cada partida), *S* es un número. Con el riesgo de lo
que falta es una variable aleatoria, y lo que se compara es el **costo final esperado**:

```math
E[\text{costo final}] = EAC + \text{costo de la decisión} + G \cdot E[S] + M \cdot E[\max(0,\ S - S_c)]
```

con *E[S]* y el atraso esperado del Monte Carlo del paso 8, con las mismas extracciones para todas
las opciones y para todos los puntos de las curvas de aceleración.

## 6. Acelerar (crashing)

Cada partida acelerable tiene un máximo de semanas y un costo por semana (segunda cuadrilla, horas
extra, más encofrado), en `red.py`; para una en curso, el máximo se escala con lo que le falta.
La fabricación del ascensor y la limpieza final no se aceleran.

En cada tramo:

1. Las candidatas son las partidas críticas (holgura < 0,01 semanas) que todavía se pueden acelerar.
2. Se prueban todas, solas y en grupos de hasta 3 (con dos rutas críticas en paralelo hay que
   acelerar las dos), acortando cada una 0,01 semanas; un lote de CPM da cuánto adelanta el fin cada
   grupo. Gana el grupo de menor costo por semana que adelanta: $\sum_{j \in g} k_j / \text{ritmo}_g$.
3. Se acorta el grupo hasta que aparece otra ruta crítica (el fin deja de bajar en línea recta: se
   busca en dos grillas de 65 largos) o hasta una semana o lo que quede acelerable.
4. Se repite hasta que ningún grupo adelanta el fin.

Sale la **curva tiempo-costo**: semanas ganadas, costo acumulado y costo por semana de cada tramo,
con la marca de cuándo cambió la ruta crítica. Los puntos candidatos son el final de cada tramo y
cada vez que el fin cruza una semana entera (la multa y los gastos generales cambian por semana); el
fin de cada punto se recalcula con el CPM. Se acelera hasta el punto de **menor costo final
esperado** (paso 5): con el riesgo, el cronograma que llega justo a la fecha contractual paga multa en
casi todas las corridas, y conviene seguir acelerando mientras lo que baja la multa esperada pague
la aceleración. Una grilla 20 veces más fina en la curva del caso da un óptimo apenas Bs 71 más
barato, así que los candidatos alcanzan. El punto de menor costo final con el cronograma solo
(`Curva.mejor_cronograma`) se informa como referencia.

## 7. Renegociar el suministro, y combinar

Pagar un adelanto al proveedor del ascensor a cambio de despacho prioritario: lo que le falta a la
fabricación baja 6 semanas (deja al menos una) y la partida cuesta Bs 95.000 más. La obra puede ganar
menos que la entrega si aparece otra ruta crítica. **Combinar** es renegociar y, sobre ese
cronograma, acelerar con la regla del paso 6. Se recomienda la opción de menor costo final
esperado.

## 8. Riesgo: Monte Carlo PERT (`montecarlo.py`)

Para cada partida pendiente, con *m* = lo que le falta según el cronograma de la decisión:

```math
a = m\,(1 - o) \qquad b = m\,(1 + q) \qquad
\alpha = 1 + 4\,\frac{m - a}{b - a} \qquad \beta = 1 + 4\,\frac{b - m}{b - a}
\qquad D = a + X\,(b - a),\ X \sim \operatorname{Beta}(\alpha, \beta)
```

| Tipo de partida | Optimista *o* | Pesimista *q* |
|---|---:|---:|
| Interior (bajo techo) | 10 % | 35 % |
| Exterior (lo que falta cae en la época de lluvias) | 10 % | 70 % |
| Suministro sin aviso | 5 % | 70 % |
| Suministro con fecha corregida | 0 % | 15 % |
| Montaje del proveedor | 10 % | 40 % |

Como *a* y *b* son proporcionales a *m*, α y β dependen solo del tipo de partida: las mismas
extracciones de *X* sirven para todas las decisiones (números aleatorios comunes). 5.000 corridas con
semilla fija; en cada una, el CPM de lo que falta (vectorizado). Salen:

- la probabilidad de terminar a tiempo, $P(T \le S_c)$, y los percentiles de la semana de fin;
- el **índice de criticidad**: la fracción de corridas en que cada partida es crítica;
- el **costo esperado**: $E[G \cdot S + M \cdot \max(0, S - S_c)]$ más el costo directo y el de la
  decisión, también para cada punto de las curvas de aceleración: es el que elige hasta dónde
  acelerar (paso 6) y la opción recomendada, y da cuánto cuesta llegar a un 80 % de probabilidad de
  cumplir.

## 9. Referencia sin valor ganado y validación (`linea_base.py`, `validacion.py`)

**Las reglas de la obra:** costo final = $BAC + (AC - EV)$ («presupuesto más los sobrecostos de
hoy», que es la $EAC_2$) y fin = $AT / (EV/BAC)$ (la proyección lineal del avance físico). Si el
sobrecosto se mide contra el flujo previsto, sin valor ganado, el costo final es $BAC + (AC - PV)$.

**Validación.** La obra del caso se simula hasta el final; en cada semana de corte de la 10 a la 65
se pronostica con lo que se sabía ese día y se compara con el costo y la fecha reales. Lo mismo en
200 obras simuladas con la misma red y otra suerte: rendimiento común lognormal (mediana 1,03,
desvío 0,04), sobrecostos normales por grupo, un atraso del ascensor de 2 a 10 semanas con
probabilidad 0,4 (avisado entre el 30 y el 80 % de la fabricación) y esperas de 1 a 2 semanas con
probabilidad 0,15 en las partidas que dependen de un suministro. Métricas, con $\hat y$ el pronóstico:

```math
\text{error absoluto medio} = \frac1n \sum \Big|\frac{\hat y}{y} - 1\Big| \qquad
\text{sesgo} = \frac1n \sum \Big(\frac{\hat y}{y} - 1\Big) \qquad
\text{(fecha: en semanas, } \hat T - T\text{)}
```

**Calibración del Monte Carlo:** en la semana de corte se corre un Monte Carlo de 1.000 corridas de
cada réplica y se mira en qué fracción de las obras la fecha real queda por debajo de su mediana
(lo ideal: 50 %) y de su P80 (lo ideal: 80 %).

**Lo que no se valida:** el resultado de las decisiones. El simulador no acelera ni renegocia, así
que la validación mide los pronósticos de la obra tal como va, no el ahorro de la recomendada.

## 10. Sensibilidad (`sensibilidad.py`)

Un supuesto a la vez, volviendo a elegir entre las cuatro opciones por costo final esperado, con el
punto de aceleración que mejor convenga: la multa (×0 a ×2), los gastos generales, el costo de
acelerar y el de renegociar (×0,5 a ×1,5) y las semanas que gana la entrega al renegociar (2 a 8).
Los cuatro primeros no cambian ningún cronograma: el costo esperado de cada punto sale de su *E[S]*
y su atraso esperado, ya calculados. Las semanas de la renegociación cambian la curva de la
combinación: se recalcula, con su Monte Carlo.

El **quiebre** es el valor en que otra opción pasa a costar menos que la recomendada, o en que deja
de convenir acelerar: «renegociar y acelerar» sin aceleración es «renegociar», cuesta lo mismo, y
el desempate elige la que hace menos. Ese empate cuenta como cambio de decisión (se marca «deja de
acelerar»). Se busca en una grilla de 0,02 (0,5 semanas para la renegociación) entre ×0 y ×3 (hasta
×2 en semanas) y se afina por bisección.

## 11. Figuras

Paleta para daltonismo: azul `#257de0`, naranja `#f47230` y aqua `#00b894`, en ese orden. Con todos
los pares, la distancia mínima es ΔE 10,8 con protanopia, deuteranopia o tritanopia (azul y aqua con
tritanopia) y 23 con visión normal: ΔE en OKLab ×100, con la simulación de Machado, Oliveira y
Fernandes (2009) a severidad 1. Lo calcula `tests/test_paleta.py`. El naranja y el aqua no llegan a 3:1 de contraste sobre blanco, así que cada serie lleva
también su marcador y su rótulo directo, y la línea base y lo proyectado se distinguen por relleno
(gris y rayado), no solo por color. Ninguna figura usa dos ejes verticales.
