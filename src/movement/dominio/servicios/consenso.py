"""Estrategias para decidir una sola postura colectiva a partir de varias personas."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from statistics import fmean
from typing import TypeVar

from ..valores import Accion, ConfiguracionConsenso, SenalMovimiento, ZonaLateral
from .interprete import InterpreteGestos

T = TypeVar("T")


@dataclass(frozen=True)
class LecturaPersona:
    """Lo que aporta una persona a la decision colectiva.

    La zona y el gesto son canales separados: el lateral es una posicion que se
    mantiene (en que carril esta) y el vertical un gesto puntual.
    """

    id_seguimiento: int
    senal: SenalMovimiento
    zona: ZonaLateral = ZonaLateral.CENTRO
    gesto: Accion = Accion.NINGUNA
    calibrada: bool = True
    """False mientras se esta fijando la postura de referencia del jugador."""

    progreso_calibracion: float = 1.0

    @property
    def accion(self) -> Accion:
        """Vista combinada de ambos canales, para mostrar y depurar."""
        return self.gesto if self.gesto is not Accion.NINGUNA else self.zona.accion


@dataclass(frozen=True)
class ResultadoConsenso:
    """Postura colectiva junto con la traza de como se decidio."""

    zona: ZonaLateral = ZonaLateral.CENTRO
    gesto: Accion = Accion.NINGUNA
    estrategia: str = "individual"
    votos_zona: dict[ZonaLateral, float] = field(default_factory=dict)
    votos_gesto: dict[Accion, float] = field(default_factory=dict)
    senal_combinada: SenalMovimiento | None = None
    participantes: int = 0

    @property
    def accion(self) -> Accion:
        return self.gesto if self.gesto is not Accion.NINGUNA else self.zona.accion

    @property
    def explicacion(self) -> str:
        detalle = f"zona={self.zona.name.lower()}"
        if self.gesto is not Accion.NINGUNA:
            detalle += f" gesto={self.gesto.value}"
        if self.votos_zona:
            votos = ", ".join(
                f"{zona.name.lower()}={peso:.1f}"
                for zona, peso in sorted(
                    self.votos_zona.items(), key=lambda par: par[1], reverse=True
                )
            )
            detalle += f" ({votos})"
        return f"{self.estrategia}: {detalle}"


class EstrategiaConsenso(ABC):
    """Regla de agregacion de las lecturas individuales."""

    nombre: str = "base"

    @abstractmethod
    def decidir(
        self,
        lecturas: Sequence[LecturaPersona],
        zona_previa: ZonaLateral = ZonaLateral.CENTRO,
        gesto_previo: Accion = Accion.NINGUNA,
    ) -> ResultadoConsenso:
        ...

    @staticmethod
    def _validas(lecturas: Sequence[LecturaPersona]) -> list[LecturaPersona]:
        return [
            lectura for lectura in lecturas if lectura.senal.valida and lectura.calibrada
        ]


class EstrategiaIndividual(EstrategiaConsenso):
    """Un solo jugador: su postura es la del sistema."""

    nombre = "individual"

    def decidir(
        self,
        lecturas: Sequence[LecturaPersona],
        zona_previa: ZonaLateral = ZonaLateral.CENTRO,
        gesto_previo: Accion = Accion.NINGUNA,
    ) -> ResultadoConsenso:
        validas = self._validas(lecturas)
        if not validas:
            return ResultadoConsenso(estrategia=self.nombre)
        lectura = validas[0]
        return ResultadoConsenso(
            zona=lectura.zona,
            gesto=lectura.gesto,
            estrategia=self.nombre,
            senal_combinada=lectura.senal,
            participantes=1,
        )


class EstrategiaPromedio(EstrategiaConsenso):
    """Dos jugadores: se promedian las senales continuas antes de decidir.

    Promediar la senal (y no la decision) hace que los movimientos opuestos se
    cancelen de forma natural y que dos inclinaciones parciales hacia el mismo
    lado sumen hasta cambiar de carril. La cooperacion se vuelve el mecanismo.
    """

    nombre = "promedio"

    def __init__(self, interprete: InterpreteGestos) -> None:
        self._interprete = interprete

    def decidir(
        self,
        lecturas: Sequence[LecturaPersona],
        zona_previa: ZonaLateral = ZonaLateral.CENTRO,
        gesto_previo: Accion = Accion.NINGUNA,
    ) -> ResultadoConsenso:
        validas = self._validas(lecturas)
        if not validas:
            return ResultadoConsenso(estrategia=self.nombre)

        combinada = SenalMovimiento(
            desplazamiento_x=fmean(lectura.senal.desplazamiento_x for lectura in validas),
            componente_posicion=fmean(lectura.senal.componente_posicion for lectura in validas),
            componente_inclinacion=fmean(
                lectura.senal.componente_inclinacion for lectura in validas
            ),
            desplazamiento_y=fmean(lectura.senal.desplazamiento_y for lectura in validas),
            compresion_torso=fmean(lectura.senal.compresion_torso for lectura in validas),
            confianza=fmean(lectura.senal.confianza for lectura in validas),
        )
        return ResultadoConsenso(
            zona=self._interprete.interpretar_zona(combinada, zona_previa),
            gesto=self._interprete.interpretar_vertical(combinada, gesto_previo),
            estrategia=self.nombre,
            senal_combinada=combinada,
            participantes=len(validas),
        )


class EstrategiaMayoria(EstrategiaConsenso):
    """Tres o mas jugadores: gana la postura que reune la mayoria de votos.

    Cada voto se pondera por la confianza de la deteccion. Si ninguna opcion
    alcanza la fraccion exigida, se mantiene el carril central y no se emite
    ningun gesto.
    """

    nombre = "mayoria"

    def __init__(self, configuracion: ConfiguracionConsenso) -> None:
        self._configuracion = configuracion

    def decidir(
        self,
        lecturas: Sequence[LecturaPersona],
        zona_previa: ZonaLateral = ZonaLateral.CENTRO,
        gesto_previo: Accion = Accion.NINGUNA,
    ) -> ResultadoConsenso:
        validas = self._validas(lecturas)
        if not validas:
            return ResultadoConsenso(estrategia=self.nombre)

        votos_zona = self._contar(validas, lambda lectura: lectura.zona)
        votos_gesto = self._contar(validas, lambda lectura: lectura.gesto)

        return ResultadoConsenso(
            zona=self._ganadora(votos_zona, ZonaLateral.CENTRO),
            gesto=self._ganadora(votos_gesto, Accion.NINGUNA),
            estrategia=self.nombre,
            votos_zona=votos_zona,
            votos_gesto=votos_gesto,
            participantes=len(validas),
        )

    @staticmethod
    def _contar(lecturas: Sequence[LecturaPersona], clave) -> dict:
        votos: Counter = Counter()
        for lectura in lecturas:
            votos[clave(lectura)] += max(lectura.senal.confianza, 1e-3)
        return dict(votos)

    def _ganadora(self, votos: dict[T, float], por_defecto: T) -> T:
        if not votos:
            return por_defecto
        ganadora, puntaje = max(votos.items(), key=lambda par: par[1])
        empates = sum(1 for valor in votos.values() if abs(valor - puntaje) <= 1e-9)
        if empates > 1:
            return por_defecto
        total = sum(votos.values())
        alcanza = total > 0 and puntaje / total >= self._configuracion.umbral_mayoria
        return ganadora if alcanza else por_defecto


class SelectorEstrategia:
    """Elige la estrategia segun cuantas personas hay en escena."""

    def __init__(
        self,
        interprete: InterpreteGestos,
        configuracion: ConfiguracionConsenso,
    ) -> None:
        self._individual = EstrategiaIndividual()
        self._promedio = EstrategiaPromedio(interprete)
        self._mayoria = EstrategiaMayoria(configuracion)

    def para(self, cantidad_personas: int) -> EstrategiaConsenso:
        if cantidad_personas <= 1:
            return self._individual
        if cantidad_personas == 2:
            return self._promedio
        return self._mayoria
