"""Seguimiento visual independiente; ni teclas ni cambios en la carrera."""
from __future__ import annotations

from dataclasses import replace

import pytest
from conftest import construir_pose
from test_celebraciones import LienzoContador

from movement.dominio.entidades import Pose, Punto, PuntoClave
from movement.presentacion.brazos_camara import leer_brazos, suavizar_brazo
from movement.presentacion.personajes_carrera import NOMBRES_AVATARES, dibujar_avatar


def pose_brazos():
    puntos = list(construir_pose().puntos)
    for clave, x, y in (
        (PuntoClave.HOMBRO_IZQ, 100, 100), (PuntoClave.CODO_IZQ, 80, 80),
        (PuntoClave.MUNECA_IZQ, 80, 50), (PuntoClave.HOMBRO_DER, 140, 100),
        (PuntoClave.CODO_DER, 150, 120), (PuntoClave.MUNECA_DER, 150, 140),
    ):
        puntos[clave] = Punto(x, y, 1)
    return Pose(puntos)


def test_brazos_independientes_y_espejo():
    pose = pose_brazos()
    izquierda, derecha = leer_brazos(pose)
    assert izquierda[3] < -24 < derecha[3]
    espejo = Pose([replace(p, x=240-p.x) for p in pose.puntos])
    izq_espejo, der_espejo = leer_brazos(espejo)
    assert izq_espejo[3] == derecha[3]
    assert der_espejo[3] == izquierda[3]


def test_mano_oculta_solo_desactiva_su_brazo():
    puntos = list(pose_brazos().puntos)
    puntos[PuntoClave.MUNECA_IZQ] = Punto(0, 0, 0)
    izquierda, derecha = leer_brazos(Pose(puntos))
    assert izquierda is None
    assert derecha is not None


def test_distancia_a_camara_no_cambia_brazos_del_avatar():
    pose = pose_brazos()
    lejos = Pose([replace(p, x=p.x*0.5, y=p.y*0.5) for p in pose.puntos])
    assert leer_brazos(pose) == leer_brazos(lejos)


def test_suavizado_no_avanza_durante_pausa():
    antes, despues = (0., 0., 0., 0.), (10., 20., 30., 40.)
    assert suavizar_brazo(antes, despues, 0) == antes
    actual = suavizar_brazo(antes, despues, 0.016)
    assert all(a < c < b for a, b, c in zip(antes, despues, actual, strict=True))


@pytest.mark.parametrize("indice", range(len(NOMBRES_AVATARES)))
def test_mover_brazos_no_agrega_figuras_por_avatar(indice):
    cantidades = []
    for brazos in (None, leer_brazos(pose_brazos()), (None, None)):
        lienzo = LienzoContador()
        dibujar_avatar(lienzo, indice, 100, 150, 0.5, False, False, "#50edbe", brazos=brazos)
        cantidades.append(lienzo.figuras)
    assert len(set(cantidades)) == 1
