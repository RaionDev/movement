"""Atajos globales de la sesion: F8 salir, F9 recalibrar, F10 teclado.

Se leen del estado global del teclado (`GetAsyncKeyState`) porque la ventana de
vista previa no puede tener el foco, y porque sin ventana no hay ningun sitio
donde recibir teclas: ejecutando con `--rapido` o `--sin-ventana` este es el
unico canal de control que queda.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..aplicacion.dto import EstadoSesion
from ..aplicacion.puertos import Presentador
from .windows_api import VK_F8, VK_F9, VK_F10, tecla_pulsada


class AtajosGlobales(Presentador):
    """Consulta los atajos una vez por fotograma y ejecuta sus callbacks.

    Es un Presentador para poder encadenarlo con el presentador de consola
    cuando no hay ventana; tambien lo reutiliza la ventana de OpenCV.
    """

    def __init__(
        self,
        al_recalibrar: Callable[[], None] | None = None,
        al_alternar_teclado: Callable[[], bool] | None = None,
        anunciar: Callable[[str], None] = print,
    ) -> None:
        self._al_recalibrar = al_recalibrar
        self._al_alternar_teclado = al_alternar_teclado
        self._anunciar = anunciar

    def atender(self) -> bool:
        """Devuelve False cuando se ha pedido salir con F8."""
        if tecla_pulsada(VK_F8):
            return False
        if tecla_pulsada(VK_F9) and self._al_recalibrar is not None:
            self._al_recalibrar()
            self._anunciar(
                "Recalibrando: colocaos en postura neutra, la referencia se "
                "captura cuando termine la cuenta atras."
            )
        if tecla_pulsada(VK_F10) and self._al_alternar_teclado is not None:
            activo = self._al_alternar_teclado()
            self._anunciar(f"Envio de teclas: {'activado' if activo else 'desactivado'}")
        return True

    def mostrar(self, imagen: Any, estado: EstadoSesion) -> bool:
        return self.atender()

    def cerrar(self) -> None:  # pragma: no cover - no hay nada que liberar
        ...
