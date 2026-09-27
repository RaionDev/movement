"""Caso de uso principal: bucle de control del juego mediante la camara."""
from __future__ import annotations

import time
from collections import deque

from ...dominio.puertos import ControladorEntrada, DetectorPose, FuenteVideo
from ...dominio.valores import Accion
from ..dto import EstadoSesion
from ..puertos import Presentador
from .procesar_fotograma import ProcesarFotograma


class ControlarJuego:
    """Lee fotogramas, decide la accion colectiva y la envia al juego.

    Depende unicamente de puertos, por lo que la misma logica funciona con una
    camara real, un video grabado o una fuente de prueba.
    """

    def __init__(
        self,
        fuente: FuenteVideo,
        detector: DetectorPose,
        procesador: ProcesarFotograma,
        controlador: ControladorEntrada,
        presentador: Presentador | None = None,
        teclado_activo: bool = True,
        retraso_activacion: float = 0.0,
    ) -> None:
        self._fuente = fuente
        self._detector = detector
        self._procesador = procesador
        self._controlador = controlador
        self._presentador = presentador
        self._teclado_activo = teclado_activo
        self._retraso = max(retraso_activacion, 0.0)
        self._tiempos: deque[float] = deque(maxlen=30)

    def asignar_presentador(self, presentador: Presentador) -> None:
        """Permite enlazar un presentador que necesita callbacks de esta sesion."""
        self._presentador = presentador

    @property
    def teclado_activo(self) -> bool:
        return self._teclado_activo

    def alternar_teclado(self) -> bool:
        """Activa o desactiva el envio de teclas sin detener el analisis."""
        self._teclado_activo = not self._teclado_activo
        if not self._teclado_activo:
            self._controlador.soltar_todo()
        return self._teclado_activo

    def recalibrar(self) -> None:
        self._procesador.reiniciar()
        self._controlador.soltar_todo()

    def ejecutar(self) -> None:
        indice = 0
        inicio = time.perf_counter()
        try:
            for imagen in self._fuente.fotogramas():
                ahora = time.perf_counter()
                marca = ahora - inicio

                fotograma = self._detector.analizar(imagen, indice, marca)
                resultado = self._procesador.ejecutar(fotograma)
                ms_proceso = (time.perf_counter() - ahora) * 1000.0

                restante = max(self._retraso - marca, 0.0)
                # Durante la cuenta atras se calibra pero no se teclea: da tiempo
                # a poner el foco en el juego sin enviarle pulsaciones sueltas.
                if self._teclado_activo and restante == 0.0:
                    self._emitir(resultado.acciones)

                self._tiempos.append(ahora)
                estado = EstadoSesion(
                    fotograma=fotograma,
                    lecturas=resultado.lecturas,
                    consenso=resultado.consenso,
                    acciones_emitidas=resultado.acciones,
                    fps=self._fps(),
                    ms_proceso=ms_proceso,
                    teclado_activo=self._teclado_activo,
                    carril_personaje=resultado.carril_personaje,
                    segundos_para_activar=restante,
                )

                if self._presentador is not None and not self._presentador.mostrar(imagen, estado):
                    break
                indice += 1
        finally:
            self.detener()

    def _emitir(self, acciones: list[Accion]) -> None:
        """Un fotograma puede traer un gesto vertical y un cambio de carril."""
        if not acciones:
            self._controlador.aplicar(Accion.NINGUNA)
            return
        for accion in acciones:
            self._controlador.aplicar(accion)

    def detener(self) -> None:
        self._controlador.soltar_todo()
        self._fuente.cerrar()
        self._detector.cerrar()
        if self._presentador is not None:
            self._presentador.cerrar()

    def _fps(self) -> float:
        if len(self._tiempos) < 2:
            return 0.0
        transcurrido = self._tiempos[-1] - self._tiempos[0]
        return (len(self._tiempos) - 1) / transcurrido if transcurrido > 0 else 0.0
