"""
Archivo:       src/yoshis_battle/gui/pantalla_inicio.py
Objetivo:      Crear la ventana y mostrar la pantalla de bienvenida donde el usuario
               elige el nivel de dificultad.
Responsabilidad:
    SI hace:
        - Crear la ventana de pygame con el tamano de gui/estilo.py.
        - Mostrar el titulo, el fondo animado con los dos Yoshis y tres losas de
          piedra: Principiante (profundidad 2), Intermedio (4) y Experto (6).
        - Mostrar tres botones pequenos: sonido (M), reglas (H) y salir (Esc).
        - Aceptar mouse (clic sobre una losa) y teclado (1, 2, 3, flechas + Enter).
        - Retornar el nivel elegido, o None si el usuario cierra la ventana o pulsa Esc.
    NO hace:
        - No crea la Partida ni juega: eso lo hace main.py con controlador/partida.py.
Importa de:    pygame, constantes (niveles), gui/estilo.py, gui/componentes.py,
               gui/sonido.py.
Lo importan:   main.py.
Contrato previsto:
    - crear_ventana() -> pygame.Surface
    - elegir_nivel(pantalla) -> str | None
          Retorna constantes.PRINCIPIANTE, INTERMEDIO o EXPERTO.
    - rects_niveles() -> list[pygame.Rect]   (zona de clic de cada losa; las usan las
          pruebas)
Controles:
    Clic / 1, 2, 3          elegir nivel
    Flechas arriba/abajo    mover la seleccion; Enter o espacio la confirma
    M                       silenciar / activar el sonido
    H                       ver las reglas del juego
    Esc / cerrar ventana    salir
"""
from __future__ import annotations

import math

import pygame

from .. import constantes
from . import componentes, estilo, sonido

NIVELES = (constantes.PRINCIPIANTE, constantes.INTERMEDIO, constantes.EXPERTO)
_PALETAS = {
    constantes.PRINCIPIANTE: componentes.LOSA_ARENA,
    constantes.INTERMEDIO: componentes.LOSA_MUSGO,
    constantes.EXPERTO: componentes.LOSA_TERRACOTA,
}
_ICONOS = ("sonido", "reglas", "salir")

ANCHO_LOSA = 460
ALTO_LOSA = 78
SEPARACION_LOSAS = 20
TOPE_LOSAS = 300
LADO_ICONO = 68
CENTRO_Y_ICONOS = 626

_REGLAS = (
    "Cada Yoshi salta como el caballo del ajedrez. Tú manejas al Yoshi rojo y la "
    "máquina al verde; la máquina siempre empieza.",
    "Hay 13 monedas: las 4 doradas del centro valen 3 puntos y las 9 normales valen 1.",
    "La partida termina cuando no quedan monedas. Gana quien tenga más puntos: hay 21 "
    "en total, así que nunca hay empate.",
    "El nivel define cuántas jugadas por adelantado piensa la máquina: 2, 4 o 6.",
)


def crear_ventana():
    """Inicializa pygame y crea la ventana del juego."""
    pygame.init()
    pygame.display.set_caption(estilo.TITULO_VENTANA)
    return pygame.display.set_mode(estilo.TAMANO_VENTANA)


def rects_niveles() -> list[pygame.Rect]:
    """Zona de cada losa de nivel, de arriba hacia abajo."""
    izquierda = estilo.ANCHO_VENTANA // 2 - ANCHO_LOSA // 2
    return [pygame.Rect(izquierda, TOPE_LOSAS + i * (ALTO_LOSA + SEPARACION_LOSAS),
                        ANCHO_LOSA, ALTO_LOSA) for i in range(len(NIVELES))]


def _rects_iconos() -> dict[str, pygame.Rect]:
    centro = estilo.ANCHO_VENTANA // 2
    rects = {}
    for i, nombre in enumerate(_ICONOS):
        rect = pygame.Rect(0, 0, LADO_ICONO, LADO_ICONO)
        rect.center = (centro + (i - 1) * 96, CENTRO_Y_ICONOS)
        rects[nombre] = rect
    return rects


def _objetivo_en(posicion):
    """Que hay bajo `posicion`: ("nivel", i), ("icono", nombre) o None."""
    for i, rect in enumerate(rects_niveles()):
        if rect.collidepoint(posicion):
            return ("nivel", i)
    for nombre, rect in _rects_iconos().items():
        if rect.collidepoint(posicion):
            return ("icono", nombre)
    return None


def _dibujar_reglas(pantalla) -> None:
    velo = pygame.Surface(estilo.TAMANO_VENTANA, pygame.SRCALPHA)
    velo.fill((8, 10, 24, 190))
    pantalla.blit(velo, (0, 0))

    panel = pygame.Rect(0, 0, 760, 470)
    panel.center = (estilo.ANCHO_VENTANA // 2, estilo.ALTO_VENTANA // 2)
    estilo.dibujar_caja(pantalla, panel, estilo.COLOR_FONDO_PANEL,
                        borde=estilo.COLOR_DORADO, grosor=3, radio=20)
    estilo.dibujar_texto(pantalla, "Cómo se juega", estilo.fuente(estilo.FAMILIA_PIXEL, "bold", 40),
                         estilo.COLOR_DORADO, (panel.centerx, panel.top + 46),
                         ancla="center", sombra=estilo.COLOR_SOMBRA)

    fuente = estilo.fuente(estilo.FAMILIA_TEXTO, "regular", 20)
    y = panel.top + 100
    for parrafo in _REGLAS:
        lineas = estilo.partir_en_lineas(parrafo, fuente, panel.width - 110)
        pygame.draw.circle(pantalla, estilo.COLOR_DORADO, (panel.left + 40, y + 11), 6)
        for linea in lineas:
            estilo.dibujar_texto(pantalla, linea, fuente, estilo.COLOR_TEXTO,
                                 (panel.left + 62, y))
            y += fuente.get_height() + 4
        y += 14

    estilo.dibujar_texto(pantalla, "Haz clic o presiona una tecla para cerrar",
                         estilo.fuente(estilo.FAMILIA_TEXTO, "bold", 16),
                         estilo.COLOR_TEXTO_SUAVE, (panel.centerx, panel.bottom - 22),
                         ancla="center")


def elegir_nivel(pantalla) -> str | None:
    """Pantalla de bienvenida; retorna el nivel elegido o None si el usuario sale."""
    fondo = componentes.Fondo()
    escenario = componentes.EscenarioYoshis()
    reloj = pygame.time.Clock()

    f_linea_1 = estilo.fuente(estilo.FAMILIA_TITULO, "regular", 78)
    f_linea_2 = estilo.fuente(estilo.FAMILIA_TITULO, "regular", 108)
    f_boton = estilo.fuente(estilo.FAMILIA_TITULO, "regular", 34)
    f_detalle = estilo.fuente(estilo.FAMILIA_TEXTO, "bold", 15)
    f_subtitulo = estilo.fuente(estilo.FAMILIA_PIXEL, "bold", 24)
    f_pie = estilo.fuente(estilo.FAMILIA_TEXTO, "bold", 15)

    rects = rects_niveles()
    rects_iconos = _rects_iconos()
    seleccion = None            # losa marcada con el teclado
    presionado = None           # objetivo sobre el que se bajo el boton del mouse
    mostrando_reglas = False
    posicion_anterior = pygame.mouse.get_pos()

    while True:
        ahora = pygame.time.get_ticks()
        posicion = pygame.mouse.get_pos()
        if posicion != posicion_anterior:
            seleccion = None    # si se mueve el mouse manda el mouse
            posicion_anterior = posicion

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return None
            if mostrando_reglas:
                if evento.type == pygame.KEYDOWN or (
                        evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1):
                    mostrando_reglas = False
                continue

            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    return None
                if evento.key == pygame.K_m:
                    sonido.alternar_silencio()
                elif evento.key == pygame.K_h:
                    mostrando_reglas = True
                elif evento.key in (pygame.K_1, pygame.K_KP1):
                    return NIVELES[0]
                elif evento.key in (pygame.K_2, pygame.K_KP2):
                    return NIVELES[1]
                elif evento.key in (pygame.K_3, pygame.K_KP3):
                    return NIVELES[2]
                elif evento.key == pygame.K_DOWN:
                    seleccion = 0 if seleccion is None else (seleccion + 1) % len(NIVELES)
                elif evento.key == pygame.K_UP:
                    seleccion = (len(NIVELES) - 1 if seleccion is None
                                 else (seleccion - 1) % len(NIVELES))
                elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    if seleccion is not None:
                        return NIVELES[seleccion]
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                presionado = _objetivo_en(evento.pos)
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                objetivo = _objetivo_en(evento.pos)
                if objetivo is not None and objetivo == presionado:
                    tipo, valor = objetivo
                    if tipo == "nivel":
                        return NIVELES[valor]
                    if valor == "sonido":
                        sonido.alternar_silencio()
                    elif valor == "reglas":
                        mostrando_reglas = True
                    elif valor == "salir":
                        return None
                presionado = None

        objetivo_hover = None if mostrando_reglas else _objetivo_en(posicion)
        if objetivo_hover is None and seleccion is not None:
            objetivo_hover = ("nivel", seleccion)

        # ---------------------------------------------------------- dibujo
        fondo.dibujar(pantalla, ahora)
        escenario.dibujar(pantalla, ahora)

        centro_x = estilo.ANCHO_VENTANA // 2
        vaiven = round(math.sin(ahora / 600) * 4)
        componentes.dibujar_texto_contorno(pantalla, "Yoshi's", f_linea_1, estilo.COLOR_DORADO,
                                           estilo.COLOR_MARCO_OSCURO, (centro_x, 88 + vaiven))
        componentes.dibujar_texto_contorno(pantalla, "Battle", f_linea_2, estilo.COLOR_DORADO,
                                           estilo.COLOR_MARCO_OSCURO, (centro_x, 178 + vaiven))
        estilo.dibujar_texto(pantalla, "Elige tu nivel", f_subtitulo, estilo.COLOR_TEXTO,
                             (centro_x, 266), ancla="center", sombra=estilo.COLOR_SOMBRA)

        for i, (nivel, rect) in enumerate(zip(NIVELES, rects)):
            detalle = f"profundidad {constantes.PROFUNDIDAD_POR_NIVEL[nivel]}  ·  tecla {i + 1}"
            componentes.dibujar_losa(
                pantalla, rect, _PALETAS[nivel], texto=nivel, fuente=f_boton,
                detalle=detalle, fuente_detalle=f_detalle,
                hover=objetivo_hover == ("nivel", i),
                presionado=presionado == ("nivel", i) and objetivo_hover == ("nivel", i))

        for nombre, rect in rects_iconos.items():
            objetivo = ("icono", nombre)
            encima = objetivo_hover == objetivo
            hundido = presionado == objetivo and encima
            componentes.dibujar_losa(pantalla, rect, componentes.LOSA_PIEDRA, hover=encima,
                                     presionado=hundido, radio=14)
            # El icono acompana a la losa: sube 3 px con el mouse encima, baja 6 al presionar.
            desplazamiento = 6 if hundido else (-3 if encima else 0)
            componentes.dibujar_icono(
                pantalla, nombre, (rect.centerx, rect.centery + desplazamiento),
                componentes.LOSA_PIEDRA.texto, activo=not sonido.silenciado())

        estilo.dibujar_texto(
            pantalla, "1 · 2 · 3 eligen el nivel   M: sonido   H: reglas   Esc: salir",
            f_pie, estilo.COLOR_TEXTO, (centro_x, estilo.ALTO_VENTANA - 14),
            ancla="midbottom", sombra=estilo.COLOR_SOMBRA)

        if mostrando_reglas:
            _dibujar_reglas(pantalla)

        pygame.display.flip()
        reloj.tick(60)
