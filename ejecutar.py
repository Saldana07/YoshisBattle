"""Lanzador de Yoshi's Battle: permite arrancar el juego desde la raiz del repositorio.

    python ejecutar.py                       juego con interfaz
    python ejecutar.py --nivel Experto       salta la pantalla de inicio
    python ejecutar.py --sin-interfaz ...    maquina contra maquina (ver --help)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from yoshis_battle.main import punto_de_entrada  # noqa: E402

if __name__ == "__main__":
    sys.exit(punto_de_entrada())
