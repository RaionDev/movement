"""Pruebas de la comprobacion de version del interprete."""
from __future__ import annotations

from pathlib import Path

from movement.entorno import (
    VERSION_MINIMA,
    archivo_registro_carrera,
    directorio_datos,
    verificar_python,
)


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


def test_rutas_de_datos_respetan_variable_de_entorno(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("MOVEMENT_DATOS", raising=False)
    assert directorio_datos().name == "datos"
    assert archivo_registro_carrera().name == "rendimiento_carrera.log"

    monkeypatch.setenv("MOVEMENT_DATOS", str(tmp_path))
    assert directorio_datos() == tmp_path
    assert archivo_registro_carrera() == tmp_path / "rendimiento_carrera.log"
