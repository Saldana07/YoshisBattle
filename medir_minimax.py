"""
Medicion de minimax por nivel: nodos expandidos, hojas evaluadas y tiempo por jugada.
Los resultados son para la seccion de minimax del informe.

    python medir_minimax.py

En cada partida la maquina juega con minimax en el nivel indicado y el humano se
simula con jugadas al azar (con semilla, para que se pueda repetir). Se mide cada
jugada de la maquina desde el inicio hasta el final de la partida.

Para cambiar el experimento, edita las variables PARTIDAS, SEMILLA y MEDIR_SIN_PODA.

Si ia/heuristica.py todavia no esta implementada, se usa una evaluacion provisional
(diferencia de puntos) y se avisa en la salida. Las cifras del informe deben salir
con la heuristica final.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from yoshis_battle import constantes  # noqa: E402
from yoshis_battle.ia import heuristica, minimax  # noqa: E402
from yoshis_battle.juego import reglas  # noqa: E402
from yoshis_battle.juego.generador import generar_estado_inicial  # noqa: E402

PARTIDAS = 10          # partidas por nivel
SEMILLA = 2026         # misma semilla = mismas partidas
MEDIR_SIN_PODA = True  # tambien medir sin poda alfa-beta (mas lento en experto)


def diferencia_de_puntos(estado):
    """Evaluacion provisional: puntos de la maquina menos puntos del humano."""
    return estado.puntos_verde - estado.puntos_rojo


def elegir_evaluacion():
    """Usa heuristica.evaluar si ya esta lista; si no, la evaluacion provisional."""
    prueba = generar_estado_inicial(random.Random(0))
    try:
        heuristica.evaluar(prueba)
        return heuristica.evaluar, "heuristica.evaluar"
    except NotImplementedError:
        return diferencia_de_puntos, "PROVISIONAL (diferencia de puntos)"


def jugar_partida(nivel, rng, evaluar, usar_poda):
    """Juega una partida completa y retorna la lista de decisiones de la maquina."""
    estado = generar_estado_inicial(rng)
    decisiones = []
    while not reglas.es_terminal(estado):
        if estado.turno == constantes.VERDE:
            decision = minimax.decidir_por_nivel(estado, nivel, evaluar, usar_poda)
            decisiones.append(decision)
            estado = reglas.aplicar_movimiento(estado, decision.movimiento)
        else:
            jugadas = reglas.movimientos_validos(estado)
            estado = reglas.aplicar_movimiento(estado, rng.choice(jugadas))
    return decisiones


def promedio(numeros):
    return sum(numeros) / len(numeros)


def imprimir_fila(nivel, profundidad, usar_poda, decisiones):
    nodos = []
    hojas = []
    milisegundos = []
    for decision in decisiones:
        nodos.append(decision.nodos_expandidos)
        hojas.append(decision.hojas_evaluadas)
        milisegundos.append(decision.segundos * 1000)

    if usar_poda:
        poda = "si"
    else:
        poda = "no"

    print("| " + nivel
          + " | " + str(profundidad)
          + " | " + poda
          + " | " + str(len(decisiones))
          + " | " + str(round(promedio(nodos)))
          + " | " + str(max(nodos))
          + " | " + str(round(promedio(hojas)))
          + " | " + str(round(promedio(milisegundos), 1))
          + " | " + str(round(max(milisegundos), 1)) + " |")


def main():
    evaluar, nombre = elegir_evaluacion()
    print("Evaluacion: " + nombre)
    print("Partidas por nivel: " + str(PARTIDAS) + " (semilla " + str(SEMILLA)
          + "); humano simulado con jugadas al azar.")
    print()
    print("| Nivel | Profundidad | Poda | Jugadas medidas | Nodos expandidos (prom.) "
          "| Nodos (max.) | Hojas evaluadas (prom.) | Tiempo prom. (ms) "
          "| Tiempo max. (ms) |")
    print("|---|---|---|---|---|---|---|---|---|")

    if MEDIR_SIN_PODA:
        modos = [True, False]
    else:
        modos = [True]

    for nivel in constantes.PROFUNDIDAD_POR_NIVEL:
        profundidad = constantes.PROFUNDIDAD_POR_NIVEL[nivel]
        for usar_poda in modos:
            rng = random.Random(SEMILLA)
            decisiones = []
            for _ in range(PARTIDAS):
                decisiones = decisiones + jugar_partida(nivel, rng, evaluar, usar_poda)
            imprimir_fila(nivel, profundidad, usar_poda, decisiones)


if __name__ == "__main__":
    main()