"""
Archivo:       tests/test_partida.py
Objetivo:      Verificar controlador/partida.py jugando partidas completas sin GUI.
QUE VERIFICA:
    - La primera jugada siempre es de la maquina y los turnos se alternan.
    - Una partida completa (humano que juega al azar) siempre termina, con la suma de
      puntos igual a 4 x 3 + 9 x 1 = 21, y tiene ganador o empate coherente con los
      puntos, en los tres niveles.
    - Durante toda la partida: Yoshis en casillas distintas, monedas sin repetir y sin
      Yoshi encima, y puntos que nunca bajan.
    - jugar_humano con un destino invalido (o fuera de turno) lanza ValueError y no
      cambia el estado.
    - Un Yoshi sin movimientos pasa el turno y queda registrado en `pases`.
    - Con la misma semilla se obtiene la misma partida.
"""
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from yoshis_battle import constantes  # noqa: E402
from yoshis_battle.controlador.partida import Partida  # noqa: E402
from yoshis_battle.juego import reglas  # noqa: E402
from yoshis_battle.modelo.estado import Estado  # noqa: E402

PUNTOS_TOTALES = (len(constantes.CASILLAS_ESPECIALES) * constantes.VALOR_MONEDA_ESPECIAL
                  + constantes.CANTIDAD_MONEDAS_NORMALES * constantes.VALOR_MONEDA_NORMAL)


def verificar_invariantes(prueba, estado, puntos_previos=(0, 0)):
    prueba.assertNotEqual(estado.pos_verde, estado.pos_rojo)
    casillas = [casilla for casilla, _ in estado.monedas]
    prueba.assertEqual(len(casillas), len(set(casillas)))
    prueba.assertNotIn(estado.pos_verde, casillas)
    prueba.assertNotIn(estado.pos_rojo, casillas)
    prueba.assertGreaterEqual(estado.puntos_verde, puntos_previos[0])
    prueba.assertGreaterEqual(estado.puntos_rojo, puntos_previos[1])
    en_juego = sum(valor for _, valor in estado.monedas)
    prueba.assertEqual(en_juego + estado.puntos_verde + estado.puntos_rojo,
                       PUNTOS_TOTALES)


def jugar_con_humano_al_azar(prueba, partida, rng, registrar=None):
    """Juega hasta el final; el humano elige al azar. Verifica invariantes y turnos."""
    previos = (0, 0)
    jugadas = 0
    while not partida.terminada():
        jugadas += 1
        prueba.assertLess(jugadas, 500, "la partida no termina")
        if partida.turno_de_maquina():
            partida.jugar_maquina()
            quien = constantes.VERDE
        else:
            destinos = partida.movimientos_humano()
            prueba.assertTrue(destinos)
            # Humano "casi al azar": toma una moneda si la tiene a un salto; si no,
            # elige al azar. (Un humano 100% aleatorio puede tardar cientos de
            # jugadas en llegar a una moneda arrinconada.)
            con_moneda = [d for d in destinos if partida.estado.valor_moneda_en(d)]
            partida.jugar_humano(rng.choice(con_moneda or destinos))
            quien = constantes.ROJO
        if registrar is not None:
            registrar.append(quien)
        verificar_invariantes(prueba, partida.estado, previos)
        previos = partida.puntos()
    return jugadas


class TestPartida(unittest.TestCase):
    def test_empieza_la_maquina(self):
        for semilla in range(20):
            partida = Partida(constantes.PRINCIPIANTE, random.Random(semilla))
            self.assertTrue(partida.turno_de_maquina())
            self.assertEqual(partida.estado.turno, constantes.VERDE)
            self.assertEqual(partida.movimientos_humano(), [])
            self.assertFalse(partida.terminada())
            self.assertIsNone(partida.ganador())
            self.assertIsNone(partida.ultima_decision)
            self.assertEqual(partida.puntos(), (0, 0))

    def test_turnos_alternados(self):
        partida = Partida(constantes.PRINCIPIANTE, random.Random(5))
        quienes = []
        jugar_con_humano_al_azar(self, partida, random.Random(1), quienes)
        self.assertEqual(quienes[0], constantes.VERDE)
        for anterior, siguiente in zip(quienes, quienes[1:]):
            self.assertNotEqual(anterior, siguiente)
        self.assertEqual([jugador for jugador, _ in partida.historial], quienes)

    def test_partida_completa_reparte_21_puntos(self):
        self.assertEqual(PUNTOS_TOTALES, 21)
        casos = [(constantes.PRINCIPIANTE, semilla) for semilla in range(8)]
        casos += [(constantes.INTERMEDIO, semilla) for semilla in range(3)]
        casos += [(constantes.EXPERTO, 0)]
        for nivel, semilla in casos:
            with self.subTest(nivel=nivel, semilla=semilla):
                partida = Partida(nivel, random.Random(semilla))
                jugar_con_humano_al_azar(self, partida, random.Random(semilla))
                self.assertTrue(partida.terminada())
                self.assertFalse(partida.estado.quedan_monedas())
                verde, rojo = partida.puntos()
                self.assertEqual(verde + rojo, 21)
                esperado = (constantes.VERDE if verde > rojo
                            else constantes.ROJO if rojo > verde
                            else constantes.EMPATE)
                self.assertEqual(partida.ganador(), esperado)
                self.assertIn(partida.ganador(),
                              (constantes.VERDE, constantes.ROJO, constantes.EMPATE))
                self.assertEqual(partida.pases, [])

    def test_jugada_humana_invalida(self):
        partida = Partida(constantes.PRINCIPIANTE, random.Random(2))
        partida.jugar_maquina()
        antes = partida.estado
        validas = partida.movimientos_humano()
        for destino in [(-1, -1), (0, 0), partida.estado.pos_rojo,
                        partida.estado.pos_verde]:
            if destino in validas:
                continue
            with self.assertRaises(ValueError):
                partida.jugar_humano(destino)
            self.assertIs(partida.estado, antes)
        self.assertEqual(partida.historial, [(constantes.VERDE, antes.pos_verde)])

    def test_jugar_fuera_de_turno_o_terminada(self):
        partida = Partida(constantes.PRINCIPIANTE, random.Random(3))
        antes = partida.estado
        with self.assertRaises(ValueError):          # turno de la maquina
            partida.jugar_humano(reglas.movimientos_validos(partida.estado)[0])
        self.assertIs(partida.estado, antes)
        partida.jugar_maquina()
        with self.assertRaises(ValueError):          # turno del humano
            partida.jugar_maquina()
        jugar_con_humano_al_azar(self, partida, random.Random(3))
        with self.assertRaises(ValueError):
            partida.jugar_maquina()
        with self.assertRaises(ValueError):
            partida.jugar_humano((0, 0))
        self.assertEqual(partida.movimientos_humano(), [])

    def test_nivel_invalido(self):
        with self.assertRaises(ValueError):
            Partida("Imposible")

    def test_ultima_decision_se_guarda(self):
        partida = Partida(constantes.INTERMEDIO, random.Random(4))
        decision = partida.jugar_maquina()
        self.assertIs(partida.ultima_decision, decision)
        self.assertEqual(decision.profundidad, 4)
        self.assertGreater(decision.nodos_expandidos, 0)

    def test_misma_semilla_misma_partida(self):
        def jugar():
            partida = Partida(constantes.INTERMEDIO, random.Random(11))
            jugar_con_humano_al_azar(self, partida, random.Random(12))
            return partida.historial, partida.puntos()
        self.assertEqual(jugar(), jugar())

    def test_semillas_distintas_dan_tableros_distintos(self):
        estados = {Partida(constantes.PRINCIPIANTE, random.Random(s)).estado
                   for s in range(5)}
        self.assertGreater(len(estados), 1)


def _verde_atrapado_en(casilla):
    """Reemplazo de movimientos_validos: verde no puede moverse si esta en `casilla`."""
    original = reglas.movimientos_validos

    def falso(estado, jugador=None):
        quien = estado.turno if jugador is None else jugador
        if quien == constantes.VERDE and estado.pos_verde == casilla:
            return []
        return original(estado, jugador)
    return falso


class TestYoshiBloqueado(unittest.TestCase):
    """Las reglas reales nunca bloquean a un caballo en 8 x 8: se simula el bloqueo."""

    def estado_base(self, turno):
        monedas = frozenset({((3, 3), 3), ((5, 6), 1), ((2, 1), 1)})
        return Estado(pos_verde=(0, 0), pos_rojo=(7, 7), monedas=monedas, turno=turno)

    def test_bloqueado_al_empezar_pasa_el_turno(self):
        with mock.patch.object(reglas, "movimientos_validos",
                               _verde_atrapado_en((0, 0))):
            partida = Partida(constantes.PRINCIPIANTE,
                              estado=self.estado_base(constantes.VERDE))
            self.assertEqual(partida.pases, [constantes.VERDE])
            self.assertEqual(partida.estado.turno, constantes.ROJO)
            self.assertFalse(partida.terminada())
            self.assertTrue(partida.movimientos_humano())

    def test_bloqueado_a_mitad_de_partida_pasa_y_la_partida_termina(self):
        rng = random.Random(0)
        with mock.patch.object(reglas, "movimientos_validos",
                               _verde_atrapado_en((0, 0))):
            partida = Partida(constantes.PRINCIPIANTE,
                              estado=self.estado_base(constantes.ROJO))
            self.assertEqual(partida.pases, [])
            jugadas = 0
            while not partida.terminada():
                jugadas += 1
                self.assertLess(jugadas, 5000)
                self.assertFalse(partida.turno_de_maquina())
                partida.jugar_humano(rng.choice(partida.movimientos_humano()))
            # Cada jugada del rojo fue seguida de un pase del verde, salvo la ultima
            # (con ella se acaban las monedas y la partida termina).
            self.assertEqual(partida.pases, [constantes.VERDE] * (jugadas - 1))
            self.assertEqual(partida.puntos()[0], 0)
            self.assertEqual(partida.puntos()[1], 5)
            self.assertEqual(partida.ganador(), constantes.ROJO)

    def test_nadie_puede_moverse_termina_la_partida(self):
        with mock.patch.object(reglas, "movimientos_validos",
                               lambda estado, jugador=None: []):
            partida = Partida(constantes.PRINCIPIANTE,
                              estado=self.estado_base(constantes.VERDE))
            self.assertTrue(partida.terminada())
            self.assertEqual(partida.ganador(), constantes.EMPATE)
            self.assertEqual(partida.pases, [])


if __name__ == "__main__":
    unittest.main()
