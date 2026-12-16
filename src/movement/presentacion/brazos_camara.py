"""Postura visual de brazos; no participa en las decisiones de movimiento."""
from __future__ import annotations

import math

from ..dominio.entidades import Pose, PuntoClave

Brazo = tuple[float, float, float, float]
Brazos = tuple[Brazo | None, Brazo | None]


def leer_brazos(pose: Pose) -> Brazos:
    cadenas = [(PuntoClave.HOMBRO_IZQ, PuntoClave.CODO_IZQ, PuntoClave.MUNECA_IZQ),
               (PuntoClave.HOMBRO_DER, PuntoClave.CODO_DER, PuntoClave.MUNECA_DER)]
    if any(pose.punto(cadena[0]).confianza < 0.5 for cadena in cadenas):
        return None, None
    # Coincide con la imagen en espejo, no con la etiqueta anatómica de YOLO.
    cadenas.sort(key=lambda cadena: pose.punto(cadena[0]).x)
    resultado = []
    for lado, cadena in zip((-1, 1), cadenas, strict=True):
        hombro, codo, mano = (pose.punto(clave) for clave in cadena)
        puntos = (hombro, codo, mano)
        if any(p.confianza < 0.5 or not math.isfinite(p.x) or not math.isfinite(p.y)
               for p in puntos):
            resultado.append(None)
            continue
        dx, dy = codo.x - hombro.x, codo.y - hombro.y
        mx, my = mano.x - codo.x, mano.y - codo.y
        largo, antebrazo = math.hypot(dx, dy), math.hypot(mx, my)
        if min(largo, antebrazo) < 1:
            resultado.append(None)
            continue
        x, y = lado * 8 + dx / largo * 14, -24 + dy / largo * 14
        resultado.append((x, y, x + mx / antebrazo * 12, y + my / antebrazo * 12))
    return tuple(resultado)


def suavizar_brazo(anterior: Brazo, destino: Brazo, paso: float) -> Brazo:
    factor = 1 - math.exp(-min(0.05, max(0.0, paso)) / 0.08)
    return tuple(a + (b-a)*factor for a, b in zip(anterior, destino, strict=True))
