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
                f"accion={estado.accion_emitida.value:<10} {estado.consenso.explicacion:<48}"
                f" {estado.aviso_gesto:<52}"
            )
            sys.stdout.flush()
        return True

    def cerrar(self) -> None:
        sys.stdout.write("\n")
        sys.stdout.flush()
