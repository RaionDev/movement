"""El diagnóstico registra bloqueos del ciclo aunque el dibujo sea rápido."""

from __future__ import annotations

import json

from movement.presentacion.rendimiento_carrera import RegistroRendimiento


def test_registra_pausa_del_ciclo_y_distingue_la_perdida_de_foco(tmp_path):
    registro = RegistroRendimiento()
    registro.fotograma(50, 1010, 2)
    registro.foco(38)
    ruta = tmp_path / "carrera.log"
    registro.guardar(ruta)
    eventos = json.loads(ruta.read_text(encoding="utf-8"))
    assert eventos[0] == {"evento": "tiron", "restante_s": 50, "intervalo_ms": 1010, "dibujo_ms": 2}
    assert eventos[1] == {"evento": "perdida_foco", "restante_s": 38}


def test_no_registra_fotogramas_normales_y_limita_la_memoria(tmp_path):
    registro = RegistroRendimiento()
    registro.fotograma(50, 17, 2)
    ruta = tmp_path / "carrera.log"
    registro.guardar(ruta)
    assert json.loads(ruta.read_text(encoding="utf-8")) == []
    for _ in range(500):
        registro.fotograma(30, 1000, 200)
    registro.guardar(ruta)
    assert len(json.loads(ruta.read_text(encoding="utf-8"))) == 300


def test_bloqueo_no_adelanta_obstaculos_y_reanuda_sin_recuperar_tiempo():
    from movement.dominio.servicios.carrera import Carrera, ObstaculoCarrera
    from movement.presentacion.rendimiento_carrera import ProtectorFluidez

    carrera = Carrera(1)
    carrera.obstaculos = (ObstaculoCarrera(0.04, 1, "bloque"),)
    carrera.monedas = ()
    protector = ProtectorFluidez()
    carrera.avanzar(protector.paso(1.2))
    assert carrera.tiempo == 0
    assert carrera.corredores[0].choques == 0
    assert protector.motivo
    for _ in range(20):
        carrera.avanzar(protector.paso(0.016))
    assert carrera.tiempo == 0
    carrera.avanzar(protector.paso(0.04))
    assert not protector.motivo
    assert carrera.tiempo == 0.04


def test_camara_atrasada_detiene_incluso_con_dibujo_fluido():
    from movement.presentacion.rendimiento_carrera import ProtectorFluidez

    protector = ProtectorFluidez()
    for _ in range(100):
        assert protector.paso(0.016, camara_atrasada=True) == 0
    assert protector.motivo == "Esperando cámara"
    assert protector.paso(0.016) == 0
    assert protector.paso(0.2) == 0  # Otro tirón reinicia la espera.
    for _ in range(22):
        paso = protector.paso(0.016)
    assert paso == 0.016
    assert protector.paso(0.07) == 0.05


def test_limite_cpu_deja_margen_en_equipos_pequenos_y_grandes(monkeypatch):
    import sys
    from types import SimpleNamespace

    from movement.infraestructura.detector_yolo import _limitar_hilos_cpu

    llamadas = []
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(set_num_threads=llamadas.append))
    for nucleos in (1, 2, 4, 8, 32):
        monkeypatch.setattr("os.cpu_count", lambda cantidad=nucleos: cantidad)
        _limitar_hilos_cpu()
    assert llamadas == [1, 1, 2, 4, 4]
