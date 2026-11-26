"""Torneo por eliminatorias: el mejor de cada carrera pasa de ronda hasta el campeón."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from random import Random

from .carrera import Carrera

TOTAL_AVATARES = 18
"""Quince animales y tres héroes; el dibujo de cada uno vive en la presentación."""


@dataclass(frozen=True)
class Participante:
    nombre: str
    avatar: int

    def __post_init__(self) -> None:
        if not self.nombre.strip() or len(self.nombre) > 18:
            raise ValueError("Escribe un nombre de 1 a 18 caracteres.")
        if not 0 <= self.avatar < TOTAL_AVATARES:
            raise ValueError("Elige uno de los avatares disponibles.")


@dataclass(frozen=True)
class ResultadoParticipante:
    participante: Participante
    puntos: int
    choques: int
    ronda: int = 1
    racha: int = 0
    """Obstáculos seguidos sin fallar al terminar: desempata a igualdad de puntos."""


def repartir(participantes: tuple, por_tanda: int) -> list[tuple]:
    """Tandas lo más parejas posible: 7 de 3 en 3 son 3, 2 y 2, no 3, 3 y 1.

    Una tanda de uno no enfrenta a nadie: quien corre solo pasa de ronda sin
    haber ganado a nadie.
    """
    cantidad = len(participantes)
    tandas = -(-cantidad // por_tanda)
    base, sobrantes = divmod(cantidad, tandas)
    resultado, inicio = [], 0
    for numero in range(tandas):
        tamano = base + (numero < sobrantes)
        resultado.append(tuple(participantes[inicio : inicio + tamano]))
        inicio += tamano
    return resultado


def ordenar_tanda(resultados) -> list[ResultadoParticipante]:
    """Del mejor al peor: más puntos, y a igualdad de puntos, mejor racha.

    Es el mismo criterio que la insignia de líder durante la carrera, así que
    quien pasa de ronda es quien la pantalla daba por delante. Los choques solo
    cuentan entre tandas distintas (en una misma, a igualdad de puntos todos
    chocaron igual). Si aún empatan, conserva el orden de la tanda (es estable):
    el desempate no puede depender del azar.
    """
    return sorted(resultados, key=lambda r: (-r.puntos, -r.racha, r.choques))


def validar_personajes(participantes) -> None:
    """Cada uno con su personaje, salvo que haya más inscritos que personajes."""
    avatares = [p.avatar for p in participantes]
    if len(avatares) <= TOTAL_AVATARES and len(set(avatares)) != len(avatares):
        raise ValueError("Cada participante necesita un personaje distinto.")


class Torneo:
    """Rondas de tandas de hasta `por_tanda`; solo el ganador de cada tanda sigue.

    Cuando una ronda tiene una sola tanda, esa es la final. Con un corredor por
    tanda no hay a quién ganar: es una contrarreloj de una sola ronda que se
    clasifica por puntos.
    """

    def __init__(
        self, participantes: list[Participante], por_tanda: int = 3, semilla: int | None = None
    ) -> None:
        if not participantes:
            raise ValueError("Inscribe al menos un participante.")
        if por_tanda not in (1, 2, 3):
            raise ValueError("Cada tanda admite de 1 a 3 corredores.")
        if len({p.nombre.casefold().strip() for p in participantes}) != len(participantes):
            raise ValueError("Usa nombres diferentes para cada participante.")
        validar_personajes(participantes)
        self.participantes = tuple(participantes)
        azar = Random(semilla)
        orden = list(participantes)
        azar.shuffle(orden)
        self.orden_sorteado = tuple(orden)
        self.semilla_circuito = azar.getrandbits(32)
        self.por_tanda = por_tanda
        self.resultados: list[ResultadoParticipante] = []
        self.ultima_tanda: tuple[ResultadoParticipante, ...] = ()
        """Resultado de la última tanda registrada, del primero al último."""
        self.ronda = 1
        self._tandas = repartir(self.orden_sorteado, por_tanda)
        self._indice = 0
        self._clasificados: list[Participante] = []
        self._por_ronda: list[list[ResultadoParticipante]] = [[]]
        self._terminado = False
        self._carreras: list[Carrera] = []
        self._antes: dict | None = None

    @property
    def contrarreloj(self) -> bool:
        return self.por_tanda == 1

    @property
    def tanda(self) -> tuple[Participante, ...]:
        return () if self._terminado else self._tandas[self._indice]

    @property
    def terminada(self) -> bool:
        return self._terminado

    @property
    def numero_tanda(self) -> int:
        return self._indice + 1

    @property
    def total_tandas(self) -> int:
        """Tandas de la ronda actual."""
        return len(self._tandas)

    @property
    def es_final(self) -> bool:
        return not self.contrarreloj and len(self._tandas) == 1

    @property
    def nombre_ronda(self) -> str:
        if self.contrarreloj:
            return "Contrarreloj"
        if self.es_final:
            return "Final"
        # Pasa uno por tanda: si caben todos en una carrera, la próxima es la final.
        if len(self._tandas) <= self.por_tanda:
            return "Semifinal"
        return f"Ronda {self.ronda}"

    @property
    def clasificados(self) -> tuple[Participante, ...]:
        """Ganadores de las tandas ya corridas en esta ronda."""
        return tuple(self._clasificados)

    @property
    def clasificacion(self) -> list[ResultadoParticipante]:
        """Del campeón al último.

        Primero los finalistas por su puesto en la final; después los eliminados
        de cada ronda, de la más avanzada a la primera, ordenados por puntos.
        Así una final de dos tiene tercer puesto: el mejor de las semifinales.
        """
        if self.contrarreloj:
            return ordenar_tanda(self.resultados)
        orden: list[ResultadoParticipante] = []
        for ronda in reversed(self._por_ronda):
            orden.extend(ordenar_tanda(r for r in ronda if r not in orden))
        return orden

    @property
    def puede_repetir(self) -> bool:
        return self._antes is not None

    def repetir_ultima(self) -> None:
        """Deshace la última tanda registrada para volver a correrla.

        Sirve si algo falló (la cámara perdió a alguien, un tirón de la
        ventana): el torneo vuelve exactamente al estado de antes de esa tanda.
        Solo se puede deshacer la última.
        """
        if self._antes is None:
            raise ValueError("No hay ninguna carrera que repetir.")
        self.__dict__.update(self._antes)
        self._antes = None

    @property
    def podio(self) -> list[ResultadoParticipante]:
        return self.clasificacion[:3] if self._terminado else []

    def registrar(self, carrera: Carrera) -> Participante | None:
        """Anota la tanda actual; devuelve quién pasa de ronda (o gana la final)."""
        if (
            self.terminada
            or not carrera.terminada
            or len(carrera.corredores) != len(self.tanda)
            or any(carrera is anterior for anterior in self._carreras)
        ):
            raise ValueError("Solo se puede registrar la tanda actual una vez terminada.")
        # Copia del estado para poder repetir esta tanda; no incluye la copia
        # anterior, así que solo se deshace la última.
        self._antes = None
        self._antes = copy.deepcopy(
            {k: v for k, v in self.__dict__.items() if k != "_carreras"}
        ) | {"_carreras": list(self._carreras)}
        resultados = [
            ResultadoParticipante(p, c.puntos, c.choques, self.ronda, c.racha)
            for p, c in zip(self.tanda, carrera.corredores, strict=True)
        ]
        self.resultados.extend(resultados)
        self._carreras.append(carrera)
        self.ultima_tanda = tuple(ordenar_tanda(resultados))
        ganador = None if self.contrarreloj else self.ultima_tanda[0].participante
        if not self.contrarreloj:
            # Los finalistas quedan en la última ronda; el resto, en la que cayó.
            self._por_ronda[-1].extend(
                r for r in resultados if r.participante != ganador or self.es_final
            )
            self._clasificados.append(ganador)
        self._indice += 1
        if self._indice < len(self._tandas):
            return ganador
        if self.contrarreloj or self.es_final:
            self._terminado = True
            return ganador
        # Siguiente ronda con los ganadores, en el orden en que se clasificaron.
        self.ronda += 1
        self._tandas = repartir(tuple(self._clasificados), self.por_tanda)
        self._indice = 0
        self._clasificados = []
        self._por_ronda.append([])
        return ganador
