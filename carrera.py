"""Inicia el videojuego propio, sin necesidad de instalar el paquete.

    python carrera.py                  # teclado: flechas, WASD e IJKL
    python carrera.py --camara         # cada persona frente a la cámara es un corredor
    python carrera.py --camara 1       # otra cámara
    python carrera.py --video muestras/tres.mp4
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from movement.presentacion.cli_carrera import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
