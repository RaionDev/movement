"""Caso de uso: convertir un fotograma analizado en una accion de juego."""
from __future__ import annotations

from ...dominio.entidades import FotogramaAnalizado, PersonaDetectada
from ...dominio.servicios.calibracion import CalibradorPersonas
from ...dominio.servicios.carriles import ControlLateral
from ...dominio.servicios.consenso import LecturaPersona, ResultadoConsenso, SelectorEstrategia
from ...dominio.servicios.estabilizador import EstabilizadorAcciones
from ...dominio.servicios.interprete import InterpreteGestos
from ...dominio.valores import Accion, ZonaLateral
from ..dto import ResultadoFotograma


class ProcesarFotograma:
    """Orquesta calibracion, interpretacion, consenso, carriles y estabilizacion.

    Es el corazon de la aplicacion y no conoce ni la camara ni el teclado:
    recibe un FotogramaAnalizado y devuelve la decision colectiva.
    """

    def __init__(
        self,
        calibrador: CalibradorPersonas,
        interprete: InterpreteGestos,
        selector: SelectorEstrategia,
        estabilizador_vertical: EstabilizadorAcciones,
        estabilizador_lateral: EstabilizadorAcciones,
        control_lateral: ControlLateral,
        max_personas: int = 3,
    ) -> None:
        self._calibrador = calibrador
        self._interprete = interprete
        self._selector = selector
        # Un estabilizador por canal: si compartieran uno, la pausa entre
        # acciones distintas haria que un cambio de carril se tragara el salto
        # que viene justo detras, y al reves.
        self._vertical = estabilizador_vertical
        self._estabilizador_lateral = estabilizador_lateral
        self._lateral = control_lateral
        self._max_personas = max_personas
        self._zonas_previas: dict[int, ZonaLateral] = {}
        self._gestos_previos: dict[int, Accion] = {}
        self._zona_previa_global = ZonaLateral.CENTRO
        self._gesto_previo_global = Accion.NINGUNA

    @property
    def control_lateral(self) -> ControlLateral:
        return self._lateral

    def reiniciar(self) -> None:
        """Vuelve a calibrar desde cero y da por centrado al personaje."""
        self._calibrador.reiniciar()
        self._vertical.reiniciar()
        self._estabilizador_lateral.reiniciar()
        self._lateral.reiniciar()
        self._zonas_previas.clear()
        self._gestos_previos.clear()
        self._zona_previa_global = ZonaLateral.CENTRO
        self._gesto_previo_global = Accion.NINGUNA

    def ejecutar(self, fotograma: FotogramaAnalizado) -> ResultadoFotograma:
        lecturas = self._leer_personas(fotograma)
        marca = fotograma.marca_tiempo

        estrategia = self._selector.para(len(lecturas))
        consenso = estrategia.decidir(lecturas, self._zona_previa_global, self._gesto_previo_global)
        self._zona_previa_global = consenso.zona
        self._gesto_previo_global = consenso.gesto

        acciones: list[Accion] = []
        gesto, disparo_gesto = self._vertical.procesar(consenso.gesto, marca)
        if disparo_gesto:
            acciones.append(gesto)

        paso = self._paso_lateral(consenso, gesto, marca)
        if paso is not Accion.NINGUNA:
            acciones.append(paso)

        return ResultadoFotograma(
            lecturas=lecturas,
            consenso=consenso,
            acciones=acciones,
            carril_personaje=self._lateral.carril_actual,
        )

    def _paso_lateral(
        self, consenso: ResultadoConsenso, gesto_activo: Accion, marca: float
    ) -> Accion:
        """Corrige el carril, salvo mientras hay un gesto vertical en curso.

        Saltando o agachado el torso cambia de forma y la lectura lateral se
        vuelve poco fiable; ademas nadie cambia de carril en mitad de un salto.
        El paso no se pierde: sigue pendiente mientras el carril no coincida con
        la zona del jugador, asi que entra en cuanto termina el gesto.
        """
        if gesto_activo is not Accion.NINGUNA:
            self._estabilizador_lateral.procesar(Accion.NINGUNA, marca)
            return Accion.NINGUNA

        pendiente = self._lateral.accion_pendiente(consenso.zona)
        emitida, disparo = self._estabilizador_lateral.procesar(pendiente, marca)
        if not disparo:
            return Accion.NINGUNA

        # El carril solo avanza cuando la tecla se emite de verdad; si el
        # estabilizador la filtra, el paso queda pendiente y se reintenta.
        self._lateral.confirmar(emitida)
        return emitida

    def _leer_personas(self, fotograma: FotogramaAnalizado) -> list[LecturaPersona]:
        personas = self._personas_relevantes(fotograma)
        ids_vigentes = {persona.id_seguimiento for persona in personas}
        self._calibrador.olvidar(ids_vigentes)
        self._zonas_previas = {
            id_: zona for id_, zona in self._zonas_previas.items() if id_ in ids_vigentes
        }
        self._gestos_previos = {
            id_: gesto for id_, gesto in self._gestos_previos.items() if id_ in ids_vigentes
        }

        lecturas: list[LecturaPersona] = []
        for persona in personas:
            identificador = persona.id_seguimiento
            senal = self._calibrador.senal(identificador, persona.pose)
            zona = self._interprete.interpretar_zona(
                senal, self._zonas_previas.get(identificador, ZonaLateral.CENTRO)
            )
            gesto = self._interprete.interpretar_vertical(
                senal, self._gestos_previos.get(identificador, Accion.NINGUNA)
            )
            self._zonas_previas[identificador] = zona
            self._gestos_previos[identificador] = gesto
            lecturas.append(
                LecturaPersona(
                    identificador,
                    senal,
                    zona,
                    gesto,
                    calibrada=self._calibrador.calibrado(identificador),
                    progreso_calibracion=self._calibrador.progreso(identificador),
                )
            )
        return lecturas

    def _personas_relevantes(self, fotograma: FotogramaAnalizado) -> list[PersonaDetectada]:
        """Ordena por area de la caja y se queda con las N mas cercanas."""
        personas = sorted(fotograma.personas, key=self._prioridad, reverse=True)
        return personas[: self._max_personas]

    @staticmethod
    def _prioridad(persona: PersonaDetectada) -> float:
        if persona.caja is None:
            return persona.confianza
        x1, y1, x2, y2 = persona.caja
        return abs(x2 - x1) * abs(y2 - y1)
