"""Adaptadores de ControladorEntrada: teclado real y simulado."""
from __future__ import annotations

import logging
import threading
import time

from ..aplicacion.dto import ConfiguracionTeclado
from ..dominio.puertos import ControladorEntrada
from ..dominio.valores import Accion

_log = logging.getLogger(__name__)


class TecladoSimulado(ControladorEntrada):
    """No toca el sistema: solo registra las acciones. Ideal para pruebas."""

    def __init__(self) -> None:
        self.historial: list[Accion] = []

    def aplicar(self, accion: Accion) -> None:
        if accion is not Accion.NINGUNA:
            self.historial.append(accion)
            _log.debug("Accion simulada: %s", accion.value)

    def soltar_todo(self) -> None:
        _log.debug("Teclado simulado liberado")


class TecladoDirectInput(ControladorEntrada):
    """Envia teclas al juego mediante pydirectinput.

    pydirectinput usa SendInput con codigos de escaneo, que es lo que los
    juegos basados en DirectX leen; pyautogui no funciona con ellos.
    """

    def __init__(self, configuracion: ConfiguracionTeclado, api: object | None = None) -> None:
        if api is None:
            import pydirectinput as api

            api.PAUSE = 0.0
            api.FAILSAFE = False
        self._teclado = api
        self._configuracion = configuracion
        # Los YAML anteriores pueden contener solo las cuatro flechas.
        self._teclas = {Accion.ESPACIO: "space"}
        self._teclas.update({
            Accion(nombre): tecla for nombre, tecla in configuracion.teclas.items()
        })
        self._presionada: Accion | None = None
        self._pendientes: dict[str, float] = {}
        self._temporizadores: dict[str, threading.Timer] = {}
        self._lock = threading.RLock()

    def aplicar(self, accion: Accion) -> None:
        """Emite la accion indicada.

        En modo pulso llega una accion solo cuando hay que dispararla, asi que
        se pulsa sin mas: filtrar aqui por repeticion se comeria el segundo
        paso al cruzar dos carriles seguidos.
        """
        with self._lock:
            self._soltar_vencidas()
            if accion is Accion.ESPACIO:
                self._pulsar(accion)
            elif self._configuracion.modo == "sostenido":
                self._sostener(accion)
            elif accion is not Accion.NINGUNA:
                self._pulsar(accion)

    def _pulsar(self, accion: Accion) -> None:
        """Baja la tecla ahora y programa su subida, sin bloquear el bucle.

        Dormir aqui para sostener el pulso paraba el analisis: esos milisegundos
        se sumaban integros a la latencia de cada accion. Un temporizador suelta
        la tecla aunque la siguiente inferencia tarde mas que el pulso.
        """
        tecla = self._teclas.get(accion)
        if tecla is None:
            return
        if tecla in self._pendientes:
            self._temporizadores.pop(tecla).cancel()
            self._pendientes.pop(tecla)
            self._teclado.keyUp(tecla)
        self._teclado.keyDown(tecla)
        duracion = max(0.0, self._configuracion.duracion_pulso)
        vence = time.perf_counter() + duracion
        self._pendientes[tecla] = vence
        temporizador = threading.Timer(duracion, self._soltar_programada, args=(tecla, vence))
        temporizador.daemon = True
        self._temporizadores[tecla] = temporizador
        temporizador.start()

    def _soltar_programada(self, tecla: str, vence: float) -> None:
        with self._lock:
            # Un callback cancelado puede estar esperando el lock: no debe
            # soltar una pulsacion posterior de la misma tecla.
            if self._pendientes.get(tecla) != vence:
                return
            try:
                self._teclado.keyUp(tecla)
            except Exception:
                _log.exception("No se pudo terminar el pulso de %s", tecla)
                return  # aplicar/soltar_todo volveran a intentar liberarla
            del self._pendientes[tecla]
            self._temporizadores.pop(tecla, None)

    def _soltar_vencidas(self) -> None:
        if not self._pendientes:
            return
        ahora = time.perf_counter()
        for tecla in [t for t, vence in self._pendientes.items() if vence <= ahora]:
            self._teclado.keyUp(tecla)
            del self._pendientes[tecla]
            self._temporizadores.pop(tecla).cancel()

    def _sostener(self, accion: Accion) -> None:
        if accion is self._presionada:
            return
        self.soltar_todo()
        tecla = self._teclas.get(accion)
        if tecla is not None:
            self._teclado.keyDown(tecla)
            self._presionada = accion

    def soltar_todo(self) -> None:
        """Suelta todas las teclas del juego, no solo la que se cree presionada.

        Es idempotente y barato, y evita que una pulsacion interrumpida a
        medias deje una flecha hundida para siempre.
        """
        with self._lock:
            self._presionada = None
            for temporizador in self._temporizadores.values():
                temporizador.cancel()
            self._temporizadores.clear()
            self._pendientes.clear()
            for tecla in set(self._teclas.values()):
                try:
                    self._teclado.keyUp(tecla)
                except Exception:  # pragma: no cover - nunca debe impedir salir
                    _log.debug("No se pudo soltar la tecla %s", tecla)
