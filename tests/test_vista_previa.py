"""La guía conserva el centro aunque el esqueleto se mueva o desaparezca."""
from __future__ import annotations

import numpy as np
from conftest import construir_pose

from movement.aplicacion.casos_uso.procesar_jugadores import EstadoJugador, ResultadoJugadores
from movement.dominio.entidades import FotogramaAnalizado, PersonaDetectada, Punto
from movement.infraestructura.vista_previa import VistaPreviaJugadores


def test_marca_fija_y_punto_actual_sin_modificar_fotograma():
    imagen = np.zeros((108, 192, 3), dtype=np.uint8)
    persona = PersonaDetectada(1, construir_pose(centro_x=110, centro_y=60), 0.9)
    estado = EstadoJugador(0, presente=True, calibrado=True, persona=persona,
                           referencia=Punto(80, 40, 1))
    fotograma = FotogramaAnalizado(0, 0, [persona], ancho=192, alto=108)
    vista = VistaPreviaJugadores(("#50edbe",))
    salida = np.asarray(vista(imagen, ResultadoJugadores((estado,), (), fotograma)))
    assert tuple(salida[40, 110]) == (255, 255, 255)
    assert tuple(salida[0, 80]) == (80, 237, 190)
    assert not imagen.any()
    ausente = EstadoJugador(0, referencia=estado.referencia)
    vacio = FotogramaAnalizado(1, 0.1, [], ancho=192, alto=108)
    salida = np.asarray(vista(imagen, ResultadoJugadores((ausente,), (), vacio)))
    assert tuple(salida[0, 80]) == (80, 237, 190)
    assert not salida[40, 110].any()
