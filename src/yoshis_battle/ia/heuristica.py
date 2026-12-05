"""
Archivo:       src/yoshis_battle/ia/heuristica.py
Objetivo:      Definir la funcion de utilidad heuristica con la que minimax evalua los
               estados donde corta la busqueda (decisiones imperfectas). Es la funcion
               que el informe debe definir y explicar.
Responsabilidad:
    SI hace:
        - Evaluar cualquier Estado desde el punto de vista de la maquina (Yoshi verde,
          MAX): valores altos = bueno para verde, bajos = bueno para rojo.
        - Dar un valor exacto y muy grande a los estados terminales:
          +UTILIDAD_VICTORIA si gana verde, -UTILIDAD_VICTORIA si gana rojo, 0 si empate.
        - Calcular con BFS la distancia en saltos de caballo entre dos casillas y
          reutilizar los resultados mediante cache.
        - Evaluar estados no terminales con los puntos, el acceso a monedas y la
          movilidad, limitando el resultado a [-MAX_HEURISTICA, MAX_HEURISTICA].
    NO hace:
        - No recorre el arbol de juego: eso es ia/minimax.py.
        - No modifica el Estado.
Importa de:    functools.cache, constantes, modelo/estado.py, modelo/movimiento.py,
               juego/reglas.py.
Lo importan:   ia/minimax.py, tests/test_heuristica.py.
Contrato:
    - UTILIDAD_VICTORIA: utilidad de victoria/derrota terminal; empate = 0.
    - MAX_HEURISTICA: cota absoluta de los valores no terminales, menor que
      UTILIDAD_VICTORIA.
    - distancia_caballo(origen, destino) -> int
    - evaluar(estado) -> float
Formula de evaluacion no terminal:
    - Para cada moneda m, I_x(m) = valor(m) / (1 + distancia_x(m)), donde la
      distancia se mide en saltos de caballo.
    - h(s) = 30 * (puntos_verde - puntos_rojo)
            + 8 * sum_m(I_verde(m) - I_rojo(m))
            + 6 * (max_m I_verde(m) - max_m I_rojo(m))
            + 0.25 * (movilidad_verde - movilidad_rojo)
      Si no quedan monedas, el estado es terminal y se usa la utilidad terminal.
      La movilidad es la cantidad de movimientos legales disponibles.
    - La evaluacion no terminal se limita a [-MAX_HEURISTICA, MAX_HEURISTICA],
      con MAX_HEURISTICA = UTILIDAD_VICTORIA - 1.
"""
from __future__ import annotations
from collections import deque
from functools import cache

from .. import constantes
from ..juego import reglas
from ..modelo.estado import Casilla, Estado
from ..modelo.movimiento import saltos_desde

UTILIDAD_VICTORIA = 1_000.0
MAX_HEURISTICA = UTILIDAD_VICTORIA - 1.0 # Evita que un estado no terminal iguale la victoria

@cache
def distancia_caballo(origen: Casilla, destino: Casilla) -> int:
    if origen == destino:
        return 0

    pendientes = deque([(origen, 0)])
    visitados = {origen}

    while pendientes:
        actual, distancia = pendientes.popleft()
        for siguiente in saltos_desde(actual):
            if siguiente == destino:
                return distancia + 1

            if siguiente not in visitados:
                visitados.add(siguiente)
                pendientes.append((siguiente, distancia + 1))

    raise ValueError(f"No existe una ruta entre {origen} y {destino}.")


def evaluar(estado: Estado) -> float:
    if reglas.es_terminal(estado):
        ganador = reglas.ganador(estado)

        if ganador == constantes.VERDE:
            return UTILIDAD_VICTORIA

        if ganador == constantes.ROJO:
            return -UTILIDAD_VICTORIA

        return 0.0

    h = 30.0 * (estado.puntos_verde - estado.puntos_rojo)

    mejor_incentivo_verde = 0.0
    mejor_incentivo_rojo = 0.0

    for casilla, valor in estado.monedas:
        distancia_verde = distancia_caballo(estado.pos_verde, casilla)
        distancia_rojo = distancia_caballo(estado.pos_rojo, casilla)

        incentivo_verde = valor / (1.0 + distancia_verde)
        incentivo_rojo = valor / (1.0 + distancia_rojo)

        h += 8.0 * (incentivo_verde - incentivo_rojo)

        if incentivo_verde > mejor_incentivo_verde:
            mejor_incentivo_verde = incentivo_verde

        if incentivo_rojo > mejor_incentivo_rojo:
            mejor_incentivo_rojo = incentivo_rojo

    h += 6.0 * (mejor_incentivo_verde - mejor_incentivo_rojo)

    movilidad_verde = len(reglas.movimientos_validos(estado, constantes.VERDE))
    movilidad_rojo = len(reglas.movimientos_validos(estado, constantes.ROJO))
    h += 0.25 * (movilidad_verde - movilidad_rojo)

    # Acotar estrictamente por debajo de UTILIDAD_VICTORIA para estados no terminales
    return max(-MAX_HEURISTICA, min(MAX_HEURISTICA, h))

