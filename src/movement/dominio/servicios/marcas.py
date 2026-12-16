"""Perfiles locales y comparación de marcas personales por modalidad."""
from __future__ import annotations

from dataclasses import dataclass, replace

from .torneo import Participante


def clave_nombre(nombre: str) -> str:
    return nombre.strip().casefold()


@dataclass(frozen=True)
class MarcaPersonal:
    nombre: str
    avatar: int
    modalidad: str
    puntos: int | None = None
    carreras: int = 0
    monedas: int = 0
    racha: int = 0

    def actualizar(self, participante: Participante, puntos: int, monedas: int,
                   racha: int) -> MarcaPersonal:
        return replace(
            self, nombre=participante.nombre, avatar=participante.avatar,
            puntos=puntos if self.puntos is None else max(self.puntos, puntos),
            carreras=self.carreras + 1, monedas=max(self.monedas, monedas),
            racha=max(self.racha, racha),
        )


def comparar_marca(anterior: int | None, puntos: int) -> str:
    if anterior is None:
        return f"Primera marca: {puntos} pts"
    if puntos > anterior:
        return f"¡Nuevo récord! +{puntos - anterior} pts ({puntos})"
    if puntos == anterior:
        return f"Récord igualado: {puntos} pts"
    return f"Récord: {anterior} · A {anterior - puntos} pts"
