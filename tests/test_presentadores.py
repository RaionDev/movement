"""Pruebas de los presentadores que no dependen de OpenCV."""
from __future__ import annotations

import contextlib
import io
from typing import Any

from movement.aplicacion.dto import EstadoSesion
from movement.aplicacion.puertos import Presentador
from movement.dominio.entidades import FotogramaAnalizado
from movement.dominio.servicios.consenso import ResultadoConsenso
from movement.dominio.valores import Accion, ZonaLateral
from movement.presentacion.compuesto import PresentadorMultiple, RegistroDisparos


def _estado(disparo: bool, accion: Accion = Accion.DERECHA) -> EstadoSesion:
    return EstadoSesion(
        fotograma=FotogramaAnalizado(indice=0, marca_tiempo=1.0),
        lecturas=[],
        consenso=ResultadoConsenso(zona=ZonaLateral.DERECHA, estrategia="individual"),
        acciones_emitidas=[accion] if disparo else [],
    )


class _Espia(Presentador):
    def __init__(self, continuar: bool = True) -> None:
        self.llamadas = 0
        self.cerrado = False
        self._continuar = continuar

    def mostrar(self, imagen: Any, estado: EstadoSesion) -> bool:
        self.llamadas += 1
        return self._continuar

    def cerrar(self) -> None:
        self.cerrado = True


def test_el_registro_solo_imprime_los_disparos() -> None:
    salida = io.StringIO()
    registro = RegistroDisparos()
    with contextlib.redirect_stdout(salida):
        registro.mostrar(None, _estado(disparo=False))
        registro.mostrar(None, _estado(disparo=True))

    lineas = [linea for linea in salida.getvalue().splitlines() if linea.strip()]
    assert len(lineas) == 1
    assert "DERECHA" in lineas[0]


def test_el_multiple_avisa_a_todos_los_presentadores() -> None:
    uno, dos = _Espia(), _Espia()
    multiple = PresentadorMultiple([uno, dos])

    assert multiple.mostrar(None, _estado(disparo=True)) is True
    assert uno.llamadas == dos.llamadas == 1

    multiple.cerrar()
    assert uno.cerrado and dos.cerrado


def test_si_uno_pide_salir_el_multiple_termina() -> None:
    quiere_salir, sigue = _Espia(continuar=False), _Espia()
    multiple = PresentadorMultiple([quiere_salir, sigue])

    assert multiple.mostrar(None, _estado(disparo=False)) is False
    # Los demas igual reciben el estado: nadie se queda sin actualizar.
    assert sigue.llamadas == 1
