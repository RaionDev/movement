"""Adaptador de FuenteVideo basado en OpenCV (camara o archivo de video)."""
from __future__ import annotations

import threading
from collections.abc import Iterator

import cv2

from ..aplicacion.dto import ConfiguracionCamara
from ..dominio.puertos import FuenteVideo, Imagen

_ESPERA_MAXIMA = 2.0
"""Segundos sin fotograma nuevo tras los que se da la camara por agotada."""


class CamaraOpenCV(FuenteVideo):
    """Captura fotogramas de una camara local, siempre el mas reciente.

    La camara produce fotogramas a su ritmo y el detector consume mucho mas
    despacio. Leyendo en el mismo hilo se van encolando y cada fotograma que se
    analiza es mas viejo que el anterior: la latencia crece sin parar hasta que
    el juego responde con segundos de retraso. Aqui un hilo lee sin descanso y
    **descarta** lo que no se haya consumido, de modo que siempre se analiza lo
    que la camara ve ahora mismo.
    """

    def __init__(self, configuracion: ConfiguracionCamara) -> None:
        self._configuracion = configuracion
        self._captura: cv2.VideoCapture | None = None
        self._hilo: threading.Thread | None = None
        self._lock = threading.Lock()
        self._nuevo = threading.Event()
        self._parar = threading.Event()
        self._ultimo = None
        self.descartados = 0
        """Fotogramas que se han tirado por llegar mas rapido de lo que se consumen."""

    def _abrir(self) -> cv2.VideoCapture:
        cfg = self._configuracion
        # CAP_DSHOW evita los varios segundos de arranque del backend MSMF en Windows.
        captura = cv2.VideoCapture(cfg.indice, cv2.CAP_DSHOW)
        if not captura.isOpened():
            captura = cv2.VideoCapture(cfg.indice)
        if not captura.isOpened():
            raise RuntimeError(
                f"No se pudo abrir la camara con indice {cfg.indice}. "
                "Revisa que no este en uso por otra aplicacion."
            )
        captura.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.ancho)
        captura.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.alto)
        captura.set(cv2.CAP_PROP_FPS, cfg.fps)
        captura.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return captura

    def fotogramas(self) -> Iterator[Imagen]:
        self._captura = self._abrir()
        if not self._configuracion.lectura_en_hilo:
            yield from self._fotogramas_directos()
            return

        self._parar.clear()
        self._hilo = threading.Thread(target=self._leer_sin_parar, daemon=True)
        self._hilo.start()
        try:
            while not self._parar.is_set():
                if not self._nuevo.wait(timeout=_ESPERA_MAXIMA):
                    break  # la camara dejo de entregar fotogramas
                with self._lock:
                    imagen = self._ultimo
                    self._nuevo.clear()
                if imagen is None:
                    break
                yield imagen
        finally:
            self.cerrar()

    def _fotogramas_directos(self) -> Iterator[Imagen]:
        """Lectura sincrona, sin hilo. Util para depurar la captura."""
        try:
            captura = self._captura
            while captura is not None and not self._parar.is_set():
                leido, imagen = captura.read()
                if not leido:
                    break
                yield self._orientar(imagen)
        finally:
            self.cerrar()

    def _leer_sin_parar(self) -> None:
        captura = self._captura
        while not self._parar.is_set() and captura is not None:
            leido, imagen = captura.read()
            if not leido:
                with self._lock:
                    self._ultimo = None
                    self._nuevo.set()
                return
            imagen = self._orientar(imagen)
            with self._lock:
                if self._nuevo.is_set():
                    # El anterior no se llego a consumir: se tira sin miramientos.
                    self.descartados += 1
                self._ultimo = imagen
                # Publicar imagen y aviso juntos evita volver a entregar la misma
                # imagen si el consumidor limpia el evento entre ambas operaciones.
                self._nuevo.set()

    def _orientar(self, imagen: Imagen) -> Imagen:
        return cv2.flip(imagen, 1) if self._configuracion.espejo else imagen

    def cerrar(self) -> None:
        self._parar.set()
        self._nuevo.set()
        hilo = self._hilo
        if hilo is not None and hilo is not threading.current_thread():
            hilo.join(timeout=1.0)
            if not hilo.is_alive():
                self._hilo = None
        if self._captura is not None and (hilo is None or not hilo.is_alive()):
            self._captura.release()
            self._captura = None


class VideoArchivoOpenCV(FuenteVideo):
    """Reproduce un archivo de video, util para depurar sin camara."""

    def __init__(self, ruta: str, espejo: bool = False, en_bucle: bool = False) -> None:
        self._ruta = ruta
        self._espejo = espejo
        self._en_bucle = en_bucle
        self._captura: cv2.VideoCapture | None = None
        self._parar = threading.Event()
        self._lock = threading.Lock()

    def fotogramas(self) -> Iterator[Imagen]:
        self._parar.clear()
        with self._lock:
            self._captura = cv2.VideoCapture(self._ruta)
            if not self._captura.isOpened():
                raise RuntimeError(f"No se pudo abrir el video: {self._ruta}")
        try:
            fallos_seguidos = 0
            while not self._parar.is_set():
                with self._lock:
                    captura = self._captura
                    if captura is None:
                        break
                    leido, imagen = captura.read()
                    if not leido:
                        if not self._en_bucle or fallos_seguidos >= 1:
                            break
                        fallos_seguidos += 1
                        captura.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        continue
                    fallos_seguidos = 0
                yield cv2.flip(imagen, 1) if self._espejo else imagen
        finally:
            self.cerrar()

    def cerrar(self) -> None:
        self._parar.set()
        with self._lock:
            if self._captura is not None:
                self._captura.release()
                self._captura = None
