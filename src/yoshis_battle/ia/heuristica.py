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
        - Calcular la distancia en saltos de caballo entre dos casillas (BFS sobre el
          tablero 8 x 8, idealmente precalculada una sola vez).
    NO hace:
        - No recorre el arbol de juego: eso es ia/minimax.py.
        - No modifica el Estado.
Importa de:    constantes, modelo/estado.py, modelo/movimiento.py, juego/reglas.py.
Lo importan:   ia/minimax.py, tests/test_heuristica.py.
Contrato previsto:
    - UTILIDAD_VICTORIA: numero mayor que cualquier valor heuristico no terminal.
    - distancia_caballo(origen, destino) -> int
    - evaluar(estado) -> float
PENDIENTE (decision de equipo, va al informe):
    - Terminos y pesos de la heuristica. Propuesta inicial para discutir:
        h(s) = w1 * (puntos_verde - puntos_rojo)
             + w2 * sum(valor / (1 + d_verde)) - w2 * sum(valor / (1 + d_rojo))
             + w3 * (movilidad_verde - movilidad_rojo)
      donde d_x es la distancia en saltos de caballo del Yoshi x a cada moneda.
    - Ajustar los pesos con partidas de prueba y dejar los resultados en docs/informe/.
"""
from __future__ import annotations
from collections import deque

from .. import constantes
from ..juego import reglas
from ..modelo.estado import Casilla, Estado
from ..modelo.movimiento import saltos_desde

UTILIDAD_VICTORIA = 1_000.0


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
    
    raise ValueError("No existe una ruta entre las casillas")


def evaluar(estado: Estado) -> float:
    if reglas.es_terminal(estado):
        ganador = reglas.ganador(estado)

        if ganador == constantes.VERDE:
            return UTILIDAD_VICTORIA
        
        if ganador == constantes.ROJO:
            return -UTILIDAD_VICTORIA
        
        return 0.0 
    
    h= 30.0 * (estado.puntos_verde - estado.puntos_rojo)

    for casilla, valor in estado.monedas:
        distancia_verde = distancia_caballo(estado.pos_verde, casilla)
        distancia_rojo = distancia_caballo(estado.pos_rojo, casilla)

        h += 8.0* valor / (1 + distancia_verde)
        h -= 8.0* valor / (1 + distancia_rojo)

    movilidad_verde = len( reglas.movimientos_validos(estado, constantes.VERDE))
    movilidad_rojo = len( reglas.movimientos_validos(estado, constantes.ROJO))
    h += 0.25 * (movilidad_verde - movilidad_rojo)

    return max(-UTILIDAD_VICTORIA, min(UTILIDAD_VICTORIA, h))

