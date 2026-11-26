"""Capa animada del paisaje: lo que se mueve con la carrera.

El cielo, la hierba y el sendero son una imagen ya pintada (`pintor_entorno`);
aquí solo queda lo que avanza hacia el corredor. Los árboles toman el aspecto
del ambiente en el que *aparecen* en el horizonte, no el del momento: al
entrar al campo los abetos cercanos siguen pasando mientras a lo lejos asoman
árboles redondos, como cuando se viaja de una región a otra.
"""

from __future__ import annotations

import math

from .lugares_carrera import dibujar_farolillos, dibujar_molino, dibujar_puente
from .perspectiva import DESBORDE_SUELO, Perspectiva, bioma, paso_fondo, pesos_bioma
from .pintor_entorno import ESCALA_MINIMA, ESPECIES, PintorEntorno, cubeta_arbol, paleta

_ARBOLES_POR_LADO = 5
_VELOCIDAD_ARBOLES = 0.1
"""Vueltas por segundo: un árbol tarda 10 s en cruzar, y al final solo pasan cipreses."""
_ANIMALES_POR_LADO = 2
_BORDE_SENDERO = 0.86
"""Borde exterior del camino en unidades de `Perspectiva.punto` (ver `pintor_entorno`)."""
_PAJAROS = 3
_PIEDRAS = 12
_LUCIERNAGAS = 10
_colores_suelo: dict[int, tuple[str, str, str]] = {}


def mezclar_color(inicio: str, fin: str, avance: float) -> str:
    canales = [
        round(int(inicio[i : i + 2], 16) * (1 - avance) + int(fin[i : i + 2], 16) * avance)
        for i in (1, 3, 5)
    ]
    return "#" + "".join(f"{canal:02x}" for canal in canales)


def _hex(color, factor: float = 1.0) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c * factor))):02x}" for c in color)


def _suelo(paso: int) -> tuple[str, str, str]:
    """Piedras y marcas de carril en el tono del camino de cada ambiente."""
    if paso not in _colores_suelo:
        camino = paleta(paso)["camino_cerca"]
        _colores_suelo[paso] = (_hex(camino, 0.72), _hex(camino, 1.18), _hex(camino, 1.28))
    return _colores_suelo[paso]


def radio_arbol(ancho: float) -> float:
    return min(30.0, ancho * 0.085)


def tamano_fondo(vista: Perspectiva) -> tuple[int, int]:
    return round(vista.ancho), round(vista.abajo + DESBORDE_SUELO - vista.arriba)


def dibujar_entorno(
    lienzo,
    pintor: PintorEntorno,
    vista: Perspectiva,
    tiempo: float,
    duracion: float,
    indice: int,
) -> None:
    paso = paso_fondo(tiempo / duracion)
    oscuro, claro, marca = _suelo(paso)
    lienzo.grupo(f"naturaleza-{indice}")
    lienzo.create_image(
        vista.x, vista.arriba, image=pintor.fondo(*tamano_fondo(vista), paso), anchor="nw"
    )
    tope = 1 + DESBORDE_SUELO / vista.alto
    for lateral in (-0.25, 0.25):
        lienzo.create_line(
            *vista.punto(lateral, 0.02),
            *vista.punto(lateral, tope),
            fill=marca,
            dash=(3, 12),
            dashoffset=-int(tiempo * 35),
        )
    for numero in range(_PIEDRAS):
        z = ((numero / _PIEDRAS + tiempo * 0.24) % 1) ** 1.6 * tope
        lateral = ((numero * 7 % 13) / 12 - 0.5) * 1.3
        cx, cy = vista.punto(lateral, z)
        radio = 0.6 + z * 2.2
        lienzo.create_oval(
            cx - radio * 2, cy - radio * 0.6, cx + radio * 2, cy + radio * 0.6,
            fill=oscuro if numero % 2 else claro, outline="",
        )
    _dibujar_pajaros(lienzo, vista, tiempo, indice)
    # Los lugares especiales llevan su propio grupo; lo que sigue vuelve a uno fijo.
    dibujar_puente(lienzo, vista, tiempo, duracion, indice)
    dibujar_molino(lienzo, vista, tiempo, duracion, indice)
    lienzo.grupo(f"arboleda-{indice}")
    _dibujar_arboles(lienzo, pintor, vista, tiempo, duracion)
    dibujar_farolillos(lienzo, vista, tiempo, duracion, indice)
    lienzo.grupo(f"luciernagas-{indice}")
    _dibujar_luciernagas(lienzo, vista, tiempo, pesos_bioma(paso)[2], indice)


def _dibujar_arboles(lienzo, pintor: PintorEntorno, vista: Perspectiva, tiempo, duracion) -> None:
    """Árboles y animales juntos: comparten suelo y deben taparse según la distancia."""
    radio = radio_arbol(vista.ancho)
    figuras = []
    for numero in range(_ARBOLES_POR_LADO):
        fase = (numero / _ARBOLES_POR_LADO + tiempo * _VELOCIDAD_ARBOLES) % 1
        # Momento en que este árbol asomó por el horizonte.
        aparicion = max(0.0, tiempo - fase / _VELOCIDAD_ARBOLES)
        for lado in (-1, 1):
            figuras.append((fase**1.6, lado, numero, bioma(aparicion / duracion), None))
    for numero in range(_ANIMALES_POR_LADO):
        for lado in (-1, 1):
            # Desfasados de los árboles para que no asomen pegados a un tronco.
            recorrido = (numero / _ANIMALES_POR_LADO + 0.13 + 0.27 * (lado > 0)
                         + tiempo * _VELOCIDAD_ARBOLES)
            fase = recorrido % 1
            aparicion = max(0.0, tiempo - fase / _VELOCIDAD_ARBOLES)
            ambiente = bioma(aparicion / duracion)
            # Cada vuelta asoma otro animal del ambiente.
            especie = (int(recorrido) + numero + (lado > 0)) % len(ESPECIES[ambiente])
            figuras.append((fase**1.6, lado, numero, ambiente, especie))
    # De lejos a cerca: con el lienzo reciclado, el elemento i es siempre el
    # i-ésimo más lejano y el orden de dibujo sale correcto sin reordenar nada.
    for z, lado, numero, ambiente, especie in sorted(figuras, key=lambda f: f[:3]):
        escala = ESCALA_MINIMA + z * (1 - ESCALA_MINIMA)
        suelo = vista.horizonte + z * vista.alto
        visible = True
        if especie is None:
            imagen = pintor.arbol(ambiente, cubeta_arbol(escala), (numero + lado) % 2, radio)
            mitad = imagen.width() / 2
            cx = vista.centro + lado * vista.ancho * (0.075 + z * 0.36)
        else:
            # Miran hacia el sendero, como si se asomaran a ver pasar la carrera.
            imagen = pintor.animal(ambiente, especie, cubeta_arbol(escala), int(lado > 0), radio)
            mitad = imagen.width() / 2
            # Siempre en la hierba, con todo el cuerpo fuera del borde del camino:
            # un animal que pisa el sendero parece un obstáculo que hay que esquivar.
            borde = abs(vista.punto(_BORDE_SENDERO, z)[0] - vista.centro)
            cx = vista.centro + lado * (borde + mitad + 3)
            # De cerca ya no cabe en la pista sin pisar el camino: se oculta.
            visible = vista.x <= cx - mitad and cx + mitad <= vista.x + vista.ancho
            if ESPECIES[ambiente][especie] == "conejo":
                suelo -= abs(math.sin(tiempo * 7 + numero * 2 + lado)) * radio * 0.3 * escala
        cx = max(vista.x + mitad, min(vista.x + vista.ancho - mitad, cx))
        lienzo.create_image(
            cx, suelo, image=imagen, anchor="s", state="normal" if visible else "hidden"
        )


def _dibujar_pajaros(lienzo, vista: Perspectiva, tiempo: float, indice: int) -> None:
    """Una bandada pequeña que cruza el cielo aleteando: dos trazos por pájaro."""
    for numero in range(_PAJAROS):
        avance = (tiempo * 0.035 + numero * 0.09 + indice * 0.31) % 1.4 - 0.2
        cx = vista.x + vista.ancho * (1 - avance) + numero * 6
        cy = vista.arriba + 16 + numero * 7 + math.sin(tiempo * 1.3 + numero) * 3
        aleteo = math.sin(tiempo * 11 + numero * 2.1) * 3.5
        tamano = 6 - numero
        # Fuera de la pista se queda plegado en el borde, sin invadir la vecina.
        if not vista.x + tamano < cx < vista.x + vista.ancho - tamano:
            cx, tamano, aleteo = vista.x + vista.ancho / 2, 0, 0
        lienzo.create_line(
            cx - tamano, cy - aleteo, cx, cy, cx + tamano, cy - aleteo,
            fill="#2c2a38" if tamano else "", width=2, smooth=True,
        )


def _dibujar_luciernagas(lienzo, vista: Perspectiva, tiempo: float, tarde: float, indice) -> None:
    if tarde < 0.35:
        return
    for numero in range(_LUCIERNAGAS):
        semilla = numero * 2.399 + indice
        z = ((numero / _LUCIERNAGAS + tiempo * 0.05) % 1) ** 1.4
        lado = 1 if numero % 2 else -1
        lateral = lado * (0.95 + 0.35 * math.sin(semilla * 3.1)) + 0.08 * math.sin(tiempo + semilla)
        cx, cy = vista.punto(lateral, z)
        cy -= (18 + 14 * math.sin(tiempo * 1.7 + semilla)) * (0.3 + z)
        brillo = (0.5 + 0.5 * math.sin(tiempo * 4 + semilla * 5)) * min(1.0, (tarde - 0.35) / 0.4)
        radio = (1.2 + 1.6 * brillo) * (0.5 + z * 0.8)
        if not vista.x + radio < cx < vista.x + vista.ancho - radio:
            cx = vista.x + vista.ancho / 2 + lado * (vista.ancho / 2 - radio - 2)
        lienzo.create_oval(
            cx - radio, cy - radio, cx + radio, cy + radio,
            fill=mezclar_color("#5a3a48", "#ffe27a", brillo), outline="",
        )
