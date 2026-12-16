"""Caso de uso: analizar la cámara en segundo plano para un juego con su propio bucle."""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, replace

from ...dominio.puertos import DetectorPose, FuenteVideo, Imagen
from ...dominio.valores import Accion
from .procesar_jugadores import EstadoJugador, ProcesarJugadores, ResultadoJugadores


@dataclass(frozen=True)
class InstantaneaJugadores:
    """Lo último que ha visto la cámara, listo para que el juego lo lea."""

    estados: tuple[EstadoJugador, ...] = ()
    gestos: tuple[tuple[int, Accion], ...] = ()
    """Gestos acumulados desde la lectura anterior: ninguno se pierde entre medias."""

    vista: object | None = None
    numero: int = 0
    """Fotogramas analizados; si no cambia, la vista es la misma de antes."""

    fps: float = 0.0
    fase: str = "cargando"
    """'cargando' (abriendo cámara y modelo), 'activa', 'error' o 'detenida'."""

    error: str = ""
    inicio_analisis: float | None = None
    """Reloj monotónico al recibir la imagen; incluye la latencia del detector."""


class SeguirJugadores:
    """Corre cámara, detector y `ProcesarJugadores` en un hilo propio.

    El juego dibuja a 60 fps y el detector va a 10-20 en CPU. Si el bucle de la
    ventana esperase al modelo, la carrera iría a saltos; aquí el análisis va
    por su lado y deja el resultado en un buzón que el juego consulta cuando
    quiere, sin bloquearse nunca.

    La cámara y el modelo se crean dentro del hilo: abrirlos tarda segundos y
    la ventana debe aparecer al instante.
    """

    def __init__(
        self,
        crear_fuente: Callable[[], FuenteVideo],
        crear_detector: Callable[[], DetectorPose],
        procesador: ProcesarJugadores,
        preparar_vista: Callable[[Imagen, ResultadoJugadores], object] | None = None,
        reloj: Callable[[], float] = time.perf_counter,
    ) -> None:
        self._crear_fuente = crear_fuente
        self._crear_detector = crear_detector
        self._procesador = procesador
        self._preparar_vista = preparar_vista
        self._reloj = reloj
        self._detector: DetectorPose | None = None
        self._fuente: FuenteVideo | None = None
        self._hilo: threading.Thread | None = None
        self._parar = threading.Event()
        self._lock = threading.Lock()
        self._plazas_pendientes: int | None = None
        self._recalibrar = False
        self._gestos: list[tuple[int, Accion]] = []
        self._ultima = InstantaneaJugadores()
        self._tiempos: deque[float] = deque(maxlen=20)

    # --- Órdenes desde el hilo del juego -------------------------------------

    def iniciar(self) -> None:
        if self._hilo is not None:
            return
        self._parar.clear()
        self._hilo = threading.Thread(target=self._bucle, name="camara-jugadores", daemon=True)
        self._hilo.start()

    def detener(self, espera: float = 3.0) -> None:
        self._parar.set()
        if self._fuente is not None:
            # Desbloquea la espera del siguiente fotograma.
            self._fuente.cerrar()
        if self._hilo is not None:
            self._hilo.join(timeout=espera)
            self._hilo = None

    def configurar(self, plazas: int) -> None:
        """Nueva tanda: se aplica en el próximo fotograma, desde el hilo de análisis."""
        with self._lock:
            self._plazas_pendientes = plazas
            self._gestos.clear()

    def recalibrar(self) -> None:
        with self._lock:
            self._recalibrar = True
            self._gestos.clear()

    def tomar(self) -> InstantaneaJugadores:
        """Último estado más los gestos pendientes, que quedan consumidos."""
        with self._lock:
            gestos, self._gestos = tuple(self._gestos), []
            return replace(self._ultima, gestos=gestos)

    # --- Análisis -------------------------------------------------------------

    def procesar(self, imagen: Imagen, indice: int, marca: float) -> ResultadoJugadores:
        """Un paso completo; el hilo lo repite, y las pruebas lo llaman directamente."""
        inicio_analisis = self._reloj()
        self._aplicar_ordenes()
        if self._detector is None:
            self._detector = self._crear_detector()
        fotograma = self._detector.analizar(imagen, indice, marca)
        resultado = self._procesador.ejecutar(fotograma)
        self._tiempos.append(self._reloj())
        # Publicar el nuevo carril y los gestos antes de dibujar la miniatura para
        # que el juego responda sin esperar la composicion de la vista previa.
        with self._lock:
            self._gestos.extend(resultado.gestos)
            self._ultima = InstantaneaJugadores(
                resultado.estados,
                (),
                self._ultima.vista,
                self._ultima.numero + 1,
                self._fps(),
                "activa",
                inicio_analisis=inicio_analisis,
            )
        if self._preparar_vista:
            vista = self._preparar_vista(imagen, resultado)
            with self._lock:
                self._ultima = replace(self._ultima, vista=vista)
        return resultado

    def _aplicar_ordenes(self) -> None:
        with self._lock:
            plazas, self._plazas_pendientes = self._plazas_pendientes, None
            recalibrar, self._recalibrar = self._recalibrar, False
        if plazas is not None:
            self._procesador.configurar(plazas)
        elif recalibrar:
            self._procesador.recalibrar()

    def _bucle(self) -> None:
        try:
            self._detector = self._crear_detector()
            self._fuente = self._crear_fuente()
            inicio = self._reloj()
            for indice, imagen in enumerate(self._fuente.fotogramas()):
                if self._parar.is_set():
                    break
                self.procesar(imagen, indice, self._reloj() - inicio)
            self._publicar_fase("detenida")
        except Exception as error:  # la ventana debe enterarse en vez de colgarse
            self._publicar_fase("error", f"{type(error).__name__}: {error}")
        finally:
            if self._fuente is not None:
                self._fuente.cerrar()
            if self._detector is not None:
                self._detector.cerrar()

    def _publicar_fase(self, fase: str, error: str = "") -> None:
        with self._lock:
            self._ultima = replace(self._ultima, fps=0.0, fase=fase, error=error)

    def _fps(self) -> float:
        if len(self._tiempos) < 2:
            return 0.0
        transcurrido = self._tiempos[-1] - self._tiempos[0]
        return (len(self._tiempos) - 1) / transcurrido if transcurrido > 0 else 0.0
