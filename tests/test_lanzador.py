"""Pruebas unitarias para el menú lanzador y construcción de comandos."""

from __future__ import annotations

from pathlib import Path

import pytest

from movement.presentacion.lanzador import (
    OpcionesInicio,
    _parsear,
    construir_comando,
    detectar_camaras,
    extraer_indice_camara,
    validar_opciones,
)


def test_construir_comando_carrera_3d_y_2d(tmp_path: Path) -> None:
    cmd_3d = construir_comando(
        OpcionesInicio(modo="carrera_3d", entrada="teclado", jugadores=2),
        python_exe="python",
        raiz=tmp_path,
    )
    assert cmd_3d == ["python", str(tmp_path / "carrera.py"), "--jugadores", "2"]

    cmd_2d_cam = construir_comando(
        OpcionesInicio(
            modo="carrera_2d",
            entrada="camara",
            camara=1,
            jugadores=3,
            dispositivo="cuda",
            rapido=True,
        ),
        python_exe="python",
        raiz=tmp_path,
    )
    assert cmd_2d_cam == [
        "python",
        str(tmp_path / "carrera.py"),
        "--jugadores",
        "3",
        "--2d",
        "--camara",
        "1",
        "--dispositivo",
        "cuda",
        "--rapido",
    ]


def test_construir_comando_externo_y_diagnostico(tmp_path: Path) -> None:
    cmd_ext = construir_comando(
        OpcionesInicio(
            modo="externo",
            entrada="video",
            video="muestras/demo.mp4",
            jugadores=2,
            dispositivo="cpu",
            rapido=True,
            sin_teclado=True,
            sin_ventana=True,
        ),
        python_exe="python",
        raiz=tmp_path,
    )
    assert cmd_ext == [
        "python",
        str(tmp_path / "jugar.py"),
        "--max-personas",
        "2",
        "--video",
        "muestras/demo.mp4",
        "--dispositivo",
        "cpu",
        "--rapido",
        "--sin-teclado",
        "--sin-ventana",
    ]

    cmd_diag = construir_comando(
        OpcionesInicio(
            modo="diagnostico",
            entrada="camara",
            camara=2,
            jugadores=1,
            solo_camara=True,
        ),
        python_exe="python",
        raiz=tmp_path,
    )
    assert cmd_diag == [
        "python",
        str(tmp_path / "herramientas" / "probar_camara.py"),
        "--max-personas",
        "1",
        "--camara",
        "2",
        "--solo-camara",
    ]


def test_validar_opciones_rechaza_combinaciones_invalidas() -> None:
    assert validar_opciones(OpcionesInicio(modo="externo", entrada="teclado")) is not None
    assert validar_opciones(OpcionesInicio(modo="diagnostico", entrada="teclado")) is not None
    assert validar_opciones(
        OpcionesInicio(modo="carrera_3d", entrada="video", video="   ")
    ) is not None
    assert validar_opciones(
        OpcionesInicio(modo="carrera_3d", entrada="camara", camara=-1)
    ) is not None
    assert validar_opciones(
        OpcionesInicio(modo="carrera_3d", entrada="teclado", jugadores=4)
    ) is not None

    with pytest.raises(ValueError):
        construir_comando(OpcionesInicio(modo="externo", entrada="teclado"))


def test_detectar_camaras_con_probador_simulado() -> None:
    sim = {0: (1280, 720), 2: (640, 480), 4: (0, 0)}
    camaras = detectar_camaras(max_indices=5, probador=lambda i: sim.get(i))
    assert [c.indice for c in camaras] == [0, 2, 4]
    assert camaras[0].etiqueta == "0 · Cámara 0 (1280×720)"
    assert camaras[1].etiqueta == "2 · Cámara 2 (640×480)"
    assert camaras[2].etiqueta == "4 · Cámara 4"


def test_extraer_indice_camara_y_parsear_cli() -> None:
    assert extraer_indice_camara("1 · Cámara 1 (640×480)") == 1
    assert extraer_indice_camara("2") == 2
    assert extraer_indice_camara(" 0 ") == 0
    assert extraer_indice_camara("") is None
    assert extraer_indice_camara("-1") is None
    assert extraer_indice_camara("camara") is None

    assert _parsear([]).consola is False
    assert _parsear(["--consola"]).consola is True
