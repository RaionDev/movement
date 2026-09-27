"""Pruebas de la comprobacion de version del interprete."""
from __future__ import annotations

from movement.entorno import VERSION_MINIMA, verificar_python


def test_una_version_compatible_no_falla() -> None:
    verificar_python(VERSION_MINIMA)
    verificar_python((3, 12))


def test_una_version_antigua_explica_como_arreglarlo() -> None:
    try:
        verificar_python((3, 8))
    except RuntimeError as error:
        mensaje = str(error)
        assert "3.8" in mensaje
        assert "py -3.10 -m venv" in mensaje
    else:  # pragma: no cover
        raise AssertionError("se esperaba un RuntimeError")
