# Diagnóstico: la máquina repite jugadas y la partida no termina

Para pasar a Sara (`ia/heuristica.py`) y a Sebastián Saldaña (`ia/minimax.py`).
No se modificó ningún archivo de ellos; todo se midió con scripts aparte.

## Casos reproducidos

1. **Principiante, semilla 6, humano aleatorio.** Tras 300 jugadas queda una sola moneda en
   `(0, 0)` y el verde alterna `(3,3)` ↔ `(2,5)` indefinidamente.
2. **Máquina contra máquina, Principiante, semilla 10.** Quedan monedas en `(0,0)` y `(7,7)`
   y los dos bandos repiten un ciclo de 4 jugadas (verde `(5,4)`↔`(3,5)`, rojo
   `(5,3)`↔`(3,4)`).

## Resultado: es un problema de la heurística, no de minimax

Para cada jugada posible del verde se calculó el valor minimax (profundidad 2, sin poda),
`heuristica.evaluar` en el estado resultante y los términos de la fórmula.

**Caso 1, verde en `(3,3)`, rojo en `(6,2)`, moneda en `(0,0)`:**

| Destino | Minimax | h(hijo) | Dist. a la moneda | Término de distancia | Término de movilidad |
|---|---|---|---|---|---|
| (1,2) / (2,1) | 478,0 | 482,4 | **1** | 2,4 | 0 |
| (2,5), (4,5), (5,2) | **480,0** | 484,4 | 3 | 0,4 | **+4** |
| (5,4) | 480,0 | 484,4 | 3 | 0,4 | +4 |
| (1,4), (4,1) | 476,0 | 480,4 | 3 | 0,4 | 0 |

**Caso 2, verde en `(5,4)`, rojo en `(5,3)`:** `(3,5)`, `(4,2)` y `(3,3)` dan el mismo valor
(30,267). La jugada hacia la moneda no es mejor, porque el rojo está igual de cerca de cada
moneda y los términos de distancia se cancelan.

- La heurística **sí distingue** acercarse de alejarse: la distancia 1 da 2,4 puntos y la
  distancia 3 da 0,4. La diferencia es de **2 puntos**.
- Pero la **movilidad** (`2.0 * (movilidad_verde - movilidad_rojo)`) cambia hasta **4 puntos**
  por mover a una casilla más abierta, y gana. Cerca de las esquinas hay menos saltos, y
  la moneda de `(0,0)` está justo en una.
- Minimax **elige correctamente** el máximo: el valor de cada jugada es el mínimo de
  `h` entre las respuestas del rojo (verificado), y el argumento máximo coincide con
  `decidir`. No hay error de alfa-beta.
- Además, con profundidad 2 la búsqueda no ve la captura de la moneda a dos saltos (ocurriría
  en el ply 3). Solo la heurística puede empujar al verde hacia ella, y es demasiado débil.

## Término responsable

En `evaluar`, la línea de movilidad:

```python
h += 2.0 * (movilidad_verde - movilidad_rojo)
```

domina al término de distancia a monedas de valor 1, que va de 0 a 4 puntos
(`8.0 * valor / (1 + distancia)`). Con pocas monedas de 1 punto el verde prefiere casillas
abiertas antes que acercarse. Y cuando el rival está igual de cerca, la distancia se cancela.

## Cambio mínimo propuesto (no aplicado)

Bajar el peso de la movilidad de `2.0` a `0.25` (o `0`). Es un cambio de un número en
`heuristica.py`. Resultados de probarlo desde fuera con `evaluar=` (Principiante, tope de
300 jugadas):

| Variante (w1, w2, w3, otro) | MvM semillas 10–19 que terminan | vs humano aleatorio semillas 0–9 |
|---|---|---|
| actual (30, 8, 2) | 2 / 10 | 9 / 10 |
| w3 = 0,25 | 9 / 10 | 10 / 10 |
| **w3 = 0** | **10 / 10** | 10 / 10 |
| w2 = 24 (30, 24, 2) | 9 / 10 | 10 / 10 |
| añadir `+3 * (dist_min_rojo - dist_min_verde)` | 9 / 10 | 10 / 10 |

Notas para quien lo aplique:

- Solo se midió terminación, no calidad de juego. Hay que comprobar con los experimentos de
  Sara que bajar la movilidad no empeora la tasa de victorias.
- Con `w3 = 0` se pierde el término de movilidad del que habla el docstring de la
  heurística; `0.25` lo conserva como desempate. Es decisión del autor.
- Después hay que reactivar las 5 pruebas de `test_heuristica.py` y repetir la tabla del
  informe.
- Las conclusiones del informe están marcadas **[ACTUALIZAR]** para esto.
