"""Menú inicial para elegir modo, cámara y opciones de Movement.

    python iniciar.py             # abre el menú gráfico
    python iniciar.py --consola   # menú interactivo en terminal
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from movement.presentacion.lanzador import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
