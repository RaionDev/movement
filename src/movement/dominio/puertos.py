"""Puertos del dominio. La infraestructura los implementa; el dominio no depende de nadie."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import Any

from .entidades import FotogramaAnalizado
from .valores import Accion

Imagen = Any
"""Alias del fotograma crudo (np.ndarray BGR). El dominio nunca lo inspecciona."""


class FuenteVideo(ABC):
    """Origen de fotogramas: camara, archivo de video o secuencia sintetica."""

    @abstractmethod
    def fotogramas(self) -> Iterator[Imagen]:
        """Itera los fotogramas disponibles hasta que la fuente se agota."""

    @abstractmethod
    def cerrar(self) -> None:
        """Libera el dispositivo o archivo."""

    def __enter__(self) -> FuenteVideo:
        return self

    def __exit__(self, *_: object) -> None:
        self.cerrar()


class DetectorPose(ABC):
    """Detecta y rastrea poses humanas en un fotograma."""

    @abstractmethod
    def analizar(self, imagen: Imagen, indice: int, marca_tiempo: float) -> FotogramaAnalizado:
        """Devuelve las personas detectadas con identidad estable entre fotogramas."""

    def cerrar(self) -> None:  # noqa: B027  # pragma: no cover - opcional
        """Libera el modelo si la implementacion lo necesita."""


class ControladorEntrada(ABC):
    """Traduce acciones del dominio en entradas del sistema operativo (teclado)."""

    @abstractmethod
    def aplicar(self, accion: Accion) -> None:
        """Sincroniza el estado del teclado con la accion vigente."""

    @abstractmethod
    def soltar_todo(self) -> None:
        """Libera cualquier tecla que hubiera quedado presionada."""

    def cerrar(self) -> None:  # pragma: no cover - opcional
        self.soltar_todo()
