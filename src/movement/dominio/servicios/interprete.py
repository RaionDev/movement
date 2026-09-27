"""Traduce senales continuas de movimiento en acciones discretas de juego."""
from __future__ import annotations

from ..valores import Accion, SenalMovimiento, UmbralesGesto, ZonaLateral


class InterpreteGestos:
    """Convierte una SenalMovimiento en una Accion aplicando histeresis.

    La histeresis evita el parpadeo cuando la senal oscila alrededor del
    umbral: para activar una accion hay que superar el umbral completo, pero
    para soltarla hay que bajar por debajo del umbral reducido.
    """

    def __init__(self, umbrales: UmbralesGesto) -> None:
        self._umbrales = umbrales

    @property
    def umbrales(self) -> UmbralesGesto:
        return self._umbrales

    def interpretar(self, senal: SenalMovimiento, accion_previa: Accion = Accion.NINGUNA) -> Accion:
        """Vista combinada de los dos canales, util para mostrar y depurar."""
        gesto = self.interpretar_vertical(senal, accion_previa)
        if gesto is not Accion.NINGUNA:
            return gesto
        zona_previa = ZonaLateral.CENTRO
        if accion_previa is Accion.IZQUIERDA:
            zona_previa = ZonaLateral.IZQUIERDA
        elif accion_previa is Accion.DERECHA:
            zona_previa = ZonaLateral.DERECHA
        return self.interpretar_zona(senal, zona_previa).accion

    def interpretar_vertical(
        self, senal: SenalMovimiento, gesto_previo: Accion = Accion.NINGUNA
    ) -> Accion:
        """Saltar o agacharse: gestos puntuales, no posiciones."""
        if senal.confianza < self._umbrales.confianza_minima:
            return Accion.NINGUNA
        return self._accion_vertical(senal, gesto_previo)

    def interpretar_zona(
        self, senal: SenalMovimiento, zona_previa: ZonaLateral = ZonaLateral.CENTRO
    ) -> ZonaLateral:
        """En que carril esta el jugador ahora mismo.

        A diferencia de los gestos verticales, el lateral es una posicion: hay
        que poder saber que el jugador ha vuelto al centro, no solo que se ha
        movido hacia un lado.
        """
        if senal.confianza < self._umbrales.confianza_minima:
            return ZonaLateral.CENTRO

        umbral = self._umbral_activo(self._umbrales.lateral, zona_previa is not ZonaLateral.CENTRO)
        if senal.desplazamiento_x >= umbral:
            return ZonaLateral.DERECHA
        if senal.desplazamiento_x <= -umbral:
            return ZonaLateral.IZQUIERDA
        return ZonaLateral.CENTRO

    def _accion_vertical(self, senal: SenalMovimiento, previa: Accion) -> Accion:
        u = self._umbrales
        salto = self._umbral_activo(u.salto, previa is Accion.SALTAR)
        agacharse = self._umbral_activo(u.agacharse, previa is Accion.AGACHARSE)

        # Se prioriza el gesto mas pronunciado en relacion con su propio umbral.
        puntaje_salto = senal.intensidad_salto / salto
        puntaje_agacharse = senal.intensidad_agacharse / agacharse

        if puntaje_salto >= 1.0 and puntaje_salto >= puntaje_agacharse:
            return Accion.SALTAR
        if puntaje_agacharse >= 1.0:
            return Accion.AGACHARSE
        return Accion.NINGUNA

    def _umbral_activo(self, umbral: float, estaba_activa: bool) -> float:
        return umbral * self._umbrales.histeresis if estaba_activa else umbral
