"""Récords persistentes, identidad y recuperación ante fallos del archivo."""
from __future__ import annotations

import pytest

from movement.aplicacion.casos_uso.guardar_jugadores import GuardarJugadores
from movement.dominio.servicios.carrera import Carrera, ObstaculoCarrera
from movement.dominio.servicios.marcas import comparar_marca
from movement.dominio.servicios.torneo import Participante
from movement.infraestructura.jugadores_json import JugadoresJSON


@pytest.mark.parametrize("antes,puntos,texto", [
    (None, -20, "Primera marca: -20 pts"),
    (-20, -10, "¡Nuevo récord! +10 pts (-10)"),
    (20, 20, "Récord igualado: 20 pts"),
    (20, 10, "Récord: 20 · A 10 pts"),
])
def test_comparacion(antes, puntos, texto):
    assert comparar_marca(antes, puntos) == texto


def test_guardar_reabrir_y_conservar_mejores_marcas(tmp_path):
    repo = JugadoresJSON(tmp_path / "datos" / "jugadores.json")
    servicio = GuardarJugadores(repo)
    ana = Participante("Ana", 0)
    servicio.inscribir([ana], "teclado")
    assert servicio.buscar(" ANA ", "teclado").puntos is None
    servicio.registrar([(ana, -20, 3, 4)], "teclado")
    servicio = GuardarJugadores(repo)
    avisos = servicio.registrar([(Participante("ana", 2), -10, 1, 2)], "teclado")
    assert "Nuevo récord" in avisos["ana"]
    marca = GuardarJugadores(repo).buscar("Ana", "teclado")
    assert (marca.puntos, marca.carreras, marca.monedas, marca.racha, marca.avatar) == (
        -10, 2, 3, 4, 2)
    assert len(repo.cargar()) == 1
    servicio.inscribir([ana], "teclado")
    assert servicio.buscar("Ana", "teclado").carreras == 2


def test_modalidades_independientes(tmp_path):
    servicio = GuardarJugadores(JugadoresJSON(tmp_path / "jugadores.json"))
    ana = Participante("Ana", 0)
    servicio.registrar([(ana, 100, 0, 0)], "teclado")
    avisos = servicio.registrar([(ana, 5, 0, 0)], "camara")
    assert "Primera marca" in avisos["Ana"]
    assert servicio.buscar("Ana", "teclado").puntos == 100
    assert servicio.buscar("Ana", "camara").puntos == 5


@pytest.mark.parametrize("contenido", ['{', '{"version": 9}',
    '{"version": 1, "jugadores": [{"nombre": "Ana"}]}'])
def test_archivo_danado_no_se_sobrescribe(tmp_path, contenido):
    ruta = tmp_path / "jugadores.json"
    ruta.write_text(contenido, encoding="utf-8")
    servicio = GuardarJugadores(JugadoresJSON(ruta))
    assert servicio.error
    servicio.inscribir([Participante("Ana", 0)], "teclado")
    assert ruta.read_text(encoding="utf-8") == contenido


def test_fallo_de_escritura_conserva_archivo_y_avisa(tmp_path, monkeypatch):
    ruta = tmp_path / "jugadores.json"
    servicio = GuardarJugadores(JugadoresJSON(ruta))
    ana = Participante("Ana", 0)
    servicio.inscribir([ana], "teclado")
    original = ruta.read_bytes()

    def fallar(*args):
        raise OSError("Disco no disponible")

    monkeypatch.setattr("movement.infraestructura.jugadores_json.os.replace", fallar)
    servicio.registrar([(ana, 100, 2, 3)], "teclado")
    assert servicio.error
    assert ruta.read_bytes() == original
    assert servicio.buscar("Ana", "teclado").puntos == 100
    assert list(tmp_path.iterdir()) == [ruta]


def test_mejor_racha_sobrevive_al_choque():
    carrera = Carrera(1)
    carrera.monedas = ()
    carrera.obstaculos = (ObstaculoCarrera(1, 0, "bloque"),
                         ObstaculoCarrera(2, 0, "bloque"),
                         ObstaculoCarrera(3, 1, "bloque"))
    carrera.avanzar(3)
    assert carrera.corredores[0].racha == 0
    assert carrera.corredores[0].mejor_racha == 2
