"""
Archivo:       tests/test_gui_pantallas.py
Objetivo:      Verificar las pantallas de interaccion de la GUI sin abrir una ventana
               real: pantalla_inicio, pantalla_final y ventana_juego.
QUE VERIFICA:
    - elegir_nivel devuelve el nivel de la tecla 1/2/3, del clic sobre una losa o de
      las flechas + Enter, y None con Esc o al cerrar la ventana.
    - mostrar_resultado devuelve True con Enter o con el boton "Jugar de nuevo" y
      False con Esc o con el boton "Salir", para los tres resultados posibles.
    - jugar_partida devuelve VOLVER con Esc y SALIR al cerrar la ventana.
    - Una partida completa (el humano hace clic en una casilla legal al azar) termina
      con TERMINADA y repartiendo 21 puntos.
    - El bucle dibuja con los paneles reales (tablero y marcador) sin errores.
Notas:
    - Usa una PartidaFalsa que cumple el contrato de controlador/partida.py para no
      depender de ese archivo; cuando exista la Partida real se puede cambiar.
    - Si pygame-ce no esta instalado, estas pruebas se saltan.
"""
import os
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

try:
    import pygame
except ImportError:  # pragma: no cover
    pygame = None

from yoshis_battle import constantes  # noqa: E402
from yoshis_battle.ia import minimax  # noqa: E402
from yoshis_battle.juego import reglas  # noqa: E402
from yoshis_battle.juego.generador import generar_estado_inicial  # noqa: E402


class PartidaFalsa:
    """Partida minima que sigue el contrato de controlador/partida.py."""

    def __init__(self, nivel, estado=None):
        self.nivel = nivel
        self.estado = estado or generar_estado_inicial(random.Random(3))
        self.ultima_decision = None

    def turno_de_maquina(self):
        return self.estado.turno == constantes.VERDE

    def jugar_maquina(self):
        decision = minimax.decidir_por_nivel(self.estado, self.nivel)
        self.estado = reglas.aplicar_movimiento(self.estado, decision.movimiento)
        self.ultima_decision = decision
        return decision

    def movimientos_humano(self):
        return reglas.movimientos_validos(self.estado, constantes.ROJO)

    def jugar_humano(self, destino):
        self.estado = reglas.aplicar_movimiento(self.estado, destino)

    def terminada(self):
        return reglas.es_terminal(self.estado)

    def ganador(self):
        return reglas.ganador(self.estado)


class TableroFalso:
    """Sustituto sin animaciones: la "posicion en pixeles" del clic es la casilla."""

    def __init__(self, rect, con_sonido=True):
        pass

    def animando(self):
        return False

    def casilla_en(self, posicion):
        return tuple(posicion)

    def dibujar(self, *args, **kwargs):
        pass


class MarcadorFalso:
    def __init__(self, rect):
        pass

    def dibujar(self, *args, **kwargs):
        pass


def _tecla(tecla):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=tecla))


def _clic(posicion):
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=posicion, button=1))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=posicion, button=1))


@unittest.skipIf(pygame is None, "pygame-ce no esta instalado")
class TestPantallas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from yoshis_battle.gui import pantalla_final, pantalla_inicio, ventana_juego
        cls.inicio, cls.final, cls.juego = pantalla_inicio, pantalla_final, ventana_juego
        pygame.init()
        cls.pantalla = pygame.display.set_mode((1120, 760))

    # No se llama a pygame.quit() aqui: estilo.py guarda las fuentes en memoria y quedarian
    # invalidas para las pruebas que corren despues en el mismo proceso.

    def setUp(self):
        pygame.event.clear()

    # ------------------------------------------------------------ sprites
    def test_yoshi_grande_suavizado_conserva_tamano_y_transparencia(self):
        from yoshis_battle.gui import cargador_sprites
        for suavizar in (True, False):
            with self.subTest(suavizar=suavizar), \
                    mock.patch.object(cargador_sprites, "SUAVIZAR_ESCALADO", suavizar):
                cuadro = cargador_sprites._escalar(
                    pygame.Surface((24, 38), pygame.SRCALPHA), 4)
                self.assertEqual(cuadro.get_size(), (96, 152))

    def test_escalado_suave_no_rellena_el_fondo(self):
        from yoshis_battle.gui import cargador_sprites
        original = pygame.Surface((8, 8), pygame.SRCALPHA)
        pygame.draw.rect(original, (30, 160, 40, 255), (2, 2, 4, 4))
        grande = cargador_sprites._escalar_suave(original, (32, 32))
        self.assertEqual(grande.get_size(), (32, 32))
        self.assertEqual(grande.get_at((0, 0)).a, 0)        # la esquina sigue transparente
        self.assertEqual(grande.get_at((16, 16)).a, 255)    # el centro sigue opaco

    # ------------------------------------------------------------ inicio
    def test_inicio_teclas_de_nivel(self):
        for tecla, nivel in ((pygame.K_1, constantes.PRINCIPIANTE),
                             (pygame.K_2, constantes.INTERMEDIO),
                             (pygame.K_3, constantes.EXPERTO)):
            with self.subTest(tecla=tecla):
                _tecla(tecla)
                self.assertEqual(self.inicio.elegir_nivel(self.pantalla), nivel)

    def test_inicio_clic_sobre_una_losa(self):
        _clic(self.inicio.rects_niveles()[2].center)
        self.assertEqual(self.inicio.elegir_nivel(self.pantalla), constantes.EXPERTO)

    def test_inicio_flechas_y_enter(self):
        _tecla(pygame.K_DOWN)
        _tecla(pygame.K_DOWN)
        _tecla(pygame.K_RETURN)
        self.assertEqual(self.inicio.elegir_nivel(self.pantalla), constantes.INTERMEDIO)

    def test_inicio_salir_con_esc_y_al_cerrar(self):
        _tecla(pygame.K_ESCAPE)
        self.assertIsNone(self.inicio.elegir_nivel(self.pantalla))
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        self.assertIsNone(self.inicio.elegir_nivel(self.pantalla))

    def test_inicio_las_reglas_se_cierran_con_una_tecla(self):
        _tecla(pygame.K_h)        # abre las reglas
        _tecla(pygame.K_1)        # solo cierra el panel, no elige el nivel
        _tecla(pygame.K_3)
        self.assertEqual(self.inicio.elegir_nivel(self.pantalla), constantes.EXPERTO)

    # ------------------------------------------------------------ final
    def test_final_enter_y_esc(self):
        for ganador in (constantes.ROJO, constantes.VERDE, constantes.EMPATE):
            with self.subTest(ganador=ganador):
                _tecla(pygame.K_RETURN)
                self.assertTrue(self.final.mostrar_resultado(self.pantalla, ganador, 12, 9))
        _tecla(pygame.K_ESCAPE)
        self.assertFalse(self.final.mostrar_resultado(self.pantalla, constantes.VERDE, 12, 9))

    def test_final_botones(self):
        de_nuevo, salir = self.final.rects_botones()
        _clic(salir.center)
        self.assertFalse(self.final.mostrar_resultado(self.pantalla, constantes.ROJO, 8, 13))
        _clic(de_nuevo.center)
        self.assertTrue(self.final.mostrar_resultado(self.pantalla, constantes.ROJO, 8, 13))

    # ------------------------------------------------------------ partida
    def test_partida_esc_vuelve_y_cerrar_sale(self):
        _tecla(pygame.K_ESCAPE)
        self.assertEqual(
            self.juego.jugar_partida(self.pantalla, PartidaFalsa(constantes.PRINCIPIANTE)),
            self.juego.VOLVER)
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        self.assertEqual(
            self.juego.jugar_partida(self.pantalla, PartidaFalsa(constantes.PRINCIPIANTE)),
            self.juego.SALIR)

    def test_partida_completa_termina_y_reparte_21_puntos(self):
        partida = PartidaFalsa(constantes.PRINCIPIANTE)
        azar = random.Random(5)
        eventos_reales = pygame.event.get

        def con_humano():
            """Cada vez que le toca al humano, hace clic en una casilla legal al azar."""
            if not partida.terminada() and not partida.turno_de_maquina():
                pygame.event.post(pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN, pos=azar.choice(partida.movimientos_humano()),
                    button=1))
            return eventos_reales()

        with mock.patch.object(self.juego, "PanelTablero", TableroFalso), \
                mock.patch.object(self.juego, "PanelMarcador", MarcadorFalso), \
                mock.patch.object(self.juego, "PAUSA_MAQUINA_MS", 0), \
                mock.patch.object(self.juego, "CELEBRACION_FINAL_MS", 0), \
                mock.patch.object(self.juego, "FPS", 1000), \
                mock.patch.object(pygame.event, "get", con_humano):
            resultado = self.juego.jugar_partida(self.pantalla, partida)

        self.assertEqual(resultado, self.juego.TERMINADA)
        self.assertTrue(partida.terminada())
        self.assertEqual(partida.estado.puntos_verde + partida.estado.puntos_rojo, 21)

    def test_partida_dibuja_con_los_paneles_reales(self):
        partida = PartidaFalsa(constantes.PRINCIPIANTE)
        eventos_reales = pygame.event.get
        llamadas = {"n": 0}

        def esc_tras_unos_cuadros():
            llamadas["n"] += 1
            if llamadas["n"] == 30:
                _tecla(pygame.K_ESCAPE)
            return eventos_reales()

        with mock.patch.object(self.juego, "PAUSA_MAQUINA_MS", 0), \
                mock.patch.object(self.juego, "FPS", 1000), \
                mock.patch.object(pygame.event, "get", esc_tras_unos_cuadros):
            resultado = self.juego.jugar_partida(self.pantalla, partida)
        self.assertEqual(resultado, self.juego.VOLVER)
        self.assertGreaterEqual(llamadas["n"], 30)


if __name__ == "__main__":
    unittest.main()
