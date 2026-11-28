"""
Archivo:       tests/test_minimax.py
Objetivo:      Verificar ia/minimax.py.
QUE VERIFICA:
    - La jugada elegida siempre es una de reglas.movimientos_validos.
    - Si hay una moneda especial a un salto y nada mejor, la maquina la toma.
    - El valor coincide con un minimax de referencia escrito aparte en esta prueba.
    - Con y sin poda alfa-beta se obtienen el mismo valor y la misma jugada, y con
      poda se expanden menos (o iguales) nodos.
    - Las jugadas que toman moneda se exploran primero.
    - decidir_por_nivel usa profundidad 2, 4 y 6 y rechaza niveles desconocidos.
    - En experto, una jugada tarda menos de 5 segundos.
    - Si el humano no tiene jugadas, la busqueda le pasa el turno; si la maquina no
      tiene jugadas en la raiz, decidir lanza ValueError.
    - decidir no modifica el estado y rechaza estados invalidos (turno del humano,
      partida terminada, profundidad menor que 1).
    - Los contadores de nodos y hojas tienen sentido.
Mientras ia/heuristica.py no este lista, las pruebas usan una evaluacion provisional:
la diferencia de puntos (verde - rojo).
"""
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from yoshis_battle import constantes  # noqa: E402
from yoshis_battle.ia import minimax  # noqa: E402
from yoshis_battle.juego import reglas  # noqa: E402
from yoshis_battle.juego.generador import generar_estado_inicial  # noqa: E402
from yoshis_battle.modelo.estado import Estado  # noqa: E402


def diferencia_de_puntos(estado):
    """Evaluacion provisional: puntos de la maquina menos puntos del humano."""
    return estado.puntos_verde - estado.puntos_rojo


def minimax_de_referencia(estado, profundidad):
    """Minimax sin optimizaciones, para comparar valores."""
    if profundidad == 0 or reglas.es_terminal(estado):
        return diferencia_de_puntos(estado)
    valores = [minimax_de_referencia(reglas.aplicar_movimiento(estado, d), profundidad - 1)
               for d in reglas.movimientos_validos(estado)]
    return max(valores) if estado.turno == constantes.VERDE else min(valores)


def estados_aleatorios(cantidad, semilla=2026):
    rng = random.Random(semilla)
    return [generar_estado_inicial(rng) for _ in range(cantidad)]


class TestMinimax(unittest.TestCase):
    def test_jugada_es_valida(self):
        for estado in estados_aleatorios(10):
            decision = minimax.decidir(estado, 2, evaluar=diferencia_de_puntos)
            self.assertIn(decision.movimiento, reglas.movimientos_validos(estado))

    def test_toma_moneda_especial_cercana(self):
        # Verde en (1, 1) puede saltar a (3, 2); ahi hay una especial y rojo esta lejos.
        estado = Estado(
            pos_verde=(1, 1),
            pos_rojo=(7, 7),
            monedas=frozenset({((3, 2), 3), ((6, 0), 1)}),
        )
        for profundidad in (1, 2, 3):
            with self.subTest(profundidad=profundidad):
                decision = minimax.decidir(estado, profundidad, evaluar=diferencia_de_puntos)
                self.assertEqual(decision.movimiento, (3, 2))

    def test_valor_igual_al_de_referencia(self):
        for estado in estados_aleatorios(5):
            for profundidad in (1, 2, 3):
                with self.subTest(profundidad=profundidad):
                    decision = minimax.decidir(estado, profundidad, evaluar=diferencia_de_puntos)
                    self.assertEqual(decision.valor,
                                     minimax_de_referencia(estado, profundidad))

    def test_alfa_beta_no_cambia_la_decision(self):
        for estado in estados_aleatorios(5, semilla=7):
            for profundidad in (2, 3, 4):
                with self.subTest(profundidad=profundidad):
                    con_poda = minimax.decidir(estado, profundidad,
                                               evaluar=diferencia_de_puntos)
                    sin_poda = minimax.decidir(estado, profundidad,
                                               evaluar=diferencia_de_puntos,
                                               usar_poda=False)
                    self.assertEqual(con_poda.valor, sin_poda.valor)
                    self.assertEqual(con_poda.movimiento, sin_poda.movimiento)
                    self.assertLessEqual(con_poda.nodos_expandidos,
                                         sin_poda.nodos_expandidos)

    def test_ordena_primero_las_jugadas_con_moneda(self):
        # Desde (0, 0) los saltos validos son (1, 2) y (2, 1), en ese orden.
        estado = Estado(
            pos_verde=(0, 0),
            pos_rojo=(7, 7),
            monedas=frozenset({((2, 1), 3), ((5, 5), 1)}),
        )
        self.assertEqual(reglas.movimientos_validos(estado), [(1, 2), (2, 1)])
        self.assertEqual(minimax.ordenar_jugadas(estado), [(2, 1), (1, 2)])

    def test_no_modifica_el_estado(self):
        estado = estados_aleatorios(1)[0]
        copia = Estado(estado.pos_verde, estado.pos_rojo, estado.monedas,
                       estado.puntos_verde, estado.puntos_rojo, estado.turno)
        minimax.decidir(estado, 3, evaluar=diferencia_de_puntos)
        self.assertEqual(estado, copia)

    def test_rechaza_estados_invalidos(self):
        estado = estados_aleatorios(1)[0]
        turno_humano = Estado(estado.pos_verde, estado.pos_rojo, estado.monedas,
                              turno=constantes.ROJO)
        terminado = Estado(estado.pos_verde, estado.pos_rojo, frozenset())
        with self.assertRaises(ValueError):
            minimax.decidir(turno_humano, 2, evaluar=diferencia_de_puntos)
        with self.assertRaises(ValueError):
            minimax.decidir(terminado, 2, evaluar=diferencia_de_puntos)
        with self.assertRaises(ValueError):
            minimax.decidir(estado, 0, evaluar=diferencia_de_puntos)

    def test_profundidad_por_nivel(self):
        estado = estados_aleatorios(1)[0]
        esperadas = {constantes.PRINCIPIANTE: 2, constantes.INTERMEDIO: 4,
                     constantes.EXPERTO: 6}
        for nivel, profundidad in esperadas.items():
            with self.subTest(nivel=nivel):
                decision = minimax.decidir_por_nivel(estado, nivel,
                                                     evaluar=diferencia_de_puntos)
                self.assertEqual(decision.profundidad, profundidad)

    def test_nivel_desconocido(self):
        estado = estados_aleatorios(1)[0]
        with self.assertRaises(ValueError):
            minimax.decidir_por_nivel(estado, "Imposible", evaluar=diferencia_de_puntos)

    def test_tiempo_en_experto(self):
        # Limite acordado: una jugada en experto debe tardar menos de 5 segundos.
        for estado in estados_aleatorios(3, semilla=11):
            decision = minimax.decidir_por_nivel(estado, constantes.EXPERTO,
                                                 evaluar=diferencia_de_puntos)
            self.assertLess(decision.segundos, 5.0)

    def test_humano_sin_movimientos_pierde_el_turno(self):
        # Con las reglas reales no pasa, asi que se simula que el rojo no puede moverse.
        reales = reglas.movimientos_validos

        def rojo_bloqueado(estado, jugador=None):
            jugador = jugador or estado.turno
            return [] if jugador == constantes.ROJO else reales(estado, jugador)

        estado = Estado(
            pos_verde=(0, 0),
            pos_rojo=(7, 7),
            monedas=frozenset({((2, 1), 3), ((5, 5), 1)}),
        )
        with mock.patch.object(reglas, "movimientos_validos", side_effect=rojo_bloqueado):
            decision = minimax.decidir(estado, 3, evaluar=diferencia_de_puntos)
        # Verde toma la especial; rojo pasa; verde vuelve a jugar.
        self.assertEqual(decision.movimiento, (2, 1))
        self.assertEqual(decision.valor, 3)

    def test_maquina_sin_movimientos(self):
        estado = estados_aleatorios(1)[0]
        with mock.patch.object(reglas, "movimientos_validos", return_value=[]):
            with self.assertRaises(ValueError):
                minimax.decidir(estado, 2, evaluar=diferencia_de_puntos)

    def test_contadores(self):
        estado = estados_aleatorios(1)[0]
        decision = minimax.decidir(estado, 1, evaluar=diferencia_de_puntos)
        # Con profundidad 1 solo se expande la raiz y cada jugada es una hoja.
        self.assertEqual(decision.nodos_expandidos, 1)
        self.assertEqual(decision.hojas_evaluadas, len(reglas.movimientos_validos(estado)))
        self.assertEqual(decision.profundidad, 1)
        self.assertGreaterEqual(decision.segundos, 0)


if __name__ == "__main__":
    unittest.main()