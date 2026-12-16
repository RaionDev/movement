"""Servidor HTTP + SSE local para ejecutar Carrera Movement 3D en WebGL2."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import tempfile
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter

from .sesion_carrera_3d import SesionCarrera3D

_LOG = logging.getLogger(__name__)
_WEB_DIR = Path(__file__).with_name("web3d")
_ARCHIVOS_ESTATICOS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/estilos.css": ("estilos.css", "text/css; charset=utf-8"),
    "/motor3d.js": ("motor3d.js", "application/javascript; charset=utf-8"),
    "/modelos3d.js": ("modelos3d.js", "application/javascript; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
}
_LIMITE_COMANDO = 65536
_RUTAS_NAVEGADOR = (
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
)


def _buscar_navegador_app() -> Path | None:
    for ruta in _RUTAS_NAVEGADOR:
        if ruta.is_file():
            return ruta
    for nombre in ("msedge", "chrome", "google-chrome", "chromium", "chromium-browser"):
        encontrado = shutil.which(nombre)
        if encontrado:
            return Path(encontrado)
    return None


class _ServidorHTTP(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, direccion: tuple[str, int], sesion: SesionCarrera3D) -> None:
        self.sesion = sesion
        self.evento_detener = threading.Event()
        super().__init__(direccion, _ManejadorCarrera3D)


class _ManejadorCarrera3D(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        _LOG.debug(format, *args)

    def do_GET(self) -> None:  # noqa: N802
        ruta = self.path.split("?", 1)[0]
        if ruta in _ARCHIVOS_ESTATICOS:
            nombre, tipo = _ARCHIVOS_ESTATICOS[ruta]
            self._enviar_archivo(_WEB_DIR / nombre, tipo)
            return
        if ruta == "/estado":
            cuerpo = json.dumps(
                self.server.sesion.estado_publico(), ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            self._enviar_bytes(HTTPStatus.OK, "application/json; charset=utf-8", cuerpo)
            return
        if ruta == "/camara.jpg":
            imagen = self.server.sesion.imagen_camara_jpeg()
            if imagen is None:
                self._enviar_bytes(HTTPStatus.NO_CONTENT, "image/jpeg", b"")
            else:
                self._enviar_bytes(HTTPStatus.OK, "image/jpeg", imagen)
            return
        if ruta == "/eventos":
            self._enviar_sse()
            return
        self._enviar_bytes(HTTPStatus.NOT_FOUND, "text/plain; charset=utf-8", b"No encontrado")

    def do_POST(self) -> None:  # noqa: N802
        ruta = self.path.split("?", 1)[0]
        if ruta == "/salir":
            self._enviar_bytes(
                HTTPStatus.OK, "application/json; charset=utf-8", b'{"ok":true}'
            )
            self.server.evento_detener.set()
            self.server.sesion.despertar_esperas()
            return
        if ruta != "/comando":
            self._enviar_bytes(HTTPStatus.NOT_FOUND, "text/plain; charset=utf-8", b"No encontrado")
            return
        try:
            largo = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._enviar_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Longitud inválida"})
            return
        if not 0 < largo <= _LIMITE_COMANDO:
            self._enviar_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Cuerpo inválido"})
            return
        try:
            datos = json.loads(self.rfile.read(largo).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._enviar_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON inválido"})
            return
        if not isinstance(datos, dict):
            self._enviar_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Se esperaba objeto"})
            return
        resultado = self.server.sesion.aplicar_comando(datos)
        estado = HTTPStatus.OK if resultado.get("ok") else HTTPStatus.BAD_REQUEST
        self._enviar_json(estado, resultado)

    def _enviar_archivo(self, ruta: Path, tipo: str) -> None:
        if not ruta.is_file():
            self._enviar_bytes(HTTPStatus.NOT_FOUND, "text/plain; charset=utf-8", b"No encontrado")
            return
        self._enviar_bytes(HTTPStatus.OK, tipo, ruta.read_bytes())

    def _enviar_json(self, estado: HTTPStatus, carga: dict) -> None:
        cuerpo = json.dumps(carga, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self._enviar_bytes(estado, "application/json; charset=utf-8", cuerpo)

    def _enviar_bytes(self, estado: HTTPStatus, tipo: str, cuerpo: bytes) -> None:
        self.send_response(estado)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.end_headers()
        if cuerpo:
            self.wfile.write(cuerpo)

    def _enviar_sse(self) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        detener = self.server.evento_detener
        sesion = self.server.sesion
        version = sesion.version_actual()
        while not detener.is_set():
            try:
                carga = json.dumps(
                    sesion.estado_publico(), ensure_ascii=False, separators=(",", ":")
                )
                self.wfile.write(f"data: {carga}\n\n".encode())
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                break
            version = sesion.esperar_cambio(version, 1.0 / 60.0, detener)


class ServidorCarrera3D:
    """Sirve la interfaz WebGL2 local y avanza la carrera a 60 Hz."""

    def __init__(
        self,
        sesion: SesionCarrera3D,
        puerto: int = 0,
        abrir_navegador: bool = True,
    ) -> None:
        self._sesion = sesion
        self._puerto = puerto
        self._abrir_navegador = abrir_navegador
        self._servidor: _ServidorHTTP | None = None
        self._hilo_http: threading.Thread | None = None
        self._hilo_sim: threading.Thread | None = None
        self._proceso_ventana: subprocess.Popen | None = None
        self._perfil_temporal: Path | None = None
        self._cerrado = False

    @property
    def url(self) -> str:
        if self._servidor is None:
            raise RuntimeError("El servidor aún no está iniciado")
        _, puerto = self._servidor.server_address
        return f"http://127.0.0.1:{puerto}"

    def iniciar_en_segundo_plano(self) -> str:
        if self._servidor is not None:
            return self.url
        self._cerrado = False
        self._servidor = _ServidorHTTP(("127.0.0.1", self._puerto), self._sesion)
        self._sesion.iniciar()
        self._hilo_http = threading.Thread(
            target=self._servidor.serve_forever,
            kwargs={"poll_interval": 0.2},
            name="carrera3d-http",
            daemon=True,
        )
        self._hilo_sim = threading.Thread(
            target=self._bucle_simulacion,
            name="carrera3d-sim",
            daemon=True,
        )
        self._hilo_http.start()
        self._hilo_sim.start()
        return self.url

    def _abrir_ventana(self, url: str) -> None:
        navegador = _buscar_navegador_app()
        if navegador is not None:
            perfil = Path(tempfile.mkdtemp(prefix="movement_3d_"))
            try:
                self._proceso_ventana = subprocess.Popen(
                    [
                        str(navegador),
                        f"--app={url}",
                        "--window-size=1280,780",
                        "--no-first-run",
                        "--no-default-browser-check",
                        f"--user-data-dir={perfil}",
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                self._perfil_temporal = perfil
                return
            except OSError:
                shutil.rmtree(perfil, ignore_errors=True)
        webbrowser.open(url)

    def ejecutar(self) -> None:
        url = self.iniciar_en_segundo_plano()
        _LOG.info("Carrera 3D disponible en %s (Ctrl+C para salir)", url)
        print(f"Carrera 3D lista en: {url}")
        if self._abrir_navegador:
            self._abrir_ventana(url)
        try:
            assert self._servidor is not None
            while not self._servidor.evento_detener.wait(timeout=0.3):
                if (
                    self._proceso_ventana is not None
                    and self._proceso_ventana.poll() is not None
                ):
                    break
        except KeyboardInterrupt:
            pass
        finally:
            self.cerrar()

    def cerrar(self) -> None:
        if self._cerrado:
            return
        self._cerrado = True
        if self._servidor is not None:
            self._servidor.evento_detener.set()
            self._sesion.despertar_esperas()
            self._servidor.shutdown()
            self._servidor.server_close()
            self._servidor = None
        if self._hilo_sim is not None:
            self._hilo_sim.join(timeout=2.0)
            self._hilo_sim = None
        if self._hilo_http is not None:
            self._hilo_http.join(timeout=2.0)
            self._hilo_http = None
        if self._proceso_ventana is not None:
            if self._proceso_ventana.poll() is None:
                self._proceso_ventana.terminate()
                try:
                    self._proceso_ventana.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    self._proceso_ventana.kill()
                    self._proceso_ventana.wait(timeout=1.0)
            self._proceso_ventana = None
        if self._perfil_temporal is not None:
            shutil.rmtree(self._perfil_temporal, ignore_errors=True)
            self._perfil_temporal = None
        self._sesion.detener()

    def _bucle_simulacion(self) -> None:
        assert self._servidor is not None
        detener = self._servidor.evento_detener
        ultimo = perf_counter()
        while not detener.is_set():
            ahora = perf_counter()
            self._sesion.avanzar(ahora - ultimo, ahora)
            ultimo = ahora
            detener.wait(timeout=1.0 / 60.0)
