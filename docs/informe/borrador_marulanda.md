# Borrador del informe: secciones de Sebastián Marulanda

> Borrador basado en el código de la rama `feature/controlador`. Los números salen de
> ejecuciones reales (suite de pruebas y experimentos de diagnóstico). Lo marcado como
> **[ACTUALIZAR]** depende de arreglar el bucle descrito en `diagnostico_bucle.md`.

## 1. Introducción

Yoshi's Battle es un juego por turnos de dos jugadores sobre un tablero de 8 × 8. Cada
jugador controla un Yoshi que se mueve como el caballo del ajedrez. En las cuatro casillas
centrales hay monedas especiales de 3 puntos y en otras nueve casillas aleatorias hay
monedas normales de 1 punto, es decir, 21 puntos en total. Los Yoshis comienzan en casillas
aleatorias sin moneda y nunca pueden ocupar la misma casilla. La partida termina cuando no
quedan monedas y gana quien tenga más puntos. Siempre empieza la máquina, que juega con el
Yoshi verde; el humano lleva el rojo.

El objetivo del proyecto es que la máquina decida sus jugadas con un árbol **minimax de
decisiones imperfectas** con **poda alfa-beta**. La búsqueda se corta a una profundidad que
depende del nivel (Principiante 2, Intermedio 4, Experto 6), y en las hojas se evalúa el
tablero con una función de utilidad heurística. La profundidad cuenta jugadas individuales
(*plies*): profundidad 2 es una jugada de la máquina y la respuesta del humano. Esto
coincide con las diapositivas, donde cada nivel del árbol alterna J1 y J2.

Este documento cubre la parte del controlador de la partida, el modo máquina contra máquina,
la arquitectura y las pruebas. La función heurística y la medición de minimax las explican
sus autores en otras secciones.

## 2. Arquitectura

### 2.1 Capas y módulos

Cada capa solo depende de las anteriores (`constantes ← modelo ← juego ← ia ← controlador ←
gui ← main`). La lógica y la IA no dependen de pygame, por eso se prueban sin ventana.

```mermaid
flowchart TD
    C[constantes.py] --> E[modelo/estado.py<br/>Estado inmutable]
    C --> M[modelo/movimiento.py<br/>salto de caballo]
    E --> R[juego/reglas.py<br/>jugadas, fin, ganador]
    M --> R
    E --> G[juego/generador.py<br/>estado inicial aleatorio]
    R --> H[ia/heuristica.py<br/>evaluar]
    R --> MM[ia/minimax.py<br/>decidir, alfa-beta]
    H --> MM
    MM --> P[controlador/partida.py<br/>Partida]
    R --> P
    G --> P
    P --> S[controlador/simulacion.py<br/>maquina vs maquina]
    P --> GUI[gui/ventana_juego.py<br/>+ pantallas]
    GUI --> MAIN[main.py<br/>argparse]
    S --> MAIN
```

| Módulo | Responsabilidad | Autor |
|---|---|---|
| `constantes.py` | Tablero, monedas, jugadores, niveles y profundidades | Equipo |
| `modelo/` | `Estado` (inmutable) y salto de caballo | Sofía |
| `juego/reglas.py` | Movimientos válidos, aplicar jugada, fin y ganador | Sofía |
| `juego/generador.py` | Tablero inicial aleatorio y repetible | Héctor Daniel |
| `ia/minimax.py` | Minimax con corte de profundidad, alfa-beta y conteo | Sebastián Saldaña |
| `ia/heuristica.py` | Función de utilidad | Sara |
| `gui/` | Interfaz con pygame-ce | Héctor Daniel y Sofía |
| `controlador/partida.py`, `controlador/simulacion.py`, `main.py` | Flujo de la partida, modo sin interfaz, argumentos | Sebastián Marulanda |

### 2.2 Representación del estado

`Estado` es un dataclass congelado: `pos_verde`, `pos_rojo` (tuplas `(fila, columna)`),
`monedas` (`frozenset` de pares `(casilla, valor)`), `puntos_verde`, `puntos_rojo` y
`turno`. Aplicar una jugada produce un `Estado` nuevo, así minimax explora ramas sin deshacer
cambios y la GUI y las pruebas pueden guardar estados sin riesgo de que cambien.

### 2.3 El controlador (`Partida`)

`Partida` conecta las reglas, la IA y la interfaz sin dibujar nada:

- `Partida(nivel, rng=None, estado=None)` genera el estado inicial con
  `generar_estado_inicial(rng)`. El turno inicial es siempre el de la máquina.
- `jugar_maquina()` pide la jugada a `minimax.decidir_por_nivel` y guarda la `Decision`
  (nodos, tiempo) en `ultima_decision` para que la interfaz la muestre.
- `jugar_humano(destino)` rechaza con `ValueError` cualquier jugada fuera de turno o no
  válida, sin cambiar el estado.
- `aplicar(destino)` aplica la jugada del jugador de turno. Lo usan los dos anteriores y
  el modo máquina contra máquina. Registra cada jugada en `historial`.
- `terminada()`, `ganador()` y `puntos()` leen el resultado de `juego/reglas.py`.

**Yoshi sin movimientos.** Tras cada jugada, `Partida` comprueba si el jugador que sigue
puede moverse. Si no puede, **pierde el turno**, y queda registrado en `pases`. Es el mismo
criterio que usa minimax en su búsqueda. Si ninguno de los dos pudiera moverse, la partida
se da por terminada y gana quien tenga más puntos. Con las reglas actuales esto no ocurre en
un tablero de 8 × 8: un caballo siempre tiene al menos dos saltos y el rival solo bloquea
uno. Por eso es una defensa que se probó simulando el bloqueo y no un caso del juego real.

```mermaid
flowchart TD
    A([Inicio: Partida nivel, rng]) --> B[generar_estado_inicial]
    B --> C{terminada?}
    C -- si --> Z([ganador y puntos])
    C -- no --> D{turno de la maquina?}
    D -- si --> E[minimax.decidir_por_nivel]
    E --> F[aplicar jugada]
    D -- no --> G[humano elige una casilla resaltada]
    G --> H{jugada valida?}
    H -- no --> G
    H -- si --> F
    F --> I[reglas.aplicar_movimiento]
    I --> J{al que sigue le quedan jugadas?}
    J -- no --> K[pasa el turno y se registra en pases]
    J -- si --> C
    K --> C
```

### 2.4 Conexión con la interfaz

`gui/ventana_juego.jugar_partida(pantalla, partida)` solo usa `terminada()`,
`turno_de_maquina()`, `movimientos_humano()`, `jugar_humano()`, `jugar_maquina()`, `estado`,
`nivel` y `ultima_decision`. Esa separación permite probar toda la lógica sin ventana.

### 2.5 Modo máquina contra máquina (`controlador/simulacion.py`)

Minimax y la heurística siempre miran desde el Yoshi verde (MAX). Para que el rojo también
pueda decidir con la IA sin modificar esos módulos, `espejo(estado)` intercambia posiciones,
puntos y turno. Las casillas destino son las mismas en el estado original y en el espejado.

`jugar_maquina_vs_maquina(nivel_verde, nivel_rojo=None, semilla=None, evaluar_verde=None,
evaluar_rojo=None, usar_poda=True, rng=None, max_jugadas=1000)` permite nivel y función de
evaluación por bando. Devuelve un `ResultadoPartida` con ganador, puntos, historial de
jugadas, pases, nodos y tiempo por bando. `ejecutar_lote` juega varias partidas con semillas
consecutivas y `resumir_lote` agrega victorias, empates, puntos y nodos y milisegundos por
decisión. La misma semilla y los mismos parámetros dan siempre la misma partida.

`max_jugadas` evita un bucle infinito. Si se alcanza, la partida se corta con
`terminada=False` y `ganador=None`, y el resumen la cuenta como `sin_terminar`. Se dejó solo
en la simulación para no cambiar las reglas del enunciado.

### 2.6 Línea de comandos (`main.py`)

```
python ejecutar.py [--nivel NIVEL] [--semilla N]
python ejecutar.py --sin-interfaz [--nivel-verde NIVEL] [--nivel-rojo NIVEL]
                   [--partidas N] [--semilla N] [--sin-poda] [--max-jugadas N]
```

Con interfaz, `--nivel` se salta la pantalla de inicio solo en la primera partida y
`--semilla` hace repetibles los tableros. En modo `--sin-interfaz` no se importa pygame.

## 3. Pruebas

Se usa `unittest`. Comando: `.venv\Scripts\python.exe -m unittest discover -s tests -v`.

**Resultado de la última ejecución: 103 pruebas, OK, 5 omitidas, unos 24 s.** Las 5 omitidas
son las de `tests/test_heuristica.py`, que siguen marcadas `@skip("PENDIENTE")` y no
dependen de este módulo.

### 3.1 Pruebas del controlador (`tests/test_partida.py`, 12)

| Prueba | Qué comprueba |
|---|---|
| `test_empieza_la_maquina` | En 20 semillas el turno inicial es del verde, sin puntos y sin jugadas humanas |
| `test_turnos_alternados` | Las jugadas se alternan máquina y humano |
| `test_partida_completa_reparte_21_puntos` | 8 semillas Principiante, 3 Intermedio y 1 Experto: la partida termina, los puntos suman 21 y el ganador coincide con los puntos |
| `test_jugada_humana_invalida` | Casilla inválida lanza `ValueError` y no cambia el estado |
| `test_jugar_fuera_de_turno_o_terminada` | Turno equivocado o partida terminada lanzan `ValueError` |
| `test_nivel_invalido`, `test_ultima_decision_se_guarda` | Validación del nivel y guardado de la `Decision` |
| `test_misma_semilla_misma_partida` | Reproducibilidad con semilla |
| `test_semillas_distintas_dan_tableros_distintos` | Variedad de tableros |
| `TestYoshiBloqueado` (3) | Pase de turno al empezar y a mitad de partida, registrado en `pases`, y fin si nadie puede moverse. Se simula el bloqueo sustituyendo `reglas.movimientos_validos` |

En cada jugada de las partidas completas se verifica además que los Yoshis estén en casillas
distintas, que las monedas no se repitan ni coincidan con un Yoshi, que los puntos no bajen
y que `monedas + puntos = 21`.

### 3.2 Pruebas de máquina contra máquina y `main` (`tests/test_simulacion.py`, 21)

- **Espejo (4):** intercambia bandos, es su propia inversa, rojo decide una jugada válida y
  toma la moneda especial a su alcance.
- **Máquina contra máquina (12):** termina y suma 21 con tres combinaciones de niveles,
  reproducibilidad con la misma semilla, semillas distintas dan partidas distintas, `rng`
  explícito equivale a semilla, cada bando usa su propia evaluación, el bando de más
  profundidad expande más nodos, sin poda se obtiene la misma partida con más o igual
  número de nodos, niveles inválidos, tope de jugadas, lote y resumen.
- **`main` (5):** modo sin interfaz y su resumen, reproducibilidad por semilla, argumentos
  inválidos (código 2), niveles sin distinguir mayúsculas y que el modo sin interfaz no
  importa pygame (se verifica en un proceso aparte).

### 3.3 Hallazgo: partidas que no terminan

Al probar partidas completas apareció un problema que no es del controlador. Con la
heurística actual, la máquina puede repetir posiciones sin ir por las últimas monedas, y la
partida no termina. Medido con `max_jugadas=300`, Principiante, semillas 10 a 19:

| Evaluación | Máquina contra máquina que terminan | Contra humano aleatorio (semillas 0 a 9) |
|---|---|---|
| Actual (pesos 30, 8, 2) | 2 de 10 | 9 de 10 |
| Peso de movilidad 0,25 | 9 de 10 | 10 de 10 |
| Peso de movilidad 0 | 10 de 10 | 10 de 10 |

El diagnóstico detallado está en `diagnostico_bucle.md`. Por ese motivo las pruebas de
partida completa de máquina contra máquina usan una evaluación de apoyo definida en el
propio test (`evaluar_avance`, premia acercarse a las monedas), y las demás ponen un tope de
jugadas. Las pruebas contra humano usan un humano que toma una moneda si la tiene a un salto.

### 3.4 Rendimiento observado

En una partida Experto (semilla 0, humano aleatorio) la máquina expandió entre 215 y 2.657
nodos por jugada y tardó entre 0,03 y 1,23 s por jugada. Es una sola partida y no una
medición sistemática; la medición completa corresponde a `medir_minimax.py`.

## 4. Conclusiones (borrador)

- El controlador cumple las reglas del enunciado: la máquina empieza con el Yoshi verde, los
  turnos se alternan, se rechazan las jugadas inválidas, el puntaje siempre es consultable
  y al final se determina el ganador. En las partidas probadas los puntos suman siempre 21.
- Separar el controlador de la interfaz permitió probar partidas completas y el modo máquina
  contra máquina sin ventana, con resultados repetibles por semilla.
- El espejo del estado permitió usar la misma IA para los dos bandos sin tocar minimax ni la
  heurística.
- **[ACTUALIZAR cuando se arregle el bucle]:** con la heurística actual muchas partidas no
  terminan (2 de 10 en máquina contra máquina). Al corregir los pesos, repetir la tabla de
  la sección 3.3 y escribir aquí el resultado, la tasa de victorias por nivel y el efecto de
  la profundidad.
- **[ACTUALIZAR]:** conclusión sobre el efecto de la profundidad (2, 4 y 6) en la calidad de
  juego y el tiempo, con los datos del experimento de Sara.
- Limitación: el enunciado no dice qué hacer si el humano nunca toma la última moneda. No se
  añadió ninguna regla; queda como consulta pendiente con el profesor.
