"""Reparte a las personas que ve la cámara entre las pistas de la carrera."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

from ..entidades import FotogramaAnalizado, PersonaDetectada


@dataclass(frozen=True)
class Asignacion:
    """Quién corre en cada pista en este fotograma."""

    personas: dict[int, PersonaDetectada] = field(default_factory=dict)
    """Plaza (0 = pista izquierda) -> persona que la controla."""

    nuevas: frozenset[int] = frozenset()
    """Plazas que acaba de ocupar otra persona: su calibración ya no vale."""


class AsignadorPlazas:
    """Decide qué persona controla cada pista y la mantiene durante la tanda.

    La plaza se reparte una sola vez, al aparecer la persona, por su posición
    horizontal: la de la izquierda de la imagen (ya en espejo) corre en la pista
    de la izquierda. A partir de ahí se sigue por identidad de seguimiento y no
    por posición, porque esquivar obliga a moverse de lado y dos jugadores que
    se acercan se intercambiarían el personaje.

    El rastreador a veces pierde a alguien y lo recupera con otro identificador.
    Mientras la plaza siga reservada (`olvido` segundos), una persona nueva que
    aparece donde estaba su dueño se toma por la misma y conserva la
    calibración; una que aparece lejos no puede quitarle la plaza.
    """

    def __init__(self, plazas: int = 3, olvido: float = 1.5, reconocimiento: float = 0.15) -> None:
        self._olvido = olvido
        self._reconocimiento = reconocimiento
        self.reiniciar(plazas)

    @property
    def plazas(self) -> int:
        return self._plazas

    def reiniciar(self, plazas: int | None = None) -> None:
        if plazas is not None:
            if plazas < 1:
                raise ValueError("Hace falta al menos una plaza.")
            self._plazas = plazas
        self._dueno: dict[int, int | None] = {}
        self._visto: dict[int, float] = {}
        self._x: dict[int, float] = {}

    def asignar(self, fotograma: FotogramaAnalizado) -> Asignacion:
        marca = fotograma.marca_tiempo
        self._olvidar_ausentes(marca)
        ancho = float(fotograma.ancho) if fotograma.ancho > 0 else 1.0
        posiciones = {id(p): _centro_x(p) / ancho for p in fotograma.personas}

        asignadas: dict[int, PersonaDetectada] = {}
        pendientes = list(fotograma.personas)

        # 1. Quien ya tenía plaza la conserva aunque se haya desplazado.
        plaza_de = {dueno: plaza for plaza, dueno in self._dueno.items() if dueno is not None}
        for persona in list(pendientes):
            plaza = plaza_de.get(persona.id_seguimiento)
            if persona.id_seguimiento >= 0 and plaza is not None and plaza not in asignadas:
                asignadas[plaza] = persona
                pendientes.remove(persona)

        # 2. Identificador nuevo en el sitio de un dueño ausente: es él mismo.
        for persona in sorted(pendientes, key=lambda p: posiciones[id(p)]):
            x = posiciones[id(persona)]
            reservadas = [
                plaza
                for plaza in self._dueno
                if plaza not in asignadas and abs(self._x[plaza] - x) <= self._reconocimiento
            ]
            if reservadas:
                plaza = min(reservadas, key=lambda p: abs(self._x[p] - x))
                asignadas[plaza] = persona
                pendientes.remove(persona)

        # 3. El resto ocupa plazas libres respetando el orden de izquierda a derecha.
        libres = [p for p in range(self._plazas) if p not in self._dueno and p not in asignadas]
        nuevas = self._repartir(pendientes, libres, posiciones)
        asignadas.update(nuevas)

        for plaza, persona in asignadas.items():
            # Los identificadores negativos son anónimos: el detector los inventa
            # cada fotograma y no sirven para reconocer a nadie.
            self._dueno[plaza] = persona.id_seguimiento if persona.id_seguimiento >= 0 else None
            self._visto[plaza] = marca
            self._x[plaza] = posiciones[id(persona)]
        return Asignacion(dict(sorted(asignadas.items())), frozenset(nuevas))

    def _olvidar_ausentes(self, marca: float) -> None:
        for plaza in [p for p, visto in self._visto.items() if marca - visto > self._olvido]:
            del self._dueno[plaza], self._visto[plaza], self._x[plaza]

    def _repartir(
        self,
        personas: list[PersonaDetectada],
        libres: list[int],
        posiciones: dict[int, float],
    ) -> dict[int, PersonaDetectada]:
        if not personas or not libres:
            return {}
        if len(personas) > len(libres):
            # Sobran personas (público, alguien que pasa): juegan las más cercanas.
            personas = sorted(personas, key=_area, reverse=True)[: len(libres)]
        personas = sorted(personas, key=lambda p: posiciones[id(p)])

        def coste(plazas: tuple[int, ...]) -> float:
            return sum(
                abs(posiciones[id(persona)] - self._hogar(plaza))
                for persona, plaza in zip(personas, plazas, strict=True)
            )

        # Con tres plazas como mucho, probar todas las combinaciones es inmediato
        # y garantiza que nadie queda a la izquierda de quien corre a su derecha.
        mejor = min(combinations(libres, len(personas)), key=coste)
        return dict(zip(mejor, personas, strict=True))

    def _hogar(self, plaza: int) -> float:
        """Dónde se espera a quien corre en esa pista: su tercio de la imagen."""
        return (plaza + 0.5) / self._plazas


def _centro_x(persona: PersonaDetectada) -> float:
    if persona.caja is not None:
        return (persona.caja[0] + persona.caja[2]) / 2
    return persona.pose.centro_hombros.x


def _area(persona: PersonaDetectada) -> float:
    if persona.caja is None:
        return persona.confianza
    x1, y1, x2, y2 = persona.caja
    return abs(x2 - x1) * abs(y2 - y1)
