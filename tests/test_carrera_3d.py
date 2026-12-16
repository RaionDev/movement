"""Pruebas de sesion, servidor HTTP/SSE y CLI del modo 3D liviano."""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from PIL import Image

from movement.aplicacion.casos_uso.guardar_jugadores import GuardarJugadores
from movement.aplicacion.casos_uso.procesar_jugadores import EstadoJugador
from movement.aplicacion.casos_uso.seguir_jugadores import InstantaneaJugadores
from movement.dominio.servicios.carrera import Carrera, ObstaculoCarrera
from movement.infraestructura.jugadores_json import JugadoresJSON
from movement.presentacion.cli_carrera import _parsear
from movement.presentacion.servidor_carrera_3d import ServidorCarrera3D
from movement.presentacion.sesion_carrera_3d import SesionCarrera3D


def test_sesion_3d_flujo_completo_de_torneo_y_marcas(tmp_path: Path) -> None:
    reloj = [0.0]
    registros = GuardarJugadores(JugadoresJSON(tmp_path / "jugadores.json"))

    def crear_carrera(jugadores: int, semilla: int = 7) -> Carrera:
        carrera = Carrera(jugadores, duracion=6.0, semilla=semilla)
        carrera.obstaculos = (ObstaculoCarrera(1.0, 1, "bloque"),)
        carrera.monedas = ()
        return carrera

    sesion = SesionCarrera3D(
        crear_carrera,
        jugadores=2,
        registros=registros,
        reloj=lambda: reloj[0],
    )
    assert sesion.estado_publico()["fase"] == "menu"

    # Inscribir torneo de 2 participantes (es directamente la final).
    res = sesion.aplicar_comando({
        "tipo": "comenzar_torneo",
        "por_tanda": 2,
        "participantes": [
            {"nombre": "Ana", "avatar": 0},
            {"nombre": "Luis", "avatar": 17},
        ],
    })
    assert res == {"ok": True}
    assert sesion.estado_publico()["fase"] == "espera"

    sesion.aplicar_comando({"tipo": "empezar_tanda"})
    assert sesion.estado_publico()["fase"] == "presentacion"
    ganador_esperado = sesion.estado_publico()["participantes"][0]["nombre"]

    # Avanzar presentación (3.0 s en pasos de 0.05 s)
    for _ in range(62):
        reloj[0] += 0.05
        sesion.avanzar(0.05, reloj[0])
    assert sesion.estado_publico()["fase"] == "corriendo"

    # Jugador 0 esquiva a la derecha; Jugador 1 se agacha sostenido sin esquivar.
    sesion.aplicar_comando({"tipo": "accion", "jugador": 0, "accion": "derecha"})
    sesion.aplicar_comando({"tipo": "accion", "jugador": 1, "accion": "agacharse"})
    sesion.aplicar_comando({"tipo": "sostener", "jugador": 1, "activo": True})

    for _ in range(120):
        reloj[0] += 0.05
        sesion.avanzar(0.05, reloj[0])

    estado = sesion.estado_publico()
    assert estado["fase"] == "llegada"
    assert estado["corredores"][0]["aciertos"] == 1
    assert estado["corredores"][1]["choques"] == 1
    assert estado["podio"][0]["nombre"] == ganador_esperado

    # Adelantar celebración hasta el podio final y comprobar guardado en disco.
    sesion.aplicar_comando({"tipo": "continuar"})
    assert sesion.estado_publico()["fase"] == "podio"
    assert registros.buscar("Ana", "teclado") is not None
    assert registros.buscar("Luis", "teclado") is not None

    # Repetir final (V) vuelve a la pantalla de espera.
    sesion.aplicar_comando({"tipo": "repetir"})
    assert sesion.estado_publico()["fase"] == "espera"

    # Volver al menú.
    sesion.aplicar_comando({"tipo": "menu"})
    assert sesion.estado_publico()["fase"] == "menu"


def test_sesion_3d_rechaza_comandos_invalidos() -> None:
    sesion = SesionCarrera3D(Carrera, jugadores=2)
    malo = sesion.aplicar_comando({
        "tipo": "comenzar_torneo",
        "por_tanda": 2,
        "participantes": [{"nombre": "Ana", "avatar": 0}, {"nombre": "Ana", "avatar": 1}],
    })
    assert malo["ok"] is False
    assert "diferentes" in malo["error"].lower()

    desconocido = sesion.aplicar_comando({"tipo": "volar"})
    assert desconocido["ok"] is False


def test_servidor_3d_http_y_sse_y_cierre_rapido(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("MOVEMENT_DATOS", str(tmp_path))
    sesion = SesionCarrera3D(Carrera, jugadores=2)
    servidor = ServidorCarrera3D(sesion, puerto=0, abrir_navegador=False)
    url = servidor.iniciar_en_segundo_plano()
    try:
        for ruta, esperado in (
            ("/", "Movement"),
            ("/estilos.css", "--fondo"),
            ("/motor3d.js", "Motor3D"),
            ("/modelos3d.js", "Modelos3D"),
            ("/app.js", "EventSource"),
        ):
            with urllib.request.urlopen(url + ruta, timeout=3) as resp:
                assert resp.status == 200
                assert esperado in resp.read().decode("utf-8")

        with urllib.request.urlopen(url + "/estado", timeout=3) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
            assert datos["fase"] == "menu"
            assert len(datos["avatares"]) == 18
            assert datos["avatares"][17] == "Dash"

        with urllib.request.urlopen(url + "/camara.jpg", timeout=3) as resp:
            assert resp.status == 204

        req = urllib.request.Request(
            url + "/comando",
            data=json.dumps({
                "tipo": "comenzar_torneo",
                "por_tanda": 2,
                "participantes": [
                    {"nombre": "Ana", "avatar": 0},
                    {"nombre": "Luis", "avatar": 17},
                ],
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            assert json.loads(resp.read().decode("utf-8"))["ok"] is True

        # Probar comando inválido devuelve 400.
        req_bad = urllib.request.Request(
            url + "/comando",
            data=b'{"tipo":"invalido"}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(req_bad, timeout=3)
        assert exc.value.code == 400

        # Probar conexión SSE abierta y verificar que cerrar() no se bloquea.
        with urllib.request.urlopen(url + "/eventos", timeout=3) as sse:
            linea = sse.readline().decode("utf-8")
            assert linea.startswith("data: ")
            evento = json.loads(linea[6:])
            assert evento["fase"] == "espera"
    finally:
        servidor.cerrar()


def test_cli_carrera_usa_3d_por_defecto_y_acepta_2d() -> None:
    por_defecto = _parsear([])
    assert por_defecto.modo_2d is False
    assert por_defecto.puerto == 0
    assert por_defecto.sin_navegador is False
    assert por_defecto.rapido is False

    en_2d = _parsear(
        ["--2d", "--jugadores", "2", "--puerto", "8080", "--sin-navegador", "--rapido"]
    )
    assert en_2d.modo_2d is True
    assert en_2d.jugadores == 2
    assert en_2d.puerto == 8080
    assert en_2d.sin_navegador is True
    assert en_2d.rapido is True


class _ControlSimulado:
    def __init__(self) -> None:
        self.actual = InstantaneaJugadores(fase="activa", numero=0)

    def iniciar(self) -> None:
        pass

    def detener(self) -> None:
        pass

    def configurar(self, plazas: int) -> None:
        pass

    def recalibrar(self) -> None:
        pass

    def tomar(self) -> InstantaneaJugadores:
        return self.actual


def test_sesion_3d_salta_dos_carriles_de_camara_en_un_solo_tick() -> None:
    reloj = [0.0]
    control = _ControlSimulado()
    sesion = SesionCarrera3D(Carrera, jugadores=1, control=control, reloj=lambda: reloj[0])
    sesion.aplicar_comando({
        "tipo": "comenzar_torneo",
        "por_tanda": 1,
        "participantes": [{"nombre": "Ana", "avatar": 0}],
    })
    sesion.aplicar_comando({"tipo": "empezar_tanda"})

    # Avanzar la presentacion completa (con camara es PRESENTACION_CAMARA = 5.0s).
    for _ in range(110):
        reloj[0] += 0.05
        control.actual = InstantaneaJugadores(
            fase="activa", numero=0, inicio_analisis=reloj[0]
        )
        sesion.avanzar(0.05, reloj[0])
    assert sesion.estado_publico()["fase"] == "corriendo"

    control.actual = InstantaneaJugadores(
        estados=(EstadoJugador(0, presente=True, calibrado=True, carril=0),),
        numero=1,
        fase="activa",
        inicio_analisis=reloj[0],
    )
    reloj[0] += 0.02
    sesion.avanzar(0.02, reloj[0])
    assert sesion.estado_publico()["corredores"][0]["carril"] == 0

    control.actual = InstantaneaJugadores(
        estados=(EstadoJugador(0, presente=True, calibrado=True, carril=2),),
        numero=2,
        fase="activa",
        inicio_analisis=reloj[0],
    )
    reloj[0] += 0.02
    sesion.avanzar(0.02, reloj[0])
    assert sesion.estado_publico()["corredores"][0]["carril"] == 2


def test_sesion_3d_comprime_miniatura_de_forma_perezosa_y_cacheada() -> None:
    reloj = [0.0]
    control = _ControlSimulado()
    img1 = Image.new("RGB", (64, 36), (10, 40, 80))
    control.actual = InstantaneaJugadores(vista=img1, numero=1, fase="activa")

    sesion = SesionCarrera3D(Carrera, jugadores=1, control=control, reloj=lambda: reloj[0])
    sesion.avanzar(0.02, 0.02)
    assert sesion._vista_jpeg is None

    jpeg1 = sesion.imagen_camara_jpeg()
    assert jpeg1 is not None and jpeg1.startswith(b"\xff\xd8")
    assert sesion.imagen_camara_jpeg() is jpeg1

    img2 = Image.new("RGB", (64, 36), (200, 30, 10))
    control.actual = InstantaneaJugadores(vista=img2, numero=2, fase="activa")
    sesion.avanzar(0.02, 0.04)
    jpeg2 = sesion.imagen_camara_jpeg()
    assert jpeg2 is not None and jpeg2.startswith(b"\xff\xd8") and jpeg2 != jpeg1


def test_esperar_cambio_despierta_inmediatamente_con_comando() -> None:
    sesion = SesionCarrera3D(Carrera, jugadores=2)
    v_inicial = sesion.version_actual()
    resultado: list[int] = []

    hilo = threading.Thread(
        target=lambda: resultado.append(sesion.esperar_cambio(v_inicial, timeout=5.0))
    )
    inicio = time.perf_counter()
    hilo.start()
    time.sleep(0.02)
    sesion.aplicar_comando({
        "tipo": "comenzar_torneo",
        "por_tanda": 2,
        "participantes": [{"nombre": "Ana", "avatar": 0}, {"nombre": "Luis", "avatar": 17}],
    })
    hilo.join(timeout=1.0)
    assert not hilo.is_alive()
    assert time.perf_counter() - inicio < 0.5
    assert resultado == [v_inicial + 1]


def test_post_salir_detiene_servidor_y_cierra_ventana_simulada(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("MOVEMENT_DATOS", str(tmp_path))
    sesion = SesionCarrera3D(Carrera, jugadores=2)
    servidor = ServidorCarrera3D(sesion, puerto=0, abrir_navegador=False)

    perfil_falso = tmp_path / "perfil_3d"
    perfil_falso.mkdir()

    class _ProcesoFalso:
        def __init__(self) -> None:
            self.vivo = True
            self.terminado = False

        def poll(self):
            return None if self.vivo else 0

        def terminate(self) -> None:
            self.terminado = True
            self.vivo = False

        def wait(self, timeout: float | None = None) -> int:
            return 0

        def kill(self) -> None:
            self.vivo = False

    proceso = _ProcesoFalso()
    servidor._proceso_ventana = proceso
    servidor._perfil_temporal = perfil_falso

    url = servidor.iniciar_en_segundo_plano()
    try:
        req = urllib.request.Request(url + "/salir", data=b"", method="POST")
        with urllib.request.urlopen(req, timeout=3) as resp:
            assert resp.status == 200
            assert json.loads(resp.read().decode("utf-8")) == {"ok": True}
        assert servidor._servidor.evento_detener.is_set()
    finally:
        servidor.cerrar()

    assert proceso.terminado is True
    assert not perfil_falso.exists()
    assert servidor._proceso_ventana is None
    assert servidor._perfil_temporal is None
