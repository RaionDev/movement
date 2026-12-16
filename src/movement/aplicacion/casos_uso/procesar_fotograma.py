"""Caso de uso: convertir un fotograma analizado en una accion de juego."""
from __future__ import annotations

from ...dominio.entidades import FotogramaAnalizado, PersonaDetectada, Punto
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
        recuperacion_gesto: float = 0.0,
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
        self._recuperacion = max(recuperacion_gesto, 0.0)
        self._fin_gesto: float | None = None
        self._zona_firme = ZonaLateral.CENTRO
        self._zonas_previas: dict[int, ZonaLateral] = {}
        self._gestos_previos: dict[int, Accion] = {}
        self._zona_previa_global = ZonaLateral.CENTRO
        self._gesto_previo_global = Accion.NINGUNA

    @property
    def control_lateral(self) -> ControlLateral:
        return self._lateral

    def referencia(self, id_seguimiento: int) -> Punto | None:
        return self._calibrador.referencia(id_seguimiento)

    def reiniciar(self) -> None:
        """Vuelve a calibrar desde cero y da por centrado al personaje."""
        self._calibrador.reiniciar()
        self._vertical.reiniciar()
        self._estabilizador_lateral.reiniciar()
        self._lateral.reiniciar()
        self._zonas_previas.clear()
        self._gestos_previos.clear()
        self._fin_gesto = None
        self._zona_firme = ZonaLateral.CENTRO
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
            zona_jugador=self._zona_firme,
            gesto_vigente=gesto,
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
        # Se mira tambien el gesto crudo del consenso, no solo el estabilizado:
        # agacharse tarda `retardo_agacharse` en confirmarse, y durante esa
        # flexion la lectura lateral ya esta degradada. Congelando solo con el
        # gesto confirmado, el paso de vuelta al centro salia antes de que el
        # agacharse llegara siquiera a emitirse.
        if gesto_activo is not Accion.NINGUNA or consenso.gesto is not Accion.NINGUNA:
            self._fin_gesto = marca
            self._estabilizador_lateral.procesar(Accion.NINGUNA, marca)
            return Accion.NINGUNA

        # Incorporarse no es instantaneo: durante un momento el torso sigue a
        # medio camino y la zona leida no es la real.
        if self._fin_gesto is not None:
            if marca - self._fin_gesto < self._recuperacion:
                self._estabilizador_lateral.procesar(Accion.NINGUNA, marca)
                return Accion.NINGUNA
            self._fin_gesto = None

        # Fuera de gestos y de la recuperacion, la zona leida es fiable.
        self._zona_firme = consenso.zona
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
            zona_previa = self._zonas_previas.get(identificador, ZonaLateral.CENTRO)
            gesto = self._interprete.interpretar_vertical(
                senal, self._gestos_previos.get(identificador, Accion.NINGUNA)
            )
            # Agachado o saltando la senal lateral se derrumba (el torso se
            # endereza y las caderas pueden salir del encuadre), asi que la
            # zona se congela en vez de recalcularse: sin esto el jugador
            # perdia su carril a mitad del gesto y el personaje volvia al
            # centro solo, que es justo lo que no debe pasar.
            zona = (
                zona_previa
                if gesto is not Accion.NINGUNA
                else self._interprete.interpretar_zona(senal, zona_previa)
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
