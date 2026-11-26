"""Miniatura de la cámara con cada esqueleto del color de su pista."""

from __future__ import annotations

from collections.abc import Sequence

import cv2
from PIL import Image

from ..aplicacion.casos_uso.procesar_jugadores import ResultadoJugadores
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
        return Image.fromarray(cv2.cvtColor(lienzo, cv2.COLOR_BGR2RGB))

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
