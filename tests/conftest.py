"""Utilidades compartidas por las pruebas: construccion de poses sinteticas."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from movement.dominio.entidades import Pose, Punto, PuntoClave  # noqa: E402


def construir_pose(
    centro_x: float = 320.0,
    centro_y: float = 240.0,
    altura_torso: float = 100.0,
    ancho_hombros: float = 80.0,
    confianza: float = 0.9,
    inclinacion: float = 0.0,
    confianza_caderas: float | None = None,
) -> Pose:
    """Crea una pose valida centrada en (centro_x, centro_y).

    `inclinacion` desplaza los hombros respecto a las caderas en fracciones de
    la altura del torso, que es justo como lo mide el dominio: 0.3 equivale a
    inclinarse claramente hacia un lado sin mover los pies.

    `confianza_caderas` permite simular que las caderas quedan fuera del
    encuadre: el detector las inventa con confianza muy baja.

    Solo se detallan los puntos del torso, que son los que usa el dominio;
    el resto se coloca de forma coherente para que el dibujo tenga sentido.
    """
    conf_caderas = confianza if confianza_caderas is None else confianza_caderas
    mitad = altura_torso / 2.0
    y_hombros = centro_y - mitad
    y_caderas = centro_y + mitad
    dx = ancho_hombros / 2.0
    # El centro del cuerpo se mantiene en centro_x: los hombros van hacia un
    # lado y las caderas hacia el otro, como al inclinarse de verdad.
    sesgo = inclinacion * altura_torso / 2.0
    centro_hombros_x = centro_x + sesgo
    centro_caderas_x = centro_x - sesgo

    puntos = [Punto(centro_x, y_hombros - 30, confianza) for _ in range(len(PuntoClave))]
    puntos[PuntoClave.HOMBRO_IZQ] = Punto(centro_hombros_x - dx, y_hombros, confianza)
    puntos[PuntoClave.HOMBRO_DER] = Punto(centro_hombros_x + dx, y_hombros, confianza)
    puntos[PuntoClave.CADERA_IZQ] = Punto(centro_caderas_x - dx * 0.7, y_caderas, conf_caderas)
    puntos[PuntoClave.CADERA_DER] = Punto(centro_caderas_x + dx * 0.7, y_caderas, conf_caderas)
    puntos[PuntoClave.RODILLA_IZQ] = Punto(centro_x - dx * 0.7, y_caderas + mitad, confianza)
    puntos[PuntoClave.RODILLA_DER] = Punto(centro_x + dx * 0.7, y_caderas + mitad, confianza)
    return Pose(puntos=puntos)


@pytest.fixture
def pose_neutra() -> Pose:
    return construir_pose()


def construir_pose_brazos(gesto: str, **parametros) -> Pose:
    pose = construir_pose(**parametros)
    puntos = list(pose.puntos)
    centro = pose.centro_hombros
    ancho = pose.ancho_hombros
    altura, separacion = {
        "recalibrar": (-1.0, 0.7),
        "espacio": (0.4, 0.1),
        "reposo": (1.0, 0.7),
    }[gesto]
    for clave, signo in ((PuntoClave.MUNECA_IZQ, -1), (PuntoClave.MUNECA_DER, 1)):
        puntos[clave] = Punto(
            centro.x + signo * ancho * separacion, centro.y + ancho * altura,
            centro.confianza,
        )
    return Pose(puntos)
