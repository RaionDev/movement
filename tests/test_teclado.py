"""Pruebas del controlador de teclado con una API de doble."""
from __future__ import annotations

import threading
import time

from movement.aplicacion.dto import ConfiguracionTeclado
from movement.dominio.valores import Accion
from movement.infraestructura.teclado import TecladoDirectInput


class _ApiFalsa:
    """Registra las pulsaciones en lugar de enviarlas al sistema."""

    def __init__(self) -> None:
        self.eventos: list[tuple[str, str]] = []

    def keyDown(self, tecla: str) -> None:  # noqa: N802 - nombre de pydirectinput
        self.eventos.append(("down", tecla))

    def keyUp(self, tecla: str) -> None:  # noqa: N802 - nombre de pydirectinput
        self.eventos.append(("up", tecla))


def _teclado(duracion: float = 0.01) -> tuple[TecladoDirectInput, _ApiFalsa]:
    api = _ApiFalsa()
    configuracion = ConfiguracionTeclado(duracion_pulso=duracion)
    return TecladoDirectInput(configuracion, api=api), api


def test_el_pulso_no_bloquea_el_bucle() -> None:
    """La tecla baja al instante; dormir aqui sumaria latencia a cada accion."""
    teclado, api = _teclado(duracion=5.0)

    inicio = time.perf_counter()
    teclado.aplicar(Accion.DERECHA)
    transcurrido = time.perf_counter() - inicio

    assert transcurrido < 0.05
    assert api.eventos == [("down", "right")]
    teclado.soltar_todo()


def test_la_tecla_se_suelta_en_una_llamada_posterior() -> None:
    teclado, api = _teclado(duracion=0.01)
    teclado.aplicar(Accion.DERECHA)
    time.sleep(0.02)
    teclado.aplicar(Accion.NINGUNA)

    assert api.eventos == [("down", "right"), ("up", "right")]


def test_soltar_todo_libera_todas_las_teclas() -> None:
    teclado, api = _teclado(duracion=5.0)
    teclado.aplicar(Accion.DERECHA)
    api.eventos.clear()

    teclado.soltar_todo()
    soltadas = {tecla for evento, tecla in api.eventos if evento == "up"}
    assert soltadas == {"left", "right", "up", "down", "space"}


def test_dos_pasos_seguidos_bajan_la_tecla_dos_veces() -> None:
    teclado, api = _teclado(duracion=0.01)
    teclado.aplicar(Accion.DERECHA)
    time.sleep(0.02)
    teclado.aplicar(Accion.DERECHA)

    bajadas = [tecla for evento, tecla in api.eventos if evento == "down"]
    assert bajadas == ["right", "right"]
    teclado.soltar_todo()


def test_pulso_se_suelta_sin_otro_fotograma() -> None:
    liberada = threading.Event()

    class ApiConAviso(_ApiFalsa):
        def keyUp(self, tecla: str) -> None:  # noqa: N802
            super().keyUp(tecla)
            liberada.set()

    api = ApiConAviso()
    teclado = TecladoDirectInput(ConfiguracionTeclado(duracion_pulso=0.01), api=api)
    try:
        teclado.aplicar(Accion.SALTAR)
        assert liberada.wait(timeout=1)
        assert api.eventos == [("down", "up"), ("up", "up")]
    finally:
        teclado.soltar_todo()


def test_callback_antiguo_no_suelta_un_pulso_nuevo() -> None:
    teclado, api = _teclado(duracion=5)
    try:
        teclado.aplicar(Accion.DERECHA)
        vencimiento_anterior = teclado._pendientes["right"]
        teclado.aplicar(Accion.DERECHA)
        assert api.eventos == [("down", "right"), ("up", "right"), ("down", "right")]
        teclado._soltar_programada("right", vencimiento_anterior)
        assert api.eventos[-1] == ("down", "right")
    finally:
        teclado.soltar_todo()


def test_espacio_funciona_con_mapeo_antiguo_y_modo_sostenido() -> None:
    api = _ApiFalsa()
    teclado = TecladoDirectInput(
        ConfiguracionTeclado(modo="sostenido", duracion_pulso=5, teclas={"saltar": "up"}),
        api=api,
    )
    try:
        teclado.aplicar(Accion.ESPACIO)
        assert api.eventos == [("down", "space")]
        assert "space" in teclado._pendientes
    finally:
        teclado.soltar_todo()
