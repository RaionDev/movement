"""Calibracion por persona: mantiene la postura de reposo como referencia."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from ..entidades import Pose, Punto
from ..valores import SenalMovimiento, UmbralesGesto


@dataclass
class LineaBase:
    """Postura neutra de una persona, suavizada en el tiempo."""

    hombros_x: float
    hombros_y: float
    """Referencia de la postura neutra: el centro de los hombros en ambos ejes.

    Se usan los hombros y no el centro del cuerpo porque recorren mas distancia
    al agacharse y siguen visibles aunque las caderas se salgan del encuadre.
    """

    escala: float
    """Medida del cuerpo con la que se normaliza; se fija al calibrar para que
    la senal no de saltos si el detector cambia de criterio a mitad de sesion."""

    inclinacion: float = 0.0
    """Desviacion lateral natural del torso en reposo (nadie esta perfectamente recto)."""

    muestras: int = 1

    def mezclar(self, pose: Pose, factor: float, confianza_minima: float) -> None:
        """Acerca la linea base a la pose actual con un promedio exponencial."""
        hombros = pose.centro_hombros
        self.hombros_x += (hombros.x - self.hombros_x) * factor
        self.hombros_y += (hombros.y - self.hombros_y) * factor
        escala = pose.escala_referencia(confianza_minima)
        if escala > 1e-6:
            self.escala += (escala - self.escala) * factor
        if pose.caderas_fiables(confianza_minima):
            self.inclinacion += (inclinacion_de(pose) - self.inclinacion) * factor
        self.muestras += 1

    @classmethod
    def desde(cls, pose: Pose, confianza_minima: float) -> LineaBase:
        hombros = pose.centro_hombros
        return cls(
            hombros_x=hombros.x,
            hombros_y=hombros.y,
            escala=pose.escala_referencia(confianza_minima),
            inclinacion=(
                inclinacion_de(pose) if pose.caderas_fiables(confianza_minima) else 0.0
            ),
        )


def inclinacion_de(pose: Pose) -> float:
    """Cuanto se desvia el torso de la vertical, normalizado por su altura.

    Positivo cuando los hombros quedan a la derecha de las caderas. Es la senal
    que de verdad distingue "inclinarse": al inclinar el cuerpo las caderas
    apenas se mueven, asi que el centro del cuerpo se desplaza solo la mitad que
    los hombros y por si solo casi nunca alcanza el umbral.

    Requiere caderas fiables; sin ellas no hay inclinacion que medir.
    """
    altura = max(pose.altura_torso, 1e-6)
    return (pose.centro_hombros.x - pose.centro_caderas.x) / altura


class CalibradorPersonas:
    """Calcula la senal de movimiento de cada persona respecto a su reposo.

    Durante los primeros `muestras_arranque` fotogramas se promedia la postura
    del jugador para fijar su referencia, y a partir de ahi queda **congelada**:
    todo se mide contra esa postura inicial. Con una referencia que persiguiera
    al jugador, quedarse agachado un rato la arrastraria hacia abajo y volver a
    la postura normal se leeria como un salto.

    El modo adaptativo existe para sesiones largas en las que el jugador se
    reacomoda, pero tiene ese riesgo; en cualquier caso, `F9` vuelve a capturar
    la referencia cuando haga falta.
    """

    def __init__(
        self,
        umbrales: UmbralesGesto,
        *,
        adaptativa: bool = False,
        factor_adaptacion: float = 0.04,
        muestras_arranque: int = 12,
        invertir_lateral: bool = False,
        tolerancia_movimiento: float = 0.08,
    ) -> None:
        if not 0.0 <= factor_adaptacion <= 1.0:
            raise ValueError("factor_adaptacion debe estar en [0, 1]")
        if muestras_arranque < 1:
            raise ValueError("muestras_arranque debe ser al menos 1")
        if not isfinite(tolerancia_movimiento) or tolerancia_movimiento <= 0:
            raise ValueError("tolerancia_movimiento debe ser positiva y finita")
        self._umbrales = umbrales
        self._adaptativa = adaptativa
        self._factor = factor_adaptacion
        self._muestras_arranque = muestras_arranque
        self._invertir = invertir_lateral
        self._bases: dict[int, LineaBase] = {}
        self._anclas: dict[int, LineaBase] = {}
        self._tolerancia = tolerancia_movimiento

    def olvidar(self, ids_vigentes: set[int]) -> None:
        """Descarta las lineas base de personas que ya no estan en escena."""
        for id_perdido in set(self._bases) - ids_vigentes:
            del self._bases[id_perdido]
            self._anclas.pop(id_perdido, None)

    def reiniciar(self) -> None:
        self._bases.clear()
        self._anclas.clear()

    def progreso(self, id_seguimiento: int) -> float:
        base = self._bases.get(id_seguimiento)
        return min(base.muestras / self._muestras_arranque, 1.0) if base else 0.0

    def calibrado(self, id_seguimiento: int) -> bool:
        base = self._bases.get(id_seguimiento)
        return base is not None and base.muestras >= self._muestras_arranque

    def referencia(self, id_seguimiento: int) -> Punto | None:
        """Copia inmutable del centro calibrado para orientar al jugador."""
        if not self.calibrado(id_seguimiento):
            return None
        base = self._bases[id_seguimiento]
        return Punto(base.hombros_x, base.hombros_y, 1.0)

    def senal(self, id_seguimiento: int, pose: Pose) -> SenalMovimiento:
        """Devuelve la senal normalizada y actualiza la linea base si procede."""
        confianza_minima = self._umbrales.confianza_minima
        if not pose.es_utilizable(confianza_minima):
            if not self.calibrado(id_seguimiento):
                self._bases.pop(id_seguimiento, None)
                self._anclas.pop(id_seguimiento, None)
            return SenalMovimiento()

        base = self._bases.get(id_seguimiento)
        if base is None:
            self._bases[id_seguimiento] = LineaBase.desde(pose, confianza_minima)
            self._anclas[id_seguimiento] = LineaBase.desde(pose, confianza_minima)
            return SenalMovimiento(confianza=self._confianza(pose))

        if base.muestras < self._muestras_arranque:
            ancla = self._anclas[id_seguimiento]
            escala = max(ancla.escala, 1e-6)
            hombros = pose.centro_hombros
            variacion = max(
                abs(hombros.x - ancla.hombros_x) / escala,
                abs(hombros.y - ancla.hombros_y) / escala,
                abs(pose.escala_referencia(confianza_minima) - ancla.escala) / escala,
                abs(inclinacion_de(pose) - ancla.inclinacion)
                if pose.caderas_fiables(confianza_minima) else 0.0,
            )
            # Comparar con el inicio del tramo evita aceptar una deriva lenta.
            if variacion > self._tolerancia:
                self._bases[id_seguimiento] = LineaBase.desde(pose, confianza_minima)
                self._anclas[id_seguimiento] = LineaBase.desde(pose, confianza_minima)
                return SenalMovimiento(confianza=self._confianza(pose))
            # Todavia se esta fijando la referencia: se promedia la postura y no
            # se emite senal, para no disparar acciones mientras te colocas.
            base.mezclar(pose, 1.0 / (base.muestras + 1), confianza_minima)
            return SenalMovimiento(confianza=self._confianza(pose))

        escala = max(base.escala, 1e-6)
        hombros = pose.centro_hombros
        # Positivo si los hombros subieron (salto), negativo si bajaron (agacharse).
        dy = (base.hombros_y - hombros.y) / escala

        hay_caderas = pose.caderas_fiables(confianza_minima)
        compresion = (
            (base.escala - pose.altura_torso) / escala if hay_caderas else 0.0
        )
        posicion = (hombros.x - base.hombros_x) / escala
        inclinacion = inclinacion_de(pose) - base.inclinacion if hay_caderas else 0.0
        # Se toma el gesto mas marcado en vez de sumarlos: dar un paso al lado
        # tambien inclina un poco el torso, y sumar ambos dispararia de mas.
        dx = max((posicion, inclinacion), key=abs)

        signo = -1.0 if self._invertir else 1.0
        senal = SenalMovimiento(
            desplazamiento_x=dx * signo,
            componente_posicion=posicion * signo,
            componente_inclinacion=inclinacion * signo,
            desplazamiento_y=dy,
            compresion_torso=compresion,
            confianza=self._confianza(pose),
        )

        factor = self._factor_actual(senal)
        if factor > 0.0:
            base.mezclar(pose, factor, confianza_minima)
        return senal

    def _factor_actual(self, senal: SenalMovimiento) -> float:
        """Cuanto se acerca la referencia a la postura actual en este fotograma."""
        if not self._adaptativa:
            return 0.0
        return self._factor if self._en_reposo(senal) else 0.0

    def _en_reposo(self, senal: SenalMovimiento) -> bool:
        u = self._umbrales
        margen = u.zona_reposo
        return (
            abs(senal.desplazamiento_x) < u.lateral * margen
            and senal.intensidad_salto < u.salto * margen
            and senal.intensidad_agacharse < u.agacharse * margen
        )

    @staticmethod
    def _confianza(pose: Pose) -> float:
        """Solo la de los hombros: son los puntos de los que depende la senal.

        Exigir tambien las caderas descartaba lecturas perfectamente validas en
        cuanto el jugador se acercaba a la camara y quedaban fuera de cuadro.
        """
        return pose.confianza_hombros
