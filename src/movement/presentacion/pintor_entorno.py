"""Paisaje pre-renderizado con PIL: lo que no se mueve se pinta una sola vez.

Tk repinta el lienzo entero en cada fotograma y su coste crece con el número
de figuras. El paisaje vectorial (cielo, colinas, sendero en bandas y unos
cuarenta óvalos por árbol y pista) se llevaba más de la mitad de ese tiempo.
Como imagen es una sola figura por pista y además admite lo que Tk no sabe
dibujar: degradados, brillo, neblina por profundidad y bordes suavizados.

Los fondos y sprites se generan en un hilo aparte. Tk solo convierte el
resultado a `PhotoImage` cuando lo necesita, porque los objetos de Tk solo se
pueden tocar desde su propio hilo.
"""

from __future__ import annotations

import math
import threading
from concurrent.futures import Future, ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageTk

from .perspectiva import ALTURA_CIELO, DESBORDE_SUELO, TOTAL_PASOS, pesos_bioma

_SUPER = 2
"""Se pinta al doble de tamaño y se reduce: bordes suaves sin antialiasing en PIL."""

FONDO_PANEL = (18, 31, 50)
_RADIO_ESQUINA = 12

Color = tuple[float, float, float]

_PALETAS: tuple[dict[str, Color | float], ...] = (
    {  # Bosque: neblina verdosa y luz tenue entre los árboles.
        "cielo_alto": (46, 84, 98), "cielo_medio": (98, 146, 146), "cielo_bajo": (170, 206, 190),
        "sol": (240, 242, 212), "brillo": (220, 232, 200), "sol_x": 0.76, "sol_y": 0.42,
        "sol_r": 8.0, "montana": (92, 134, 128), "colina": (44, 88, 70),
        "hierba_lejos": (70, 116, 86), "hierba_cerca": (26, 66, 46),
        "camino_lejos": (146, 106, 72), "camino_cerca": (172, 120, 74), "borde": (92, 70, 50),
        "niebla": (168, 204, 190),
    },
    {  # Campo: cielo abierto, hierba luminosa.
        "cielo_alto": (54, 132, 212), "cielo_medio": (118, 180, 232), "cielo_bajo": (204, 234, 246),
        "sol": (255, 248, 204), "brillo": (255, 240, 170), "sol_x": 0.72, "sol_y": 0.30,
        "sol_r": 10.0, "montana": (146, 180, 204), "colina": (118, 166, 72),
        "hierba_lejos": (174, 206, 108), "hierba_cerca": (100, 150, 56),
        "camino_lejos": (200, 156, 100), "camino_cerca": (206, 152, 94), "borde": (138, 102, 62),
        "niebla": (210, 236, 244),
    },
    {  # Atardecer: sol bajo y grande, siluetas violáceas.
        "cielo_alto": (40, 36, 92), "cielo_medio": (196, 88, 122), "cielo_bajo": (255, 176, 112),
        "sol": (255, 222, 150), "brillo": (255, 150, 92), "sol_x": 0.66, "sol_y": 0.80,
        "sol_r": 16.0, "montana": (112, 72, 122), "colina": (96, 62, 90),
        "hierba_lejos": (112, 90, 112), "hierba_cerca": (42, 44, 58),
        "camino_lejos": (222, 156, 108), "camino_cerca": (204, 138, 94), "borde": (86, 56, 60),
        "niebla": (255, 176, 122),
    },
)

# Árboles: (tronco, sombra de copa, copa, luz de copa) por ambiente.
_ARBOLES = (
    ((92, 66, 44), (20, 62, 42), (36, 92, 58), (72, 132, 84)),
    ((112, 82, 52), (66, 122, 46), (104, 158, 62), (164, 204, 98)),
    ((52, 36, 40), (34, 26, 44), (54, 40, 66), (255, 150, 92)),
)
CUBETAS_ARBOL = 20
ESCALA_MINIMA = 0.12


def _mezclar(a: Color, b: Color, t: float) -> Color:
    return tuple(x + (y - x) * t for x, y in zip(a, b, strict=True))


def paleta(paso: int) -> dict[str, Color | float]:
    pesos = pesos_bioma(paso)
    resultado: dict[str, Color | float] = {}
    for clave in _PALETAS[0]:
        valores = [p[clave] for p in _PALETAS]
        if isinstance(valores[0], tuple):
            resultado[clave] = tuple(
                sum(peso * v[i] for peso, v in zip(pesos, valores, strict=True)) for i in range(3)
            )
        else:
            resultado[clave] = sum(peso * v for peso, v in zip(pesos, valores, strict=True))
    return resultado


def escala_cubeta(cubeta: int) -> float:
    """Escala de un árbol en su cubeta: geométrica, igual de fina cerca y lejos."""
    return ESCALA_MINIMA * (1 / ESCALA_MINIMA) ** (cubeta / (CUBETAS_ARBOL - 1))


def cubeta_arbol(escala: float) -> int:
    proporcion = math.log(max(escala, ESCALA_MINIMA) / ESCALA_MINIMA) / math.log(1 / ESCALA_MINIMA)
    return max(0, min(CUBETAS_ARBOL - 1, round(proporcion * (CUBETAS_ARBOL - 1))))


# --- Pintura (sin Tk: se ejecuta en el hilo auxiliar) ----------------------------


def pintar_fondo(ancho: int, alto: int, paso: int) -> Image.Image:
    """Cielo, montañas, hierba y sendero de una pista para un paso de ambiente."""
    p = paleta(paso)
    w, h = ancho * _SUPER, alto * _SUPER
    cielo = ALTURA_CIELO * _SUPER
    suelo_alto = (alto - DESBORDE_SUELO - ALTURA_CIELO) * _SUPER
    filas = np.arange(h, dtype=np.float32)[:, None]
    columnas = np.arange(w, dtype=np.float32)[None, :]
    lienzo = np.zeros((h, w, 3), np.float32)

    # Cielo en tres tonos: el medio da el rosa del atardecer.
    t = np.clip(filas / cielo, 0, 1)
    arriba = np.clip(t / 0.55, 0, 1)
    abajo = np.clip((t - 0.55) / 0.45, 0, 1)
    for canal in range(3):
        tono = (
            p["cielo_alto"][canal]
            + (p["cielo_medio"][canal] - p["cielo_alto"][canal]) * arriba
            + (p["cielo_bajo"][canal] - p["cielo_medio"][canal]) * abajo
        )
        lienzo[:, :, canal] = np.broadcast_to(tono, (h, w))

    # Sol con halo: lo que más cambia de un ambiente a otro.
    sx, sy, radio = p["sol_x"] * w, p["sol_y"] * cielo, p["sol_r"] * _SUPER
    distancia = np.sqrt((columnas - sx) ** 2 + (filas - sy) ** 2)
    halo = np.exp(-((distancia / (radio * 4.5)) ** 2)) * 0.55
    disco = np.clip((radio - distancia) / (1.5 * _SUPER) + 0.5, 0, 1)
    for canal in range(3):
        lienzo[:, :, canal] += (p["brillo"][canal] - lienzo[:, :, canal]) * halo
        lienzo[:, :, canal] += (p["sol"][canal] - lienzo[:, :, canal]) * disco

    # Hierba: más clara y con neblina a lo lejos, con grano fino cerca.
    z = np.clip((filas - cielo) / suelo_alto, 0, None)
    lejania = np.clip(1 - z, 0, 1) ** 1.3
    neblina = np.clip(1 - z, 0, 1) ** 5 * 0.5
    grano = np.random.default_rng(7).normal(0, 1, (h, w)).astype(np.float32)
    por_debajo = filas >= cielo
    for canal in range(3):
        cerca, lejos = p["hierba_cerca"][canal], p["hierba_lejos"][canal]
        tono = cerca + (lejos - cerca) * lejania
        tono = tono + (p["niebla"][canal] - tono) * neblina + grano * 7 * np.clip(z, 0, 1)
        lienzo[:, :, canal] = np.where(por_debajo, tono, lienzo[:, :, canal])

    imagen = Image.fromarray(np.clip(lienzo, 0, 255).astype(np.uint8))
    dibujo = ImageDraw.Draw(imagen)
    _montanas(dibujo, w, cielo, p)
    _sendero(dibujo, w, cielo, suelo_alto, h, p)
    imagen = _vineta(imagen)
    imagen = imagen.resize((ancho, alto), Image.Resampling.LANCZOS)
    return _redondear(imagen)


def _montanas(dibujo: ImageDraw.ImageDraw, w: int, cielo: int, p) -> None:
    azar = np.random.default_rng(3)
    lejos = _mezclar(p["montana"], p["cielo_bajo"], 0.35)
    puntos = [(0, cielo)]
    for i in range(13):
        puntos.append((w * i / 12, cielo * (0.42 + 0.3 * azar.random() if i % 2 else 0.68)))
    puntos.append((w, cielo))
    dibujo.polygon(puntos, fill=tuple(round(c) for c in lejos))
    colina = [(0, cielo)]
    for i in range(41):
        x = w * i / 40
        y = cielo * (0.80 - 0.10 * math.sin(i / 40 * math.tau * 1.5 + 0.6) - 0.05 * math.sin(i / 3))
        colina.append((x, y))
    colina.append((w, cielo + _SUPER))
    dibujo.polygon(colina, fill=tuple(round(c) for c in p["colina"]))


def _sendero(dibujo, w: int, cielo: int, suelo_alto: int, h: int, p) -> None:
    """Borde de tierra, camino y rodadas en el centro de cada carril."""

    def punto(lateral: float, z: float) -> tuple[float, float]:
        return w / 2 + lateral * w * (0.09 + z * 0.91) / 2, cielo + z * suelo_alto

    tope = (h - cielo) / suelo_alto
    bandas = 40
    for banda in range(bandas):
        lejos, cerca = tope * banda / bandas, tope * (banda + 1) / bandas
        neblina = max(0.0, 1 - cerca) ** 3 * 0.5
        borde = _mezclar(_mezclar(p["borde"], p["camino_lejos"], 0.2), p["niebla"], neblina)
        camino = _mezclar(p["camino_lejos"], p["camino_cerca"], min(1.0, cerca))
        camino = _mezclar(camino, p["niebla"], neblina)
        oscuro = _mezclar(camino, p["borde"], 0.28)
        capas = ((0.86, borde), (0.78, oscuro), (0.70, camino))
        for mitad, color in capas:
            dibujo.polygon(
                [
                    punto(-mitad, lejos), punto(mitad, lejos),
                    punto(mitad, cerca), punto(-mitad, cerca),
                ],
                fill=tuple(round(c) for c in color),
            )
        # Rodadas: las pisadas gastan el centro de cada carril y lo hacen legible.
        for centro in (-0.5, 0.0, 0.5):
            dibujo.polygon(
                [
                    punto(centro - 0.07, lejos), punto(centro + 0.07, lejos),
                    punto(centro + 0.07, cerca), punto(centro - 0.07, cerca),
                ],
                fill=tuple(round(c) for c in _mezclar(camino, oscuro, 0.45)),
            )


def _vineta(imagen: Image.Image) -> Image.Image:
    w, h = imagen.size
    y, x = np.ogrid[:h, :w]
    distancia = ((x - w / 2) / (w / 2)) ** 2 + ((y - h * 0.55) / (h * 0.75)) ** 2
    factor = np.clip(1 - 0.22 * distancia, 0.6, 1)[:, :, None]
    return Image.fromarray(np.clip(np.asarray(imagen) * factor, 0, 255).astype(np.uint8))


def _redondear(imagen: Image.Image) -> Image.Image:
    """Esquinas redondeadas sobre el color del panel: la pista parece una tarjeta."""
    mascara = Image.new("L", (imagen.width * 4, imagen.height * 4), 0)
    ImageDraw.Draw(mascara).rounded_rectangle(
        (0, 0, mascara.width - 1, mascara.height - 1), _RADIO_ESQUINA * 4, fill=255
    )
    mascara = mascara.resize(imagen.size, Image.Resampling.LANCZOS)
    fondo = Image.new("RGB", imagen.size, FONDO_PANEL)
    fondo.paste(imagen, (0, 0), mascara)
    return fondo


def pintar_arbol(bioma: int, cubeta: int, variante: int, radio_base: float) -> Image.Image:
    """Sprite RGBA apoyado en su borde inferior; los lejanos ya traen la neblina."""
    escala = escala_cubeta(cubeta)
    r = radio_base * escala * _SUPER
    tronco, sombra, copa, luz = _ARBOLES[bioma]
    niebla = _PALETAS[bioma]["niebla"]
    lejania = (1 - (escala - ESCALA_MINIMA) / (1 - ESCALA_MINIMA)) ** 2 * (0.6, 0.6, 0.3)[bioma]
    tronco, sombra, copa, luz = (_mezclar(c, niebla, lejania) for c in (tronco, sombra, copa, luz))
    altura = r * (3.0, 2.0, 3.4)[bioma]
    ancho = int(r * 2.6) + 4
    alto = int(altura + r * 1.2) + 4
    imagen = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(imagen)
    cx, pie = ancho / 2, alto - 2

    def rgba(color: Color, alfa: int = 255) -> tuple[int, int, int, int]:
        return (*(round(c) for c in color), alfa)

    suelo = _mezclar(_mezclar(_PALETAS[bioma]["hierba_cerca"], (0, 0, 0), 0.35), niebla, lejania)
    d.ellipse((cx - r, pie - r * 0.22, cx + r, pie + r * 0.12), fill=rgba(suelo))
    d.rectangle((cx - r * 0.13, pie - altura * 0.55, cx + r * 0.13, pie), fill=rgba(tronco))
    d.rectangle((cx + r * 0.02, pie - altura * 0.55, cx + r * 0.13, pie), fill=rgba(sombra, 90))
    lado = 1 if variante else -1
    if bioma == 0:
        # Abeto: tres pisos con la cara iluminada a la izquierda.
        for piso in range(3):
            base = pie - altura * (0.28 + piso * 0.22)
            mitad = r * (1.15 - piso * 0.27)
            punta = base - altura * 0.36
            d.polygon([(cx - mitad, base), (cx + mitad, base), (cx, punta)], fill=rgba(sombra))
            d.polygon([(cx - mitad, base), (cx, base), (cx, punta)], fill=rgba(copa))
            d.polygon(
                [(cx - mitad * 0.55, base - (base - punta) * 0.35), (cx - mitad * 0.15, base),
                 (cx, punta)],
                fill=rgba(luz, 150),
            )
    elif bioma == 1:
        # Árbol redondo con arbusto en flor al pie.
        copas = ((0, -0.95, 1.0), (-0.55 * lado, -0.7, 0.72), (0.6 * lado, -0.62, 0.66))
        for dx, dy, f in copas:
            x0, y0 = cx + dx * r, pie - altura * 0.62 + dy * r * 0.6
            d.ellipse((x0 - r * f, y0 - r * f, x0 + r * f, y0 + r * f), fill=rgba(sombra))
        for dx, dy, f in copas:
            x0, y0 = cx + dx * r - r * 0.12, pie - altura * 0.62 + dy * r * 0.6 - r * 0.1
            d.ellipse((x0 - r * f * 0.8, y0 - r * f * 0.8, x0 + r * f * 0.8, y0 + r * f * 0.8),
                      fill=rgba(copa))
        x0, y0 = cx - r * 0.35, pie - altura * 0.62 - r * 0.75
        d.ellipse((x0 - r * 0.35, y0 - r * 0.3, x0 + r * 0.35, y0 + r * 0.3), fill=rgba(luz, 170))
        d.ellipse((cx - r * 0.9, pie - r * 0.42, cx + r * 0.2, pie + r * 0.05), fill=rgba(copa))
        for fx in (-0.6, -0.25, 0.05):
            d.ellipse((cx + fx * r - r * 0.07, pie - r * 0.32, cx + fx * r + r * 0.07,
                       pie - r * 0.18), fill=(255, 226, 140, 255))
    else:
        # Ciprés en contraluz: estrecho y apuntado; el sol bajo enciende el borde derecho.
        base, cima = pie - altura * 0.14, pie - altura

        def silueta(desplazamiento: float, estrechar: float) -> list[tuple[float, float]]:
            puntos = []
            for i in range(25):
                t = i / 24
                mitad = r * 0.62 * estrechar * math.sin(math.pi * t**0.8) * (1 - 0.45 * t)
                puntos.append((cx + desplazamiento + mitad, base + (cima - base) * t))
            for i in range(24, -1, -1):
                t = i / 24
                mitad = r * 0.62 * estrechar * math.sin(math.pi * t**0.8) * (1 - 0.45 * t)
                puntos.append((cx + desplazamiento - mitad, base + (cima - base) * t))
            return puntos

        d.polygon(silueta(0, 1.0), fill=rgba(luz))
        d.polygon(silueta(-r * 0.09, 0.97), fill=rgba(copa))
        d.polygon(silueta(-r * 0.2, 0.55), fill=rgba(sombra))
    return _reducir_sprite(imagen)


def _reducir_sprite(imagen: Image.Image) -> Image.Image:
    imagen = imagen.filter(ImageFilter.GaussianBlur(0.6 * _SUPER))
    tamano = (max(1, imagen.width // _SUPER), max(1, imagen.height // _SUPER))
    imagen = imagen.resize(tamano, Image.Resampling.LANCZOS)
    # Transparencia de todo o nada: Tk mezcla el alfa parcial por software en cada
    # repintado y con 30 árboles en pantalla eso costaba unos 2,5 ms por fotograma.
    alfa = imagen.getchannel("A").point(lambda valor: 255 if valor > 110 else 0)
    imagen.putalpha(alfa)
    return imagen


ESPECIES = (("conejo", "ciervo"), ("oveja", "vaca"), ("zorro", "conejo"))
"""Animales que asoman en cada ambiente (bosque, campo, atardecer)."""

_LARGO_ANIMAL = {"conejo": 0.75, "ciervo": 1.7, "oveja": 1.25, "vaca": 1.8, "zorro": 1.35}
"""Largo del cuerpo en radios de árbol: el ciervo no puede medir lo que el conejo."""


def pintar_animal(
    bioma: int, especie: int, cubeta: int, mirando: int, radio_base: float
) -> Image.Image:
    """Animal de perfil, apoyado en su borde inferior; mira a la derecha si `mirando` es 0."""
    nombre = ESPECIES[bioma][especie]
    escala = escala_cubeta(cubeta)
    s = radio_base * escala * _SUPER * 1.3
    ancho, alto = int(s * (_LARGO_ANIMAL[nombre] + 1.6)) + 6, int(s * 2.2) + 6
    imagen = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(imagen)
    cx, pie = ancho / 2, alto - 2
    niebla = _PALETAS[bioma]["niebla"]
    lejania = (1 - (escala - ESCALA_MINIMA) / (1 - ESCALA_MINIMA)) ** 2 * (0.6, 0.6, 0.3)[bioma]
    # Al atardecer van a contraluz, como los cipreses: casi siluetas.
    contraluz = 0.45 if bioma == 2 else 0.0

    def tono(color: Color) -> tuple[int, int, int, int]:
        color = _mezclar(_mezclar(color, (40, 28, 48), contraluz), niebla, lejania)
        return (*(round(c) for c in color), 255)

    def elipse(x: float, y: float, rx: float, ry: float, color: Color) -> None:
        d.ellipse(
            (cx + (x - rx) * s, pie + (y - ry) * s, cx + (x + rx) * s, pie + (y + ry) * s),
            fill=tono(color),
        )

    def pata(x: float, arriba: float, grosor: float, color: Color) -> None:
        d.rounded_rectangle(
            (cx + (x - grosor) * s, pie + arriba * s, cx + (x + grosor) * s, pie),
            radius=max(1, grosor * s), fill=tono(color),
        )

    def poligono(puntos, color: Color) -> None:
        d.polygon([(cx + x * s, pie + y * s) for x, y in puntos], fill=tono(color))

    ojo = (30, 24, 28)
    if nombre == "conejo":
        pelo, claro = (150, 122, 98), (226, 212, 194)
        elipse(-0.05, -0.27, 0.33, 0.24, pelo)
        elipse(-0.18, -0.16, 0.2, 0.15, _mezclar(pelo, (0, 0, 0), 0.15))
        elipse(0.27, -0.46, 0.17, 0.15, pelo)
        elipse(0.2, -0.78, 0.055, 0.2, pelo)
        elipse(0.3, -0.76, 0.055, 0.19, _mezclar(pelo, (255, 190, 190), 0.3))
        elipse(-0.37, -0.33, 0.09, 0.09, claro)
        elipse(0.32, -0.49, 0.03, 0.03, ojo)
        elipse(0.18, -0.06, 0.12, 0.05, claro)
    elif nombre == "ciervo":
        pelo, claro = (160, 104, 62), (236, 214, 180)
        for x, sombra in ((-0.55, 0.2), (-0.38, 0.0), (0.42, 0.2), (0.58, 0.0)):
            pata(x, -0.9, 0.055, _mezclar(pelo, (0, 0, 0), sombra))
        elipse(0.0, -0.95, 0.68, 0.27, pelo)
        elipse(0.05, -0.8, 0.5, 0.11, claro)
        poligono([(0.45, -1.1), (0.62, -1.62), (0.82, -1.58), (0.72, -0.98)], pelo)
        elipse(0.85, -1.62, 0.2, 0.12, pelo)
        elipse(1.0, -1.58, 0.07, 0.05, (60, 40, 34))
        elipse(0.8, -1.66, 0.03, 0.03, ojo)
        elipse(0.66, -1.76, 0.08, 0.04, pelo)
        astas = (110, 82, 58)
        for base in (0.72, 0.8):
            d.line(
                [(cx + base * s, pie - 1.72 * s), (cx + (base - 0.12) * s, pie - 2.05 * s)],
                fill=tono(astas), width=max(1, round(s * 0.05)),
            )
            d.line(
                [(cx + (base - 0.06) * s, pie - 1.88 * s),
                 (cx + (base + 0.06) * s, pie - 2.02 * s)],
                fill=tono(astas), width=max(1, round(s * 0.04)),
            )
        elipse(-0.66, -1.1, 0.08, 0.06, claro)
    elif nombre == "oveja":
        lana, cara = (242, 240, 232), (52, 44, 48)
        for x in (-0.38, 0.32):
            pata(x, -0.42, 0.05, cara)
        for x, y, r in ((-0.4, -0.62, 0.25), (-0.1, -0.72, 0.28), (0.22, -0.66, 0.25),
                        (-0.25, -0.48, 0.25), (0.12, -0.5, 0.26)):
            elipse(x, y, r, r * 0.9, lana)
        elipse(0.52, -0.66, 0.15, 0.17, cara)
        elipse(0.43, -0.78, 0.09, 0.05, cara)
        elipse(0.56, -0.7, 0.03, 0.03, (240, 240, 240))
    elif nombre == "vaca":
        piel, mancha, hocico = (246, 242, 234), (48, 42, 46), (232, 168, 168)
        for x in (-0.62, -0.45, 0.45, 0.62):
            pata(x, -0.75, 0.07, piel)
        elipse(0.0, -0.88, 0.75, 0.32, piel)
        elipse(-0.3, -0.95, 0.22, 0.16, mancha)
        elipse(0.25, -0.8, 0.18, 0.12, mancha)
        elipse(0.0, -0.58, 0.14, 0.08, hocico)
        elipse(0.88, -1.0, 0.2, 0.22, piel)
        elipse(0.95, -0.86, 0.15, 0.1, hocico)
        elipse(0.85, -1.08, 0.03, 0.03, ojo)
        poligono([(0.78, -1.18), (0.7, -1.32), (0.84, -1.2)], (220, 206, 170))
        elipse(-0.78, -0.82, 0.05, 0.2, mancha)
    else:  # zorro
        pelo, claro, oscuro = (222, 112, 44), (250, 238, 222), (60, 36, 34)
        poligono([(-0.45, -0.55), (-1.05, -0.62), (-1.15, -0.4), (-0.5, -0.38)], pelo)
        elipse(-1.05, -0.5, 0.13, 0.1, claro)
        for x in (-0.35, -0.2, 0.3, 0.45):
            pata(x, -0.38, 0.045, oscuro)
        elipse(0.0, -0.5, 0.5, 0.2, pelo)
        elipse(0.05, -0.38, 0.35, 0.08, claro)
        elipse(0.58, -0.68, 0.18, 0.15, pelo)
        poligono([(0.68, -0.72), (0.98, -0.62), (0.68, -0.58)], claro)
        elipse(0.97, -0.62, 0.035, 0.03, oscuro)
        poligono([(0.45, -0.78), (0.5, -0.98), (0.6, -0.8)], oscuro)
        poligono([(0.6, -0.8), (0.68, -0.98), (0.72, -0.78)], oscuro)
        elipse(0.66, -0.7, 0.025, 0.025, ojo)
    if mirando:
        imagen = ImageOps.mirror(imagen)
    return _reducir_sprite(imagen)


def pintar_sombra(ancho: int) -> Image.Image:
    """Sombra difusa del corredor; una elipse plana se veía recortada."""
    alto = max(4, ancho // 4)
    imagen = Image.new("RGBA", (ancho + 16, alto + 16), (0, 0, 0, 0))
    ImageDraw.Draw(imagen).ellipse((8, 8, ancho + 8, alto + 8), fill=(20, 10, 18, 150))
    return imagen.filter(ImageFilter.GaussianBlur(4))


# --- Caché y conversión a Tk (hilo de la ventana) ---------------------------------


class PintorEntorno:
    """Sirve fondos y sprites ya convertidos a Tk, generándolos por adelantado."""

    def __init__(self, maestro) -> None:
        self._maestro = maestro
        self._hilo = ThreadPoolExecutor(max_workers=1, thread_name_prefix="pintor")
        self._lock = threading.Lock()
        self._pendientes: dict[tuple, Future] = {}
        self._tk: dict[tuple, ImageTk.PhotoImage] = {}
        self._tamano_fondo: tuple[int, int] | None = None
        self._ultimo_fondo = None

    def preparar(self, ancho: int, alto: int, radio_arbol: float, paso: int = 0) -> None:
        """Encarga todo lo de ese tamaño, empezando por el paso que se ve ahora."""
        if self._tamano_fondo == (ancho, alto):
            return
        self._tamano_fondo = (ancho, alto)
        with self._lock:
            # Al redimensionar, lo encargado para el tamaño anterior ya no sirve.
            for clave in [c for c in self._pendientes if c[0] == "fondo"]:
                if self._pendientes[clave].cancel():
                    del self._pendientes[clave]
        for orden in sorted(range(TOTAL_PASOS), key=lambda p: abs(p - paso)):
            self._encargar(("fondo", ancho, alto, orden), pintar_fondo, ancho, alto, orden)
        for bioma in range(3):
            for cubeta in range(CUBETAS_ARBOL):
                for variante in (0, 1):
                    clave = ("arbol", bioma, cubeta, variante, round(radio_arbol, 1))
                    self._encargar(clave, pintar_arbol, bioma, cubeta, variante, radio_arbol)
        for bioma in range(3):
            for especie in range(len(ESPECIES[bioma])):
                for cubeta in range(CUBETAS_ARBOL):
                    for mirando in (0, 1):
                        argumentos = (bioma, especie, cubeta, mirando, round(radio_arbol, 1))
                        self._encargar(("animal", *argumentos), pintar_animal, *argumentos)

    def fondo(self, ancho: int, alto: int, paso: int):
        clave = ("fondo", ancho, alto, paso)
        if clave in self._tk or self._convertir_si_listo(clave):
            self._ultimo_fondo = self._tk[clave]
            return self._ultimo_fondo
        # Mientras se genera el paso exacto vale el más cercano ya listo.
        for distancia in range(1, TOTAL_PASOS):
            for vecino in (paso - distancia, paso + distancia):
                listo = ("fondo", ancho, alto, vecino)
                if listo in self._tk or self._convertir_si_listo(listo):
                    self._ultimo_fondo = self._tk[listo]
                    return self._ultimo_fondo
        # Al redimensionar vale un instante el del tamaño anterior: pintar aquí
        # costaría más de 100 ms en cada paso del arrastre.
        if self._ultimo_fondo is not None:
            return self._ultimo_fondo
        self._ultimo_fondo = self._convertir(
            clave, self._esperar(clave, pintar_fondo, ancho, alto, paso)
        )
        return self._ultimo_fondo

    def arbol(self, bioma: int, cubeta: int, variante: int, radio: float):
        clave = ("arbol", bioma, cubeta, variante, round(radio, 1))
        if clave in self._tk or self._convertir_si_listo(clave):
            return self._tk[clave]
        return self._convertir(
            clave, self._esperar(clave, pintar_arbol, bioma, cubeta, variante, radio)
        )

    def animal(self, bioma: int, especie: int, cubeta: int, mirando: int, radio: float):
        argumentos = (bioma, especie, cubeta, mirando, round(radio, 1))
        clave = ("animal", *argumentos)
        if clave in self._tk or self._convertir_si_listo(clave):
            return self._tk[clave]
        return self._convertir(clave, self._esperar(clave, pintar_animal, *argumentos))

    def sombra(self, ancho: int):
        clave = ("sombra", ancho)
        if clave not in self._tk:
            self._convertir(clave, pintar_sombra(ancho))
        return self._tk[clave]

    def cerrar(self) -> None:
        self._hilo.shutdown(wait=False, cancel_futures=True)

    def _encargar(self, clave: tuple, funcion, *argumentos) -> None:
        with self._lock:
            if clave not in self._pendientes and clave not in self._tk:
                self._pendientes[clave] = self._hilo.submit(funcion, *argumentos)

    def _esperar(self, clave: tuple, funcion, *argumentos) -> Image.Image:
        with self._lock:
            futuro = self._pendientes.pop(clave, None)
        if futuro is not None and futuro.done():
            return futuro.result()
        return funcion(*argumentos)

    def _convertir_si_listo(self, clave: tuple) -> bool:
        with self._lock:
            futuro = self._pendientes.get(clave)
            if futuro is None or not futuro.done():
                return False
            del self._pendientes[clave]
        self._convertir(clave, futuro.result())
        return True

    def _convertir(self, clave: tuple, imagen: Image.Image):
        self._tk[clave] = ImageTk.PhotoImage(imagen, master=self._maestro)
        return self._tk[clave]
