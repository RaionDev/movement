"""Caso de uso: cada persona delante de la cámara controla su propio corredor."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from ...dominio.entidades import FotogramaAnalizado, PersonaDetectada, Punto
from ...dominio.servicios.plazas import AsignadorPlazas
from ...dominio.valores import Accion
from .procesar_fotograma import ProcesarFotograma

_VERTICALES = (Accion.SALTAR, Accion.AGACHARSE)


@dataclass(frozen=True)
class EstadoJugador:
    """Lo que la cámara sabe de quien corre en una pista."""

    plaza: int
    presente: bool = False
    calibrado: bool = False
    carril: int | None = None
    """Pista donde quiere estar (0 = izquierda); None si no hay lectura fiable."""

    gesto: Accion = Accion.NINGUNA
    """Gesto vertical en curso, para sostener el agacharse mientras dure."""

    persona: PersonaDetectada | None = None
    referencia: Punto | None = None
    """Centro de hombros calibrado, en píxeles de la imagen en espejo."""


@dataclass(frozen=True)
class ResultadoJugadores:
    estados: tuple[EstadoJugador, ...]
    gestos: tuple[tuple[int, Accion], ...]
    """Gestos que se disparan en este fotograma, como (plaza, accion)."""

    fotograma: FotogramaAnalizado


class ProcesarJugadores:
    """Un `ProcesarFotograma` independiente por pista, sin consenso entre ellos.

    Cada jugador conserva todo lo que ya se afinó para el modo colectivo
    (calibración congelada, histéresis, retardo del agacharse, carril que no se
    pierde al agacharse) porque cada pista tiene su propio procesador entero.
    """

    def __init__(
        self,
        asignador: AsignadorPlazas,
        crear_procesador: Callable[[], ProcesarFotograma],
    ) -> None:
        self._asignador = asignador
        self._crear = crear_procesador
        self._procesadores: list[ProcesarFotograma] = []
        self.configurar(asignador.plazas)

    @property
    def plazas(self) -> int:
        return len(self._procesadores)

    def configurar(self, plazas: int) -> None:
        """Nueva tanda: se reparten las plazas y se calibra a todos de cero."""
        self._asignador.reiniciar(plazas)
        self._procesadores = [self._crear() for _ in range(plazas)]

    def recalibrar(self) -> None:
        """Vuelve a capturar la postura de todos sin cambiar quién corre dónde."""
        for procesador in self._procesadores:
            procesador.reiniciar()

    def ejecutar(self, fotograma: FotogramaAnalizado) -> ResultadoJugadores:
        asignacion = self._asignador.asignar(fotograma)
        estados: list[EstadoJugador] = []
        gestos: list[tuple[int, Accion]] = []
        for plaza, procesador in enumerate(self._procesadores):
            persona = asignacion.personas.get(plaza)
            if persona is None:
                # No se llama al procesador: con un fotograma vacío olvidaría la
                # calibración, y el detector pierde a alguien a menudo con tres
                # personas en imagen.
                estados.append(EstadoJugador(plaza, referencia=procesador.referencia(0)))
                continue
            if plaza in asignacion.nuevas:
                procesador.reiniciar()
            # Identificador fijo dentro de cada procesador: si el rastreador
            # renumera a la persona, su postura de referencia sigue valiendo.
            propia = replace(persona, id_seguimiento=0)
            resultado = procesador.ejecutar(replace(fotograma, personas=[propia]))
            calibrado = bool(resultado.lecturas) and resultado.lecturas[0].calibrada
            gestos.extend((plaza, a) for a in resultado.acciones if a in _VERTICALES)
            # La zona del jugador, no el carril del seguidor: este avanza un
            # paso cada vez con `enfriamiento_lateral` entre pasos, y cruzar
            # dos carriles llegaba tarde. El corredor va directo a la zona.
            carril = resultado.zona_jugador
            estados.append(
                EstadoJugador(
                    plaza,
                    presente=True,
                    calibrado=calibrado,
                    # Mientras se calibra el seguidor está en el centro por
                    # defecto: devolverlo arrastraría al corredor sin motivo.
                    carril=int(carril) + 1 if calibrado and carril is not None else None,
                    gesto=resultado.gesto_vigente,
                    persona=persona,
                    referencia=procesador.referencia(0),
                )
            )
        return ResultadoJugadores(tuple(estados), tuple(gestos), fotograma)
