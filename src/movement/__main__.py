"""Permite ejecutar la aplicacion con `python -m movement`."""
from __future__ import annotations

import sys

from .presentacion.cli import main

if __name__ == "__main__":
    sys.exit(main())
