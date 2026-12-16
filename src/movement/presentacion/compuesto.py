"""Presentadores auxiliares: registro en consola y composicion de varios."""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..aplicacion.dto import EstadoSesion
from ..aplicacion.puertos import Presentador


class RegistroDisparos(Presentador):
    """Imprime una linea cada vez que el sistema emite una accion nueva."""

    def __init__(self, mostrar_detalle: bool = True) -> None:
        self._detalle = mostrar_detalle
        self._ultimo_aviso = ""

    def mostrar(self, imagen: Any, estado: EstadoSesion) -> bool:
        if estado.aviso_gesto != self._ultimo_aviso:
            if estado.aviso_gesto:
                print(estado.aviso_gesto)
            self._ultimo_aviso = estado.aviso_gesto
        if estado.disparo_nuevo:
            detalle = f"  <- {estado.consenso.explicacion}" if self._detalle else ""
            acciones = " + ".join(
                accion.value.upper() for accion in estado.acciones_emitidas
            )
            print(
                f"[{estado.fotograma.marca_tiempo:6.2f}s] "
                f"{estado.personas} persona(s) -> {acciones}{detalle}"
            )
        return True

    def cerrar(self) -> None:
        print("Sesion finalizada.")


class PresentadorMultiple(Presentador):
    """Encadena varios presentadores; basta que uno pida salir para terminar."""

    def __init__(self, presentadores: Sequence[Presentador]) -> None:
        self._presentadores = list(presentadores)

    def mostrar(self, imagen: Any, estado: EstadoSesion) -> bool:
        continuar = True
        for presentador in self._presentadores:
            if not presentador.mostrar(imagen, estado):
                continuar = False
        return continuar

    def cerrar(self) -> None:
        for presentador in self._presentadores:
            presentador.cerrar()
