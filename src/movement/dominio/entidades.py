"""Entidades del dominio: puntos clave, poses y personas detectadas."""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from enum import IntEnum


class PuntoClave(IntEnum):
    """Indices del esqueleto COCO-17 que usa YOLO-pose."""

    NARIZ = 0
    OJO_IZQ = 1
    OJO_DER = 2
    OREJA_IZQ = 3
    OREJA_DER = 4
    HOMBRO_IZQ = 5
    HOMBRO_DER = 6
    CODO_IZQ = 7
    CODO_DER = 8
    MUNECA_IZQ = 9
    MUNECA_DER = 10
    CADERA_IZQ = 11
    CADERA_DER = 12
    RODILLA_IZQ = 13
    RODILLA_DER = 14
    TOBILLO_IZQ = 15
    TOBILLO_DER = 16


FACTOR_ANCHO_HOMBROS = 1.2
"""Relacion aproximada entre la altura del torso y el ancho de hombros.

Mantiene los umbrales comparables cuando hay que normalizar por el ancho de
hombros en lugar de por la altura del torso.
"""

ESQUELETO: tuple[tuple[int, int], ...] = (
    (PuntoClave.HOMBRO_IZQ, PuntoClave.HOMBRO_DER),
    (PuntoClave.HOMBRO_IZQ, PuntoClave.CODO_IZQ),
    (PuntoClave.CODO_IZQ, PuntoClave.MUNECA_IZQ),
    (PuntoClave.HOMBRO_DER, PuntoClave.CODO_DER),
    (PuntoClave.CODO_DER, PuntoClave.MUNECA_DER),
    (PuntoClave.HOMBRO_IZQ, PuntoClave.CADERA_IZQ),
    (PuntoClave.HOMBRO_DER, PuntoClave.CADERA_DER),
    (PuntoClave.CADERA_IZQ, PuntoClave.CADERA_DER),
    (PuntoClave.CADERA_IZQ, PuntoClave.RODILLA_IZQ),
    (PuntoClave.RODILLA_IZQ, PuntoClave.TOBILLO_IZQ),
    (PuntoClave.CADERA_DER, PuntoClave.RODILLA_DER),
    (PuntoClave.RODILLA_DER, PuntoClave.TOBILLO_DER),
)


@dataclass(frozen=True)
class Punto:
    """Punto clave en coordenadas de pixel con su confianza."""

    x: float
    y: float
    confianza: float = 0.0

    @property
    def valido(self) -> bool:
        return self.confianza > 0.0

    def medio_con(self, otro: Punto) -> Punto:
        return Punto(
            x=(self.x + otro.x) / 2.0,
            y=(self.y + otro.y) / 2.0,
            confianza=min(self.confianza, otro.confianza),
        )


@dataclass(frozen=True)
class Pose:
    """Conjunto de 17 puntos clave de una persona en un instante."""

    puntos: Sequence[Punto]

    def __post_init__(self) -> None:
        if len(self.puntos) != len(PuntoClave):
            raise ValueError(
                f"Se esperaban {len(PuntoClave)} puntos clave, llegaron {len(self.puntos)}"
            )

    def punto(self, clave: PuntoClave) -> Punto:
        return self.puntos[int(clave)]

    def confianza_de(self, claves: Iterable[PuntoClave]) -> float:
        valores = [self.punto(c).confianza for c in claves]
        return min(valores) if valores else 0.0

    @property
    def centro_hombros(self) -> Punto:
        return self.punto(PuntoClave.HOMBRO_IZQ).medio_con(self.punto(PuntoClave.HOMBRO_DER))

    @property
    def centro_caderas(self) -> Punto:
        return self.punto(PuntoClave.CADERA_IZQ).medio_con(self.punto(PuntoClave.CADERA_DER))

    @property
    def altura_torso(self) -> float:
        """Distancia vertical entre hombros y caderas."""
        return abs(self.centro_caderas.y - self.centro_hombros.y)

    @property
    def ancho_hombros(self) -> float:
        return abs(self.punto(PuntoClave.HOMBRO_DER).x - self.punto(PuntoClave.HOMBRO_IZQ).x)

    @property
    def confianza_hombros(self) -> float:
        return self.confianza_de((PuntoClave.HOMBRO_IZQ, PuntoClave.HOMBRO_DER))

    @property
    def confianza_caderas(self) -> float:
        return self.confianza_de((PuntoClave.CADERA_IZQ, PuntoClave.CADERA_DER))

    def caderas_fiables(self, confianza_minima: float) -> bool:
        return self.confianza_caderas >= confianza_minima and self.altura_torso > 1e-6

    def escala_referencia(self, confianza_minima: float = 0.0) -> float:
        """Medida del cuerpo por la que se normaliza todo, en pixeles.

        Se prefiere la altura del torso, pero si las caderas quedan fuera del
        encuadre el detector las inventa y esa altura se vuelve inestable. En
        ese caso se usa el ancho de hombros, que sigue siendo visible: es la
        diferencia entre que el sistema funcione de medio cuerpo o no funcione.
        """
        if self.caderas_fiables(confianza_minima):
            return self.altura_torso
        ancho = self.ancho_hombros
        return ancho * FACTOR_ANCHO_HOMBROS if ancho > 1e-6 else 0.0

    def es_utilizable(self, confianza_minima: float) -> bool:
        """Basta con ver los hombros; las caderas son opcionales."""
        return (
            self.confianza_hombros >= confianza_minima
            and self.escala_referencia(confianza_minima) > 1e-6
        )

    @property
    def centro_cuerpo(self) -> Punto:
        return self.centro_hombros.medio_con(self.centro_caderas)


@dataclass(frozen=True)
class PersonaDetectada:
    """Persona identificada por el rastreador junto a su pose."""

    id_seguimiento: int
    pose: Pose
    confianza: float = 0.0
    caja: tuple[float, float, float, float] | None = None
    """Caja delimitadora (x1, y1, x2, y2) en pixeles, si el detector la aporta."""


@dataclass(frozen=True)
class FotogramaAnalizado:
    """Resultado de aplicar el detector de pose sobre un fotograma."""

    indice: int
    marca_tiempo: float
    personas: list[PersonaDetectada] = field(default_factory=list)
    ancho: int = 0
    alto: int = 0

    @property
    def cantidad_personas(self) -> int:
        return len(self.personas)
