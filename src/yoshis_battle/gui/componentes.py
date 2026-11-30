"""
Archivo:       src/yoshis_battle/gui/componentes.py
Objetivo:      Reunir las piezas visuales que comparten la pantalla de inicio y la
               pantalla final: el fondo (cielo, nubes y pasto), los dos Yoshis de
               adorno, las "losas" de piedra que hacen de botones y los iconos.
Responsabilidad:
    SI hace:
        - Dibujar el fondo: cielo con degradado y estrellas, nubes que se desplazan
          despacio y una franja de pasto en cuadros (como las casillas del tablero).
        - Dibujar a los dos Yoshis (verde a la izquierda, rojo a la derecha) paseando
          por el pasto con su ciclo de caminar, cada uno con una moneda girando encima.
        - Dibujar una losa (boton de piedra con borde, brillo y moteado) en tres
          estados: normal, con el mouse encima y presionada.
        - Dibujar los iconos de los botones pequenos (sonido, reglas, salir) y texto
          con contorno para los titulos.
    NO hace:
        - No lee eventos ni decide que pasa al hacer clic: eso es de cada pantalla.
        - No lee assets/: los Yoshis y las monedas los pide a gui/cargador_sprites.py.
Importa de:    pygame, gui/estilo.py, gui/cargador_sprites.py.
Lo importan:   gui/pantalla_inicio.py, gui/pantalla_final.py.
Contrato:
    - PaletaLosa(cara, borde, texto, sombra_texto) y las paletas LOSA_ARENA,
      LOSA_MUSGO, LOSA_TERRACOTA y LOSA_PIEDRA.
    - Fondo().dibujar(superficie, ahora_ms)
    - EscenarioYoshis().dibujar(superficie, ahora_ms)   (los dos Yoshis paseando)
    - dibujar_losa(superficie, rect, paleta, texto=None, fuente=None, detalle=None,
                   fuente_detalle=None, hover=False, presionado=False) -> None
    - dibujar_icono(superficie, nombre, centro, color, activo=True) -> None
          nombre: "sonido", "reglas" o "salir".
    - dibujar_texto_contorno(superficie, texto, fuente, color, contorno, posicion,
                             ancla="center", grosor=3) -> pygame.Rect
Decisiones de equipo:
    - Los botones son losas de piedra y los Yoshis de la pantalla de inicio son los
      mismos sprites del tablero; no hay arte nuevo que cargar.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from . import cargador_sprites, estilo

ALTO_PASTO = 80
LADO_CUADRO_PASTO = 40
ELEVACION_LOSA = 8


@dataclass(frozen=True)
class PaletaLosa:
    cara: tuple
    borde: tuple
    texto: tuple
    sombra_texto: tuple


LOSA_ARENA = PaletaLosa((236, 206, 142), (128, 90, 50), (84, 54, 26), (252, 234, 188))
LOSA_MUSGO = PaletaLosa((148, 198, 82), (58, 100, 38), (32, 64, 22), (196, 232, 140))
LOSA_TERRACOTA = PaletaLosa((200, 88, 60), (110, 38, 26), (255, 238, 206), (110, 38, 26))
LOSA_PIEDRA = PaletaLosa((156, 156, 184), (66, 66, 98), (250, 250, 255), (66, 66, 98))


def aclarar(color, cantidad: int) -> tuple:
    """Mismo color, mas claro (cada canal sube `cantidad`, con tope 255)."""
    return tuple(min(255, canal + cantidad) for canal in color)


# ---------------------------------------------------------------- texto
def dibujar_texto_contorno(superficie, texto: str, fuente, color, contorno, posicion,
                           ancla: str = "center", grosor: int = 3) -> pygame.Rect:
    """Texto con contorno grueso y sombra, estilo titulo de videojuego."""
    imagen = fuente.render(str(texto), True, color)
    borde = fuente.render(str(texto), True, contorno)
    sombra = fuente.render(str(texto), True, estilo.COLOR_SOMBRA)
    rect = imagen.get_rect(**{ancla: posicion})
    superficie.blit(sombra, rect.move(0, grosor + 5))
    for dx in (-grosor, 0, grosor):
        for dy in (-grosor, 0, grosor):
            if dx or dy:
                superficie.blit(borde, rect.move(dx, dy))
    superficie.blit(imagen, rect)
    return rect


# ---------------------------------------------------------------- losas
_manchas_cache: dict = {}


def _manchas(ancho: int, alto: int, color) -> pygame.Surface:
    """Capa translucida con el moteado de la piedra (siempre igual para un tamano)."""
    clave = (ancho, alto, tuple(color))
    if clave not in _manchas_cache:
        capa = pygame.Surface((ancho, alto), pygame.SRCALPHA)
        azar = random.Random(ancho * 7919 + alto)
        for _ in range(16):
            x = azar.randrange(16, max(17, ancho - 16))
            y = azar.randrange(12, max(13, alto - 12))
            pygame.draw.circle(capa, (*color, 46), (x, y), azar.randrange(2, 5))
        _manchas_cache[clave] = capa
    return _manchas_cache[clave]


def dibujar_losa(superficie, rect, paleta: PaletaLosa, texto=None, fuente=None,
                 detalle=None, fuente_detalle=None, hover: bool = False,
                 presionado: bool = False, radio: int = 18) -> None:
    """Boton de piedra. `rect` es su posicion en reposo; al pasar el mouse sube un poco
    y al presionarlo se hunde. `detalle` es una linea pequena debajo del texto."""
    base = pygame.Rect(rect)
    pygame.draw.rect(superficie, estilo.COLOR_SOMBRA, base.move(0, ELEVACION_LOSA),
                     border_radius=radio)
    if presionado:
        cuerpo = base.move(0, ELEVACION_LOSA - 2)
    elif hover:
        cuerpo = base.move(0, -3)
    else:
        cuerpo = base
    cara = aclarar(paleta.cara, 20) if (hover or presionado) else paleta.cara

    pygame.draw.rect(superficie, paleta.borde, cuerpo, border_radius=radio)
    interior = cuerpo.inflate(-10, -10)
    pygame.draw.rect(superficie, cara, interior, border_radius=max(2, radio - 4))
    superficie.blit(_manchas(interior.width, interior.height, paleta.borde),
                    interior.topleft)
    brillo = pygame.Surface((max(1, interior.width - 28), 5), pygame.SRCALPHA)
    pygame.draw.rect(brillo, (255, 255, 255, 80), brillo.get_rect(), border_radius=2)
    superficie.blit(brillo, (interior.left + 14, interior.top + 6))

    if texto and fuente:
        desplazamiento = -9 if detalle else 0
        estilo.dibujar_texto(superficie, texto, fuente, paleta.texto,
                             (cuerpo.centerx, cuerpo.centery + desplazamiento),
                             ancla="center", sombra=paleta.sombra_texto)
    if detalle and fuente_detalle:
        estilo.dibujar_texto(superficie, detalle, fuente_detalle, paleta.texto,
                             (cuerpo.centerx, cuerpo.centery + 23), ancla="center")


def _cruz(superficie, centro, radio: int, color, grosor: int) -> None:
    cx, cy = centro
    pygame.draw.line(superficie, color, (cx - radio, cy - radio), (cx + radio, cy + radio), grosor)
    pygame.draw.line(superficie, color, (cx - radio, cy + radio), (cx + radio, cy - radio), grosor)


def dibujar_icono(superficie, nombre: str, centro, color, activo: bool = True) -> None:
    """Iconos de los botones pequenos. `activo=False` tacha el altavoz (sin sonido)."""
    cx, cy = centro
    if nombre == "sonido":
        pygame.draw.polygon(superficie, color, [
            (cx - 16, cy - 7), (cx - 7, cy - 7), (cx + 4, cy - 17),
            (cx + 4, cy + 17), (cx - 7, cy + 7), (cx - 16, cy + 7)])
        if activo:
            pygame.draw.arc(superficie, color, pygame.Rect(cx - 2, cy - 10, 22, 20), -0.9, 0.9, 3)
            pygame.draw.arc(superficie, color, pygame.Rect(cx - 6, cy - 18, 34, 36), -0.9, 0.9, 3)
        else:
            _cruz(superficie, (cx + 16, cy), 7, estilo.COLOR_ROJO, 4)
    elif nombre == "reglas":
        fuente = estilo.fuente(estilo.FAMILIA_TITULO, "regular", 46)
        estilo.dibujar_texto(superficie, "?", fuente, color, (cx, cy), ancla="center")
    elif nombre == "salir":
        _cruz(superficie, (cx, cy), 12, color, 6)


# ---------------------------------------------------------------- fondo
def _degradado(ancho: int, alto: int, arriba, abajo) -> pygame.Surface:
    superficie = pygame.Surface((ancho, alto))
    for y in range(alto):
        t = y / max(1, alto - 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(arriba, abajo))
        pygame.draw.line(superficie, color, (0, y), (ancho, y))
    return superficie


def _crear_nube(ancho: int) -> pygame.Surface:
    alto = ancho // 2
    nube = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    color = (255, 255, 255, 46)
    pygame.draw.ellipse(nube, color, (0, int(alto * 0.45), ancho, int(alto * 0.55)))
    pygame.draw.ellipse(nube, color, (int(ancho * 0.12), int(alto * 0.12),
                                      int(ancho * 0.42), int(alto * 0.70)))
    pygame.draw.ellipse(nube, color, (int(ancho * 0.38), 0, int(ancho * 0.50), int(alto * 0.80)))
    return nube


class Fondo:
    """Cielo nocturno con nubes que pasan despacio y pasto en cuadros abajo."""

    def __init__(self) -> None:
        ancho, alto = estilo.TAMANO_VENTANA
        alto_cielo = alto - ALTO_PASTO
        self._cielo = _degradado(ancho, alto_cielo, (24, 30, 66), (112, 150, 214))
        azar = random.Random(11)
        for _ in range(70):
            x = azar.randrange(ancho)
            y = azar.randrange(0, int(alto_cielo * 0.5))
            pygame.draw.rect(self._cielo, (255, 250, 220), (x, y, 2, 2))

        # (imagen, x inicial, y, velocidad en px por segundo)
        self._nubes = [
            (_crear_nube(260), 80, 60, 9),
            (_crear_nube(200), 520, 150, 6),
            (_crear_nube(320), 860, 40, 12),
            (_crear_nube(180), 300, 380, 7),
            (_crear_nube(240), 960, 470, 10),
        ]

        self._pasto = pygame.Surface((ancho, ALTO_PASTO))
        for fila in range(ALTO_PASTO // LADO_CUADRO_PASTO):
            for columna in range(ancho // LADO_CUADRO_PASTO + 1):
                color = (estilo.COLOR_PASTO_CLARO if (fila + columna) % 2 == 0
                         else estilo.COLOR_PASTO_OSCURO)
                pygame.draw.rect(self._pasto, color,
                                 (columna * LADO_CUADRO_PASTO, fila * LADO_CUADRO_PASTO,
                                  LADO_CUADRO_PASTO, LADO_CUADRO_PASTO))
        pygame.draw.rect(self._pasto, estilo.COLOR_VERDE_OSCURO, (0, 0, ancho, 5))

    def dibujar(self, superficie, ahora: int) -> None:
        superficie.blit(self._cielo, (0, 0))
        for nube, x_inicial, y, velocidad in self._nubes:
            recorrido = estilo.ANCHO_VENTANA + nube.get_width()
            x = (x_inicial + velocidad * ahora / 1000) % recorrido - nube.get_width()
            superficie.blit(nube, (int(x), y))
        superficie.blit(self._pasto, (0, estilo.ALTO_VENTANA - ALTO_PASTO))


class EscenarioYoshis:
    """Yoshi verde (izquierda) y Yoshi rojo (derecha) que pasean por el pasto, con una
    moneda girando encima. Son los mismos sprites del tablero (ciclo de caminar)."""

    TAMANO_YOSHI = 168     # con la hoja actual da un Yoshi de ~96 x 156 (factor 4)
    TAMANO_MONEDA = 84
    MARGEN = 100           # x donde empieza el paseo del Yoshi verde (desde el borde)
    RECORRIDO = 150        # cuanto se aleja de ese punto antes de dar la vuelta
    VELOCIDAD = 45         # pixeles por segundo

    def __init__(self) -> None:
        yoshis = cargador_sprites.cargar_animaciones_yoshi(self.TAMANO_YOSHI)
        monedas = cargador_sprites.cargar_animaciones(self.TAMANO_MONEDA)
        self._verde = yoshis["yoshi_verde"]
        self._rojo = yoshis["yoshi_rojo"]
        self._moneda = monedas["moneda_especial"]

    def _paseo(self, ahora: int, desfase_ms: int = 0) -> tuple[int, bool]:
        """Posicion x del paseo (desde MARGEN) y si va hacia la derecha."""
        avance = ((ahora + desfase_ms) / 1000 * self.VELOCIDAD) % (2 * self.RECORRIDO)
        if avance < self.RECORRIDO:
            return round(avance), True
        return round(2 * self.RECORRIDO - avance), False

    def dibujar(self, superficie, ahora: int) -> None:
        pie = estilo.ALTO_VENTANA - ALTO_PASTO + 52
        # El verde pasea en la izquierda y el rojo, desfasado, en la derecha (espejo).
        paseos = (
            (self._verde, self._paseo(ahora), False),
            (self._rojo, self._paseo(ahora, 3300), True),
        )
        for i, (animaciones, (avance, a_la_derecha), es_derecho) in enumerate(paseos):
            if es_derecho:
                x = estilo.ANCHO_VENTANA - self.MARGEN - avance
                a_la_derecha = not a_la_derecha
            else:
                x = self.MARGEN + avance
            # Se usa la vista de tres cuartos: en el perfil de la hoja las patas casi no se
            # mueven, y en esta se ve cada pie alternarse al caminar.
            cuadros = animaciones["abajo_derecha" if a_la_derecha else "abajo_izquierda"]
            cuadro = cuadros[(ahora // 110) % len(cuadros)]
            superficie.blit(cuadro, cuadro.get_rect(midbottom=(x, pie)))
            moneda = self._moneda[(ahora // 55 + i * 7) % len(self._moneda)]
            flota = round(math.sin((ahora + i * 400) / 400) * 8)
            superficie.blit(moneda, moneda.get_rect(center=(x, pie - 205 + flota)))
