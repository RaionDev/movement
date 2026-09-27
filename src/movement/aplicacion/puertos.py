"""Puertos que la aplicacion necesita de las capas externas."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from .dto import ConfiguracionApp, EstadoSesion


class Presentador(ABC):
    """Muestra el estado de la sesion (ventana, consola, registro...)."""

    @abstractmethod
    def mostrar(self, imagen: Any, estado: EstadoSesion) -> bool:
        """Renderiza el estado. Devuelve False cuando el usuario pide salir."""

    def cerrar(self) -> None:  # pragma: no cover - opcional
        ...


class RepositorioConfiguracion(ABC):
    """Carga la configuracion de la aplicacion desde una fuente externa."""

    @abstractmethod
    def cargar(self) -> ConfiguracionApp:
        ...
