"""Estabiliza la accion en el tiempo para evitar entradas erraticas."""
from __future__ import annotations

from collections.abc import Mapping

from ..valores import Accion


class EstabilizadorAcciones:
    """Filtra la accion en el tiempo antes de convertirla en una pulsacion.

    Aplica cuatro reglas: confirmar la accion durante N fotogramas seguidos (el
    detector falla en fotogramas sueltos), un enfriamiento por accion para que
    un gesto sostenido no genere una rafaga de pulsaciones, una pausa breve
    entre acciones distintas para no encadenar un gesto con el rebote del
    anterior, y un retardo opcional por accion para las que solo cuentan si se
    sostienen.

    Confirmar durante mas de un fotograma reduce los falsos positivos, pero con
    pocos FPS hace perder gestos rapidos como el salto, que dura dos o tres
    fotogramas.
    """

    def __init__(
        self,
        fotogramas_confirmacion: int = 1,
        enfriamiento_segundos: float = 0.35,
        enfriamiento_entre_acciones: float = 0.2,
        retardos: Mapping[Accion, float] | None = None,
        opuestas: Mapping[Accion, Accion] | None = None,
        repetir_sostenida: bool = False,
    ) -> None:
        if fotogramas_confirmacion < 1:
            raise ValueError("fotogramas_confirmacion debe ser al menos 1")
        self._necesarios = fotogramas_confirmacion
        self._enfriamiento = enfriamiento_segundos
        self._enfriamiento_entre = enfriamiento_entre_acciones
        self._retardos = dict(retardos or {})
        self._opuestas = dict(opuestas or {})
        self._repetir_sostenida = repetir_sostenida
        self._ultimo_disparo_global: float | None = None
        self._inicio_candidata = 0.0
        self._candidata = Accion.NINGUNA
        self._repeticiones = 0
        self._confirmada = Accion.NINGUNA
        self._ultimo_disparo: dict[Accion, float] = {}

    @property
    def accion_confirmada(self) -> Accion:
        return self._confirmada

    def reiniciar(self) -> None:
        self._candidata = Accion.NINGUNA
        self._repeticiones = 0
        self._confirmada = Accion.NINGUNA
        self._ultimo_disparo.clear()
        self._ultimo_disparo_global = None
        self._inicio_candidata = 0.0

    def procesar(self, accion: Accion, marca_tiempo: float) -> tuple[Accion, bool]:
        """Devuelve (accion vigente, si es un disparo nuevo en este fotograma)."""
        if accion is self._candidata:
            self._repeticiones += 1
        else:
            self._candidata = accion
            self._repeticiones = 1
            self._inicio_candidata = marca_tiempo

        if self._repeticiones < self._necesarios:
            return self._confirmada, False

        if self._exige_reposo(accion):
            # Nadie salta directamente desde agachado: si el detector lo ve, es
            # el movimiento de incorporarse. Se suelta el gesto sin emitir nada
            # y se obliga a pasar por la postura neutra.
            self._confirmada = Accion.NINGUNA
            self._ultimo_disparo_global = marca_tiempo
            return Accion.NINGUNA, False

        if self._esperando_retardo(accion, marca_tiempo):
            return self._confirmada, False

        if accion is self._confirmada:
            return self._repetir(accion, marca_tiempo)

        if accion is not Accion.NINGUNA and self._en_enfriamiento(accion, marca_tiempo):
            return self._confirmada, False

        anterior = self._confirmada
        self._confirmada = accion
        if accion is not Accion.NINGUNA:
            self._ultimo_disparo[accion] = marca_tiempo
            self._ultimo_disparo_global = marca_tiempo
            return accion, True

        if anterior is not Accion.NINGUNA:
            # El enfriamiento entre acciones cuenta desde que se suelta el gesto,
            # no desde que se emitio: al incorporarse tras estar agachado un rato
            # el cuerpo rebota hacia arriba y se leeria como un salto.
            self._ultimo_disparo_global = marca_tiempo
        return accion, False

    def _repetir(self, accion: Accion, marca_tiempo: float) -> tuple[Accion, bool]:
        """Vuelve a emitir una accion que sigue pendiente, si toca.

        El canal lateral la necesita: cruzar dos carriles son dos pulsaciones
        iguales seguidas, sin que la zona del jugador llegue a cambiar. Los
        gestos verticales no, o mantenerse agachado seria una rafaga.
        """
        if not self._repetir_sostenida or accion is Accion.NINGUNA:
            return self._confirmada, False
        if self._en_enfriamiento(accion, marca_tiempo):
            return self._confirmada, False

        self._ultimo_disparo[accion] = marca_tiempo
        self._ultimo_disparo_global = marca_tiempo
        return accion, True

    def _exige_reposo(self, accion: Accion) -> bool:
        """True si la accion es la contraria de la que esta vigente."""
        if self._confirmada is Accion.NINGUNA or accion is Accion.NINGUNA:
            return False
        return self._opuestas.get(accion) is self._confirmada

    def _esperando_retardo(self, accion: Accion, marca_tiempo: float) -> bool:
        """Algunas acciones solo valen si se sostienen un momento.

        Antes de saltar uno flexiona las piernas para tomar impulso, y esa
        flexion es un descenso identico al de agacharse. Lo que las distingue es
        la duracion: el impulso dura un instante y agacharse se mantiene, asi
        que basta con esperar antes de dar la accion por buena.
        """
        retardo = self._retardos.get(accion, 0.0)
        return retardo > 0.0 and (marca_tiempo - self._inicio_candidata) < retardo

    def _en_enfriamiento(self, accion: Accion, marca_tiempo: float) -> bool:
        anterior = self._ultimo_disparo.get(accion)
        if anterior is not None and (marca_tiempo - anterior) < self._enfriamiento:
            return True

        # Pausa breve entre acciones distintas: al caer de un salto el cuerpo
        # queda por debajo de su linea base y se leeria como "agacharse".
        global_ = self._ultimo_disparo_global
        return global_ is not None and (marca_tiempo - global_) < self._enfriamiento_entre
