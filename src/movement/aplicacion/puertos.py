"""Puertos que la aplicacion necesita de las capas externas."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..dominio.servicios.marcas import MarcaPersonal
from .dto import ConfiguracionApp, EstadoSesion


class Presentador(ABC):
    """Muestra el estado de la sesion (ventana, consola, registro...)."""

    @abstractmethod
    def mostrar(self, imagen: Any, estado: EstadoSesion) -> bool:
        """Renderiza el estado. Devuelve False cuando el usuario pide salir."""

    def cerrar(self) -> None:  # noqa: B027  # pragma: no cover - opcional
        """Libera recursos asociados al presentador si los hay."""


class RepositorioConfiguracion(ABC):
    """Carga la configuracion de la aplicacion desde una fuente externa."""

    @abstractmethod
    def cargar(self) -> ConfiguracionApp:
        ...


class RepositorioJugadores(ABC):
    @abstractmethod
    def cargar(self) -> list[MarcaPersonal]:
        ...

    @abstractmethod
    def guardar(self, marcas: list[MarcaPersonal]) -> None:
        ...
