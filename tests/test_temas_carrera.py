"""Escenarios por fase, sin cambiar el trazado ni la identidad de los obstáculos."""
from __future__ import annotations

import numpy as np
import pytest

from movement.dominio.servicios.torneo import Participante, Torneo
from movement.presentacion.pintor_entorno import PintorEntorno, pintar_fondo
from movement.presentacion.temas_carrera import tema_ronda


@pytest.mark.parametrize("cantidad,por_tanda,tema", [
    (12, 3, "natural"), (7, 3, "cumbres"), (3, 3, "festival"), (3, 1, "natural"),
])
def test_escenario_segun_fase_real(cantidad, por_tanda, tema):
    torneo = Torneo([Participante(f"Persona {i}", i) for i in range(cantidad)], por_tanda)
    assert tema_ronda(torneo.nombre_ronda) == tema


def test_fondos_distintos_opacos_y_camino_conservado():
    fondos = [np.asarray(pintar_fondo(192, 320, 0, tema))
              for tema in ("natural", "cumbres", "festival")]
    assert all(f.shape == (320, 192, 3) for f in fondos)
    assert not np.array_equal(fondos[0][:62], fondos[1][:62])
    assert not np.array_equal(fondos[1][:62], fondos[2][:62])
    # El mismo sendero marrón conserva la lectura de obstáculos y carriles.
    for fondo in fondos:
        camino = fondo[200:300, 80:110].mean(axis=(0, 1))
        assert camino[0] > camino[1] > camino[2]


def test_cambiar_tema_invalida_fondos_pero_conserva_sprites():
    pintor = PintorEntorno(None)
    try:
        pintor._tk = {("fondo", 192, 320, 0, "natural"): object(), ("arbol", 0): object()}
        pintor._tamano_fondo = (192, 320)
        pintor.elegir_tema("cumbres")
        assert pintor._tamano_fondo is None
        assert list(pintor._tk) == [("arbol", 0)]
        assert pintor.tema == "cumbres"
        with pytest.raises(ValueError):
            pintor.elegir_tema("inexistente")
    finally:
        pintor.cerrar()
