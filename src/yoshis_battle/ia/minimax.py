"""
Archivo:       src/yoshis_battle/ia/minimax.py
Objetivo:      Elegir la jugada de la maquina con un arbol minimax de decisiones
               imperfectas: se expande hasta la profundidad limite del nivel y alli se
               evalua con la heuristica.
Responsabilidad:
    SI hace:
        - Recorrer el arbol de juego alternando MAX (verde, maquina) y MIN (rojo, humano)
          hasta la profundidad limite o hasta un estado terminal.
        - Usar ia/heuristica.evaluar en las hojas (o la funcion de evaluacion que se le
          pase, util para pruebas y experimentos).
        - Retornar, ademas de la jugada, datos para el informe: valor, nodos
          expandidos, hojas evaluadas y tiempo.
    NO hace:
        - No conoce la interfaz ni el flujo de la partida.
        - No define la heuristica.
Importa de:    constantes, modelo/estado.py, juego/reglas.py, ia/heuristica.py.
Lo importan:   controlador/partida.py, tests/test_minimax.py.
Contrato:
    - Decision: dataclass con movimiento (Casilla), valor (float),
      nodos_expandidos (int), segundos (float), hojas_evaluadas (int) y
      profundidad (int).
    - decidir(estado, profundidad, evaluar=None) -> Decision
          `estado.turno` debe ser constantes.VERDE y la partida no debe haber
          terminado. `evaluar` por defecto es heuristica.evaluar.
Definiciones usadas en el conteo:
    - Nodo expandido: estado del que se generan sus hijos (incluye la raiz).
    - Hoja evaluada: estado donde se corta la busqueda (profundidad 0 o terminal) y
      se llama a la funcion de evaluacion.
    - La profundidad cuenta jugadas individuales: profundidad 2 = una jugada de la
      maquina y la respuesta del humano.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable

from .. import constantes
from ..juego import reglas
from ..modelo.estado import Casilla, Estado
from . import heuristica

FuncionEvaluacion = Callable[[Estado], float]


@dataclass(frozen=True)
class Decision:
    movimiento: Casilla
    valor: float
    nodos_expandidos: int
    segundos: float
    hojas_evaluadas: int = 0
    profundidad: int = 0


class _Contador:
    """Lleva la cuenta de nodos expandidos y hojas evaluadas en una busqueda."""

    def __init__(self) -> None:
        self.expandidos = 0
        self.hojas = 0


def decidir(estado: Estado, profundidad: int,
            evaluar: FuncionEvaluacion | None = None) -> Decision:
    """Mejor jugada para la maquina con minimax hasta `profundidad`."""
    if estado.turno != constantes.VERDE:
        raise ValueError("decidir solo se usa en el turno de la maquina (verde).")
    if reglas.es_terminal(estado):
        raise ValueError("La partida ya termino: no hay jugada que decidir.")
    if profundidad < 1:
        raise ValueError(f"La profundidad debe ser al menos 1, no {profundidad}.")
    if evaluar is None:
        evaluar = heuristica.evaluar

    contador = _Contador()
    inicio = time.perf_counter()

    contador.expandidos += 1
    mejor_movimiento = None
    mejor_valor = -math.inf
    for destino in reglas.movimientos_validos(estado):
        hijo = reglas.aplicar_movimiento(estado, destino)
        valor = _minimax(hijo, profundidad - 1, evaluar, contador)
        if valor > mejor_valor:
            mejor_valor = valor
            mejor_movimiento = destino

    return Decision(
        movimiento=mejor_movimiento,
        valor=mejor_valor,
        nodos_expandidos=contador.expandidos,
        segundos=time.perf_counter() - inicio,
        hojas_evaluadas=contador.hojas,
        profundidad=profundidad,
    )


def _minimax(estado: Estado, profundidad: int, evaluar: FuncionEvaluacion,
             contador: _Contador) -> float:
    """Valor minimax de `estado` mirando `profundidad` jugadas hacia adelante."""
    if profundidad == 0 or reglas.es_terminal(estado):
        contador.hojas += 1
        return evaluar(estado)

    contador.expandidos += 1
    maximiza = estado.turno == constantes.VERDE
    mejor = -math.inf if maximiza else math.inf
    for destino in reglas.movimientos_validos(estado):
        hijo = reglas.aplicar_movimiento(estado, destino)
        valor = _minimax(hijo, profundidad - 1, evaluar, contador)
        mejor = max(mejor, valor) if maximiza else min(mejor, valor)
    return mejor