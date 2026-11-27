"""Presentador minimo por consola, para ejecutar sin ventana grafica."""
from __future__ import annotations

import sys
from typing import Any

from ..aplicacion.dto import EstadoSesion
from ..aplicacion.puertos import Presentador


class ConsolaSimple(Presentador):
    """Escribe una linea de estado reutilizando la misma fila de la terminal."""

    def __init__(self, cada_n_fotogramas: int = 3) -> None:
        self._cada = max(cada_n_fotogramas, 1)

    def mostrar(self, imagen: Any, estado: EstadoSesion) -> bool:
        if estado.fotograma.indice % self._cada == 0:
            sys.stdout.write(
                f"\rpersonas={estado.personas} fps={estado.fps:4.1f} "
                f"accion={estado.accion_emitida.value:<10} {self._aviso(estado):<48}"
                f" {estado.aviso_gesto:<52}"
            )
            sys.stdout.flush()
        return True

    @staticmethod
    def _aviso(estado: EstadoSesion) -> str:
        """Sin ventana, esta linea es la unica pista de que se esta calibrando."""
        if estado.segundos_para_activar > 0:
            return f"calibrando, quedate quieto: {estado.segundos_para_activar:3.0f}s"
        return estado.consenso.explicacion

    def cerrar(self) -> None:
        sys.stdout.write("\n")
        sys.stdout.flush()
