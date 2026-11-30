"""
Archivo:       tests/test_simulacion.py
Objetivo:      Verificar el modo maquina contra maquina y los argumentos de main.py.
QUE VERIFICA:
    - espejo intercambia bandos y es su propia inversa.
    - Una partida maquina contra maquina termina, suma 21 y tiene ganador coherente.
    - Es reproducible: misma semilla = mismas jugadas; semillas distintas difieren.
    - Cada bando usa su propio nivel y su propia funcion de evaluacion.
    - ejecutar_lote / resumir_lote, el tope de jugadas y los errores por parametros
      invalidos.
    - main.py: modo --sin-interfaz, argumentos invalidos y que no importa pygame.
Nota:
    Con ia/heuristica.evaluar muchas partidas maquina contra maquina no terminan
    (las dos IA repiten posiciones sin ir por las ultimas monedas). Por eso las pruebas
    que necesitan una partida completa usan `evaluar_avance`, una evaluacion de apoyo
    que premia acercarse a las monedas, y las demas ponen un tope de jugadas.
"""
import contextlib
import io
import random
import subprocess
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from yoshis_battle import constantes, main  # noqa: E402
from yoshis_battle.controlador import simulacion  # noqa: E402
from yoshis_battle.ia.heuristica import distancia_caballo  # noqa: E402
from yoshis_battle.juego import reglas  # noqa: E402
from yoshis_battle.juego.generador import generar_estado_inicial  # noqa: E402

P = constantes.PRINCIPIANTE
I = constantes.INTERMEDIO


def evaluar_avance(estado):
    """Evaluacion de apoyo (no es la del proyecto): puntos y cercania a las monedas."""
    valor = 100.0 * (estado.puntos_verde - estado.puntos_rojo)
    if estado.monedas:
        valor -= min(distancia_caballo(estado.pos_verde, c) for c, _ in estado.monedas)
        valor += 0.5 * min(distancia_caballo(estado.pos_rojo, c)
                           for c, _ in estado.monedas)
    return valor


def partida_completa(nivel_verde, nivel_rojo=None, semilla=0, **extra):
    return simulacion.jugar_maquina_vs_maquina(
        nivel_verde, nivel_rojo, semilla=semilla, evaluar_verde=evaluar_avance,
        evaluar_rojo=evaluar_avance, max_jugadas=300, **extra)


class TestEspejo(unittest.TestCase):
    def test_espejo_intercambia_bandos(self):
        estado = generar_estado_inicial(random.Random(1))
        espejado = simulacion.espejo(estado)
        self.assertEqual(espejado.pos_verde, estado.pos_rojo)
        self.assertEqual(espejado.pos_rojo, estado.pos_verde)
        self.assertEqual(espejado.turno, constantes.ROJO)
        self.assertEqual(espejado.monedas, estado.monedas)

    def test_espejo_es_su_propia_inversa(self):
        estado = generar_estado_inicial(random.Random(2))
        self.assertEqual(simulacion.espejo(simulacion.espejo(estado)), estado)

    def test_rojo_decide_una_jugada_valida_para_rojo(self):
        inicial = generar_estado_inicial(random.Random(3))
        estado = reglas.aplicar_movimiento(inicial,
                                           reglas.movimientos_validos(inicial)[0])
        self.assertEqual(estado.turno, constantes.ROJO)
        decision = simulacion.decidir_para(estado, P)
        self.assertIn(decision.movimiento, reglas.movimientos_validos(estado))

    def test_rojo_prefiere_la_moneda_especial_a_su_alcance(self):
        # Rojo en (1, 2) puede saltar a (3, 3) (moneda de 3); verde esta lejos.
        from yoshis_battle.modelo.estado import Estado
        monedas = frozenset({((3, 3), 3), ((7, 0), 1)})
        estado = Estado(pos_verde=(7, 6), pos_rojo=(1, 2), monedas=monedas,
                        turno=constantes.ROJO)
        self.assertEqual(simulacion.decidir_para(estado, P).movimiento, (3, 3))


class TestMaquinaContraMaquina(unittest.TestCase):
    def test_partida_termina_y_reparte_21_puntos(self):
        for nivel_verde, nivel_rojo in [(P, P), (I, P), (P, I)]:
            with self.subTest(verde=nivel_verde, rojo=nivel_rojo):
                r = partida_completa(nivel_verde, nivel_rojo, semilla=4)
                self.assertTrue(r.terminada)
                self.assertEqual(r.puntos_verde + r.puntos_rojo, 21)
                esperado = (constantes.VERDE if r.puntos_verde > r.puntos_rojo
                            else constantes.ROJO if r.puntos_rojo > r.puntos_verde
                            else constantes.EMPATE)
                self.assertEqual(r.ganador, esperado)
                self.assertEqual(r.jugadas[0][0], constantes.VERDE)
                self.assertEqual(r.pases, ())
                self.assertEqual(r.decisiones_verde + r.decisiones_rojo, len(r.jugadas))
                for (a, _), (b, _) in zip(r.jugadas, r.jugadas[1:]):
                    self.assertNotEqual(a, b)

    def test_reproducible_con_la_misma_semilla(self):
        a = partida_completa(I, P, semilla=7)
        b = partida_completa(I, P, semilla=7)
        self.assertEqual(a.jugadas, b.jugadas)
        self.assertEqual((a.puntos_verde, a.puntos_rojo, a.ganador, a.nodos_verde,
                          a.nodos_rojo),
                         (b.puntos_verde, b.puntos_rojo, b.ganador, b.nodos_verde,
                          b.nodos_rojo))

    def test_reproducible_con_la_heuristica_del_proyecto(self):
        a = simulacion.jugar_maquina_vs_maquina(P, semilla=1, max_jugadas=40)
        b = simulacion.jugar_maquina_vs_maquina(P, semilla=1, max_jugadas=40)
        self.assertEqual(a.jugadas, b.jugadas)
        self.assertEqual(len(a.jugadas), len(b.jugadas))

    def test_semillas_distintas_dan_partidas_distintas(self):
        jugadas = {partida_completa(P, semilla=s).jugadas for s in range(4)}
        self.assertGreater(len(jugadas), 1)

    def test_rng_explicito_equivale_a_semilla(self):
        a = partida_completa(P, semilla=9)
        b = simulacion.jugar_maquina_vs_maquina(
            P, rng=random.Random(9), evaluar_verde=evaluar_avance,
            evaluar_rojo=evaluar_avance, max_jugadas=300)
        self.assertEqual(a.jugadas, b.jugadas)

    def test_cada_bando_usa_su_evaluacion(self):
        llamadas = {"verde": 0, "rojo": 0}

        def contar(bando):
            def evaluar(estado):
                llamadas[bando] += 1
                return evaluar_avance(estado)
            return evaluar

        simulacion.jugar_maquina_vs_maquina(
            P, semilla=1, evaluar_verde=contar("verde"), evaluar_rojo=contar("rojo"),
            max_jugadas=300)
        self.assertGreater(llamadas["verde"], 0)
        self.assertGreater(llamadas["rojo"], 0)

    def test_nodos_reflejan_el_nivel_de_cada_bando(self):
        r = partida_completa(I, P, semilla=2)
        self.assertGreater(r.nodos_verde / r.decisiones_verde,
                           r.nodos_rojo / r.decisiones_rojo)

    def test_sin_poda_da_el_mismo_resultado_con_mas_nodos(self):
        con = partida_completa(P, semilla=3)
        sin = partida_completa(P, semilla=3, usar_poda=False)
        self.assertEqual(con.jugadas, sin.jugadas)
        self.assertGreaterEqual(sin.nodos_verde, con.nodos_verde)

    def test_nivel_invalido(self):
        with self.assertRaises(ValueError):
            simulacion.jugar_maquina_vs_maquina("Imposible")
        with self.assertRaises(ValueError):
            simulacion.jugar_maquina_vs_maquina(P, "Imposible")

    def test_tope_de_jugadas_corta_la_partida(self):
        r = simulacion.jugar_maquina_vs_maquina(P, semilla=1, max_jugadas=5)
        self.assertFalse(r.terminada)
        self.assertIsNone(r.ganador)
        self.assertEqual(len(r.jugadas), 5)
        self.assertEqual(simulacion.resumir_lote([r])["sin_terminar"], 1)

    def test_lote_y_resumen(self):
        parametros = dict(nivel_verde=P, evaluar_verde=evaluar_avance,
                          evaluar_rojo=evaluar_avance, max_jugadas=300)
        resultados = simulacion.ejecutar_lote(3, semilla=10, **parametros)
        self.assertEqual([r.semilla for r in resultados], [10, 11, 12])
        resumen = simulacion.resumir_lote(resultados)
        self.assertEqual(resumen["partidas"], 3)
        self.assertEqual(resumen["sin_terminar"], 0)
        self.assertEqual(resumen["victorias_verde"] + resumen["victorias_rojo"]
                         + resumen["empates"], 3)
        self.assertAlmostEqual(resumen["puntos_verde_prom"]
                               + resumen["puntos_rojo_prom"], 21)
        repetido = simulacion.ejecutar_lote(3, semilla=10, **parametros)
        self.assertEqual([r.jugadas for r in resultados],
                         [r.jugadas for r in repetido])

    def test_lote_invalido(self):
        with self.assertRaises(ValueError):
            simulacion.ejecutar_lote(0, nivel_verde=P)
        with self.assertRaises(ValueError):
            simulacion.resumir_lote([])


def correr_main(*argumentos):
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        codigo = main.punto_de_entrada(list(argumentos))
    return codigo, salida.getvalue()


class TestMain(unittest.TestCase):
    def test_sin_interfaz_juega_y_resume(self):
        codigo, texto = correr_main("--sin-interfaz", "--partidas", "2",
                                    "--semilla", "3", "--nivel", "principiante",
                                    "--max-jugadas", "40")
        self.assertEqual(codigo, 0)
        self.assertIn("Resumen: 2 partidas", texto)
        self.assertEqual(texto.count("  partida "), 2)

    def test_sin_interfaz_es_reproducible(self):
        def partidas(texto):
            return [linea for linea in texto.splitlines()
                    if linea.startswith("  partida ")]
        args = ("--sin-interfaz", "--partidas", "2", "--semilla", "5",
                "--nivel-verde", "Intermedio", "--nivel-rojo", "Principiante",
                "--max-jugadas", "40")
        self.assertEqual(partidas(correr_main(*args)[1]), partidas(correr_main(*args)[1]))

    def test_argumentos_invalidos(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                main.punto_de_entrada(["--nivel", "Imposible"])
            self.assertEqual(error.exception.code, 2)
            with self.assertRaises(SystemExit):
                main.punto_de_entrada(["--semilla", "abc"])
            self.assertEqual(main.punto_de_entrada(["--sin-interfaz", "--partidas", "0"]),
                             2)

    def test_nivel_ignora_mayusculas(self):
        args = main.crear_parser().parse_args(["--nivel", "eXpErTo"])
        self.assertEqual(args.nivel, constantes.EXPERTO)

    def test_modo_sin_interfaz_no_importa_pygame(self):
        codigo = ("import sys; sys.path.insert(0, r'%s');"
                  "from yoshis_battle import main;"
                  "main.punto_de_entrada(['--sin-interfaz', '--nivel', 'Principiante',"
                  " '--max-jugadas', '10']);"
                  "sys.exit(1 if 'pygame' in sys.modules else 0)" % (RAIZ / "src"))
        proceso = subprocess.run([sys.executable, "-c", codigo],
                                 capture_output=True, text=True)
        self.assertEqual(proceso.returncode, 0, proceso.stderr)


if __name__ == "__main__":
    unittest.main()
