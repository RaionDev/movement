"""Personajes del juego: animales y héroes originales, dibujados con formas suaves.

Todo se dibuja en coordenadas propias del personaje (x a la derecha, y hacia
arriba en negativo, los pies en y = 0) y `_Pincel` las lleva a la pantalla.
Así el giro de la presentación, el tamaño y la postura agachada se aplican en
un solo sitio en vez de en cada figura.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

NOMBRES_AVATARES = (
    "Perro", "Gato", "Ratón", "Persona", "León", "Elefante", "Oso", "Búho",
    "Guerrero", "Ninja", "Robot",
    "Pingüino", "Rana", "Zorro", "Panda", "Conejo", "Dinosaurio", "Colibrí",
)
HUMANOS = frozenset({3, 8, 9, 10})
GUERRERO, NINJA, ROBOT = 8, 9, 10
PINGUINO, RANA, ZORRO, PANDA, CONEJO, DINOSAURIO, COLIBRI = 11, 12, 13, 14, 15, 16, 17

# (pelaje o ropa, sombra, claro o piel) de cada avatar.
_PALETAS = (
    ("#c68b50", "#80502f", "#f4d6a1"),
    ("#dc9850", "#925634", "#ffe1b0"),
    ("#a5afba", "#616f85", "#dbe0e5"),
    ("#69a5c0", "#304c68", "#f0cfac"),
    ("#d5a04c", "#8d4c2a", "#f8dc9c"),
    ("#a4adb5", "#657482", "#d0d7dc"),
    ("#997052", "#543b30", "#d6b58a"),
    ("#a88763", "#594735", "#eadabd"),
    ("#6a50c8", "#352673", "#f1c9a0"),
    ("#2c3650", "#151a28", "#e8c29a"),
    ("#9ba7b6", "#556173", "#dfe6ef"),
    ("#2b3140", "#161a24", "#f4f1e8"),
    ("#5fb547", "#2f6e2a", "#d8f0a8"),
    ("#e0702c", "#93401a", "#fbe6cf"),
    ("#f2f2ee", "#2a2a30", "#ffffff"),
    ("#e9e4dc", "#a39a8f", "#ffffff"),
    ("#6cbf5a", "#3a7d34", "#dff2b8"),
    ("#26b5a0", "#136b5e", "#e6f6ef"),
)
_CINTURON = {3: "#304c68", GUERRERO: "#2ec4b6", NINJA: "#6b7385", ROBOT: "#556173"}

CELEBRACIONES = (
    "cola",  # Perro: da vueltas persiguiéndose la cola.
    "saludo",  # Gato
    "saltitos",  # Ratón: brincos cortos y rápidos.
    "brazos",  # Persona: los dos brazos arriba.
    "brazos",  # León
    "balanceo",  # Elefante: se mece de lado a lado con los brazos en alto.
    "balanceo",  # Oso
    "alas",  # Búho: abre las alas y se queda flotando.
    "brazos",  # Guerrero: con el aura encendida.
    "giro",  # Ninja: saltos altos dando vueltas.
    "baile",  # Robot: pasos y brazos en ángulo recto.
    "contoneo",  # Pingüino: se bambolea agitando las aletas.
    "brinco",  # Rana: saltos enormes.
    "cola",  # Zorro: también persigue su cola, que es la más vistosa.
    "balanceo",  # Panda
    "brinco",  # Conejo
    "pisoton",  # Dinosaurio: pisotones de lado a lado.
    "zumbido",  # Colibrí: se queda suspendido en el aire y va de un lado a otro.
)
"""Cómo celebra cada avatar al llegar a la meta, por su índice."""


@dataclass(frozen=True)
class PoseCelebracion:
    """Lo que la celebración cambia del corredor: posición, giro y postura."""

    estilo: str
    elevacion: float
    desplazamiento: float = 0.0
    giro: float = 1.0
    de_frente: bool = True
    en_el_aire: bool = False


def pose_celebracion(indice: int, tiempo: float, ganador: bool) -> PoseCelebracion:
    """Pose de la celebración `tiempo` segundos después de empezarla.

    Quien gana celebra con más energía: salta más alto o flota más arriba.
    """
    estilo = CELEBRACIONES[indice]
    brinco = 30 if ganador else 12
    if estilo == "cola":
        # Vueltas sobre sí mismo: el giro negativo dibuja la espalda reflejada.
        vuelta = math.cos(tiempo * 7.5)
        giro = math.copysign(max(0.12, abs(vuelta)), vuelta)
        elevacion = abs(math.sin(tiempo * 15)) * (6 if ganador else 3)
        return PoseCelebracion(estilo, elevacion, giro=giro, de_frente=vuelta > 0)
    if estilo == "alas":
        elevacion = brinco * 0.7 + 8 + math.sin(tiempo * 6) * 5
        return PoseCelebracion(estilo, elevacion, en_el_aire=True)
    if estilo == "giro":
        fase = tiempo % 1.2 / 1.2
        elevacion = math.sin(fase * math.pi) * (brinco * 1.6 + 16)
        # Dos vueltas por salto: aterriza siempre de frente.
        vuelta = math.cos(fase * math.tau * 2)
        giro = math.copysign(max(0.12, abs(vuelta)), vuelta)
        return PoseCelebracion(
            estilo, elevacion, giro=giro, de_frente=vuelta > 0, en_el_aire=elevacion > 3
        )
    if estilo == "balanceo":
        elevacion = abs(math.sin(tiempo * 8)) * brinco * 0.25
        return PoseCelebracion(estilo, elevacion, desplazamiento=math.sin(tiempo * 4) * 9)
    if estilo == "baile":
        # Pasos secos de un lado a otro, al compás de los brazos.
        compas = math.floor(tiempo * 3)
        desplazamiento = (-7, 0, 7, 0)[compas % 4]
        elevacion = abs(math.sin(tiempo * 3 * math.pi)) * 4
        return PoseCelebracion(estilo, elevacion, desplazamiento=desplazamiento)
    if estilo == "zumbido":
        # Suspendido en el aire como un colibrí: se desplaza a golpes cortos.
        elevacion = brinco * 0.6 + 14 + math.sin(tiempo * 9) * 3
        desplazamiento = math.sin(tiempo * 3) * 10
        return PoseCelebracion(estilo, elevacion, desplazamiento, en_el_aire=True)
    if estilo == "contoneo":
        # El bamboleo de un pingüino: de lado a lado sin despegar apenas.
        elevacion = abs(math.sin(tiempo * 12)) * 3
        return PoseCelebracion(estilo, elevacion, desplazamiento=math.sin(tiempo * 6) * 6)
    if estilo == "brinco":
        fase = tiempo % 0.8 / 0.8
        elevacion = math.sin(fase * math.pi) * (brinco * 1.7 + 10)
        return PoseCelebracion(estilo, elevacion, en_el_aire=elevacion > 3)
    if estilo == "pisoton":
        compas = math.floor(tiempo * 2.5)
        # Levanta el cuerpo entre pisotón y pisotón y cae de golpe.
        elevacion = abs(math.sin(tiempo * 2.5 * math.pi)) * (8 if ganador else 5)
        return PoseCelebracion(estilo, elevacion, desplazamiento=(-6, 6)[compas % 2])
    rapidez, altura = (11, 0.5) if estilo == "saltitos" else (6, 1.0)
    if estilo == "brazos":
        rapidez, altura = 5, 1.1
    elevacion = abs(math.sin(tiempo * rapidez)) * brinco * altura
    return PoseCelebracion(estilo, elevacion, en_el_aire=elevacion > 3)


def _altura_agachado(dy: float) -> float:
    """Agachado: las patas casi igual, el tronco se encoge y la cabeza baja entera.

    Aplastar todo el cuerpo por igual (como se hacía antes) deformaba la cabeza
    hasta dejar una mancha irreconocible; aquí la cabeza conserva su forma y es
    el tronco el que se recoge, como al flexionar las piernas.
    """
    if dy >= -8:
        return dy
    if dy >= -30:
        return -8 + (dy + 8) * 0.45
    return -17.9 + (dy + 30) * 0.97


class _Pincel:
    def __init__(self, lienzo, x, y, giro, tamano, agachado) -> None:
        self._lienzo = lienzo
        self._x, self._y = x, y
        self._ancho = giro * tamano
        self._tamano = tamano
        self._agachado = agachado

    def punto(self, dx: float, dy: float) -> tuple[float, float]:
        alto = _altura_agachado(dy) if self._agachado else dy
        return self._x + dx * self._ancho, self._y + alto * self._tamano

    def _plano(self, puntos) -> list[float]:
        return [valor for dx, dy in puntos for valor in self.punto(dx, dy)]

    def ovalo(self, a, b, c, d, tono, borde="") -> None:
        x1, y1 = self.punto(a, b)
        x2, y2 = self.punto(c, d)
        self._lienzo.create_oval(
            x1, y1, x2, y2, fill=tono, outline=borde, width=max(1, round(self._tamano))
        )

    def circulo(self, cx, cy, radio, tono, borde="") -> None:
        self.ovalo(cx - radio, cy - radio, cx + radio, cy + radio, tono, borde)

    def linea(self, puntos, tono, grosor) -> None:
        self._lienzo.create_line(
            *self._plano(puntos),
            fill=tono,
            width=grosor * self._tamano,
            smooth=True,
            capstyle="round",
        )

    def poligono(self, puntos, tono, borde="", suave=False) -> None:
        self._lienzo.create_polygon(
            *self._plano(puntos), fill=tono, outline=borde, smooth=suave,
            width=max(1, round(self._tamano)),
        )


def dibujar_avatar(
    lienzo,
    indice: int,
    x: float,
    y: float,
    tiempo: float,
    agachado: bool,
    saltando: bool,
    color: str,
    de_frente: bool = False,
    saludar: bool = False,
    giro: float = 1.0,
    tamano: float = 1.0,
    celebracion: str = "",
) -> None:
    """`celebracion`: estilo de `CELEBRACIONES` en curso, o vacío si no celebra."""
    pelaje, sombra, claro = _PALETAS[indice]
    p = _Pincel(lienzo, x, y, giro, tamano, agachado)
    humano = indice in HUMANOS
    paso = math.sin(tiempo * 17)
    vaiven = math.sin(tiempo * 9) * 5
    if celebracion == "cola":
        # Meneo rápido y amplio: la cola que persigue va siempre por delante.
        vaiven = math.sin(tiempo * 26) * 9

    if indice == GUERRERO:
        _aura(p, tiempo, saltando or celebracion == "brazos")
    if humano:
        _cintas(p, indice, vaiven, de_frente)
    elif celebracion == "alas":
        _alas(p, tiempo, pelaje, sombra, claro)
    else:
        _cola(p, indice, vaiven, pelaje, sombra)

    # Brazos (o patas delanteras): el que saluda se dibuja después, por delante.
    for lado in (-1, 1):
        if (saludar and lado == 1) or celebracion == "alas" or indice == COLIBRI:
            continue
        if celebracion == "baile":
            _brazo_robot(p, lado, tiempo, sombra, claro)
            continue
        if celebracion == "contoneo":
            aleteo = math.sin(tiempo * 14 + lado) * 8
            puntos = [(lado * 8, -24), (lado * 21, -24 + aleteo)]
        elif indice == DINOSAURIO and not agachado:
            # Bracitos cortos: lo que hace reconocible al dinosaurio.
            alza = -6 if celebracion else (paso * 2 * lado)
            puntos = [(lado * 9, -27), (lado * 14, -24 + alza)]
        elif celebracion in ("brazos", "balanceo"):
            # Brazos en alto; al mecerse suben y bajan alternados.
            alza = math.sin(tiempo * 8 + lado * 1.6) * (5 if celebracion == "balanceo" else 2)
            # La melena del león y las orejas del elefante taparían unas manos cercanas.
            abre = 10 if indice in (4, 5) else 0
            puntos = [
                (lado * 8, -24), (lado * (18 + abre * 0.6), -36), (lado * (23 + abre), -51 + alza)
            ]
        elif agachado:
            # Manos sobre las rodillas: se ve que la postura es intencionada.
            puntos = [(lado * 8, -24), (lado * 15, -17), (lado * 14, -10)]
        else:
            desplazamiento = (5 if saltando else paso * 5) * lado
            puntos = [(lado * 8, -22), (lado * 15, -12 + desplazamiento)]
        p.linea(puntos, sombra, 7)
        mano = puntos[-1]
        # Aletas y patas negras acaban en negro, no en una mano clara.
        palma = sombra if indice in (PINGUINO, PANDA) else claro
        p.ovalo(mano[0] - 5, mano[1] - 4, mano[0] + 5, mano[1] + 5, palma)

    _cuerpo(p, indice, pelaje, sombra, claro, de_frente)
    _piernas(p, indice, pelaje, sombra, claro, paso, saltando, agachado)
    if not humano:
        _orejas(p, indice, sombra, pelaje)

    p.ovalo(-17, -62, 17, -31, sombra)
    p.ovalo(-15, -62, 16, -33, pelaje)
    if humano:
        _cabeza_humana(p, indice, pelaje, sombra, claro, tiempo, de_frente)
    else:
        _cabeza_animal(p, indice, pelaje, sombra, claro, paso, de_frente)

    if saludar:
        _saludo(p, tiempo, pelaje, sombra, claro)

    # Pañuelo del color de la pista: lo que identifica al jugador de espaldas.
    p.linea([(-11, -32), (0, -29), (11, -32)], color, 5)
    p.poligono([(5, -30), (19, -23), (9, -18)], color)


def dibujar_retrato(lienzo, indice: int, cx: float, cy: float, escala: float = 1.4) -> None:
    """Primer plano de frente, encuadrado en la cabeza: para elegir personaje.

    Se dibuja el personaje entero, grande, con la cabeza centrada en (cx, cy);
    el lienzo recorta el cuerpo, que queda por debajo del borde.
    """
    dibujar_avatar(
        lienzo, indice, cx, cy + 50 * escala, 0.0, False, False, "#9ed49a",
        de_frente=True, tamano=escala,
    )


# --- Partes comunes ---------------------------------------------------------------


def _brazo_robot(p: _Pincel, lado: int, tiempo: float, sombra, claro) -> None:
    """Brazo en ángulo recto que cambia de pose a cada compás, como un baile robot."""
    arriba = (math.floor(tiempo * 3) + (lado > 0)) % 2 == 0
    # Bien separado del cuerpo: la cabeza cuadrada taparía un brazo pegado.
    hombro, codo = (lado * 8, -24), (lado * 26, -24)
    mano = (lado * 26, -42) if arriba else (lado * 26, -8)
    # Dos tramos rectos: con una sola línea suavizada el codo saldría redondo.
    p.linea([hombro, codo], sombra, 7)
    p.linea([codo, mano], sombra, 6)
    p.ovalo(mano[0] - 5, mano[1] - 4, mano[0] + 5, mano[1] + 5, claro)


def _saludo(p: _Pincel, tiempo: float, pelaje, sombra, claro) -> None:
    """Codo hacia fuera y mano a un lado de la cabeza, nunca encima.

    Con el brazo recto hacia arriba la mano quedaba sobre la oreja y parecía
    que el personaje se tocaba la cabeza.
    """
    angulo = math.radians(29 + 15 * math.sin(tiempo * 11))
    codo = (28, -31)
    mano = (codo[0] + 18 * math.sin(angulo), codo[1] - 18 * math.cos(angulo))
    p.linea([(10, -27), (19, -31), codo], sombra, 7)
    p.linea([codo, mano], sombra, 6)
    p.circulo(*mano, 5.5, claro, sombra)
    # Dedos abiertos: una mano que saluda, no un puño.
    for dedo in (-1, 0, 1):
        apertura = math.radians(dedo * 28) + angulo
        punta = (mano[0] + 8 * math.sin(apertura), mano[1] - 8 * math.cos(apertura))
        p.linea([mano, punta], claro, 2.5)


def _cuerpo(p: _Pincel, indice, pelaje, sombra, claro, de_frente) -> None:
    p.ovalo(-15, -37, 15, -6, sombra)
    p.ovalo(-13, -38, 14, -8, pelaje, sombra)
    if indice not in HUMANOS:
        p.ovalo(-8, -28, 8, -9, claro)
        for mancha in (-1, 1):
            p.linea([(mancha * 6, -24), (mancha * 8, -19)], pelaje, 2)
        return
    p.linea([(-10, -13), (10, -13)], _CINTURON[indice], 4 if indice != GUERRERO else 5)
    if indice == 3:
        p.linea([(0, -34), (0, -16)], "#c3e3e8", 1)
    elif indice == GUERRERO:
        if de_frente:
            p.poligono([(-6, -37), (6, -37), (0, -26)], claro)  # cuello del gi
        # Las puntas del fajín ondean al lado: el gi se reconoce también de espaldas.
        p.linea([(8, -13), (12, -6), (10, -1)], _CINTURON[indice], 3)
    elif indice == ROBOT and de_frente:
        p.ovalo(-7, -31, 7, -18, "#cfd8e3", sombra)
        p.circulo(-3, -24.5, 1.8, "#ff6b6b")
        p.circulo(3, -24.5, 1.8, "#7dff9a")
    elif indice == ROBOT:
        for rejilla in (-26, -22, -18):
            p.linea([(-6, rejilla), (6, rejilla)], sombra, 1)


def _piernas(p: _Pincel, indice, pelaje, sombra, claro, paso, saltando, agachado) -> None:
    calzado = {
        3: "#354052", GUERRERO: "#2a2140", NINJA: "#0f131c", ROBOT: "#3a4250",
        PINGUINO: "#f29b38",
    }
    if indice in (PANDA, PINGUINO):
        pelaje = sombra
    for lado in (-1, 1):
        if agachado:
            # Rodillas hacia fuera y pies separados: flexionado, no aplastado.
            p.linea([(lado * 7, -14), (lado * 16, -8), (lado * 13, -2)], pelaje, 8)
            pie = lado * 13
            desplazamiento = 0.0
        else:
            desplazamiento = (-6 if saltando else paso * 6) * lado
            p.linea([(lado * 8, -13), (lado * 11, -3 + desplazamiento)], pelaje, 8)
            pie = lado * 11
        p.ovalo(pie - 7, -6 + desplazamiento, pie + 7, 3 + desplazamiento, claro, sombra)
        if indice in calzado:
            p.ovalo(pie - 7, -3 + desplazamiento, pie + 8, 3 + desplazamiento, calzado[indice])
        else:
            for dedo in (-2, 2):
                p.linea(
                    [(pie + dedo, desplazamiento), (pie + dedo, desplazamiento + 2)], sombra, 1
                )


# --- Animales ---------------------------------------------------------------------


def _cola(p: _Pincel, indice, vaiven, pelaje, sombra) -> None:
    # Las colas tienen siluetas distintas incluso con los animales de espaldas.
    if indice == 0:
        p.linea([(10, -14), (26, -21), (25 + vaiven, -34)], sombra, 8)
        p.linea([(10, -15), (25, -22), (25 + vaiven, -34)], pelaje, 5)
    elif indice in (1, 4):
        p.linea([(11, -13), (30, -19), (31 + vaiven, -42), (24, -45)], sombra, 7)
        p.linea([(11, -14), (29, -20), (30 + vaiven, -42), (24, -45)], pelaje, 4)
    elif indice == 2:
        p.linea([(10, -12), (29, -7), (34, -21), (25 + vaiven, -25)], "#db9ca8", 3)
    elif indice == 6:
        p.ovalo(10, -19, 22, -7, sombra)
    elif indice == ZORRO:
        # Cola gruesa con la punta blanca: la silueta del zorro de espaldas.
        p.linea([(10, -14), (27, -20), (30 + vaiven, -38)], sombra, 12)
        p.linea([(10, -15), (26, -21), (29 + vaiven, -37)], pelaje, 9)
        p.circulo(30 + vaiven, -40, 5, "#fbf3e6")
    elif indice == CONEJO:
        p.circulo(13, -14, 6, "#ffffff", sombra)
    elif indice == PANDA:
        p.circulo(12, -14, 4, sombra)
    elif indice == PINGUINO:
        p.poligono([(6, -8), (16, -4), (8, -2)], sombra)
    elif indice == COLIBRI:
        _alas_colibri(p, vaiven, sombra)
    elif indice == DINOSAURIO:
        p.poligono(
            [(9, -20), (30 + vaiven * 0.5, -10), (40 + vaiven, -6), (28, -4), (9, -9)],
            pelaje, sombra, suave=True,
        )
        for punta in range(3):
            x = 14 + punta * 8
            p.poligono([(x, -17 + punta * 2), (x + 3, -23 + punta * 2), (x + 6, -16 + punta * 2)],
                       "#f0a33a")
    elif indice == 7:
        for lado in (-1, 1):
            for pluma in range(3):
                p.linea(
                    [
                        (lado * 10, -31),
                        (lado * (21 - pluma * 2), -17 - pluma * 3),
                        (lado * 12, -10 - pluma * 2),
                    ],
                    sombra,
                    5,
                )


def _alas(p: _Pincel, tiempo: float, pelaje, sombra, claro) -> None:
    """Alas abiertas que aletean: tres plumas largas por lado, en abanico."""
    aleteo = math.sin(tiempo * 12) * 9
    for lado in (-1, 1):
        hombro = (lado * 10, -30)
        puntas = [
            (lado * 44, -44 - aleteo),
            (lado * 47, -30 - aleteo * 0.6),
            (lado * 40, -17 - aleteo * 0.2),
        ]
        p.poligono([hombro, *puntas, (lado * 12, -16)], sombra, suave=True)
        p.poligono(
            [(lado * 12, -29), (lado * 38, -40 - aleteo), (lado * 36, -24 - aleteo * 0.5),
             (lado * 13, -19)],
            pelaje, suave=True,
        )
        for pluma, punta in enumerate(puntas):
            p.linea([(lado * 20, -27 + pluma * 3), punta], claro, 1.5)


def _alas_colibri(p: _Pincel, vaiven: float, sombra) -> None:
    """Alas finas que baten tan rápido que se ven como un abanico claro."""
    batido = math.sin(vaiven * 3.1) * 6
    for lado in (-1, 1):
        p.poligono(
            [(lado * 10, -30), (lado * 34, -46 - batido), (lado * 40, -36 - batido),
             (lado * 14, -22)],
            "#bfeee4", "#7cc9ba", suave=True,
        )
        p.poligono([(lado * 12, -29), (lado * 30, -42 - batido), (lado * 16, -24)], "#e6faf4")
    # Cola en horquilla: la silueta del colibrí de espaldas.
    for lado in (-1, 1):
        p.poligono([(lado * 2, -10), (lado * 9, 4), (lado * 4, 2)], sombra)


def _orejas(p: _Pincel, indice, sombra, pelaje) -> None:
    if indice == CONEJO:
        for lado in (-1, 1):
            p.ovalo(lado * 8 - 6, -92, lado * 8 + 6, -55, sombra)
            p.ovalo(lado * 8 - 5, -91, lado * 8 + 5, -57, pelaje)
            p.ovalo(lado * 8 - 2.5, -86, lado * 8 + 2.5, -62, "#efb3bf")
        return
    if indice == RANA:
        # Los ojos sobresalen por encima de la cabeza, también de espaldas.
        for lado in (-1, 1):
            p.circulo(lado * 9, -61, 7, pelaje, sombra)
        return
    if indice == PANDA:
        for lado in (-1, 1):
            p.circulo(lado * 14, -61, 7, sombra)
        return
    if indice == DINOSAURIO:
        for numero, (x, y) in enumerate(((-8, -63), (0, -66), (8, -63))):
            alto = 9 if numero == 1 else 7
            p.poligono([(x - 4, y + 3), (x, y - alto + 3), (x + 4, y + 3)], "#f0a33a")
        return
    if indice == ZORRO:
        for lado in (-1, 1):
            p.poligono([(lado * 17, -48), (lado * 15, -72), (lado * 3, -56)], pelaje, sombra)
            p.poligono([(lado * 14, -53), (lado * 13, -66), (lado * 7, -56)], "#fbe6cf")
            p.poligono([(lado * 16, -66), (lado * 15, -72), (lado * 12, -67)], "#2b211c")
        return
    if indice in (2, 5, 6):
        for lado in (-1, 1):
            radio = 14 if indice == 5 else (10 if indice == 2 else 7)
            p.ovalo(
                lado * 14 - radio, -69, lado * 14 + radio, -49 + (10 if indice == 5 else 0), sombra
            )
            p.ovalo(lado * 14 - 7, -66, lado * 14 + 7, -52, "#e5acb6")
            if indice == 5:
                p.ovalo(lado * 19 - 8, -61, lado * 19 + 8, -36, "#bfc4cb", sombra)
                p.linea([(lado * 17, -56), (lado * 23, -46), (lado * 18, -39)], "#8795a2", 1)
    elif indice in (1, 7):
        for lado in (-1, 1):
            p.poligono([(lado * 17, -49), (lado * 15, -70), (lado * 3, -57)], sombra)
            p.poligono([(lado * 14, -53), (lado * 13, -65), (lado * 7, -56)], "#e8ad9c")
    if indice == 4:
        puntas = []
        for numero in range(28):
            angulo = numero * math.tau / 28
            radio = 27 if numero % 2 else 23
            puntas.append((math.cos(angulo) * radio, -47 + math.sin(angulo) * radio))
        p.poligono(puntas, "#83462e", "#5e3528", suave=True)
        p.ovalo(-21, -70, 21, -24, "#aa6434")


def _cabeza_animal(p: _Pincel, indice, pelaje, sombra, claro, paso, de_frente) -> None:
    if indice == 0:
        for lado in (-1, 1):
            caida = paso * lado * 2
            p.ovalo(lado * 16 - 6, -59 + caida, lado * 16 + 6, -34 + caida, sombra)
    # Sin brillos en la cabeza: un óvalo claro en la frente parecía una mancha
    # y, de espaldas, la huella de una mano. Solo el gato lleva rayas.
    if not de_frente:
        if indice == 1:
            for alto in (-56, -49):
                p.linea([(-11, alto + 2), (0, alto - 1), (11, alto + 2)], sombra, 2)
        return
    if indice == 1:
        for marca in range(3):
            p.linea([(-5 + marca * 5, -60), (-4 + marca * 4, -54)], sombra, 2)
    if indice in _CARAS:
        _CARAS[indice](p, pelaje, sombra, claro)
        return
    # Hocico y ojos permiten reconocer al animal también en las pistas pequeñas.
    p.ovalo(-10, -47, 10, -33, claro)
    _ojos(p)
    p.ovalo(-3, -44, 3, -40, "#e1a4b1" if indice == 2 else "#353037")
    p.linea([(0, -40), (0, -37)], sombra, 1)
    p.linea([(-4, -36), (0, -34), (4, -36)], "#674636", 1)
    if indice in (1, 2):
        for lado in (-1, 1):
            for altura in (-42, -38):
                p.linea([(lado * 8, altura), (lado * 22, altura - 2)], claro, 1)
    if indice == 5:
        p.linea([(0, -43), (0, -28), (7, -25)], sombra, 9)
        p.linea([(-8, -39), (-10, -29)], "#f9eed0", 3)
        p.linea([(8, -39), (10, -29)], "#f9eed0", 3)
        for anillo in (-39, -35, -31):
            p.linea([(-3, anillo), (3, anillo)], "#a7b3bd", 1)
    elif indice == 7:
        for lado in (-1, 1):
            p.ovalo(lado * 8 - 7, -55, lado * 8 + 7, -41, "#f7e8be")
            p.ovalo(lado * 8 - 3, -52, lado * 8 + 3, -44, "#392f2b")
        p.linea([(-3, -41), (0, -36), (3, -41)], "#d8953e", 3)


def _cara_pinguino(p: _Pincel, pelaje, sombra, claro) -> None:
    # Antifaz blanco en forma de corazón y pico naranja.
    p.ovalo(-13, -57, 1, -36, claro)
    p.ovalo(-1, -57, 13, -36, claro)
    p.ovalo(-9, -45, 9, -33, claro)
    _ojos(p, -52)
    p.poligono([(-5, -43), (5, -43), (0, -36)], "#f29b38", "#b5651d")


def _cara_rana(p: _Pincel, pelaje, sombra, claro) -> None:
    for lado in (-1, 1):
        p.circulo(lado * 9, -61, 5, "#f8f3e8")
        p.circulo(lado * 9, -60, 2.5, "#272e39")
    p.ovalo(-11, -44, 11, -33, claro)
    # Sonrisa ancha de oreja a oreja.
    p.linea([(-11, -42), (-5, -37), (5, -37), (11, -42)], sombra, 2)
    for lado in (-1, 1):
        p.circulo(lado * 3, -47, 1, sombra)


def _cara_zorro(p: _Pincel, pelaje, sombra, claro) -> None:
    # Mejillas blancas que se juntan en un hocico afilado.
    p.poligono([(-15, -46), (0, -50), (15, -46), (0, -32)], claro)
    _ojos(p, -55)
    p.ovalo(-3, -38, 3, -34, "#2b211c")


def _cara_panda(p: _Pincel, pelaje, sombra, claro) -> None:
    for lado in (-1, 1):
        p.ovalo(lado * 8 - 5, -57, lado * 8 + 5, -44, sombra)
    _ojos(p, -53)
    p.ovalo(-4, -43, 4, -38, sombra)
    p.linea([(-4, -35), (0, -33), (4, -35)], sombra, 1)


def _cara_conejo(p: _Pincel, pelaje, sombra, claro) -> None:
    p.ovalo(-10, -47, 10, -33, claro)
    _ojos(p)
    p.poligono([(-3, -44), (3, -44), (0, -40)], "#e58fa0")
    p.linea([(0, -40), (0, -37)], sombra, 1)
    # Dos paletas: la sonrisa del conejo.
    p.ovalo(-3, -37, 0, -32, "#ffffff", sombra)
    p.ovalo(0, -37, 3, -32, "#ffffff", sombra)
    for lado in (-1, 1):
        for altura in (-42, -38):
            p.linea([(lado * 8, altura), (lado * 21, altura - 2)], sombra, 1)


def _cara_dinosaurio(p: _Pincel, pelaje, sombra, claro) -> None:
    # Morro ancho con dientecillos: más gracioso que temible.
    p.ovalo(-14, -48, 14, -31, claro)
    _ojos(p, -57)
    for lado in (-1, 1):
        p.circulo(lado * 4, -44, 1.3, sombra)
    p.linea([(-9, -37), (9, -37)], sombra, 2)
    for x in (-6, -2, 2, 6):
        p.poligono([(x - 1.5, -37), (x + 1.5, -37), (x, -34.5)], "#ffffff")


def _cara_colibri(p: _Pincel, pelaje, sombra, claro) -> None:
    # Garganta magenta, como la de los colibríes de verdad.
    p.ovalo(-8, -40, 8, -32, "#d6407a")
    p.ovalo(-5, -39, 5, -34, "#f07aa6")
    _ojos(p, -55)
    # Pico largo y fino que sobresale de la cara: lo que lo hace inconfundible.
    p.linea([(2, -46), (16, -45), (30, -42)], "#2b2a33", 2.5)


_CARAS = {
    PINGUINO: _cara_pinguino,
    RANA: _cara_rana,
    ZORRO: _cara_zorro,
    PANDA: _cara_panda,
    CONEJO: _cara_conejo,
    DINOSAURIO: _cara_dinosaurio,
    COLIBRI: _cara_colibri,
}


def _ojos(p: _Pincel, alto: float = -53) -> None:
    for lado in (-1, 1):
        p.ovalo(lado * 7 - 3, alto, lado * 7 + 3, alto + 7, "#f8f3e8")
        p.ovalo(lado * 7 - 1, alto + 2, lado * 7 + 2, alto + 6, "#272e39")
        p.ovalo(lado * 7 - 1, alto + 2, lado * 7 + 0.5, alto + 3.5, "#ffffff")


# --- Humanos y héroes -------------------------------------------------------------


def _aura(p: _Pincel, tiempo: float, saltando: bool) -> None:
    """Llamas de energía que suben alrededor del guerrero; crecen al saltar."""
    escala = 1.2 if saltando else 1.0
    for capa, (tono, borde) in enumerate((("#7fe3ff", "#2fa8db"), ("#c9f4ff", ""))):
        puntos = []
        for k in range(18):
            angulo = math.pi / 2 + k / 18 * math.tau
            seno = math.sin(angulo)
            # Las llamas tiran hacia arriba: casi nada abajo, mucho en lo alto.
            subida = (0.15 + 0.85 * max(0.0, -seno)) * (k % 2)
            llama = (9 + 6 * math.sin(tiempo * 21 + k * 2.1)) * subida * (1 - capa * 0.55)
            radio_x, radio_y = (22, 34) if capa == 0 else (17, 29)
            puntos.append(
                (
                    math.cos(angulo) * (radio_x + llama * 0.5) * escala,
                    -34 + seno * radio_y * escala - llama * 1.4,
                )
            )
        p.poligono(puntos, tono, borde, suave=True)


def _cintas(p: _Pincel, indice, vaiven, de_frente) -> None:
    """Cintas que ondean detrás de la cabeza: se ven sobre todo de espaldas."""
    if indice not in (GUERRERO, NINJA) or de_frente:
        return
    tono = "#e0464e" if indice == GUERRERO else "#d8434b"
    for desfase in (0, 4):
        p.linea([(8, -54), (20, -50 + desfase), (29 + vaiven, -44 + desfase)], tono, 3)


def _cabeza_humana(p: _Pincel, indice, pelaje, sombra, claro, tiempo, de_frente) -> None:
    if indice == ROBOT:
        _cabeza_robot(p, pelaje, sombra, tiempo, de_frente)
        return
    if indice == NINJA:
        # Capucha entera; de frente solo asoma la franja de los ojos.
        p.ovalo(-15, -63, 16, -33, pelaje)
        p.linea([(-15, -57), (16, -57)], "#d8434b", 3)
        if de_frente:
            p.ovalo(-12, -55, 13, -43, claro)
            _ojos(p, -53)
            for lado in (-1, 1):
                p.linea([(lado * 4, -55), (lado * 10, -57)], "#0f131c", 1.5)
        return
    p.ovalo(-15, -62, 16, -33, claro)
    if indice == GUERRERO:
        _pelo_de_punta(p, de_frente)
    elif de_frente:
        p.ovalo(-15, -65, 16, -51, "#493c37")
    else:
        p.ovalo(-15, -65, 16, -51, "#493c37")
        p.ovalo(-15, -62, 16, -37, "#493c37")
    if not de_frente:
        return
    _ojos(p)
    if indice == GUERRERO:
        # Cejas firmes: el guerrero está concentrado.
        for lado in (-1, 1):
            p.linea([(lado * 3, -54), (lado * 10, -57)], "#3b3350", 2)
    p.ovalo(-3, -44, 3, -40, "#d6a582")
    p.linea([(-4, -36), (0, -34), (4, -36)], "#674636", 1)


def _pelo_de_punta(p: _Pincel, de_frente: bool) -> None:
    """Pelo plateado en siete mechones grandes, con cinta roja en la frente."""
    tono, borde = "#e4eaff", "#7f8bb3"
    if not de_frente:
        p.ovalo(-16, -63, 17, -35, tono, borde)
    puntos = []
    mechones = 7
    for k in range(mechones * 2 + 1):
        angulo = math.radians(196 + 148 * k / (mechones * 2))
        # Los del centro más altos y todos algo inclinados: pelo con movimiento.
        alto = 30 - 6 * abs(k / (mechones * 2) - 0.5) * 2
        radio = 15 if k % 2 == 0 else alto
        inclinacion = 4 if k % 2 else 0
        puntos.append(
            (math.cos(angulo) * radio + inclinacion, -53 + math.sin(angulo) * radio)
        )
    p.poligono(puntos, tono, borde)
    # Un reflejo en cada mechón lo separa del de al lado.
    for k in range(1, mechones * 2, 2):
        angulo = math.radians(196 + 148 * k / (mechones * 2))
        p.linea(
            [(math.cos(angulo) * 12, -53 + math.sin(angulo) * 12),
             (math.cos(angulo) * 21 + 2, -53 + math.sin(angulo) * 21)],
            "#ffffff", 1.5,
        )
    if not de_frente:
        # De espaldas los mechones también caen hacia la nuca.
        for lado in (-1, 0, 1):
            p.poligono([(lado * 9 - 5, -40), (lado * 9 + 5, -40), (lado * 11, -31)], tono, borde)
    p.linea([(-15, -55), (16, -55)], "#e0464e", 3)


def _cabeza_robot(p: _Pincel, pelaje, sombra, tiempo, de_frente) -> None:
    p.poligono([(-16, -64), (17, -64), (17, -32), (-16, -32)], pelaje, sombra)
    for lado in (-1, 1):
        p.circulo(lado * 18, -48, 3.5, sombra)
    p.linea([(0, -64), (0, -72)], sombra, 2)
    encendida = math.sin(tiempo * 6) > 0
    p.circulo(0, -74, 3, "#ff5f6d" if encendida else "#7dff9a", sombra)
    if de_frente:
        p.poligono([(-12, -56), (13, -56), (13, -44), (-12, -44)], "#1b2433")
        for lado in (-1, 1):
            p.ovalo(lado * 6 - 3, -53, lado * 6 + 3, -47, "#5ff4ff")
        for rejilla in (-4, 0, 4):
            p.linea([(rejilla, -40), (rejilla, -36)], sombra, 1.5)
    else:
        p.poligono([(-9, -58), (10, -58), (10, -40), (-9, -40)], "#c7d0dc", sombra)
        for tornillo in (-6, 7):
            p.circulo(tornillo, -55, 1.2, sombra)
