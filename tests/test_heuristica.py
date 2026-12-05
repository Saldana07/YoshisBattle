"""
Archivo:       tests/test_heuristica.py
Objetivo:      Verificar ia/heuristica.py.
QUE VERIFICARA:
    - distancia_caballo: 0 a la misma casilla, 1 a un salto, 6 de (0,0) a (7,7).
    - evaluar da +UTILIDAD_VICTORIA / -UTILIDAD_VICTORIA / 0 en estados terminales.
    - Un estado no terminal nunca alcanza UTILIDAD_VICTORIA en valor absoluto.
    - Con todo igual, tener mas puntos que el rival da un valor mayor.
    - Con todo igual, estar mas cerca de una moneda especial da un valor mayor.
    - Intercambiar posiciones y puntajes de ambos jugadores invierte el signo
      de la evaluacion.
    - A igual distancia, una moneda especial aporta mas que una moneda normal.
    - Una victoria terminal vale mas que un estado no terminal donde queda una
      moneda especial cercana.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from yoshis_battle.ia import heuristica  # noqa: E402,F401
from yoshis_battle.modelo.estado import  Estado  # noqa: E402,F401

class TestHeuristica(unittest.TestCase):
   
    def test_distancia_caballo(self):
        self.assertEqual(heuristica.distancia_caballo((0, 0), (0, 0)), 0)
        self.assertEqual(heuristica.distancia_caballo((0, 0), (1, 2)), 1)
        self.assertEqual(heuristica.distancia_caballo((0, 0), (7, 7)), 6)

    def test_valores_terminales(self):
        casos = (
            (Estado((0,0), (7,7), frozenset(), 13, 8),
             heuristica.UTILIDAD_VICTORIA),
            (Estado((0,0), (7,7), frozenset(), 8, 13),
             -heuristica.UTILIDAD_VICTORIA),
            (Estado((0,0), (7,7), frozenset(), 10, 10), 0.0),
        )

        for estado, esperado in casos:
            with self.subTest(puntos=(estado.puntos_verde, estado.puntos_rojo)):
                self.assertEqual(heuristica.evaluar(estado), esperado)

    
    def test_no_terminal_acotado(self):
        estado = Estado(
            pos_verde= (1, 2),
            pos_rojo= (7, 7),
            monedas= frozenset({((3, 3), 3)}),
            puntos_verde= 9,
            puntos_rojo= 9
        )
        self.assertTrue(estado.quedan_monedas())
        self.assertLess(
            abs(heuristica.evaluar(estado)),
            heuristica.UTILIDAD_VICTORIA,                       
        )

    def test_mas_puntos_es_mejor(self):
        monedas = frozenset({((3, 3), 3)})
        estado_verde_arriba = Estado(
            (1,2), (7,7), monedas, puntos_verde=10, puntos_rojo=8
        )
        estado_rojo_arriba = Estado(
            (1,2), (7,7), monedas, puntos_verde=8, puntos_rojo=10
        )
        self.assertGreater(
            heuristica.evaluar(estado_verde_arriba),
            heuristica.evaluar(estado_rojo_arriba),
        )
        
    def test_mas_cerca_de_especial_es_mejor(self):
        monedas = frozenset({((3, 3), 3)})
        estado_cerca = Estado(
            (1,2), (7,7), monedas, puntos_verde=9, puntos_rojo=9
        )
        estado_lejos = Estado(
            (2,4), (7,7), monedas, puntos_verde=9, puntos_rojo=9
        )
        self.assertEqual(
            heuristica.distancia_caballo(estado_cerca.pos_verde, (3,3)), 1
        )
        self.assertEqual(
            heuristica.distancia_caballo(estado_lejos.pos_verde, (3,3)), 2
        )
        self.assertGreater(
            heuristica.evaluar(estado_cerca),
            heuristica.evaluar(estado_lejos),
        )

    def test_simetria_exacta(self):
        # Si intercambiamos posiciones y puntos de Verde y Rojo, el signo debe invertirse
        
        monedas = frozenset({((3, 3), 3), ((0, 7), 1)})
        estado_a = Estado((1, 2), (6, 5), monedas, puntos_verde=5, puntos_rojo=2)
        estado_b = Estado((6, 5), (1, 2), monedas, puntos_verde=2, puntos_rojo=5)
        self.assertAlmostEqual(
            heuristica.evaluar(estado_a),
            -heuristica.evaluar(estado_b),
        )

    def test_prioriza_moneda_especial_sobre_normal(self):
        # A igual distancia (1 salto), una moneda especial (3 pts) vale más que una normal (1 pt)
        
        estado_especial = Estado(
            (1, 2), (7, 7), frozenset({((3, 3), 3)}), puntos_verde=0, puntos_rojo=0
        )
        estado_normal = Estado(
            (1, 2), (7, 7), frozenset({((3, 3), 1)}), puntos_verde=0, puntos_rojo=0
        )
        self.assertGreater(
            heuristica.evaluar(estado_especial),
            heuristica.evaluar(estado_normal),
        )

    def test_capturar_moneda_vale_mas_que_acercarse(self):
        # Tener el punto ya capturado debe superar a estar a 1 salto de capturarlo
        
        estado_capturada = Estado(
            (3, 3), (7, 7), frozenset(), puntos_verde=3, puntos_rojo=0
        )
        estado_a_un_salto = Estado(
            (1, 2), (7, 7), frozenset({((3, 3), 3)}), puntos_verde=0, puntos_rojo=0
        )
        self.assertGreater(
            heuristica.evaluar(estado_capturada),
            heuristica.evaluar(estado_a_un_salto),
        )

if __name__ == "__main__":
    unittest.main()
