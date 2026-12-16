"""Aspecto de los obstáculos: cada ambiente tiene los suyos.

El dominio solo conoce tres tipos (`bloque` se esquiva, `valla` se salta y
`arco` se pasa agachado); aquí se elige con qué dibujo se presenta cada uno.
El aspecto depende del ambiente en el que el obstáculo *llega* al corredor y,
dentro de él, las variantes salen por turnos para que el recorrido no se
repita. La silueta de cada tipo se mantiene (bajo y estrecho, bajo y ancho,
alto y ancho) para que se reconozca qué gesto pide sin leer el rótulo.

Todo se dibuja con el pie en (x, y): `mitad` es la mitad del ancho y `altura`
la del obstáculo, ya en perspectiva.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

from .perspectiva import bioma

ASPECTOS: dict[str, tuple[tuple[str, ...], ...]] = {
    # Por ambiente (bosque, campo, atardecer), las variantes que van saliendo.
    "bloque": (
        ("barril", "seta", "tocon", "cajas"),
        ("fardo", "cajas", "calabaza", "barril"),
        ("roca", "vasija", "piedras", "barril"),
    ),
    "valla": (
        ("tronco", "troncos"),
        ("cerca", "fardos", "barrera", "abrevadero"),
        ("muro", "troncos", "barrera"),
    ),
    "arco": (
        ("rama", "letrero"),
        ("tuberia", "banderines", "letrero"),
        ("farolillos", "arco_piedra"),
    ),
}


def asignar_aspectos(obstaculos: Iterable, duracion: float) -> tuple[str, ...]:
    """Dibujo de cada obstáculo de la carrera, en el mismo orden.

    Las variantes de cada tipo y ambiente salen por turnos, así que dos
    obstáculos iguales seguidos nunca llevan el mismo dibujo. Depende solo de
    la carrera: el dibujo no cambia mientras el obstáculo se acerca.
    """
    turnos: dict[tuple[str, int], int] = {}
    aspectos = []
    for obstaculo in obstaculos:
        ambiente = bioma(obstaculo.llegada / duracion)
        variantes = ASPECTOS[obstaculo.tipo][ambiente]
        turno = turnos.get((obstaculo.tipo, ambiente), 0)
        turnos[(obstaculo.tipo, ambiente)] = turno + 1
        aspectos.append(variantes[turno % len(variantes)])
    return tuple(aspectos)


def dibujar_obstaculo(
    lienzo,
    aspecto: str,
    x: float,
    y: float,
    mitad: float,
    altura: float,
    escala: float,
    tiempo: float = 0.0,
) -> None:
    """Dibuja el obstáculo; `tiempo` solo mueve adornos, nunca la silueta.

    Lo que se mueve (banderines, farolillos, hojas, hierba) cuelga de la
    estructura o crece a su pie. Postes, vigas y bultos no se mueven: son lo
    que el jugador lee para decidir el gesto, y la colisión no cambia.
    """
    borde = max(1, round(2 * escala))
    lienzo.create_oval(
        x - mitad * 1.2, y - 4 * escala, x + mitad * 1.3, y + 6 * escala,
        fill="#3b2930", outline="",
    )
    _DIBUJOS[aspecto](lienzo, x, y, mitad, altura, escala, borde, tiempo)


# --- Para esquivar: bajos y estrechos --------------------------------------------


def _barril(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    # Duela curva y aros metálicos hacen reconocible el barril a distancia.
    lienzo.create_polygon(
        x - m * 0.8, y - h, x + m * 0.8, y - h, x + m, y - h * 0.65, x + m, y - h * 0.25,
        x + m * 0.8, y, x - m * 0.8, y, x - m, y - h * 0.25, x - m, y - h * 0.65,
        fill="#9a643c", outline="#3d271e", smooth=True, width=b,
    )
    # Sombra lateral derecha para dar volumen cilíndrico.
    lienzo.create_polygon(
        x + m * 0.25, y - h, x + m * 0.8, y - h, x + m, y - h * 0.65, x + m, y - h * 0.25,
        x + m * 0.8, y, x + m * 0.25, y,
        fill="#76492b", outline="", smooth=True,
    )
    for duela in (-0.6, -0.2, 0.25, 0.65):
        lienzo.create_line(
            x + m * duela * 0.8, y - h, x + m * duela, y - h * 0.5, x + m * duela * 0.8, y,
            fill="#c99357" if duela < 0 else "#563523", smooth=True, width=b,
        )
    for franja in (0.22, 0.78):
        cy = y - h * franja
        lienzo.create_rectangle(
            x - m, cy - 3 * e, x + m, cy + 3 * e, fill="#60727a", outline="#2e383d", width=b
        )
        lienzo.create_line(
            x - m * 0.9, cy - 1.5 * e, x + m * 0.9, cy - 1.5 * e,
            fill="#aeb9b4", width=max(1, b - 1),
        )
    lienzo.create_oval(
        x - m * 0.8, y - h - 5 * e, x + m * 0.8, y - h + 5 * e,
        fill="#c89359", outline="#4f3525", width=b,
    )
    lienzo.create_polygon(
        x, y - h * 0.65, x + m * 0.3, y - h * 0.5, x, y - h * 0.35, x - m * 0.3, y - h * 0.5,
        fill="#e9bf63", outline="#4c3525", width=b,
    )


def _tocon(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Tocón con raíces y dos setas: el bosque talado deja estos en el sendero."""
    alto = h * 0.78
    lienzo.create_polygon(
        x - m * 0.72, y - alto, x + m * 0.72, y - alto, x + m * 0.78, y - h * 0.15,
        x + m * 1.1, y, x - m * 1.1, y, x - m * 0.78, y - h * 0.15,
        fill="#7a5234", outline="#3e2a20", width=b,
    )
    for corteza in (-0.45, -0.1, 0.3, 0.6):
        lienzo.create_line(
            x + m * corteza, y - alto + 4 * e, x + m * corteza * 1.15, y - 2 * e,
            fill="#5a3b26" if corteza > 0 else "#9a6b42", width=b,
        )
    lienzo.create_oval(
        x - m * 0.72, y - alto - 5 * e, x + m * 0.72, y - alto + 5 * e,
        fill="#e0b57a", outline="#5a3b26", width=b,
    )
    for anillo in (0.48, 0.22):
        lienzo.create_oval(
            x - m * anillo, y - alto - 3.3 * e * anillo / 0.48,
            x + m * anillo, y - alto + 3.3 * e * anillo / 0.48,
            outline="#b98a55", width=max(1, b - 1),
        )
    for dx, tam in ((-0.95, 1.0), (-0.62, 0.7)):
        sx, r = x + m * dx, 7 * e * tam
        lienzo.create_rectangle(
            sx - r * 0.3, y - r * 1.3, sx + r * 0.3, y, fill="#f2e6cc", outline=""
        )
        lienzo.create_arc(
            sx - r, y - r * 2.1, sx + r, y - r * 0.5, start=0, extent=180,
            fill="#d9443f", outline="#7a2424", width=max(1, b - 1),
        )
        lienzo.create_oval(
            sx - r * 0.35, y - r * 1.8, sx - r * 0.05, y - r * 1.5, fill="#fff4e4", outline=""
        )


def _fardo(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Fardo de heno visto de frente: volumen dorado y espiral."""
    r = min(m * 1.08, h * 0.5)
    cy = y - r
    lienzo.create_oval(
        x - r, cy - r, x + r, cy + r, fill="#dfb754", outline="#7a5b22", width=b
    )
    lienzo.create_oval(
        x - r * 0.84, cy - r * 0.84, x + r * 0.68, cy + r * 0.68,
        fill="#ecd077", outline="",
    )
    for vuelta in range(3):
        radio = r * (0.75 - vuelta * 0.22)
        lienzo.create_arc(
            x - radio, cy - radio, x + radio, cy + radio, start=30 + vuelta * 70, extent=250,
            style="arc", outline="#aa802d", width=b,
        )
    lienzo.create_line(x - r, cy, x + r, cy, fill="#a8393a", width=max(1, round(3 * e)))
    lienzo.create_oval(
        x - 3 * e, cy - 3 * e, x + 3 * e, cy + 3 * e, fill="#c44545", outline="#5e1f1f",
    )
    for paja in (-0.6, 0.15, 0.55):
        lienzo.create_line(
            x + r * paja, cy - r * 0.95, x + r * (paja + 0.15), cy - r * 1.16,
            fill="#f7e396", width=b,
        )


def _calabaza(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    ancho, alto = m * 0.96, h * 0.74
    for gajo, radio_x, tono in (
        (-0.56, 0.48, "#bc5b1c"), (0.56, 0.48, "#bc5b1c"),
        (-0.28, 0.45, "#da7224"), (0.28, 0.45, "#da7224"),
        (0.0, 0.44, "#ef8e32"),
    ):
        cx = x + ancho * gajo
        lienzo.create_oval(
            cx - ancho * radio_x, y - alto, cx + ancho * radio_x, y,
            fill=tono, outline="#6f3312", width=b,
        )
    lienzo.create_oval(
        x - ancho * 0.18, y - alto * 0.85, x + ancho * 0.05, y - alto * 0.52,
        fill="#f9be6d", outline="",
    )
    lienzo.create_line(
        x, y - alto + 2 * e, x + 2 * e, y - alto - 7 * e, x + 7 * e, y - alto - 9 * e,
        fill="#476427", width=max(2, round(4 * e)), smooth=True,
    )
    lienzo.create_polygon(
        x + 2 * e, y - alto - 4 * e, x - 9 * e, y - alto - 10 * e, x - 4 * e, y - alto - 2 * e,
        fill="#6fa03b", outline="#38541e", width=max(1, b - 1),
    )


def _roca(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Roca a contraluz: facetas de sombra y sol bajo del atardecer."""
    contorno = (
        (-1.05, 0), (-1.0, -0.42), (-0.7, -0.82), (-0.2, -1.0), (0.38, -0.92),
        (0.85, -0.6), (1.08, -0.18), (1.0, 0),
    )
    puntos = [c for dx, dy in contorno for c in (x + m * dx, y + h * 0.82 * dy)]
    lienzo.create_polygon(*puntos, fill="#634f62", outline="#2a1f2e", width=b)
    lienzo.create_polygon(
        x - m * 0.2, y - h * 0.82, x + m * 0.38, y - h * 0.75, x + m * 0.5, y - h * 0.28,
        x - m * 0.1, y - h * 0.38,
        fill="#7d667b", outline="",
    )
    lienzo.create_polygon(
        x + m * 0.38, y - h * 0.75, x + m * 0.85, y - h * 0.49, x + m * 1.08, y - h * 0.15,
        x + m * 0.7, y - h * 0.3,
        fill="#efa778", outline="",
    )
    lienzo.create_line(
        x - m * 0.5, y - h * 0.6, x - m * 0.1, y - h * 0.38, x + m * 0.05, y - h * 0.1,
        fill="#3d2e3d", width=b,
    )
    for dx, r in ((-1.25, 3.5), (1.25, 2.5)):
        cx = x + m * dx
        lienzo.create_oval(
            cx - r * e, y - r * e * 1.2, cx + r * e, y + r * e * 0.3,
            fill="#58475a", outline="#2f2433", width=max(1, b - 1),
        )
    _hierba(lienzo, x, y, m, e, t, ("#55603f", "#7a7a4c"))


def _hierba(lienzo, x, y, m, e, t, tonos=("#4f6b3c", "#6f8c4a")) -> None:
    """Matas de hierba al pie de una piedra; solo se mecen las puntas."""
    for mata, dx in enumerate((-1.2, -0.62, 0.55, 1.15)):
        base = x + m * dx
        for brizna in (-1, 0, 1):
            viento = math.sin(t * 3.2 + mata * 1.7 + brizna * 0.6) * 2.2 * e
            alto = (9 + 4 * (brizna == 0) + 3 * (mata % 2)) * e
            lienzo.create_line(
                base + brizna * 2 * e, y + 1 * e,
                base + brizna * 3.2 * e + viento, y - alto,
                fill=tonos[(mata + brizna) % 2], width=max(1, round(2 * e)),
            )


# --- Para saltar: bajos y anchos --------------------------------------------------


def _tronco(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    radio = 10 * e
    lienzo.create_rectangle(
        x - m, y - 2 * radio, x + m, y, fill="#815033", outline="#422f29", width=b
    )
    lienzo.create_line(
        x - m, y - radio * 1.85, x + m, y - radio * 1.85,
        fill="#c49b64", width=max(1, round(3 * e)),
    )
    for nudo in (-0.75, -0.35, 0.35, 0.75):
        nx = x + m * nudo
        lienzo.create_oval(
            nx - radio * 0.35, y - radio * 1.4, nx + radio * 0.35, y - radio * 0.65,
            outline="#493226", width=b,
        )
    lienzo.create_oval(
        x - m - radio * 0.4, y - 2 * radio, x - m + radio * 0.4, y,
        fill="#563c2c", outline="#be9259", width=b,
    )
    lienzo.create_oval(
        x + m - radio, y - 2 * radio, x + m + radio, y, fill="#deb276", outline="#633e29", width=b
    )
    for anillo in (0.6, 0.2):
        lienzo.create_oval(
            x + m - radio * anillo, y - radio * (1 + anillo),
            x + m + radio * anillo, y - radio * (1 - anillo),
            outline="#a77945", width=b,
        )
    # Una rama con hojas rompe la línea recta del tronco.
    lienzo.create_line(
        x - m * 0.45, y - radio * 1.7, x - m * 0.2, y - radio * 2.6, x + m * 0.05, y - radio * 2.7,
        fill="#61432d", width=max(2, round(5 * e)),
    )
    for hoja in (-0.22, 0.02):
        hx = x + m * hoja
        lienzo.create_oval(
            hx - 5 * e, y - radio * 3.0, hx + 5 * e, y - radio * 2.45,
            fill="#5c9a4c", outline="#2f5a2c", width=max(1, b - 1),
        )


def _cerca(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Cerca de madera blanca de granja: dos travesaños y estacas en punta."""
    alto = 24 * e
    for travesano in (0.35, 0.75):
        cy = y - alto * travesano
        lienzo.create_rectangle(
            x - m, cy - 2.5 * e, x + m, cy + 2.5 * e, fill="#efe6d2", outline="#7d6a55", width=b
        )
    estacas = 9
    for numero in range(estacas):
        ex = x - m + 2 * m * numero / (estacas - 1)
        lienzo.create_polygon(
            ex - 3.5 * e, y, ex - 3.5 * e, y - alto, ex, y - alto - 5 * e, ex + 3.5 * e, y - alto,
            ex + 3.5 * e, y,
            fill="#f8f2e4", outline="#7d6a55", width=b,
        )
    for flor, tono in ((-0.7, "#f36f8f"), (-0.15, "#ffd84f"), (0.4, "#f36f8f"), (0.8, "#ffffff")):
        fx = x + m * flor
        lienzo.create_line(fx, y, fx, y - 6 * e, fill="#4f8a3a", width=max(1, b - 1))
        lienzo.create_oval(
            fx - 2.5 * e, y - 9 * e, fx + 2.5 * e, y - 4 * e, fill=tono, outline=""
        )


def _muro(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Muro bajo de piedra seca; cada piedra con su tono y albardilla superior."""
    alto = 22 * e
    lienzo.create_rectangle(
        x - m, y - alto, x + m, y, fill="#403242", outline="#211824", width=b
    )
    tonos = ("#8d778b", "#a1879c", "#7b667a", "#ab94a6")
    for fila in range(2):
        piedras = 7
        largo = 2 * m / piedras
        for numero in range(piedras + fila):
            px0 = x - m + largo * (numero - 0.5 * fila)
            px0, px1 = max(x - m, px0), min(x + m, px0 + largo)
            arriba = y - alto + 3 * e + (alto - 3 * e) * fila / 2
            lienzo.create_oval(
                px0 + e, arriba + e, px1 - e, arriba + (alto - 3 * e) / 2 - e,
                fill=tonos[(numero * 3 + fila) % 4], outline="#2a1f2e", width=max(1, b - 1),
            )
    lienzo.create_rectangle(
        x - m * 1.01, y - alto - 2 * e, x + m * 1.01, y - alto + 3 * e,
        fill="#9a8296", outline="#2a1f2e", width=b,
    )
    lienzo.create_line(
        x - m, y - alto - 1 * e, x + m, y - alto - 1 * e, fill="#f3ad7e", width=max(1, round(2 * e))
    )


# --- Para agacharse: altos y anchos -----------------------------------------------


def _postes(lienzo, x, y, m, h, e, b, tono: str, borde: str) -> None:
    grosor = max(3, round(8 * e))
    for lado in (-1, 1):
        px = x + lado * m
        lienzo.create_rectangle(
            px - grosor / 2, y - h, px + grosor / 2, y, fill=tono, outline=borde, width=b
        )


def _rama(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Rama caída entre dos troncos, con hojas colgando a la altura de la cabeza."""
    _postes(lienzo, x, y, m, h, e, b, "#6b4a30", "#33241a")
    lienzo.create_line(
        x - m * 1.05, y - h * 1.02, x - m * 0.4, y - h * 0.92, x + m * 0.2, y - h * 1.05,
        x + m * 1.05, y - h * 0.95,
        fill="#33241a", width=max(4, round(11 * e)), smooth=True,
    )
    lienzo.create_line(
        x - m * 1.05, y - h * 1.02, x - m * 0.4, y - h * 0.92, x + m * 0.2, y - h * 1.05,
        x + m * 1.05, y - h * 0.95,
        fill="#7a5638", width=max(2, round(7 * e)), smooth=True,
    )
    for numero in range(9):
        hx = x - m * 0.9 + m * 1.8 * numero / 8 + math.sin(t * 3 + numero) * 1.5 * e
        caida = (4 + 5 * (numero % 3)) * e
        cy = y - h + caida + math.sin(t * 2.4 + numero * 0.7) * e
        tono = ("#3f7f45", "#5d9e4f", "#2f6a3d")[numero % 3]
        lienzo.create_oval(
            hx - 7 * e, cy - 6 * e, hx + 7 * e, cy + 6 * e,
            fill=tono, outline="#22472b", width=max(1, b - 1),
        )


def _tuberia(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    grosor = max(4, round(10 * e))
    coordenadas = (x - m, y, x - m, y - h, x + m, y - h, x + m, y)
    lienzo.create_line(*coordenadas, fill="#263f49", width=grosor + 4, joinstyle="round")
    lienzo.create_line(*coordenadas, fill="#668d92", width=grosor, joinstyle="round")
    lienzo.create_line(
        x - m, y - h + 2 * e, x + m, y - h + 2 * e, fill="#b9dbcf", width=max(1, round(2 * e))
    )
    for union in (-0.55, 0.55):
        ux = x + m * union
        lienzo.create_line(
            ux, y - h - grosor * 0.65, ux, y - h + grosor * 0.65,
            fill="#bac8bd", width=max(2, round(4 * e)),
        )
    # Una señal colgante diferencia el paso bajo de un objeto para saltar.
    lienzo.create_line(x, y - h, x, y - h + 9 * e, fill="#d6d1a7", width=b)
    lienzo.create_oval(
        x - 8 * e, y - h + 6 * e, x + 8 * e, y - h + 22 * e,
        fill="#e7b44e", outline="#453b32", width=b,
    )
    lienzo.create_line(
        x, y - h + 9 * e, x, y - h + 18 * e, x - 3 * e, y - h + 15 * e, x, y - h + 18 * e,
        x + 3 * e, y - h + 15 * e,
        fill="#4a3b31", width=b,
    )


def _farolillos(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Pórtico de madera con farolillos encendidos: se ven bien con poca luz."""
    _postes(lienzo, x, y, m, h, e, b, "#4a3236", "#1e1418")
    lienzo.create_rectangle(
        x - m * 1.08, y - h - 6 * e, x + m * 1.08, y - h + 2 * e,
        fill="#5e3f40", outline="#1e1418", width=b,
    )
    farolillos = 5
    for numero in range(farolillos):
        fx = x - m * 0.8 + m * 1.6 * numero / (farolillos - 1)
        cuelga = y - h + 2 * e
        alto = 13 * e
        largo = 4 * e + alto / 2 + math.sin(numero * 1.7) * e
        # Péndulo desde el gancho: cada farolillo con su propio ritmo.
        angulo = math.sin(t * 2.6 + numero * 1.3) * 0.3
        lx = fx + math.sin(angulo) * largo
        cy = cuelga + math.cos(angulo) * largo
        cuerda = largo - alto / 2
        tono = ("#ffcf5a", "#ff8a5c", "#ffe48f")[numero % 3]
        lienzo.create_line(
            fx, cuelga, fx + math.sin(angulo) * cuerda, cuelga + math.cos(angulo) * cuerda,
            fill="#1e1418", width=max(1, b - 1),
        )
        lienzo.create_oval(
            lx - 9 * e, cy - alto * 0.72, lx + 9 * e, cy + alto * 0.72,
            fill="#66323a", outline="",
        )
        lienzo.create_oval(
            lx - 6 * e, cy - alto / 2, lx + 6 * e, cy + alto / 2,
            fill=tono, outline="#7a2f2a", width=max(1, b - 1),
        )
        lienzo.create_line(
            lx - 5 * e, cy, lx + 5 * e, cy, fill="#c45a3a", width=max(1, b - 1)
        )


# --- Variantes añadidas para que el recorrido no sea monótono ---------------------


def _seta(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Seta gigante del bosque: sombrero rojo redondeado con volumen y lunares."""
    lienzo.create_polygon(
        x - m * 0.34, y, x - m * 0.25, y - h * 0.62, x + m * 0.25, y - h * 0.62, x + m * 0.34, y,
        fill="#f5ead0", outline="#7f6a4c", width=b,
    )
    lienzo.create_polygon(
        x + m * 0.05, y - h * 0.6, x + m * 0.24, y - h * 0.6, x + m * 0.31, y - 2 * e,
        x + m * 0.1, y - 2 * e,
        fill="#dfd0b0", outline="",
    )
    lienzo.create_oval(
        x - m * 1.06, y - h * 0.68, x + m * 1.06, y - h * 0.50,
        fill="#d8c39b", outline="#6e1f1f", width=b,
    )
    lienzo.create_arc(
        x - m * 1.12, y - h * 1.08, x + m * 1.12, y - h * 0.18, start=0, extent=180,
        fill="#dc443c", outline="#661b1b", width=b,
    )
    lienzo.create_arc(
        x - m * 0.92, y - h * 1.00, x + m * 0.35, y - h * 0.45, start=60, extent=100,
        style="arc", outline="#f27a68", width=max(1, round(3 * e)),
    )
    for dx, dy, r in ((-0.52, 0.80, 4.5), (0.08, 0.94, 5.5), (0.58, 0.78, 4.0), (-0.12, 0.72, 3.0)):
        cx, cy = x + m * dx, y - h * dy
        lienzo.create_oval(cx - r * e, cy - r * e * 0.8, cx + r * e, cy + r * e * 0.8,
                           fill="#fff7e8", outline="")


def _cajas(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Dos cajas de madera apiladas con listones y sombra."""
    for x0, x1, y0, y1 in (
        (x - m, x + m * 0.95, y - h * 0.55, y),
        (x - m * 0.62, x + m * 0.58, y - h * 1.0, y - h * 0.55),
    ):
        lienzo.create_rectangle(x0, y0, x1, y1, fill="#c48e50", outline="#4f321c", width=b)
        margen = (x1 - x0) * 0.12
        lienzo.create_rectangle(
            x0 + margen, y0 + margen, x1 - margen, y1 - margen,
            fill="#a7743d", outline="#6e4927", width=b,
        )
        lienzo.create_line(x0 + margen, y1 - margen, x1 - margen, y0 + margen,
                           fill="#7d5530", width=max(1, round(3 * e)))
        lienzo.create_line(x0 + 2 * e, y0 + 2 * e, x1 - 2 * e, y0 + 2 * e,
                           fill="#dfad70", width=max(1, round(2 * e)))


def _vasija(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Tinaja de barro con una franja pintada."""
    lienzo.create_polygon(
        x - m * 0.35, y - h, x + m * 0.35, y - h, x + m * 0.3, y - h * 0.85,
        x + m * 1.0, y - h * 0.55, x + m * 0.75, y - h * 0.08, x + m * 0.45, y,
        x - m * 0.45, y, x - m * 0.75, y - h * 0.08, x - m * 1.0, y - h * 0.55,
        x - m * 0.3, y - h * 0.85,
        fill="#c4643a", outline="#5a2a1f", smooth=True, width=b,
    )
    lienzo.create_line(
        x - m * 0.92, y - h * 0.5, x + m * 0.92, y - h * 0.5,
        fill="#f0c27a", width=max(1, round(3 * e)),
    )
    for dx in (-0.45, 0.0, 0.45):
        cx = x + m * dx
        lienzo.create_oval(cx - 2 * e, y - h * 0.5 - 2 * e, cx + 2 * e, y - h * 0.5 + 2 * e,
                           fill="#5a2a1f", outline="")
    lienzo.create_oval(
        x - m * 0.4, y - h - 3 * e, x + m * 0.4, y - h + 3 * e,
        fill="#8c3f27", outline="#5a2a1f", width=b,
    )
    lienzo.create_line(x + m * 0.35, y - h * 0.78, x + m * 0.55, y - h * 0.45,
                       fill="#ec9a6a", width=b)


def _piedras(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Hito de piedras apiladas, de mayor a menor, con volumen y sol rasante."""
    for ancho, alto, base, tono, somb in (
        (1.02, 0.38, 0.0, "#6d5a6c", "#544353"),
        (0.76, 0.32, 0.35, "#806c7e", "#635163"),
        (0.48, 0.30, 0.64, "#947f91", "#756274"),
    ):
        lienzo.create_oval(
            x - m * ancho, y - h * (base + alto), x + m * ancho, y - h * base,
            fill=somb, outline="#2a1f2e", width=b,
        )
        lienzo.create_oval(
            x - m * ancho * 0.92, y - h * (base + alto * 0.96), x + m * ancho * 0.78,
            y - h * (base + alto * 0.14),
            fill=tono, outline="",
        )
        lienzo.create_arc(
            x - m * ancho * 0.9, y - h * (base + alto * 0.95), x + m * ancho * 0.9,
            y - h * (base + alto * 0.2), start=10, extent=70, style="arc",
            outline="#efa778", width=b,
        )
    _hierba(lienzo, x, y, m, e, t, ("#55603f", "#7a7a4c"))


def _troncos(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Pila de troncos: dos abajo y uno encima, más cortos que el tronco suelto."""
    radio = 6 * e
    for x0, x1, base in ((x - m, x - m * 0.02, 0), (x + m * 0.02, x + m, 0),
                         (x - m * 0.6, x + m * 0.6, 2 * radio * 0.9)):
        arriba = y - base - 2 * radio
        lienzo.create_rectangle(x0, arriba, x1, y - base, fill="#7b4d31", outline="#3c2a20",
                                width=b)
        lienzo.create_line(x0, arriba + radio * 0.4, x1, arriba + radio * 0.4,
                           fill="#b9874f", width=b)
        lienzo.create_oval(x1 - radio, arriba, x1 + radio, y - base, fill="#ddb074",
                           outline="#633e29", width=b)
        lienzo.create_oval(x1 - radio * 0.4, arriba + radio * 0.6, x1 + radio * 0.4,
                           arriba + radio * 1.4, outline="#a77945", width=max(1, b - 1))


def _fardos(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Fila de pacas de paja atadas con cuerda."""
    pacas = 4
    largo = 2 * m / pacas
    alto = 22 * e
    for numero in range(pacas):
        x0 = x - m + largo * numero
        lienzo.create_rectangle(x0 + e, y - alto, x0 + largo - e, y, fill="#e0bb58",
                                outline="#8a6a2a", width=b)
        lienzo.create_line(x0 + e, y - alto * 0.35, x0 + largo - e, y - alto * 0.35,
                           fill="#f3d988", width=b)
        for cuerda in (0.3, 0.7):
            cx = x0 + largo * cuerda
            lienzo.create_line(cx, y - alto, cx, y, fill="#a3393a", width=b)


def _barrera(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Barrera de obra a rayas sobre dos caballetes."""
    alto = 20 * e
    for lado in (-0.82, 0.82):
        px = x + m * lado
        lienzo.create_line(px - 6 * e, y, px, y - alto, px + 6 * e, y,
                           fill="#5c4632", width=max(2, round(3 * e)))
    tablon = (y - alto - 2 * e, y - alto + 6 * e)
    lienzo.create_rectangle(x - m, tablon[0], x + m, tablon[1], fill="#f4f0e6",
                            outline="#5a1f1f", width=b)
    franjas = 7
    paso = 2 * m / franjas
    for numero in range(franjas):
        x0 = x - m + paso * numero
        lienzo.create_polygon(
            x0, tablon[1], x0 + paso * 0.5, tablon[0], x0 + paso, tablon[0], x0 + paso * 0.5,
            tablon[1],
            fill="#d8423e", outline="",
        )


def _abrevadero(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Abrevadero de madera lleno de agua."""
    alto = 22 * e
    for lado in (-0.85, 0.85):
        px = x + m * lado
        lienzo.create_rectangle(px - 3 * e, y - alto * 0.4, px + 3 * e, y, fill="#5c3e28",
                                outline="")
    lienzo.create_polygon(
        x - m, y - alto, x + m, y - alto, x + m * 0.94, y - alto * 0.35, x - m * 0.94,
        y - alto * 0.35,
        fill="#9a6a3e", outline="#4a321f", width=b,
    )
    lienzo.create_rectangle(x - m * 0.97, y - alto - 2 * e, x + m * 0.97, y - alto + 3 * e,
                            fill="#5fb0d8", outline="#4a321f", width=b)
    for brillo in (-0.5, 0.1, 0.6):
        bx = x + m * brillo
        lienzo.create_line(bx, y - alto, bx + 8 * e, y - alto, fill="#d6f1ff", width=b)
    lienzo.create_line(x - m * 0.97, y - alto * 0.68, x + m * 0.97, y - alto * 0.68,
                       fill="#6e4a2c", width=b)


def _letrero(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Viga con un cartel colgante de flechas hacia abajo: pide agacharse."""
    _postes(lienzo, x, y, m, h, e, b, "#6b4a30", "#33241a")
    lienzo.create_rectangle(x - m * 1.06, y - h - 5 * e, x + m * 1.06, y - h + 3 * e,
                            fill="#8a6040", outline="#33241a", width=b)
    lienzo.create_line(x - m * 1.02, y - h - 3 * e, x + m * 1.02, y - h - 3 * e,
                       fill="#b8885c", width=max(1, b - 1))
    vaiven = math.sin(t * 2.2) * 2 * e
    for lado in (-0.3, 0.3):
        lienzo.create_line(x + m * lado, y - h + 3 * e, x + m * lado + vaiven, y - h + 7 * e,
                           fill="#33241a", width=b)
    arriba, abajo = y - h + 7 * e, y - h + 21 * e
    lienzo.create_rectangle(x - m * 0.44 + vaiven, arriba, x + m * 0.44 + vaiven, abajo,
                            fill="#ffd34d", outline="#33241a", width=b)
    for flecha in (-0.2, 0.2):
        fx = x + m * flecha + vaiven
        lienzo.create_line(fx - 4 * e, arriba + 4 * e, fx, abajo - 4 * e, fx + 4 * e,
                           arriba + 4 * e, fill="#2b2420", width=max(1, round(2.5 * e)))


def _banderines(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Viga de fiesta con una guirnalda de banderines de colores."""
    _postes(lienzo, x, y, m, h, e, b, "#e9e2d0", "#6e6250")
    lienzo.create_line(x - m * 1.05, y - h, x + m * 1.05, y - h, fill="#6e6250",
                       width=max(3, round(6 * e)))
    banderas = 8
    tonos = ("#e94b4b", "#ffcf4a", "#4ab0e9", "#6cc56a")
    for numero in range(banderas):
        x0 = x - m * 0.95 + 1.9 * m * numero / banderas
        x1 = x0 + 1.9 * m / banderas * 0.85
        caida = math.sin(math.pi * (numero + 0.5) / banderas) * 5 * e
        arriba = y - h + 2 * e + caida
        # La punta ondea; el borde atado a la cuerda se queda donde está.
        ondea = math.sin(t * 7 + numero * 0.9) * 3 * e
        lienzo.create_polygon(x0, arriba, x1, arriba, (x0 + x1) / 2 + ondea,
                              arriba + 11 * e - abs(ondea) * 0.3,
                              fill=tonos[numero % 4], outline="#4a3b31", width=max(1, b - 1))
    lienzo.create_line(
        x - m, y - h + 2 * e, x, y - h + 2 * e + 5 * e, x + m, y - h + 2 * e,
        fill="#4a3b31", width=max(1, b - 1), smooth=True,
    )


def _arco_piedra(lienzo, x, y, m, h, e, b, t=0.0) -> None:
    """Arco de piedra en ruinas, con basa y dovela central encendida por el sol."""
    grosor = max(4, 11 * e)
    tonos = ("#7a6578", "#8c7589", "#6b5768")
    for lado in (-1, 1):
        px = x + lado * m
        bloques = 4
        for numero in range(bloques):
            y1 = y - h * numero / bloques
            y0 = y - h * (numero + 1) / bloques
            lienzo.create_rectangle(px - grosor / 2, y0, px + grosor / 2, y1,
                                    fill=tonos[(numero + lado) % 3], outline="#2f2433", width=b)
        lienzo.create_rectangle(px - grosor * 0.72, y - 6 * e, px + grosor * 0.72, y,
                                fill="#635163", outline="#2f2433", width=b)
    dovelas = 6
    for numero in range(dovelas):
        x0 = x - m - grosor / 2 + (2 * m + grosor) * numero / dovelas
        x1 = x - m - grosor / 2 + (2 * m + grosor) * (numero + 1) / dovelas
        central = numero in (2, 3)
        lienzo.create_rectangle(x0, y - h - grosor * (0.9 if central else 0.7), x1,
                                y - h + grosor * 0.3,
                                fill="#efa778" if central else tonos[numero % 3],
                                outline="#2f2433", width=b)


_DIBUJOS = {
    "barril": _barril,
    "tocon": _tocon,
    "seta": _seta,
    "cajas": _cajas,
    "fardo": _fardo,
    "calabaza": _calabaza,
    "roca": _roca,
    "vasija": _vasija,
    "piedras": _piedras,
    "tronco": _tronco,
    "troncos": _troncos,
    "cerca": _cerca,
    "fardos": _fardos,
    "barrera": _barrera,
    "abrevadero": _abrevadero,
    "muro": _muro,
    "rama": _rama,
    "letrero": _letrero,
    "tuberia": _tuberia,
    "banderines": _banderines,
    "farolillos": _farolillos,
    "arco_piedra": _arco_piedra,
}
