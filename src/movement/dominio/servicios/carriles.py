"""Traduce la posicion del jugador en los movimientos que faltan al personaje."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..valores import Accion, ZonaLateral


class ControlLateral(ABC):
    """Decide que accion lateral emitir a partir de la zona del jugador."""

    nombre: str = "base"

    @abstractmethod
    def accion_pendiente(self, zona: ZonaLateral) -> Accion:
        """Accion que habria que emitir ahora, sin darla todavia por hecha."""

    @abstractmethod
    def confirmar(self, accion: Accion) -> None:
        """Avisa de que la accion llego de verdad al juego."""

    def reiniciar(self) -> None:  # noqa: B027
        """Vuelve al estado inicial (personaje en el carril central)."""

    @property
    def carril_actual(self) -> ZonaLateral | None:
        """Carril donde se cree que esta el personaje, o None si no se lleva cuenta."""
        return None


class SeguidorCarriles(ControlLateral):
    """Mantiene alineado el carril del personaje con la zona del jugador.

    Los juegos de carriles no entienden gestos sino posiciones: si el jugador
    se aparta a la derecha y luego vuelve al centro, el personaje se queda en
    el carril derecho porque volver al centro no genera ninguna pulsacion. Aqui
    se lleva la cuenta del carril en el que deberia estar el personaje y se
    emite un paso cada vez, hasta igualar la zona del jugador.

    El estado solo avanza cuando la accion se confirma, de modo que una tecla
    filtrada por el estabilizador se reintenta en el fotograma siguiente en vez
    de perderse.
    """

    nombre = "carriles"

    def __init__(self, carril_inicial: ZonaLateral = ZonaLateral.CENTRO) -> None:
        self._inicial = carril_inicial
        self._carril = carril_inicial

    @property
    def carril(self) -> ZonaLateral:
        return self._carril

    @property
    def carril_actual(self) -> ZonaLateral | None:
        return self._carril

    def accion_pendiente(self, zona: ZonaLateral) -> Accion:
        if zona > self._carril:
            return Accion.DERECHA
        if zona < self._carril:
            return Accion.IZQUIERDA
        return Accion.NINGUNA

    def confirmar(self, accion: Accion) -> None:
        if accion is Accion.DERECHA:
            self._carril = ZonaLateral(min(int(self._carril) + 1, int(ZonaLateral.DERECHA)))
        elif accion is Accion.IZQUIERDA:
            self._carril = ZonaLateral(max(int(self._carril) - 1, int(ZonaLateral.IZQUIERDA)))

    def reiniciar(self) -> None:
        self._carril = self._inicial


class ControlLateralPorGestos(ControlLateral):
    """Emite la direccion tal cual, sin recordar donde esta el personaje.

    Sirve para juegos que responden a gestos sueltos en lugar de carriles.
    """

    nombre = "gestos"

    def accion_pendiente(self, zona: ZonaLateral) -> Accion:
        return zona.accion

    def confirmar(self, accion: Accion) -> None:
        return None
