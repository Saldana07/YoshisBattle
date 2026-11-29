# Yoshi's Battle

Juego por turnos de dos jugadores en el que la computadora decide sus jugadas con un
árbol **minimax de decisiones imperfectas** y poda alfa-beta. Proyecto académico del
curso de Inteligencia Artificial de la Universidad del Valle.

> Estado: en desarrollo.

## El juego

- Tablero de 8 x 8. Cada jugador controla un Yoshi que se mueve como el **caballo del
  ajedrez**.
- En las cuatro casillas del centro hay **monedas especiales** que valen **3 puntos**.
- En otras casillas al azar hay **9 monedas normales** que valen **1 punto**.
- La posición inicial de los Yoshis también es aleatoria. Nunca coincide con una moneda,
  y los dos Yoshis nunca pueden estar en la misma casilla.
- La computadora (Yoshi verde) siempre hace la primera jugada. El jugador humano lleva
  el Yoshi rojo.
- La partida termina cuando no quedan monedas y gana quien tenga más puntos.

## Niveles de dificultad

| Nivel        | Profundidad del árbol minimax | Qué anticipa la computadora |
|--------------|-------------------------------|-----------------------------|
| Principiante | 2                             | Su jugada y la respuesta del humano |
| Intermedio   | 4                             | Dos jugadas propias y dos del humano |
| Experto      | 6                             | Tres jugadas propias y tres del humano |

La búsqueda se corta en la profundidad del nivel y ahí evalúa el tablero con una función
de utilidad heurística. Para responder rápido, usa **poda alfa-beta** y explora primero
las jugadas que toman moneda. La poda no cambia la jugada elegida; solo evita revisar
ramas que no pueden influir en la decisión.

## Requisitos

- Python 3.10 o superior
- [pygame-ce](https://pyga.me/) 2.5 o superior

## Instalación

Desde la raíz del repositorio, crea un entorno virtual e instala las dependencias.

Windows (PowerShell):

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux / macOS:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Si PowerShell no permite activar el entorno, ejecuta una vez
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. No instales `pygame` y `pygame-ce`
en el mismo entorno, porque entran en conflicto.

## Ejecución

```
python ejecutar.py
```

También se puede ejecutar desde la carpeta `src/` con `python -m yoshis_battle.main`.

Demo de la interfaz (tablero, Yoshis, monedas y marcador):

```
python demo_interfaz.py
```

## Medir el rendimiento de minimax

```
python medir_minimax.py
```

El script juega varias partidas completas por nivel: la computadora usa minimax y el
humano se simula con jugadas al azar, con una semilla fija para que el resultado se pueda
repetir. Al final imprime una tabla con los nodos expandidos, las hojas evaluadas y el
tiempo por jugada, con y sin poda alfa-beta. Para cambiar el número de partidas, la
semilla o si se mide sin poda, edita las variables al inicio del archivo.

## Pruebas

```
python -m unittest discover -s tests -v
```

## Estructura del proyecto

```
YoshisBattle/
├── ejecutar.py                 Lanzador del juego
├── demo_interfaz.py            Demo de la interfaz
├── medir_minimax.py            Medición de nodos y tiempos de minimax
├── requirements.txt
├── docs/
│   └── Proyecto2.pdf           Enunciado
├── assets/                     Sprites y sonidos
├── src/yoshis_battle/
│   ├── main.py                 Punto de entrada
│   ├── constantes.py           Tablero, monedas, jugadores y niveles
│   ├── modelo/                 Estado del juego y salto de caballo
│   ├── juego/                  Tablero inicial aleatorio y reglas
│   ├── ia/                     Minimax con poda alfa-beta y heurística
│   ├── controlador/            Turnos y fin de la partida
│   └── gui/                    Interfaz gráfica con pygame-ce
└── tests/                      Pruebas unitarias
```

## Arquitectura

Cada capa solo depende de las anteriores:

```
constantes <- modelo <- juego <- ia <- controlador <- gui <- main
```

La lógica del juego y la inteligencia artificial no dependen de pygame, así que se
pueden probar sin abrir la interfaz.

## Licencia

Distribuido bajo la licencia MIT. Ver [LICENSE](LICENSE).

Proyecto educativo sin fines de lucro. Yoshi es una marca de Nintendo; este proyecto no
está afiliado ni respaldado por Nintendo.