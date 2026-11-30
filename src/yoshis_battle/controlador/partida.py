"""
Archivo:       src/yoshis_battle/controlador/partida.py
Objetivo:      Llevar una partida completa: crear el tablero inicial, alternar turnos
               entre la maquina y el humano, y avisar cuando termina y quien gano.
Responsabilidad:
    SI hace:
        - Crear el estado inicial con juego/generador.py para el nivel elegido.
        - Garantizar que la maquina (verde) hace la primera jugada.
        - Pedirle la jugada a ia/minimax.py en el turno de la maquina.
        - Validar y aplicar la jugada del humano en su turno.
        - Pasar el turno cuando el jugador de turno no tiene jugadas (y registrarlo en
          `pases`), de modo que la GUI nunca se quede esperando una jugada imposible.
        - Exponer el estado actual, los puntos, de quien es el turno, si termino y el
          ganador, para que la GUI los muestre.
        - Guardar la ultima Decision de la IA (nodos, tiempo) para mostrarla o para
          las pruebas del informe.
    NO hace:
        - No dibuja nada ni lee eventos de pygame: eso es gui/.
        - No implementa reglas ni busqueda: las delega.
Importa de:    constantes, modelo/estado.py, juego/generador.py, juego/reglas.py,
               ia/minimax.py.
Lo importan:   gui/ventana_juego.py, main.py, controlador/simulacion.py,
               tests/test_partida.py.
Contrato:
    - Partida(nivel, rng=None, estado=None)
          `estado` (opcional, solo para pruebas) reemplaza al estado aleatorio.
          Lanza ValueError si el nivel no existe.
    - Partida.estado -> Estado
    - Partida.turno_de_maquina() -> bool
    - Partida.jugar_maquina() -> Decision
          Solo valido si es turno de la maquina y la partida no ha terminado.
    - Partida.movimientos_humano() -> list[Casilla]   (vacio si no es su turno)
    - Partida.jugar_humano(destino) -> None
          Lanza ValueError si no es su turno o `destino` no es valido.
    - Partida.aplicar(destino) -> None
          Aplica la jugada del jugador de turno sea quien sea (lo usa el modo
          maquina contra maquina). Lanza ValueError si `destino` no es valido.
    - Partida.terminada() -> bool
    - Partida.ganador() -> str | None
    - Partida.puntos() -> tuple[int, int]            (verde, rojo)
    - Partida.ultima_decision -> Decision | None
    - Partida.pases -> list[str]    jugadores que perdieron el turno, en orden.
    - Partida.historial -> list[tuple[str, Casilla]]   (jugador, destino) en orden.
Yoshi sin movimientos:
    - Se pasa el turno (mismo criterio que ia/minimax.py). Con las reglas actuales no
      ocurre en 8 x 8. Si ninguno de los dos pudiera moverse, la partida se da por
      terminada y gana quien tenga mas puntos.
"""
from __future__ import annotations

import random
from dataclasses import replace

from .. import constantes
from ..ia import minimax
from ..ia.minimax import Decision
from ..juego import reglas
from ..juego.generador import generar_estado_inicial
from ..modelo.estado import Casilla, Estado


class Partida:
    def __init__(self, nivel: str, rng: random.Random | None = None,
                 estado: Estado | None = None) -> None:
        if nivel not in constantes.PROFUNDIDAD_POR_NIVEL:
            raise ValueError(f"Nivel desconocido: {nivel!r}")
        self.nivel = nivel
        if estado is None:
            estado = generar_estado_inicial(rng)
        self.estado: Estado = estado
        self.ultima_decision: Decision | None = None
        self.pases: list[str] = []
        self.historial: list[tuple[str, Casilla]] = []
        self._bloqueada = False
        self._pasar_si_bloqueado()

    # ------------------------------------------------------------- consultas
    def turno_de_maquina(self) -> bool:
        return self.estado.turno == constantes.JUGADOR_MAQUINA

    def movimientos_humano(self) -> list[Casilla]:
        if self.terminada() or self.estado.turno != constantes.JUGADOR_HUMANO:
            return []
        return reglas.movimientos_validos(self.estado)

    def terminada(self) -> bool:
        return self._bloqueada or reglas.es_terminal(self.estado)

    def ganador(self) -> str | None:
        if not self.terminada():
            return None
        if self._bloqueada:
            if self.estado.puntos_verde > self.estado.puntos_rojo:
                return constantes.VERDE
            if self.estado.puntos_rojo > self.estado.puntos_verde:
                return constantes.ROJO
            return constantes.EMPATE
        return reglas.ganador(self.estado)

    def puntos(self) -> tuple[int, int]:
        return self.estado.puntos_verde, self.estado.puntos_rojo

    # ---------------------------------------------------------------- jugadas
    def jugar_maquina(self) -> Decision:
        if self.terminada():
            raise ValueError("La partida ya termino.")
        if not self.turno_de_maquina():
            raise ValueError("No es el turno de la maquina.")
        decision = minimax.decidir_por_nivel(self.estado, self.nivel)
        self.ultima_decision = decision
        self.aplicar(decision.movimiento)
        return decision

    def jugar_humano(self, destino: Casilla) -> None:
        if self.terminada():
            raise ValueError("La partida ya termino.")
        if self.estado.turno != constantes.JUGADOR_HUMANO:
            raise ValueError("No es el turno del humano.")
        self.aplicar(destino)

    def aplicar(self, destino: Casilla) -> None:
        """Aplica la jugada del jugador de turno y pasa el turno si el rival no puede."""
        jugador = self.estado.turno
        self.estado = reglas.aplicar_movimiento(self.estado, destino)
        self.historial.append((jugador, destino))
        self._pasar_si_bloqueado()

    # ---------------------------------------------------------------- interno
    def _pasar_si_bloqueado(self) -> None:
        """Si al jugador de turno no le quedan jugadas, pierde el turno."""
        if reglas.es_terminal(self.estado):
            return
        if reglas.movimientos_validos(self.estado):
            return
        bloqueado = self.estado.turno
        rival = Estado.rival(bloqueado)
        if not reglas.movimientos_validos(self.estado, rival):
            self._bloqueada = True    # nadie puede moverse: no hay como seguir
            return
        self.pases.append(bloqueado)
        self.estado = replace(self.estado, turno=rival)
