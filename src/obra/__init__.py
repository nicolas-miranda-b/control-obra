"""Obra: ¿dónde intervenir para que no se disparen el costo ni el plazo?

Un edificio de departamentos de planta baja y 8 pisos en Santa Cruz de la Sierra, en 30
partidas con presupuesto, duración y precedencias. Un CPM propio arma la línea base; una
simulación con semilla fija da el avance y el costo real semana a semana. Al corte, el valor
ganado (con tres EAC y earned schedule) dice cómo va y cuánto costará; la replanificación
CPM desde el corte compara dos decisiones (acelerar partidas críticas o renegociar el
suministro del ascensor) y su combinación; un Monte Carlo PERT les pone riesgo. Como el
futuro es simulado, todo se valida contra la obra simulada hasta el final.
"""

__version__ = "1.0.0"
