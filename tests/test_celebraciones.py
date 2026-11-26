"""Cada avatar celebra la llegada a su manera."""
from __future__ import annotations

import pytest

from movement.dominio.servicios.torneo import TOTAL_AVATARES
from movement.presentacion.personajes_carrera import (
    CELEBRACIONES,
    dibujar_avatar,
    pose_celebracion,
)


class LienzoContador:
    def __init__(self) -> None:
        self.figuras = 0

    def __getattr__(self, nombre: str):
        if nombre.startswith("create_"):
            return lambda *coordenadas, **opciones: self._sumar()
        raise AttributeError(nombre)

    def _sumar(self) -> None:
        self.figuras += 1


def poses(indice: int, ganador: bool = True):
    return [pose_celebracion(indice, t / 20, ganador) for t in range(60)]


def test_cada_avatar_tiene_celebracion_y_hay_variedad() -> None:
    assert len(CELEBRACIONES) == TOTAL_AVATARES
    assert len(set(CELEBRACIONES)) >= 7


def test_el_perro_da_vueltas_persiguiendo_la_cola() -> None:
    giros = [pose.giro for pose in poses(0)]
    # Se le ve de frente y de espaldas (giro negativo: la espalda reflejada).
    assert min(giros) < -0.9 and max(giros) > 0.9
    assert {pose.de_frente for pose in poses(0)} == {True, False}


def test_el_buho_flota_con_las_alas_abiertas() -> None:
    assert all(pose.estilo == "alas" and pose.elevacion > 0 for pose in poses(7))
    assert all(pose.en_el_aire for pose in poses(7))


def test_el_robot_baila_de_un_lado_a_otro() -> None:
    assert {pose.desplazamiento for pose in poses(10)} == {-7, 0, 7}


def test_el_ninja_aterriza_de_frente() -> None:
    pose = pose_celebracion(9, 1.2, True)
    assert pose.de_frente and pose.elevacion == pytest.approx(0, abs=1e-6)


def test_quien_gana_celebra_con_mas_energia() -> None:
    for indice in range(TOTAL_AVATARES):
        alto_ganador = max(p.elevacion for p in poses(indice, True))
        alto_resto = max(p.elevacion for p in poses(indice, False))
        assert alto_ganador >= alto_resto


@pytest.mark.parametrize("indice", range(TOTAL_AVATARES))
def test_todas_las_celebraciones_se_dibujan(indice: int) -> None:
    for pose in poses(indice)[::7]:
        lienzo = LienzoContador()
        dibujar_avatar(
            lienzo, indice, 100, 200, 1.0, False, pose.en_el_aire, "#50edbe",
            de_frente=pose.de_frente, giro=pose.giro, celebracion=pose.estilo,
        )
        assert lienzo.figuras > 10
