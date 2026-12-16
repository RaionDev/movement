"""Objetos de valor del dominio: acciones, senales y configuracion de gestos."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum
from math import isfinite


class ZonaLateral(IntEnum):
    """Carril en el que se situa el jugador respecto a su postura neutra.

    Los juegos de carriles no responden a gestos sino a posiciones: hay que
    saber donde esta el jugador, no solo que se ha movido.
    """

    IZQUIERDA = -1
    CENTRO = 0
    DERECHA = 1

    @property
    def accion(self) -> Accion:
        """Accion equivalente si se interpretara la zona como un gesto suelto."""
        if self is ZonaLateral.IZQUIERDA:
            return Accion.IZQUIERDA
        if self is ZonaLateral.DERECHA:
            return Accion.DERECHA
        return Accion.NINGUNA


class Accion(str, Enum):
    """Accion de juego derivada del movimiento corporal."""

    NINGUNA = "ninguna"
    IZQUIERDA = "izquierda"
    DERECHA = "derecha"
    SALTAR = "saltar"
    AGACHARSE = "agacharse"
    ESPACIO = "espacio"

    @property
    def es_direccional(self) -> bool:
        return self in (Accion.IZQUIERDA, Accion.DERECHA)


@dataclass(frozen=True)
class SenalMovimiento:
    """Senal continua y normalizada del movimiento de una persona.

    Los valores estan normalizados por la altura del torso, de modo que son
    independientes de la distancia de la persona a la camara.
    """

    desplazamiento_x: float = 0.0
    """Positivo = la persona se inclino o desplazo hacia el lado derecho."""

    componente_posicion: float = 0.0
    """Parte de desplazamiento_x que viene de mover el cuerpo entero."""

    componente_inclinacion: float = 0.0
    """Parte de desplazamiento_x que viene de inclinar el torso."""

    desplazamiento_y: float = 0.0
    """Positivo = el cuerpo subio (salto); negativo = bajo (agacharse)."""

    compresion_torso: float = 0.0
    """Positivo = el torso se acorto respecto a su linea base.

    Es solo informativo: se muestra en el panel de diagnostico pero no
    interviene en ninguna decision. Medirlo resultaba poco fiable porque el
    torso apenas se acorta al agacharse de verdad.
    """

    confianza: float = 0.0
    """Confianza media de los puntos clave usados (0..1)."""

    @property
    def valida(self) -> bool:
        return self.confianza > 0.0

    @property
    def intensidad_salto(self) -> float:
        """Cuanto subio el cuerpo respecto a su postura neutra."""
        return self.desplazamiento_y

    @property
    def intensidad_agacharse(self) -> float:
        """Cuanto bajo el cuerpo respecto a su postura neutra.

        Es la imagen especular del salto: una sola medida, el descenso de la
        referencia. Agacharse flexionando las rodillas, encorvarse o hincar una
        rodilla bajan los hombros, asi que todas las formas cuentan igual.
        """
        return -self.desplazamiento_y


@dataclass(frozen=True)
class UmbralesGesto:
    """Umbrales que definen cuando una senal se convierte en accion."""

    lateral: float = 0.22
    """Desplazamiento_x minimo para considerar izquierda/derecha."""

    salto: float = 0.18
    """Cuanto debe subir el cuerpo para considerar un salto."""

    agacharse: float = 0.22
    """Cuanto debe bajar el cuerpo para considerar que se agacha."""

    histeresis: float = 0.6
    """Fraccion del umbral que debe cruzarse hacia abajo para soltar la accion."""

    zona_reposo: float = 0.3
    """Fraccion del umbral por debajo de la cual la postura se considera neutra.

    Solo dentro de esta zona se adapta la linea base. Si fuera demasiado amplia,
    un gesto lento seria absorbido por la referencia y nunca llegaria a
    dispararse.
    """

    confianza_minima: float = 0.4
    """Confianza minima de los puntos clave para aceptar la lectura."""

    def __post_init__(self) -> None:
        for nombre in ("lateral", "salto", "agacharse"):
            if getattr(self, nombre) <= 0:
                raise ValueError(f"El umbral '{nombre}' debe ser mayor que cero")
        if not 0.0 < self.histeresis <= 1.0:
            raise ValueError("La histeresis debe estar en el rango (0, 1]")
        if not 0.0 < self.zona_reposo <= 1.0:
            raise ValueError("La zona_reposo debe estar en el rango (0, 1]")


@dataclass(frozen=True)
class ConfiguracionConsenso:
    """Parametros del consenso entre varias personas."""

    max_personas: int = 3
    umbral_mayoria: float = 0.5
    """Fraccion de votos necesaria para imponer una accion en modo mayoria."""

    def __post_init__(self) -> None:
        if not 1 <= self.max_personas <= 8:
            raise ValueError("max_personas debe estar entre 1 y 8")
        if not isfinite(self.umbral_mayoria) or not 0.0 < self.umbral_mayoria <= 1.0:
            raise ValueError("umbral_mayoria debe estar en el rango (0, 1]")


@dataclass(frozen=True)
class ConfiguracionGestosEspeciales:
    activo: bool = True
    segundos_recalibrar: float = 1.2
    segundos_espacio: float = 0.25
    segundos_preparacion: float = 1.0
    segundos_rearmar: float = 0.3
    confianza_minima: float = 0.5

    def __post_init__(self) -> None:
        for nombre in (
            "segundos_recalibrar", "segundos_espacio",
            "segundos_preparacion", "segundos_rearmar",
        ):
            valor = getattr(self, nombre)
            if not isfinite(valor) or valor <= 0:
                raise ValueError(f"{nombre} debe ser positivo y finito")
        if not 0 < self.confianza_minima <= 1:
            raise ValueError("confianza_minima debe estar en (0, 1]")
