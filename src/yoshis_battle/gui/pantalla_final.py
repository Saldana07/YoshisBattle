"""
Archivo:       src/yoshis_battle/gui/pantalla_final.py
Objetivo:      Anunciar al final de la partida quien gano (o si hubo empate) con el
               marcador final.
Responsabilidad:
    SI hace:
        - Dibujar el mismo fondo de la pantalla de inicio (cielo, nubes y pasto) y encima
          un panel con el resultado ("Ganaste!", "Perdiste" o "Empate"), el puntaje de
          la maquina y el del humano, y el Yoshi ganador celebrando.
        - Ofrecer dos losas de piedra: "Jugar de nuevo" y "Salir".
    NO hace:
        - No decide el ganador: lo recibe de controlador/partida.py.
Importa de:    pygame, constantes, gui/estilo.py, gui/cargador_sprites.py,
               gui/componentes.py, gui/sonido.py.
Lo importan:   main.py.
Contrato previsto:
    - mostrar_resultado(pantalla, ganador, puntos_verde, puntos_rojo) -> bool
          True = jugar de nuevo, False = salir.
    - rects_botones() -> tuple[pygame.Rect, pygame.Rect]   (jugar de nuevo, salir; las
          usan las pruebas)
Controles:
    Clic en una losa, o Enter / espacio / R = jugar de nuevo; Esc o cerrar = salir;
    M = silenciar.
"""
from __future__ import annotations

import pygame

from .. import constantes
from . import cargador_sprites, componentes, estilo, sonido

ANCHO_PANEL = 700
ALTO_PANEL = 520
ANCHO_TARJETA = 310
ALTO_TARJETA = 220
ANCHO_BOTON = 280
ALTO_BOTON = 70
TAMANO_YOSHI = 126     # Yoshi de ~72 x 114 (factor 3)
COLOR_SOMBRA_PISO = (34, 41, 69)  # sombra suave bajo los pies, sobre COLOR_TARJETA


def _panel() -> pygame.Rect:
    panel = pygame.Rect(0, 0, ANCHO_PANEL, ALTO_PANEL)
    panel.center = (estilo.ANCHO_VENTANA // 2, estilo.ALTO_VENTANA // 2)
    return panel


def rects_botones() -> tuple[pygame.Rect, pygame.Rect]:
    """Zona de clic de "Jugar de nuevo" y de "Salir"."""
    panel = _panel()
    separacion = 30
    ancho_total = 2 * ANCHO_BOTON + separacion
    izquierda = panel.centerx - ancho_total // 2
    arriba = panel.top + 410
    return (pygame.Rect(izquierda, arriba, ANCHO_BOTON, ALTO_BOTON),
            pygame.Rect(izquierda + ANCHO_BOTON + separacion, arriba, ANCHO_BOTON, ALTO_BOTON))


def _textos_resultado(ganador: str, puntos_verde: int, puntos_rojo: int):
    """(titular, color del titular, frase) segun quien gano."""
    if ganador == constantes.ROJO:
        return "Ganaste!", estilo.COLOR_DORADO, f"¡Venciste a la máquina por {puntos_rojo - puntos_verde}!"
    if ganador == constantes.VERDE:
        return "Perdiste", estilo.COLOR_ROJO, "La máquina ganó esta vez. ¡Intenta de nuevo!"
    return "Empate", estilo.COLOR_TEXTO, "Quedaron igualados."


def _dibujar_tarjeta(pantalla, rect, jugador, puntos, gana, cuadro, fuentes) -> None:
    nombre = "Máquina" if jugador == constantes.VERDE else "Tú"
    color = estilo.COLOR_VERDE if jugador == constantes.VERDE else estilo.COLOR_ROJO
    borde, grosor = (estilo.COLOR_DORADO, 4) if gana else (estilo.COLOR_BORDE, 2)
    estilo.dibujar_caja(pantalla, rect, estilo.COLOR_TARJETA, borde=borde, grosor=grosor, radio=16)

    estilo.dibujar_texto(pantalla, nombre, fuentes["nombre"], estilo.COLOR_TEXTO,
                         (rect.centerx, rect.top + 30), ancla="center")
    pie = (rect.left + 84, rect.top + 180)
    pygame.draw.ellipse(pantalla, COLOR_SOMBRA_PISO, (pie[0] - 40, pie[1] - 9, 80, 16))
    pantalla.blit(cuadro, cuadro.get_rect(midbottom=pie))
    estilo.dibujar_texto(pantalla, str(puntos), fuentes["puntos"], color,
                         (rect.left + 228, rect.top + 112), ancla="center",
                         sombra=estilo.COLOR_SOMBRA)
    estilo.dibujar_texto(pantalla, "puntos", fuentes["caption"], estilo.COLOR_TEXTO_SUAVE,
                         (rect.left + 228, rect.top + 164), ancla="center")


def mostrar_resultado(pantalla, ganador: str, puntos_verde: int, puntos_rojo: int) -> bool:
    """Pantalla final; retorna True si el usuario quiere jugar otra vez."""
    fondo = componentes.Fondo()
    yoshis = cargador_sprites.cargar_animaciones_yoshi(TAMANO_YOSHI)
    fuentes = {
        "titular": estilo.fuente(estilo.FAMILIA_TITULO, "regular", 78),
        "frase": estilo.fuente(estilo.FAMILIA_PIXEL, "bold", 24),
        "nombre": estilo.fuente(estilo.FAMILIA_PIXEL, "bold", 24),
        "puntos": estilo.fuente(estilo.FAMILIA_TITULO, "regular", 76),
        "caption": estilo.fuente(estilo.FAMILIA_TEXTO, "regular", 15),
    }
    f_boton = estilo.fuente(estilo.FAMILIA_TITULO, "regular", 28)
    f_pie = estilo.fuente(estilo.FAMILIA_TEXTO, "bold", 15)

    titular, color_titular, frase = _textos_resultado(ganador, puntos_verde, puntos_rojo)
    panel = _panel()
    tarjeta_verde = pygame.Rect(panel.left + 25, panel.top + 160, ANCHO_TARJETA, ALTO_TARJETA)
    tarjeta_rojo = pygame.Rect(panel.right - 25 - ANCHO_TARJETA, panel.top + 160,
                               ANCHO_TARJETA, ALTO_TARJETA)
    boton_de_nuevo, boton_salir = rects_botones()
    botones = (("de_nuevo", boton_de_nuevo), ("salir", boton_salir))

    reloj = pygame.time.Clock()
    presionado = None

    def objetivo_en(posicion):
        for nombre, rect in botones:
            if rect.collidepoint(posicion):
                return nombre
        return None

    while True:
        ahora = pygame.time.get_ticks()
        posicion = pygame.mouse.get_pos()

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return False
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    return False
                if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_r):
                    return True
                if evento.key == pygame.K_m:
                    sonido.alternar_silencio()
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                presionado = objetivo_en(evento.pos)
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                objetivo = objetivo_en(evento.pos)
                if objetivo is not None and objetivo == presionado:
                    return objetivo == "de_nuevo"
                presionado = None

        hover = objetivo_en(posicion)

        fondo.dibujar(pantalla, ahora)
        estilo.dibujar_caja(pantalla, panel, estilo.COLOR_FONDO_PANEL,
                            borde=estilo.COLOR_DORADO, grosor=3, radio=24)
        componentes.dibujar_texto_contorno(pantalla, titular, fuentes["titular"], color_titular,
                                           estilo.COLOR_MARCO_OSCURO,
                                           (panel.centerx, panel.top + 62))
        estilo.dibujar_texto(pantalla, frase, fuentes["frase"], estilo.COLOR_TEXTO,
                             (panel.centerx, panel.top + 128), ancla="center")

        for rect, jugador, puntos in ((tarjeta_verde, constantes.VERDE, puntos_verde),
                                      (tarjeta_rojo, constantes.ROJO, puntos_rojo)):
            clave = "yoshi_verde" if jugador == constantes.VERDE else "yoshi_rojo"
            gana = jugador == ganador
            if gana:
                cuadros = yoshis[clave][cargador_sprites.ANIMACION_CELEBRAR]
                cuadro = cuadros[(ahora // 150) % len(cuadros)]
            else:
                cuadro = yoshis[clave]["abajo"][0]
            _dibujar_tarjeta(pantalla, rect, jugador, puntos, gana, cuadro, fuentes)

        componentes.dibujar_losa(
            pantalla, boton_de_nuevo, componentes.LOSA_MUSGO, texto="Jugar de nuevo",
            fuente=f_boton, hover=hover == "de_nuevo",
            presionado=presionado == "de_nuevo" and hover == "de_nuevo")
        componentes.dibujar_losa(
            pantalla, boton_salir, componentes.LOSA_TERRACOTA, texto="Salir",
            fuente=f_boton, hover=hover == "salir",
            presionado=presionado == "salir" and hover == "salir")
        estilo.dibujar_texto(pantalla, "Enter: jugar de nuevo   ·   Esc: salir", f_pie,
                             estilo.COLOR_TEXTO_SUAVE, (panel.centerx, panel.bottom - 8),
                             ancla="midbottom")

        pygame.display.flip()
        reloj.tick(60)
