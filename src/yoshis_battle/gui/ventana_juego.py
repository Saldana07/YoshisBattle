"""
Archivo:       src/yoshis_battle/gui/ventana_juego.py
Objetivo:      Correr el bucle de eventos de una partida: turno de la maquina, clics del
               humano y redibujado del tablero y el marcador.
Responsabilidad:
    SI hace:
        - Dibujar PanelTablero y PanelMarcador en cada cuadro.
        - En el turno de la maquina: mostrar "pensando", pedir Partida.jugar_maquina()
          y hacer una pausa corta para que se vea la jugada.
        - En el turno del humano: resaltar Partida.movimientos_humano() y aplicar el
          clic con Partida.jugar_humano(destino).
        - Esperar a que termine la animacion del salto antes de pedir la jugada de la
          maquina y antes de aceptar un clic del humano.
        - Al terminar la partida, dejar que el ultimo salto aterrice y que el ganador
          celebre unos segundos; luego (o con un clic / Enter) pasar a la pantalla final.
    NO hace:
        - No implementa reglas ni IA; no muestra la pantalla final.
Importa de:    pygame, controlador/partida.py (solo recibe el objeto), gui/estilo.py,
               gui/panel_tablero.py, gui/panel_marcador.py, gui/sonido.py.
Lo importan:   main.py.
Contrato previsto:
    - TERMINADA, VOLVER, SALIR: constantes de resultado.
    - jugar_partida(pantalla, partida) -> str
          TERMINADA si se acabaron las monedas, VOLVER con Esc, SALIR al cerrar.
Controles:
    Clic sobre una casilla resaltada = mover el Yoshi rojo; Esc = volver al menu;
    M = silenciar; Enter / clic al final = ver el resultado.
Decisiones de equipo:
    - La busqueda de la maquina se corre en el mismo hilo que la ventana: en el nivel
      Experto tarda menos de un segundo por jugada, asi que la ventana no se congela
      de forma apreciable. (Resuelve el pendiente del README.)
"""
from __future__ import annotations

import pygame

from . import estilo, sonido
from .panel_marcador import PanelMarcador
from .panel_tablero import PanelTablero

TERMINADA = "terminada"
VOLVER = "volver"
SALIR = "salir"

PAUSA_MAQUINA_MS = 700        # cuanto "piensa" la maquina antes de mover
CELEBRACION_FINAL_MS = 3200   # cuanto se ve el ganador celebrando antes del resultado
FPS = 60


def jugar_partida(pantalla, partida) -> str:
    """Bucle de una partida; retorna TERMINADA, VOLVER o SALIR."""
    try:
        return _bucle(pantalla, partida)
    finally:
        # Si se sale a mitad de partida (Esc o cerrar), la musica no debe seguir sonando.
        sonido.detener_musica(400)


def _bucle(pantalla, partida) -> str:
    tablero = PanelTablero(estilo.RECT_TABLERO)
    marcador = PanelMarcador(estilo.RECT_MARCADOR)
    reloj = pygame.time.Clock()
    f_aviso = estilo.fuente(estilo.FAMILIA_TEXTO, "bold", 14)
    centro_marcador = estilo.RECT_MARCADOR[0] + estilo.RECT_MARCADOR[2] // 2

    ultima_jugada = None
    inicio_espera = pygame.time.get_ticks()   # la maquina empieza: pausa corta inicial
    fin_desde = None                          # desde cuando se ve la partida terminada

    while True:
        ahora = pygame.time.get_ticks()
        animando = tablero.animando()
        terminada = partida.terminada()
        turno_humano = (not terminada and not animando
                        and not partida.turno_de_maquina())
        resaltadas = partida.movimientos_humano() if turno_humano else []
        puede_continuar = terminada and not animando

        # ---------------------------------------------------------- eventos
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return SALIR
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    return VOLVER
                if evento.key == pygame.K_m:
                    sonido.alternar_silencio()
                elif puede_continuar and evento.key in (
                        pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    return TERMINADA
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if puede_continuar:
                    return TERMINADA
                if turno_humano:
                    destino = tablero.casilla_en(evento.pos)
                    if destino in resaltadas:
                        partida.jugar_humano(destino)
                        inicio_espera = ahora
                        turno_humano = False
                        resaltadas = []

        # ---------------------------------------------------------- maquina
        pensando = (not partida.terminada()) and partida.turno_de_maquina()
        if animando:
            inicio_espera = ahora    # la maquina "piensa" despues de que aterrice el salto
        if pensando and not animando and ahora - inicio_espera >= PAUSA_MAQUINA_MS:
            origen = partida.estado.pos_verde
            decision = partida.jugar_maquina()
            ultima_jugada = (origen, decision.movimiento)
            pensando = False

        # ---------------------------------------------------------- fin de partida
        if partida.terminada():
            if animando:
                fin_desde = None
            elif fin_desde is None:
                fin_desde = ahora
            elif ahora - fin_desde >= CELEBRACION_FINAL_MS:
                return TERMINADA
        else:
            fin_desde = None

        # ---------------------------------------------------------- dibujo
        pantalla.fill(estilo.COLOR_FONDO)
        tablero.dibujar(pantalla, partida.estado, resaltadas=resaltadas,
                        ultima_jugada=ultima_jugada,
                        casilla_hover=tablero.casilla_en(pygame.mouse.get_pos()))
        marcador.dibujar(pantalla, partida.estado, partida.nivel, pensando=pensando,
                         decision=partida.ultima_decision)

        if partida.terminada() and not animando:
            aviso, color = "Clic o Enter para ver el resultado", estilo.COLOR_DORADO
        else:
            aviso = "M: activar sonido" if sonido.silenciado() else "M: silenciar"
            color = estilo.COLOR_TEXTO_SUAVE
        estilo.dibujar_texto(pantalla, aviso, f_aviso, color,
                             (centro_marcador, estilo.ALTO_VENTANA - 12), ancla="midbottom")

        pygame.display.flip()
        reloj.tick(FPS)
