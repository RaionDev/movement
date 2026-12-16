"""Identidad visual de cada fase; no altera recorridos ni colisiones."""
from __future__ import annotations

import math

from PIL import ImageDraw

NOMBRES_TRAMOS = {
    "natural": ("Bosque", "Campo", "Atardecer"),
    "cumbres": ("Cumbres", "Valle alpino", "Cima dorada"),
    "festival": ("Luna", "Festival", "Gran final"),
}


def tema_ronda(nombre_ronda: str) -> str:
    return {"Semifinal": "cumbres", "Final": "festival"}.get(nombre_ronda, "natural")


def ambientar_paleta(paleta: dict, tema: str) -> dict:
    resultado = dict(paleta)
    if tema == "cumbres":
        resultado.update(
            cielo_alto=(35, 82, 142),
            cielo_medio=(112, 168, 204),
            cielo_bajo=(214, 234, 236),
            montana=(88, 114, 144),
            colina=(62, 102, 92),
            niebla=(203, 225, 231),
        )
    elif tema == "festival":
        resultado.update(
            cielo_alto=(11, 16, 46),
            cielo_medio=(29, 38, 82),
            cielo_bajo=(98, 76, 132),
            sol=(252, 245, 212),
            brillo=(130, 160, 224),
            sol_r=11.5,
            sol_y=0.3,
            montana=(46, 54, 94),
            colina=(34, 62, 72),
            hierba_lejos=(58, 96, 100),
            hierba_cerca=(24, 52, 62),
            niebla=(110, 118, 166),
        )
    elif tema != "natural":
        raise ValueError(f"Escenario desconocido: {tema}")
    return resultado


def dibujar_identidad(dibujo: ImageDraw.ImageDraw, ancho: int, cielo: int, tema: str) -> None:
    """Decoración lejana fuera del sendero; queda integrada en el fondo opaco."""
    if tema == "cumbres":
        picos = (
            (0.14, 0.14, 0.24, (104, 129, 156), (74, 96, 124)),
            (0.36, 0.34, 0.16, (118, 142, 168), (88, 110, 138)),
            (0.84, 0.08, 0.28, (98, 124, 152), (68, 91, 120)),
        )
        for centro, altura, radio, luz_roca, sombra_roca in picos:
            x, y, r = ancho * centro, cielo * altura, ancho * radio
            dibujo.polygon([(x - r, cielo), (x, y), (x + r, cielo)], fill=luz_roca)
            dibujo.polygon([(x, y), (x + r * 0.14, cielo), (x + r, cielo)], fill=sombra_roca)
            # Casquete de nieve con vertiente iluminada y sombra azulada.
            nieve_izq = [
                (x, y),
                (x - r * 0.36, y + (cielo - y) * 0.38),
                (x - r * 0.15, y + (cielo - y) * 0.28),
                (x + r * 0.05, y + (cielo - y) * 0.42),
                (x + r * 0.06, cielo * 0.2 + y * 0.8),
            ]
            nieve_der = [
                (x, y),
                (x + r * 0.05, y + (cielo - y) * 0.42),
                (x + r * 0.22, y + (cielo - y) * 0.30),
                (x + r * 0.38, y + (cielo - y) * 0.36),
            ]
            dibujo.polygon(nieve_izq, fill=(240, 248, 250))
            dibujo.polygon(nieve_der, fill=(192, 214, 232))
    elif tema == "festival":
        for numero in range(40):
            x = (numero * 73 % 997) / 997 * ancho
            y = (numero * 37 % 89) / 100 * cielo * 0.9
            if numero % 7 == 0:
                r = 4.2
                dibujo.line((x - r, y, x + r, y), fill=(248, 242, 208), width=2)
                dibujo.line((x, y - r, x, y + r), fill=(248, 242, 208), width=2)
                dibujo.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 252, 236))
            else:
                r = 1.2 if numero % 3 else 2.2
                dibujo.ellipse((x - r, y - r, x + r, y + r), fill=(236, 228, 194))
        # Guirnaldas sobre el horizonte: no parecen vigas a la altura del corredor.
        tonos = ((255, 210, 108), (255, 134, 108), (144, 224, 216), (255, 228, 148))
        for lado in (0.0, 0.76):
            x0, x1 = ancho * lado, ancho * (lado + 0.24)
            puntos_cuerda = []
            for paso in range(11):
                t = paso / 10
                px = x0 + (x1 - x0) * t
                py = cielo * (0.04 + 0.28 * math.sin(math.pi * t))
                puntos_cuerda.append((px, py))
            dibujo.line(puntos_cuerda, fill=(196, 162, 94), width=2)
            for numero in range(5):
                t = (numero + 0.5) / 5
                x = x0 + (x1 - x0) * t
                y = cielo * (0.04 + 0.28 * math.sin(math.pi * t))
                tono = tonos[numero % len(tonos)]
                dibujo.ellipse((x - 8, y - 4, x + 8, y + 12), fill=(120, 84, 92))
                dibujo.ellipse((x - 5, y - 1, x + 5, y + 9), fill=tono)
                dibujo.rectangle((x - 3, y - 2, x + 3, y), fill=(72, 52, 58))
