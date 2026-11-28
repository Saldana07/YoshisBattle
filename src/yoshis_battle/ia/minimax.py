"""
Archivo:       src/yoshis_battle/ia/minimax.py
Objetivo:      Elegir la jugada de la maquina con un arbol minimax de decisiones
               imperfectas: se expande hasta la profundidad limite del nivel y alli se
               evalua con la heuristica.
Responsabilidad:
    SI hace:
        - Recorrer el arbol de juego alternando MAX (verde, maquina) y MIN (rojo, humano)
          hasta la profundidad limite o hasta un estado terminal.
        - Usar ia/heuristica.evaluar en las hojas (o la funcion de evaluacion que se le
          pase, util para pruebas y experimentos).
        - Aplicar poda alfa-beta para que el nivel experto (profundidad 6) responda
          en un tiempo razonable. Se puede apagar para comparar en el informe.
        - Ordenar las jugadas antes de expandirlas (primero las que toman moneda, de
          mayor valor) para que la poda corte antes.
        - Retornar, ademas de la jugada, datos para el informe: valor, nodos
          expandidos, hojas evaluadas y tiempo.
    NO hace:
        - No conoce la interfaz ni el flujo de la partida.
        - No define la heuristica.
Importa de:    constantes, modelo/estado.py, juego/reglas.py, ia/heuristica.py.
Lo importan:   controlador/partida.py, tests/test_minimax.py.
Contrato:
    - Decision: objeto con movimiento, valor, nodos_expandidos, segundos,
      hojas_evaluadas y profundidad.
    - decidir(estado, profundidad, evaluar=None, usar_poda=True) -> Decision
          El turno debe ser de la maquina (verde) y la partida no debe haber
          terminado. Si no se pasa `evaluar`, se usa heuristica.evaluar.
          Con y sin poda el valor y la jugada son los mismos; con poda se expanden
          menos nodos.
    - decidir_por_nivel(estado, nivel, evaluar=None, usar_poda=True) -> Decision
          Busca la profundidad del nivel en constantes.PROFUNDIDAD_POR_NIVEL
          (Principiante = 2, Intermedio = 4, Experto = 6) y llama a decidir. Lanza
          ValueError si el nivel no existe.
Definiciones usadas en el conteo:
    - Nodo expandido: estado del que se generan sus hijos (incluye la raiz).
    - Hoja evaluada: estado donde se corta la busqueda (profundidad 0 o terminal) y
      se llama a la funcion de evaluacion.
    - La profundidad cuenta jugadas individuales: profundidad 2 = una jugada de la
      maquina y la respuesta del humano.
Yoshi sin movimientos:
    - Con las reglas actuales no deberia pasar (un caballo siempre tiene al menos dos
      saltos y el rival solo bloquea uno), pero la busqueda lo soporta: si el jugador
      de turno no tiene jugadas, pierde el turno y la busqueda sigue con el rival,
      gastando un nivel de profundidad. Es el mismo criterio del controlador.
    - Si la maquina no tiene jugadas en la raiz, decidir lanza ValueError.
Desempate:
    - Entre jugadas con el mismo valor gana la primera en el orden de exploracion:
      primero las que toman moneda especial, luego normal, luego sin moneda y, entre
      iguales, el orden de juego/reglas.movimientos_validos.
"""
import time

from .. import constantes
from ..juego import reglas
from ..modelo.estado import Estado
from . import heuristica

INFINITO = float("inf")


class Decision:
    """Resultado de una busqueda: la jugada elegida y los datos para el informe."""

    def __init__(self, movimiento, valor, nodos_expandidos, segundos,
                 hojas_evaluadas=0, profundidad=0):
        self.movimiento = movimiento
        self.valor = valor
        self.nodos_expandidos = nodos_expandidos
        self.segundos = segundos
        self.hojas_evaluadas = hojas_evaluadas
        self.profundidad = profundidad


class Contador:
    """Cuenta los nodos expandidos y las hojas evaluadas de una busqueda."""

    def __init__(self):
        self.expandidos = 0
        self.hojas = 0


def decidir(estado, profundidad, evaluar=None, usar_poda=True):
    """Mejor jugada para la maquina con minimax (y alfa-beta) hasta `profundidad`."""
    if estado.turno != constantes.VERDE:
        raise ValueError("decidir solo se usa en el turno de la maquina (verde).")
    if reglas.es_terminal(estado):
        raise ValueError("La partida ya termino: no hay jugada que decidir.")
    if profundidad < 1:
        raise ValueError("La profundidad debe ser al menos 1.")
    if evaluar is None:
        evaluar = heuristica.evaluar

    contador = Contador()
    inicio = time.perf_counter()

    jugadas = ordenar_jugadas(estado)
    if len(jugadas) == 0:
        raise ValueError("La maquina no tiene jugadas validas: el turno debe pasar.")

    # La raiz es un nodo MAX: la maquina elige la jugada de mayor valor.
    contador.expandidos += 1
    mejor_movimiento = None
    mejor_valor = -INFINITO
    alfa = -INFINITO
    beta = INFINITO
    for destino in jugadas:
        hijo = reglas.aplicar_movimiento(estado, destino)
        valor = valor_minimax(hijo, profundidad - 1, alfa, beta, evaluar, contador,
                              usar_poda)
        if valor > mejor_valor:
            mejor_valor = valor
            mejor_movimiento = destino
        if usar_poda and mejor_valor > alfa:
            alfa = mejor_valor

    segundos = time.perf_counter() - inicio
    return Decision(mejor_movimiento, mejor_valor, contador.expandidos, segundos,
                    contador.hojas, profundidad)


def decidir_por_nivel(estado, nivel, evaluar=None, usar_poda=True):
    """Como `decidir`, usando la profundidad del nivel elegido por el usuario."""
    if nivel not in constantes.PROFUNDIDAD_POR_NIVEL:
        raise ValueError("Nivel desconocido: " + str(nivel))
    profundidad = constantes.PROFUNDIDAD_POR_NIVEL[nivel]
    return decidir(estado, profundidad, evaluar, usar_poda)


def valor_minimax(estado, profundidad, alfa, beta, evaluar, contador, usar_poda):
    """Valor minimax de `estado` mirando `profundidad` jugadas hacia adelante.

    alfa: el mejor valor que MAX (verde) ya tiene asegurado en el camino hasta aqui.
    beta: el mejor valor que MIN (rojo) ya tiene asegurado en el camino hasta aqui.
    Si alfa >= beta, ninguno de los dos dejaria llegar el juego a este nodo, asi que
    las jugadas que faltan no cambian la decision y se podan.
    """
    # Corte: se llego al limite de profundidad o ya no quedan monedas.
    if profundidad == 0 or reglas.es_terminal(estado):
        contador.hojas += 1
        return evaluar(estado)

    contador.expandidos += 1
    jugadas = ordenar_jugadas(estado)

    if len(jugadas) == 0:
        # El jugador de turno no puede moverse: pierde el turno y juega el rival.
        sin_mover = Estado(estado.pos_verde, estado.pos_rojo, estado.monedas,
                           estado.puntos_verde, estado.puntos_rojo,
                           Estado.rival(estado.turno))
        return valor_minimax(sin_mover, profundidad - 1, alfa, beta, evaluar,
                             contador, usar_poda)

    if estado.turno == constantes.VERDE:
        # Nodo MAX: la maquina busca el valor mas alto.
        mejor = -INFINITO
        for destino in jugadas:
            hijo = reglas.aplicar_movimiento(estado, destino)
            valor = valor_minimax(hijo, profundidad - 1, alfa, beta, evaluar, contador,
                                  usar_poda)
            if valor > mejor:
                mejor = valor
            if mejor > alfa:
                alfa = mejor
            if usar_poda and alfa >= beta:
                break
        return mejor

    # Nodo MIN: el humano busca el valor mas bajo.
    mejor = INFINITO
    for destino in jugadas:
        hijo = reglas.aplicar_movimiento(estado, destino)
        valor = valor_minimax(hijo, profundidad - 1, alfa, beta, evaluar, contador,
                              usar_poda)
        if valor < mejor:
            mejor = valor
        if mejor < beta:
            beta = mejor
        if usar_poda and alfa >= beta:
            break
    return mejor


def ordenar_jugadas(estado):
    """Jugadas validas del jugador de turno, primero las que toman moneda.

    Primero van las que caen en una moneda especial, despues las que caen en una
    normal y al final las que no toman moneda. Dentro de cada grupo se conserva el
    orden de reglas.movimientos_validos.
    """
    con_especial = []
    con_normal = []
    sin_moneda = []
    for destino in reglas.movimientos_validos(estado):
        valor = estado.valor_moneda_en(destino)
        if valor == constantes.VALOR_MONEDA_ESPECIAL:
            con_especial.append(destino)
        elif valor == constantes.VALOR_MONEDA_NORMAL:
            con_normal.append(destino)
        else:
            sin_moneda.append(destino)
    return con_especial + con_normal + sin_moneda