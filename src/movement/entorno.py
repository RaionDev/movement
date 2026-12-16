"""Comprobaciones y rutas portables del entorno de ejecucion."""
from __future__ import annotations

import os
import sys
from pathlib import Path

VERSION_MINIMA = (3, 10)


def verificar_python(version: tuple[int, ...] | None = None) -> None:
    """Falla pronto y con un mensaje claro si el interprete es demasiado antiguo.

    Sin esto el error aparece mas tarde y disfrazado: en Python 3.9 o menor,
    pip solo encuentra versiones muy viejas de numpy y torch, y el fallo parece
    un problema de dependencias en lugar de la version del interprete.
    """
    actual = version or sys.version_info[:2]
    if tuple(actual) >= VERSION_MINIMA:
        return

    minima = ".".join(str(parte) for parte in VERSION_MINIMA)
    encontrada = ".".join(str(parte) for parte in actual)
    raise RuntimeError(
        f"Movement necesita Python {minima} o superior, pero el entorno usa {encontrada}.\n"
        "Vuelve a crear el entorno virtual con una version compatible:\n"
        "    py -3.10 -m venv .venv\n"
        r"    .venv\Scripts\activate" "\n"
        "    python -m pip install --upgrade pip\n"
        "    pip install -r requirements.txt"
    )


def _raiz_local() -> Path | None:
    raiz = Path(__file__).resolve().parents[2]
    return raiz if (raiz / "pyproject.toml").is_file() else None


def directorio_datos() -> Path:
    """Carpeta para perfiles locales: `MOVEMENT_DATOS`, repositorio o ~/.movement."""
    personalizado = os.environ.get("MOVEMENT_DATOS", "").strip()
    if personalizado:
        return Path(personalizado)
    raiz = _raiz_local()
    return raiz / "datos" if raiz is not None else Path.home() / ".movement"


def archivo_registro_carrera() -> Path:
    """Ruta de `rendimiento_carrera.log`: `MOVEMENT_DATOS`, repositorio o ~/.movement."""
    personalizado = os.environ.get("MOVEMENT_DATOS", "").strip()
    if personalizado:
        return Path(personalizado) / "rendimiento_carrera.log"
    raiz = _raiz_local()
    if raiz is not None:
        return raiz / "rendimiento_carrera.log"
    return Path.home() / ".movement" / "rendimiento_carrera.log"
