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
