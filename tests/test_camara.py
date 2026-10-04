"""Captura con un doble de OpenCV, sin dispositivo ni librerias nativas."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

from movement.aplicacion.dto import ConfiguracionCamara


def test_publica_el_aviso_bajo_el_mismo_lock_que_la_imagen(monkeypatch) -> None:
    ruta = Path(__file__).parents[1] / "src/movement/infraestructura/camara_opencv.py"
    monkeypatch.setitem(sys.modules, "cv2", SimpleNamespace())
    spec = importlib.util.spec_from_file_location("movement.infraestructura.camara_prueba", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    camara = modulo.CamaraOpenCV(ConfiguracionCamara(espejo=False))
    lecturas = iter([(True, "imagen1"), (True, "imagen2"), (False, None)])
    camara._captura = SimpleNamespace(read=lambda: next(lecturas))
    publicadas = []

    class Aviso:
        def is_set(self):
            return bool(publicadas)

        def set(self):
            # Si el aviso se publica fuera del lock, un consumidor puede leer
            # la imagen y limpiar el aviso antes de que el productor lo active.
            assert camara._lock.locked()
            publicadas.append(camara._ultimo)

    camara._nuevo = Aviso()
    camara._leer_sin_parar()
    assert publicadas == ["imagen1", "imagen2", None]
    assert camara.descartados == 1
