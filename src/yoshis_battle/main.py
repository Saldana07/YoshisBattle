"""
Archivo:       src/yoshis_battle/main.py
Objetivo:      Punto de entrada del juego: crear la ventana y conectar todas las piezas
               (controlador, ia, juego, modelo y gui), o correr partidas maquina contra
               maquina sin interfaz.
Responsabilidad:
    SI hace:
        - Leer los argumentos de linea de comandos (nivel, semilla, modo sin interfaz).
        - Orquestar el flujo: elegir nivel -> partida -> pantalla final -> de nuevo al
          inicio, hasta que el usuario cierre la aplicacion.
        - Ser el unico archivo que importa de gui/ (composicion), y solo en modo grafico.
        - En modo --sin-interfaz, jugar lotes de partidas maquina contra maquina con
          controlador/simulacion.py e imprimir un resumen.
    NO hace:
        - No implementa reglas, IA ni dibujo: delega todo.
Importa de:    controlador/partida.py, controlador/simulacion.py, gui/pantalla_inicio.py,
               gui/ventana_juego.py, gui/pantalla_final.py.
Lo importan:   ejecutar.py.
Ejecucion:
    Desde la raiz del repositorio:   python ejecutar.py [opciones]
    Desde la carpeta src/:           python -m yoshis_battle.main [opciones]
    Con interfaz:
        --nivel {Principiante,Intermedio,Experto}   se salta la pantalla de inicio
                                                    solo en la primera partida
        --semilla N                                 tableros repetibles
    Sin interfaz (maquina contra maquina):
        --sin-interfaz
        --nivel-verde NIVEL  --nivel-rojo NIVEL     (por defecto, el de --nivel)
        --nivel NIVEL        nivel de ambos bandos si no se dan los anteriores
        --partidas N         numero de partidas (la i usa la semilla + i)
        --semilla N          semilla inicial (por defecto 0)
        --sin-poda           desactiva alfa-beta
        --max-jugadas N      tope de jugadas por partida (por defecto 1000)
Contrato:
    - punto_de_entrada(argv=None) -> int: 0 si todo bien, 1 si falta pygame-ce o hay
      piezas sin implementar. Argumentos invalidos terminan con codigo 2 (argparse).
"""
from __future__ import annotations

import argparse
import random
import sys

from . import constantes

NIVEL_POR_DEFECTO_SIN_INTERFAZ = constantes.PRINCIPIANTE


def _nivel(texto: str) -> str:
    """Convierte 'experto' / 'EXPERTO' / 'Experto' en el nombre oficial del nivel."""
    for nivel in constantes.PROFUNDIDAD_POR_NIVEL:
        if nivel.lower() == texto.strip().lower():
            return nivel
    opciones = ", ".join(constantes.PROFUNDIDAD_POR_NIVEL)
    raise argparse.ArgumentTypeError(f"nivel desconocido: {texto!r} (opciones: {opciones})")


def crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yoshis_battle",
        description="Yoshi's Battle: Yoshi verde (maquina, minimax con alfa-beta) "
                    "contra Yoshi rojo (humano).")
    parser.add_argument("--nivel", type=_nivel, default=None,
                        help="Principiante (2), Intermedio (4) o Experto (6). Con "
                             "interfaz, salta la pantalla de inicio en la primera "
                             "partida.")
    parser.add_argument("--semilla", type=int, default=None,
                        help="semilla aleatoria para repetir tableros")
    parser.add_argument("--sin-interfaz", action="store_true",
                        help="juega partidas maquina contra maquina sin ventana")
    parser.add_argument("--nivel-verde", type=_nivel, default=None,
                        help="nivel del Yoshi verde (solo --sin-interfaz)")
    parser.add_argument("--nivel-rojo", type=_nivel, default=None,
                        help="nivel del Yoshi rojo (solo --sin-interfaz)")
    parser.add_argument("--partidas", type=int, default=1,
                        help="cantidad de partidas (solo --sin-interfaz)")
    parser.add_argument("--sin-poda", action="store_true",
                        help="desactiva la poda alfa-beta (solo --sin-interfaz)")
    parser.add_argument("--max-jugadas", type=int, default=1000,
                        help="tope de jugadas por partida; si se alcanza, la partida "
                             "queda 'sin terminar' (solo --sin-interfaz)")
    return parser


def _ejecutar_sin_interfaz(args) -> int:
    from .controlador import simulacion

    if args.partidas < 1:
        print("--partidas debe ser al menos 1.", file=sys.stderr)
        return 2
    base = args.nivel or NIVEL_POR_DEFECTO_SIN_INTERFAZ
    nivel_verde = args.nivel_verde or base
    nivel_rojo = args.nivel_rojo or base
    semilla = 0 if args.semilla is None else args.semilla

    print(f"Maquina contra maquina: verde={nivel_verde} "
          f"(prof. {constantes.PROFUNDIDAD_POR_NIVEL[nivel_verde]}) vs "
          f"rojo={nivel_rojo} (prof. {constantes.PROFUNDIDAD_POR_NIVEL[nivel_rojo]}), "
          f"poda={'no' if args.sin_poda else 'si'}, semilla inicial={semilla}")
    resultados = simulacion.ejecutar_lote(
        args.partidas, semilla, nivel_verde=nivel_verde, nivel_rojo=nivel_rojo,
        usar_poda=not args.sin_poda, max_jugadas=args.max_jugadas)
    for numero, r in enumerate(resultados):
        print(f"  partida {numero + 1} (semilla {semilla + numero}): "
              f"verde {r.puntos_verde} - rojo {r.puntos_rojo} -> "
              f"{r.ganador if r.terminada else 'sin terminar (tope de jugadas)'}")
    resumen = simulacion.resumir_lote(resultados)
    print(f"Resumen: {resumen['partidas']} partidas | "
          f"verde {resumen['victorias_verde']} | rojo {resumen['victorias_rojo']} | "
          f"empates {resumen['empates']} | sin terminar {resumen['sin_terminar']}")
    print(f"  puntos promedio: verde {resumen['puntos_verde_prom']:.2f}, "
          f"rojo {resumen['puntos_rojo_prom']:.2f}")
    print(f"  nodos por decision: verde {resumen['nodos_por_decision_verde']:.0f}, "
          f"rojo {resumen['nodos_por_decision_rojo']:.0f}")
    print(f"  ms por decision: verde {resumen['ms_por_decision_verde']:.1f}, "
          f"rojo {resumen['ms_por_decision_rojo']:.1f}")
    return 0


def punto_de_entrada(argv: list[str] | None = None) -> int:
    """Corre el juego completo. Retorna el codigo de salida del proceso."""
    args = crear_parser().parse_args(argv)

    if args.sin_interfaz:
        return _ejecutar_sin_interfaz(args)

    try:
        import pygame
    except ImportError:
        print(
            "No se encontro pygame-ce. Activa el entorno virtual e instala las "
            "dependencias con: pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    from .controlador.partida import Partida
    from .gui.pantalla_final import mostrar_resultado
    from .gui.pantalla_inicio import crear_ventana, elegir_nivel
    from .gui.ventana_juego import SALIR, TERMINADA, jugar_partida

    rng = random.Random(args.semilla) if args.semilla is not None else None
    nivel_forzado = args.nivel

    try:
        pantalla = crear_ventana()
        while True:
            if nivel_forzado is not None:
                nivel, nivel_forzado = nivel_forzado, None
            else:
                nivel = elegir_nivel(pantalla)
            if nivel is None:
                return 0
            partida = Partida(nivel, rng)
            resultado = jugar_partida(pantalla, partida)
            if resultado == SALIR:
                return 0
            if resultado == TERMINADA:
                estado = partida.estado
                if not mostrar_resultado(pantalla, partida.ganador(),
                                         estado.puntos_verde, estado.puntos_rojo):
                    return 0
    except NotImplementedError as pendiente:
        print(f"Esqueleto: todavia falta implementar -> {pendiente}", file=sys.stderr)
        return 1
    finally:
        pygame.quit()


if __name__ == "__main__":
    sys.exit(punto_de_entrada())
