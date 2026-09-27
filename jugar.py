"""Punto de entrada directo, sin necesidad de instalar el paquete.

Equivale a `python -m movement`, pero funciona ejecutandose tal cual desde la
raiz del repositorio porque anade `src/` al path. Acepta los mismos argumentos:

    python jugar.py
    python jugar.py --sin-ventana
    python jugar.py --retraso-inicio 10 --sin-teclado
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from movement.presentacion.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
