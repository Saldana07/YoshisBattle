"""
Archivo:       src/yoshis_battle/controlador/simulacion.py
Objetivo:      Jugar partidas maquina contra maquina sin interfaz, para los experimentos.
Responsabilidad:
    SI hace:
        - Jugar una partida completa en la que verde y rojo los decide minimax, cada
          bando con su propio nivel (profundidad) y su propia funcion de evaluacion.
        - Hacer que rojo pueda decidir como MAX "espejando" el estado: se intercambian
          colores, posiciones, puntos y turno, de modo que minimax y la heuristica
          (que siempre miran desde verde) sirvan sin modificarse.
        - Repetir lotes de partidas con semillas consecutivas y resumirlos.
    NO hace:
        - No importa pygame ni dibuja nada.
        - No modifica ia/minimax.py ni ia/heuristica.py.
Importa de:    constantes, modelo/estado.py, ia/minimax.py, controlador/partida.py.
Lo importan:   main.py, tests/test_simulacion.py y los experimentos de Sara.
Contrato:
    - espejo(estado) -> Estado
    - jugar_maquina_vs_maquina(nivel_verde, nivel_rojo=None, semilla=None,
          evaluar_verde=None, evaluar_rojo=None, usar_poda=True, rng=None,
          max_jugadas=1000) -> ResultadoPartida
          nivel_rojo=None usa el mismo nivel que verde. evaluar_* recibe un Estado
          visto desde el bando que decide (ese bando es "verde" para la funcion) y
          devuelve un numero; None usa heuristica.evaluar. Si se pasa `rng` se usa
          en lugar de `semilla`. `max_jugadas` (1000) evita un bucle infinito si
          las IA repiten posiciones sin tomar la ultima moneda: al alcanzarlo la
          partida se corta con terminada=False y ganador=None. Misma semilla y mismos parametros = misma partida.
    - ejecutar_lote(partidas, semilla=0, **parametros) -> list[ResultadoPartida]
          Partida i usa la semilla `semilla + i`. Los parametros son los de
          jugar_maquina_vs_maquina (sin semilla ni rng).
    - resumir_lote(resultados) -> dict
Notas:
    - Si el rival de turno no puede moverse, Partida pasa el turno (ver partida.py).
"""
from __future__ import annotations

import random
from dataclasses import dataclass, replace

from .. import constantes
from ..ia import minimax
from ..ia.minimax import Decision
from ..modelo.estado import Casilla, Estado
from .partida import Partida


@dataclass
class ResultadoPartida:
    ganador: str | None       # None si se alcanzo max_jugadas sin terminar
    terminada: bool
    puntos_verde: int
    puntos_rojo: int
    nivel_verde: str
    nivel_rojo: str
    semilla: int | None
    jugadas: tuple[tuple[str, Casilla], ...]
    pases: tuple[str, ...]
    nodos_verde: int
    nodos_rojo: int
    segundos_verde: float
    segundos_rojo: float
    decisiones_verde: int
    decisiones_rojo: int


def espejo(estado: Estado) -> Estado:
    """El mismo tablero visto desde el otro bando (verde <-> rojo)."""
    return replace(estado,
                   pos_verde=estado.pos_rojo, pos_rojo=estado.pos_verde,
                   puntos_verde=estado.puntos_rojo, puntos_rojo=estado.puntos_verde,
                   turno=Estado.rival(estado.turno))


def decidir_para(estado: Estado, nivel: str, evaluar=None, usar_poda: bool = True
                 ) -> Decision:
    """Decision de minimax para el jugador de turno, sea verde o rojo."""
    if estado.turno == constantes.VERDE:
        return minimax.decidir_por_nivel(estado, nivel, evaluar, usar_poda)
    # Rojo decide sobre el estado espejado; las casillas destino son las mismas.
    return minimax.decidir_por_nivel(espejo(estado), nivel, evaluar, usar_poda)


def jugar_maquina_vs_maquina(nivel_verde: str, nivel_rojo: str | None = None,
                             semilla: int | None = None, evaluar_verde=None,
                             evaluar_rojo=None, usar_poda: bool = True,
                             rng: random.Random | None = None,
                             max_jugadas: int = 1000) -> ResultadoPartida:
    if nivel_rojo is None:
        nivel_rojo = nivel_verde
    for nivel in (nivel_verde, nivel_rojo):
        if nivel not in constantes.PROFUNDIDAD_POR_NIVEL:
            raise ValueError(f"Nivel desconocido: {nivel!r}")
    if rng is None:
        rng = random.Random(semilla)

    partida = Partida(nivel_verde, rng)
    niveles = {constantes.VERDE: nivel_verde, constantes.ROJO: nivel_rojo}
    evaluadores = {constantes.VERDE: evaluar_verde, constantes.ROJO: evaluar_rojo}
    nodos = {constantes.VERDE: 0, constantes.ROJO: 0}
    segundos = {constantes.VERDE: 0.0, constantes.ROJO: 0.0}
    cuenta = {constantes.VERDE: 0, constantes.ROJO: 0}

    while not partida.terminada() and len(partida.historial) < max_jugadas:
        jugador = partida.estado.turno
        decision = decidir_para(partida.estado, niveles[jugador],
                                evaluadores[jugador], usar_poda)
        nodos[jugador] += decision.nodos_expandidos
        segundos[jugador] += decision.segundos
        cuenta[jugador] += 1
        partida.aplicar(decision.movimiento)

    return ResultadoPartida(
        ganador=partida.ganador(), terminada=partida.terminada(),
        puntos_verde=partida.estado.puntos_verde,
        puntos_rojo=partida.estado.puntos_rojo,
        nivel_verde=nivel_verde, nivel_rojo=nivel_rojo, semilla=semilla,
        jugadas=tuple(partida.historial), pases=tuple(partida.pases),
        nodos_verde=nodos[constantes.VERDE], nodos_rojo=nodos[constantes.ROJO],
        segundos_verde=segundos[constantes.VERDE],
        segundos_rojo=segundos[constantes.ROJO],
        decisiones_verde=cuenta[constantes.VERDE],
        decisiones_rojo=cuenta[constantes.ROJO],
    )


def ejecutar_lote(partidas: int, semilla: int = 0, **parametros
                  ) -> list[ResultadoPartida]:
    if partidas < 1:
        raise ValueError("Hay que jugar al menos una partida.")
    return [jugar_maquina_vs_maquina(semilla=semilla + i, **parametros)
            for i in range(partidas)]


def resumir_lote(resultados: list[ResultadoPartida]) -> dict:
    """Victorias, empates, puntos y nodos/tiempos promedio por decision."""
    total = len(resultados)
    if total == 0:
        raise ValueError("No hay resultados que resumir.")
    dec_v = sum(r.decisiones_verde for r in resultados)
    dec_r = sum(r.decisiones_rojo for r in resultados)

    def por_decision(suma, decisiones):
        return suma / decisiones if decisiones else 0.0

    return {
        "partidas": total,
        "victorias_verde": sum(r.ganador == constantes.VERDE for r in resultados),
        "victorias_rojo": sum(r.ganador == constantes.ROJO for r in resultados),
        "empates": sum(r.ganador == constantes.EMPATE for r in resultados),
        "puntos_verde_prom": sum(r.puntos_verde for r in resultados) / total,
        "puntos_rojo_prom": sum(r.puntos_rojo for r in resultados) / total,
        "nodos_por_decision_verde": por_decision(
            sum(r.nodos_verde for r in resultados), dec_v),
        "nodos_por_decision_rojo": por_decision(
            sum(r.nodos_rojo for r in resultados), dec_r),
        "ms_por_decision_verde": 1000 * por_decision(
            sum(r.segundos_verde for r in resultados), dec_v),
        "ms_por_decision_rojo": 1000 * por_decision(
            sum(r.segundos_rojo for r in resultados), dec_r),
        "pases": sum(len(r.pases) for r in resultados),
        "sin_terminar": sum(not r.terminada for r in resultados),
    }
