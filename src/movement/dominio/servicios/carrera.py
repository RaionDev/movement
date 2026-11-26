"""Reglas del runner local, independientes de la ventana y de la cámara."""

from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

from ..valores import Accion


@dataclass(frozen=True)
class ObstaculoCarrera:
    llegada: float
    carril: int
    tipo: str

    @property
    def ocupa_todos_los_carriles(self) -> bool:
        return self.tipo in ("valla", "arco")


@dataclass
class Corredor:
    carril: int = 1
    gesto: Accion = Accion.NINGUNA
    fin_gesto: float = 0.0
    puntos: int = 0
    aciertos: int = 0
    choques: int = 0
    golpe_hasta: float = 0.0
    racha: int = 0
    """Obstáculos superados seguidos; es solo un aliciente, no da puntos."""


UMBRALES_RACHA = (3, 5, 10)
"""Rachas a partir de las que cambia la recompensa visual: pisadas, estela, fiesta."""


def nivel_racha(racha: int) -> int:
    """0 sin racha; 1, 2 o 3 según los umbrales superados."""
    return sum(racha >= umbral for umbral in UMBRALES_RACHA)


class Carrera:
    """Todos recorren el mismo circuito; cada entrada afecta a un solo jugador.

    El reloj avanza únicamente al recibir tiempo de juego. Así una pausa o
    perder el foco no consume gestos ni acerca obstáculos.
    """

    DURACION_GESTO = 0.8
    ANTICIPACION = 3.0
    MARGEN_SOSTENIDO = 0.2
    """Lo que dura un agacharse sostenido después de la última confirmación."""

    def __init__(self, jugadores: int = 3, duracion: float = 60.0, semilla: int = 7) -> None:
        if jugadores not in (1, 2, 3):
            raise ValueError("La carrera admite de uno a tres jugadores.")
        if not math.isfinite(duracion) or duracion < 5:
            raise ValueError("La duración debe ser finita y de al menos cinco segundos.")
        self.duracion = duracion
        self.corredores = [Corredor() for _ in range(jugadores)]
        self.tiempo = 0.0
        self.pausada = False
        azar = Random(semilla)
        obstaculos = []
        llegada = 4.0
        while llegada < duracion:
            obstaculos.append(
                ObstaculoCarrera(
                    llegada, azar.randrange(3), azar.choice(("bloque", "valla", "arco"))
                )
            )
            llegada += max(1.1, 2.0 - llegada / 80)
        self.obstaculos = tuple(obstaculos)
        self._siguiente = 0

    @property
    def terminada(self) -> bool:
        return self.tiempo >= self.duracion

    @property
    def ganadores(self) -> list[int]:
        """Números (desde 1) de quien va primero; varios solo si empatan del todo."""
        mejor = max(self._marca(corredor) for corredor in self.corredores)
        return [i + 1 for i, c in enumerate(self.corredores) if self._marca(c) == mejor]

    @staticmethod
    def _marca(corredor: Corredor) -> tuple[int, int]:
        """Lo que decide quién va delante: los puntos y, si empatan, la racha.

        A igualdad de puntos todos han superado y chocado lo mismo (cada
        obstáculo da +10 o −20 a todos), así que los choques no desempatan.
        La racha sí: va delante quien lleva más obstáculos seguidos sin fallar.
        """
        return corredor.puntos, corredor.racha

    @property
    def lideres(self) -> tuple[int, ...]:
        """Quién va primero (índices); varios si empatan en puntos y en racha.

        Vacío mientras no se ha resuelto ningún obstáculo, si corre uno solo o
        si empatan todos: en esos casos no hay nadie por delante.
        """
        if len(self.corredores) < 2 or self._siguiente == 0:
            return ()
        lideres = tuple(i - 1 for i in self.ganadores)
        # Si empatan todos, nadie va por delante: marcarlos a todos no dice nada.
        return () if len(lideres) == len(self.corredores) else lideres

    @property
    def lider_por_racha(self) -> bool:
        """El líder empata a puntos con alguien y va delante solo por la racha."""
        lideres = self.lideres
        if len(lideres) != 1:
            return False
        puntos = self.corredores[lideres[0]].puntos
        return sum(c.puntos == puntos for c in self.corredores) > 1

    def actuar(self, jugador: int, accion: Accion) -> None:
        if not 0 <= jugador < len(self.corredores):
            raise ValueError("Jugador fuera de la carrera.")
        if self.pausada or self.terminada:
            return
        corredor = self.corredores[jugador]
        if accion is Accion.IZQUIERDA:
            corredor.carril = max(0, corredor.carril - 1)
        elif accion is Accion.DERECHA:
            corredor.carril = min(2, corredor.carril + 1)
        elif accion in (Accion.SALTAR, Accion.AGACHARSE):
            # Repetir el mismo gesto no lo prolonga (la repetición automática del
            # teclado lo alargaría sin fin), pero cambiar de gesto sí: con la
            # cámara el salto llega justo al incorporarse, cuando el agacharse
            # anterior aún no ha expirado, y se perdería.
            if self.tiempo >= corredor.fin_gesto or accion is not corredor.gesto:
                corredor.gesto = accion
                corredor.fin_gesto = self.tiempo + self.DURACION_GESTO

    def sostener(self, jugador: int, accion: Accion) -> None:
        """Prolonga un agacharse mientras el jugador siga abajo.

        Quien se agacha delante de la cámara se queda abajo hasta que pasa la
        tubería; cortar el gesto a los 0,8 s le haría chocar estando agachado de
        verdad. Saltar no se sostiene: nadie se queda en el aire.
        """
        if not 0 <= jugador < len(self.corredores):
            raise ValueError("Jugador fuera de la carrera.")
        if accion is not Accion.AGACHARSE or self.pausada or self.terminada:
            return
        corredor = self.corredores[jugador]
        if corredor.gesto is Accion.AGACHARSE:
            corredor.fin_gesto = max(corredor.fin_gesto, self.tiempo + self.MARGEN_SOSTENIDO)

    def avanzar(self, segundos: float) -> None:
        if not math.isfinite(segundos) or segundos < 0:
            raise ValueError("El tiempo transcurrido debe ser finito y no negativo.")
        if self.pausada or self.terminada:
            return
        destino = min(self.duracion, self.tiempo + segundos)
        # Resolver por fecha de cruce evita atravesar obstáculos entre fotogramas.
        while self._siguiente < len(self.obstaculos):
            obstaculo = self.obstaculos[self._siguiente]
            if obstaculo.llegada > destino:
                break
            for corredor in self.corredores:
                gesto = corredor.gesto if obstaculo.llegada < corredor.fin_gesto else Accion.NINGUNA
                esquivado = (
                    (not obstaculo.ocupa_todos_los_carriles and corredor.carril != obstaculo.carril)
                    or (obstaculo.tipo == "valla" and gesto is Accion.SALTAR)
                    or (obstaculo.tipo == "arco" and gesto is Accion.AGACHARSE)
                )
                if esquivado:
                    corredor.puntos += 10
                    corredor.aciertos += 1
                    corredor.racha += 1
                else:
                    corredor.puntos -= 20
                    corredor.choques += 1
                    corredor.racha = 0
                    corredor.golpe_hasta = obstaculo.llegada + 0.4
            self._siguiente += 1
        self.tiempo = destino
        for corredor in self.corredores:
            if self.tiempo >= corredor.fin_gesto:
                corredor.gesto = Accion.NINGUNA

    def visibles(self) -> tuple[ObstaculoCarrera, ...]:
        return tuple(
            obstaculo
            for obstaculo in self.obstaculos[self._siguiente :]
            if obstaculo.llegada - self.tiempo <= self.ANTICIPACION
        )


class AnunciadorLider:
    """Decide cuándo anunciar un líder nuevo durante la carrera.

    Solo se anuncia a quien pasa a ir primero en solitario y no era el último
    anunciado: con un obstáculo cada segundo y medio, los empates van y vienen,
    y repetir «¡Ahora lidera Ana!» cada vez que deshace un empate cansaría. Los
    empates no se anuncian; se ven en la insignia de cada pista.
    """

    def __init__(self) -> None:
        self._anunciado: int | None = None
        self._visto = False

    def reiniciar(self) -> None:
        self._anunciado = None
        self._visto = False

    def actualizar(self, lideres: tuple[int, ...]) -> int | None:
        """Índice del jugador a anunciar, o `None` si no hay nada nuevo."""
        if len(lideres) != 1 or lideres[0] == self._anunciado:
            self._visto = self._visto or bool(lideres)
            return None
        primero = not self._visto
        self._anunciado, self._visto = lideres[0], True
        # El primer líder de la carrera no se anuncia: todos acaban de empezar.
        return None if primero else lideres[0]
