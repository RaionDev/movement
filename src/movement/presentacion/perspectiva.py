"""Geometría de la pista y ambientes del recorrido, compartidos por todo el dibujo."""

from __future__ import annotations

from dataclasses import dataclass

ALTURA_CIELO = 62
"""Píxeles de cielo sobre el horizonte, en cada pista."""

DESBORDE_SUELO = 20
"""El suelo sigue por debajo del corredor: no queda franja vacía bajo las patas."""

BIOMAS = ("Bosque", "Campo", "Atardecer")
PASOS_TRANSICION = 12
"""Fondos distintos por transición: suficientes para que el cambio se vea continuo."""

_TRANSICIONES = ((0.36, 0.14), (0.64, 0.14))
"""(inicio, duración) de bosque→campo y campo→atardecer, en fracción de carrera."""


@dataclass(frozen=True)
class Perspectiva:
    """Convierte (lateral, profundidad) en píxeles; la colisión no depende de esto."""

    x: float
    ancho: float
    arriba: float
    abajo: float

    @property
    def centro(self) -> float:
        return self.x + self.ancho / 2

    @property
    def horizonte(self) -> float:
        return self.arriba + ALTURA_CIELO

    @property
    def alto(self) -> float:
        return self.abajo - self.horizonte

    def punto(self, lateral: float, z: float) -> tuple[float, float]:
        """`lateral` de -1 a 1 sobre el ancho de la pista; `z` 0 horizonte, 1 corredor."""
        return (
            self.centro + lateral * self.ancho * (0.09 + z * 0.91) / 2,
            self.horizonte + z * self.alto,
        )


def _suave(valor: float) -> float:
    valor = max(0.0, min(1.0, valor))
    return valor * valor * (3 - 2 * valor)


def paso_fondo(progreso: float) -> int:
    """Fondo pre-renderizado que toca: 0 bosque, 12 campo, 24 atardecer."""
    paso = 0
    for inicio, duracion in _TRANSICIONES:
        paso += round(_suave((progreso - inicio) / duracion) * PASOS_TRANSICION)
    return paso


def pesos_bioma(paso: int) -> tuple[float, float, float]:
    """Mezcla (bosque, campo, atardecer) de un paso de fondo."""
    if paso <= PASOS_TRANSICION:
        campo = paso / PASOS_TRANSICION
        return 1 - campo, campo, 0.0
    tarde = (paso - PASOS_TRANSICION) / PASOS_TRANSICION
    return 0.0, 1 - tarde, tarde


def bioma(progreso: float) -> int:
    """Ambiente dominante en ese momento de la carrera."""
    pesos = pesos_bioma(paso_fondo(progreso))
    return max(range(3), key=pesos.__getitem__)


TOTAL_PASOS = 2 * PASOS_TRANSICION + 1
MARCAS_BIOMA = tuple(inicio + duracion / 2 for inicio, duracion in _TRANSICIONES)
"""Momento (fracción de carrera) en que cambia el ambiente dominante."""
