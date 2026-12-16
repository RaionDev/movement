"""Miniatura de la cámara con cada esqueleto del color de su pista."""

from __future__ import annotations

from collections.abc import Sequence

import cv2
from PIL import Image

from ..aplicacion.casos_uso.procesar_jugadores import EstadoJugador, ResultadoJugadores
from ..dominio.entidades import ESQUELETO, PersonaDetectada, PuntoClave
from ..dominio.puertos import Imagen

_GRIS = (150, 150, 150)
_CONFIANZA_DIBUJO = 0.3


def _bgr(color: str) -> tuple[int, int, int]:
    return int(color[5:7], 16), int(color[3:5], 16), int(color[1:3], 16)


class VistaPreviaJugadores:
    """Prepara la miniatura en el hilo de análisis, no en el del juego.

    Reducir y dibujar sobre la imagen completa cuesta varios milisegundos que
    el juego no puede permitirse a 60 fps; aquí se hacen a la par del detector
    y la ventana solo tiene que mostrar el resultado.

    Sirve sobre todo para saber quién es quién: el esqueleto de cada persona
    sale con el color de su pista y su número encima; el público, en gris.
    """

    def __init__(self, colores: Sequence[str], ancho: int = 192, alto: int = 108) -> None:
        self._colores = [_bgr(color) for color in colores]
        self._ancho = ancho
        self._alto = alto

    def __call__(self, imagen: Imagen, resultado: ResultadoJugadores) -> Image.Image:
        alto, ancho = imagen.shape[:2]
        escala = min(self._ancho / ancho, self._alto / alto)
        tamano = (max(1, round(ancho * escala)), max(1, round(alto * escala)))
        # Oscurecida para que los esqueletos destaquen sobre cualquier fondo.
        lienzo = cv2.convertScaleAbs(
            cv2.resize(imagen, tamano, interpolation=cv2.INTER_AREA), alpha=0.6
        )
        plazas = {id(e.persona): e for e in resultado.estados if e.persona is not None}
        for persona in resultado.fotograma.personas:
            estado = plazas.get(id(persona))
            color = self._colores[estado.plaza % len(self._colores)] if estado else _GRIS
            self._esqueleto(lienzo, persona, escala, color)
            if estado is not None:
                self._rotulo(lienzo, persona, escala, color, f"J{estado.plaza + 1}")
        for estado in resultado.estados:
            color = self._colores[estado.plaza % len(self._colores)]
            self._centro(lienzo, estado, escala, color)
        return Image.fromarray(cv2.cvtColor(lienzo, cv2.COLOR_BGR2RGB))

    @staticmethod
    def _centro(lienzo, estado: EstadoJugador, escala: float, color) -> None:
        referencia = estado.referencia
        if referencia is None:
            return
        alto, ancho = lienzo.shape[:2]
        x = max(0, min(ancho - 1, round(referencia.x * escala)))
        y = max(0, min(alto - 1, round(referencia.y * escala)))
        # La línea queda anclada a la calibración, nunca al esqueleto que se mueve.
        for inicio in range(0, alto - 12, 8):
            cv2.line(lienzo, (x, inicio), (x, min(inicio + 4, alto - 12)), color, 1)
        cv2.drawMarker(lienzo, (x, y), (0, 0, 0), cv2.MARKER_CROSS, 11, 3)
        cv2.drawMarker(lienzo, (x, y), color, cv2.MARKER_CROSS, 9, 1)
        texto = f"J{estado.plaza + 1}:0"
        sitio = (max(0, min(ancho - 32, x - 16)), alto - 3)
        cv2.putText(lienzo, texto, sitio, cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 0), 3)
        cv2.putText(lienzo, texto, sitio, cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)
        if estado.persona is not None:
            hombros = estado.persona.pose.centro_hombros
            if hombros.confianza >= _CONFIANZA_DIBUJO:
                actual = max(0, min(ancho - 1, round(hombros.x * escala)))
                cv2.line(lienzo, (x, y), (actual, y), color, 1)
                cv2.circle(lienzo, (actual, y), 3, (0, 0, 0), -1)
                cv2.circle(lienzo, (actual, y), 2, (255, 255, 255), -1)

    @staticmethod
    def _esqueleto(lienzo, persona: PersonaDetectada, escala: float, color) -> None:
        pose = persona.pose
        for origen, destino in ESQUELETO:
            a, b = pose.punto(PuntoClave(origen)), pose.punto(PuntoClave(destino))
            if min(a.confianza, b.confianza) < _CONFIANZA_DIBUJO:
                continue
            cv2.line(
                lienzo,
                (round(a.x * escala), round(a.y * escala)),
                (round(b.x * escala), round(b.y * escala)),
                color,
                2,
                cv2.LINE_AA,
            )

    @staticmethod
    def _rotulo(lienzo, persona: PersonaDetectada, escala: float, color, texto: str) -> None:
        if persona.caja is not None:
            x = (persona.caja[0] + persona.caja[2]) / 2 * escala
            y = persona.caja[1] * escala
        else:
            hombros = persona.pose.centro_hombros
            x, y = hombros.x * escala, hombros.y * escala - 20
        posicion = (max(0, round(x) - 9), max(11, round(y) - 3))
        cv2.putText(lienzo, texto, posicion, cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 3)
        cv2.putText(lienzo, texto, posicion, cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
