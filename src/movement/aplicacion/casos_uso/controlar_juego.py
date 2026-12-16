"""Caso de uso principal: bucle de control del juego mediante la camara."""
from __future__ import annotations

import time
from collections import deque

from ...dominio.puertos import ControladorEntrada, DetectorPose, FuenteVideo
from ...dominio.servicios.gestos_especiales import GestosEspeciales, ResultadoGestoEspecial
from ...dominio.valores import Accion
from ..dto import EstadoSesion, ResultadoFotograma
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
        retraso_recalibracion: float = 0.0,
        gestos_especiales: GestosEspeciales | None = None,
    ) -> None:
        self._fuente = fuente
        self._detector = detector
        self._procesador = procesador
        self._controlador = controlador
        self._presentador = presentador
        self._teclado_activo = teclado_activo
        self._retraso = max(retraso_activacion, 0.0)
        self._retraso_recalibracion = max(retraso_recalibracion, 0.0)
        self._marca_actual = 0.0
        self._fin_recalibracion: float | None = None
        self._tiempos: deque[float] = deque(maxlen=30)
        self._gestos_especiales = gestos_especiales
        self._atajo_activo = False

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

    def recalibrar(self, inmediata: bool = False) -> None:
        """Vuelve a capturar la postura de referencia.

        Con `inmediata=False` (F9) abre una cuenta atras para colocarse:
        mientras dura, la calibracion se reinicia en cada fotograma y no se
        envian teclas. Con `inmediata=True` (atajo corporal) la preparacion ya
        se hizo antes de disparar, asi que se captura de inmediato.
        """
        self._procesador.reiniciar()
        self._controlador.soltar_todo()
        self._fin_recalibracion = (
            None if inmediata else self._marca_actual + self._retraso_recalibracion
        )
        if self._gestos_especiales is not None:
            self._gestos_especiales.reiniciar()

    def _espera_recalibracion(self, marca: float) -> float:
        """Segundos que quedan de recalibracion; 0 si no hay ninguna en curso."""
        if self._fin_recalibracion is None:
            return 0.0
        restante = self._fin_recalibracion - marca
        if restante <= 0.0:
            self._fin_recalibracion = None
            return 0.0
        # Se descarta lo calibrado hasta ahora para que la referencia salga de
        # los fotogramas posteriores a la cuenta atras.
        self._procesador.reiniciar()
        return restante

    def ejecutar(self) -> None:
        indice = 0
        inicio = time.perf_counter()
        try:
            for imagen in self._fuente.fotogramas():
                ahora = time.perf_counter()
                marca = ahora - inicio
                self._marca_actual = marca

                fotograma = self._detector.analizar(imagen, indice, marca)
                especial = (
                    self._gestos_especiales.procesar(fotograma.personas, marca)
                    if self._gestos_especiales is not None else ResultadoGestoEspecial()
                )
                if especial.recalibrar:
                    self.recalibrar(inmediata=True)
                espera = self._espera_recalibracion(marca)
                if especial.bloquear:
                    # No calibrar con los brazos levantados ni interpretar el
                    # movimiento del torso durante un atajo como otra flecha.
                    if not self._atajo_activo:
                        self._controlador.soltar_todo()
                    resultado = ResultadoFotograma(
                        acciones=[Accion.ESPACIO] if especial.espacio else [],
                        carril_personaje=self._procesador.control_lateral.carril_actual,
                    )
                else:
                    resultado = self._procesador.ejecutar(fotograma)
                self._atajo_activo = especial.bloquear
                ms_proceso = (time.perf_counter() - ahora) * 1000.0

                restante = max(self._retraso - marca, espera, 0.0)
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
                    aviso_gesto=especial.aviso,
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
