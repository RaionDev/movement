"""Personajes del juego: animales y héroes originales en estilo vector chibi.

Todo se dibuja en coordenadas propias del personaje (x a la derecha, y hacia
arriba en negativo, los pies en y = 0) y `_Pincel` las lleva a la pantalla.
Así el giro de la presentación, el tamaño y la postura agachada se aplican en
un solo sitio en vez de en cada figura.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .brazos_camara import Brazos

NOMBRES_AVATARES = (
    "Perro", "Gato", "Ratón", "Persona", "León", "Elefante", "Oso", "Búho",
    "Guerrero", "Ninja", "Robot",
    "Pingüino", "Rana", "Zorro", "Panda", "Conejo", "Dinosaurio", "Dash",
)
HUMANOS = frozenset({3, 8, 9, 10})
LEON, ELEFANTE, BUHO, GUERRERO, NINJA, ROBOT = 4, 5, 7, 8, 9, 10
PINGUINO, RANA, ZORRO, PANDA, CONEJO, DINOSAURIO, DASH = 11, 12, 13, 14, 15, 16, 17

# (pelaje o ropa, sombra, claro o piel, contorno oscuro cálido) de cada avatar.
_PALETAS = (
    ("#d4955a", "#8d5632", "#fae2b8", "#3e2316"),  # 0 Perro
    ("#e7a158", "#9c5933", "#ffebd0", "#432418"),  # 1 Gato
    ("#aeb8c6", "#6a7890", "#eef3f8", "#303a4b"),  # 2 Ratón
    ("#5c9dc0", "#315374", "#f5d4b3", "#26283a"),  # 3 Persona
    ("#dfa54b", "#964f2a", "#fce4aa", "#422115"),  # 4 León
    ("#a9b4c2", "#687789", "#dce3ec", "#313c4b"),  # 5 Elefante
    ("#a37655", "#5c3e30", "#e3c49d", "#332018"),  # 6 Oso
    ("#ae8862", "#624733", "#f4e6cc", "#35241b"),  # 7 Búho
    ("#6c52d4", "#37277d", "#f5cfb0", "#241b4a"),  # 8 Guerrero
    ("#313c58", "#181e2e", "#f0caa4", "#101420"),  # 9 Ninja
    ("#a4b2c4", "#59667a", "#e4ebf4", "#242c3a"),  # 10 Robot
    ("#2d3548", "#171c28", "#faf7ef", "#111520"),  # 11 Pingüino
    ("#63be4c", "#32752c", "#e1f6b5", "#1c431b"),  # 12 Rana
    ("#ea762e", "#9e4219", "#fdf0de", "#471f11"),  # 13 Zorro
    ("#f5f5f0", "#272932", "#ffffff", "#1e2028"),  # 14 Panda
    ("#eee9e1", "#aba196", "#ffffff", "#4a423b"),  # 15 Conejo
    ("#6dc55c", "#3a8334", "#e6f6bf", "#1f491e"),  # 16 Dinosaurio
    ("#42b4f5", "#1375c8", "#eef9ff", "#0e2c52"),  # 17 Dash
)
_CINTURON = {3: "#2b4a69", GUERRERO: "#2ec4b6", NINJA: "#6b7385", ROBOT: "#556173"}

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
    "zumbido",  # Dash: se queda suspendida en el aire y va de un lado a otro.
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
        # Suspendida en el aire: se desplaza a golpes cortos.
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

    def ovalo(self, a, b, c, d, tono, borde="", grosor: float = 1.1) -> None:
        x1, y1 = self.punto(a, b)
        x2, y2 = self.punto(c, d)
        self._lienzo.create_oval(
            x1, y1, x2, y2, fill=tono, outline=borde,
            width=max(1, round(self._tamano * grosor)),
        )

    def circulo(self, cx, cy, radio, tono, borde="", grosor: float = 1.1) -> None:
        self.ovalo(cx - radio, cy - radio, cx + radio, cy + radio, tono, borde, grosor)

    def linea(self, puntos, tono, grosor) -> None:
        self._lienzo.create_line(
            *self._plano(puntos),
            fill=tono,
            width=max(1, grosor * self._tamano),
            smooth=True,
            capstyle="round",
        )

    def poligono(self, puntos, tono, borde="", suave=False, grosor: float = 1.1) -> None:
        self._lienzo.create_polygon(
            *self._plano(puntos), fill=tono, outline=borde, smooth=suave,
            width=max(1, round(self._tamano * grosor)),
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
    brazos: Brazos | None = None,
) -> None:
    """`celebracion`: estilo de `CELEBRACIONES` en curso, o vacío si no celebra."""
    pelaje, sombra, claro, contorno = _PALETAS[indice]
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
        _cintas(p, indice, vaiven, de_frente, contorno)
    elif celebracion == "alas":
        _alas(p, tiempo, pelaje, sombra, claro, contorno)
    else:
        _cola(p, indice, vaiven, pelaje, sombra, claro, contorno, brazos, de_frente)

    _brazos(
        p, indice, pelaje, sombra, claro, contorno, tiempo, paso,
        agachado, saltando, saludar, celebracion, brazos,
    )
    _cuerpo(p, indice, pelaje, sombra, claro, contorno, de_frente)
    _piernas(p, indice, pelaje, sombra, claro, contorno, paso, saltando, agachado)

    if not humano:
        _orejas(p, indice, sombra, pelaje, claro, contorno, de_frente)

    if humano:
        _cabeza_humana(p, indice, pelaje, sombra, claro, contorno, tiempo, de_frente)
    else:
        _cabeza_animal(p, indice, pelaje, sombra, claro, contorno, paso, de_frente)

    if saludar:
        _saludo(p, tiempo, pelaje, sombra, claro, contorno)

    _panuelo(p, color, contorno)


def dibujar_retrato(lienzo, indice: int, cx: float, cy: float, escala: float = 1.4) -> None:
    """Primer plano de frente, encuadrado en la cabeza: para elegir personaje."""
    if indice == CONEJO:
        escala_local, centro_y = escala * 0.78, 57.5
    elif indice == GUERRERO:
        escala_local, centro_y = escala * 0.78, 54.5
    elif indice == ROBOT:
        escala_local, centro_y = escala * 0.85, 52.5
    elif indice == DASH:
        escala_local, centro_y = escala * 0.86, 50.5
    elif indice == LEON:
        escala_local, centro_y = escala * 0.86, 48.0
    else:
        escala_local, centro_y = escala * 0.92, 47.0
    dibujar_avatar(
        lienzo, indice, cx, cy + centro_y * escala_local, 0.0, False, False, "#9ed49a",
        de_frente=True, tamano=escala_local,
    )


# --- Partes comunes ---------------------------------------------------------------


def _brazos(
    p: _Pincel,
    indice: int,
    pelaje: str,
    sombra: str,
    claro: str,
    contorno: str,
    tiempo: float,
    paso: float,
    agachado: bool,
    saltando: bool,
    saludar: bool,
    celebracion: str,
    brazos: Brazos | None,
) -> None:
    for lado in (-1, 1):
        if (saludar and lado == 1) or celebracion == "alas" or indice == DASH:
            continue
        if celebracion == "baile":
            _brazo_robot(p, lado, tiempo, pelaje, sombra, claro, contorno)
            continue
        brazo = brazos[0 if lado == -1 else 1] if brazos else None
        if brazo is not None and not celebracion:
            ex, ey, mx, my = brazo
            if indice == DINOSAURIO:
                ex, ey = lado * 8 + (ex - lado * 8) * 0.6, -24 + (ey + 24) * 0.6
                mx, my = lado * 8 + (mx - lado * 8) * 0.6, -24 + (my + 24) * 0.6
            puntos = [(lado * 9, -24), (ex, ey), (mx, my)]
        elif celebracion == "contoneo":
            aleteo = math.sin(tiempo * 14 + lado) * 8
            puntos = [(lado * 9, -24), (lado * 21, -24 + aleteo)]
        elif indice == DINOSAURIO and not agachado:
            alza = -6 if celebracion else (paso * 2 * lado)
            puntos = [(lado * 9, -27), (lado * 14, -24 + alza)]
        elif celebracion in ("brazos", "balanceo"):
            alza = math.sin(tiempo * 8 + lado * 1.6) * (5 if celebracion == "balanceo" else 2)
            abre = 10 if indice in (4, ELEFANTE) else 0
            puntos = [
                (lado * 9, -24), (lado * (18 + abre * 0.6), -36), (lado * (23 + abre), -51 + alza),
            ]
        elif agachado:
            puntos = [(lado * 9, -24), (lado * 15, -17), (lado * 14, -10)]
        else:
            desplazamiento = (5 if saltando else paso * 5) * lado
            puntos = [(lado * 9, -22), (lado * 15, -12 + desplazamiento)]
        tono_brazo = sombra if indice in (PINGUINO, PANDA) else pelaje
        p.linea(puntos, contorno, 8.6)
        p.linea(puntos, tono_brazo, 6.2)
        mano = puntos[-1]
        palma = sombra if indice in (PINGUINO, PANDA) else claro
        p.ovalo(mano[0] - 4.6, mano[1] - 4, mano[0] + 4.6, mano[1] + 4.5, palma, contorno, 1.0)


def _panuelo(p: _Pincel, color: str, contorno: str) -> None:
    p.linea([(-11.5, -32), (0, -28.5), (11.5, -32)], contorno, 6.5)
    p.linea([(-11, -32), (0, -28.5), (11, -32)], color, 4.3)
    p.poligono([(3, -30), (18, -24), (11, -18), (4, -25)], color, contorno)
    p.circulo(3.5, -28.5, 3.0, color, contorno)


def _brazo_robot(p: _Pincel, lado: int, tiempo: float, pelaje, sombra, claro, contorno) -> None:
    """Brazo en ángulo recto que cambia de pose a cada compás, como un baile robot."""
    arriba = (math.floor(tiempo * 3) + (lado > 0)) % 2 == 0
    hombro, codo = (lado * 9, -24), (lado * 26, -24)
    mano = (lado * 26, -42) if arriba else (lado * 26, -8)
    for tramo in ((hombro, codo), (codo, mano)):
        p.linea(list(tramo), contorno, 8.5)
        p.linea(list(tramo), pelaje, 6.0)
    p.circulo(codo[0], codo[1], 3.3, sombra, contorno)
    p.ovalo(mano[0] - 4.8, mano[1] - 4.2, mano[0] + 4.8, mano[1] + 4.2, claro, contorno)


def _saludo(p: _Pincel, tiempo: float, pelaje, sombra, claro, contorno) -> None:
    """Codo hacia fuera y mano a un lado de la cabeza, nunca encima."""
    angulo = math.radians(29 + 15 * math.sin(tiempo * 11))
    codo = (28, -31)
    mano = (codo[0] + 18 * math.sin(angulo), codo[1] - 18 * math.cos(angulo))
    p.linea([(10, -27), (19, -31), codo], contorno, 8.6)
    p.linea([(10, -27), (19, -31), codo], pelaje, 6.2)
    p.linea([codo, mano], contorno, 7.6)
    p.linea([codo, mano], pelaje, 5.4)
    p.circulo(*mano, 5.2, claro, contorno)
    for dedo in (-1, 0, 1):
        apertura = math.radians(dedo * 28) + angulo
        punta = (mano[0] + 7.5 * math.sin(apertura), mano[1] - 7.5 * math.cos(apertura))
        p.linea([mano, punta], contorno, 3.6)
        p.linea([mano, punta], claro, 2.0)


def _cuerpo(p: _Pincel, indice, pelaje, sombra, claro, contorno, de_frente) -> None:
    p.ovalo(-14.5, -38, 14.5, -6.5, pelaje, contorno, 1.3)
    # Volumen suave: sombra inferior y brillo en el hombro izquierdo.
    p.ovalo(-12, -16, 12, -7.5, sombra)
    if indice not in HUMANOS:
        if de_frente:
            p.ovalo(-8.5, -29, 8.5, -8.5, claro)
            if indice == DINOSAURIO:
                for raya in (-23, -18, -13):
                    p.linea([(-5.5, raya), (5.5, raya)], "#c8df9c", 1.2)
            elif indice == BUHO:
                for x_p in (-4, 0, 4):
                    p.linea([(x_p - 2, -22), (x_p, -19), (x_p + 2, -22)], sombra, 1.3)
            else:
                for mancha in (-1, 1):
                    p.linea([(mancha * 5.5, -24), (mancha * 7.5, -19)], pelaje, 1.8)
        else:
            _espalda_animal(p, indice, pelaje, sombra, claro, contorno)
        return

    p.linea([(-10.5, -13), (10.5, -13)], contorno, 5.8 if indice != GUERRERO else 6.8)
    p.linea([(-10, -13), (10, -13)], _CINTURON[indice], 4.0 if indice != GUERRERO else 4.8)
    if indice == 3:
        if de_frente:
            p.linea([(0, -33), (0, -16)], "#a9d6ee", 1.4)
            for lado in (-1, 1):
                p.linea([(lado * 3.5, -31), (lado * 4, -22)], "#f2f6fa", 1.5)
        else:
            # Capucha plegada de la sudadera en la espalda.
            p.poligono([(-10, -34), (10, -34), (7, -23), (-7, -23)], sombra, contorno, suave=True)
    elif indice == GUERRERO:
        if de_frente:
            p.poligono([(-6.5, -37), (6.5, -37), (0, -25)], claro, contorno)
        else:
            p.circulo(0, -24, 4.2, "#2ec4b6", contorno)
        p.linea([(8, -13), (13, -6), (11, -1)], contorno, 4.5)
        p.linea([(8, -13), (13, -6), (11, -1)], _CINTURON[indice], 2.8)
    elif indice == NINJA:
        if de_frente:
            p.linea([(-7, -33), (7, -18)], "#4b556e", 2.2)
            p.linea([(7, -33), (-7, -18)], "#4b556e", 2.2)
        else:
            # Katana diagonal en la espalda.
            p.linea([(8, -36), (-9, -14)], "#111520", 4.0)
            p.linea([(8, -36), (13, -43)], "#d8434b", 3.5)
            p.linea([(5, -38), (11, -34)], "#d9b44a", 2.2)
    elif indice == ROBOT:
        if de_frente:
            p.poligono([(-8, -32), (8, -32), (8, -18), (-8, -18)], "#d8e1ec", contorno)
            p.circulo(-3.5, -25, 2.0, "#ff6b6b", contorno, 0.8)
            p.circulo(3.5, -25, 2.0, "#5ff4ff", contorno, 0.8)
        else:
            p.poligono([(-8, -32), (8, -32), (8, -16), (-8, -16)], "#798699", contorno)
            for rejilla in (-27, -23, -19):
                p.linea([(-5, rejilla), (5, rejilla)], "#3b4554", 1.5)


def _espalda_animal(p: _Pincel, indice: int, pelaje, sombra, claro, contorno) -> None:
    if indice == PANDA:
        # Franja negra característica cruzando los hombros del panda.
        p.ovalo(-13.5, -35, 13.5, -22, sombra)
    elif indice == 1:
        for altura in (-27, -21, -15):
            p.linea([(-7, altura + 1.5), (0, altura - 1.5), (7, altura + 1.5)], sombra, 2.2)
    elif indice == BUHO:
        # Alas plegadas en la espalda.
        for lado in (-1, 1):
            p.poligono(
                [(lado * 4, -31), (lado * 13, -24), (lado * 11, -11), (lado * 2, -16)],
                sombra, contorno, suave=True,
            )
    elif indice == PINGUINO:
        p.ovalo(-11, -33, 11, -13, "#3b465e")
        p.ovalo(-7, -14, 7, -8, claro)
    elif indice == RANA:
        for mx, my, r in ((-5, -26, 2.4), (5, -21, 2.0), (-3, -15, 1.8)):
            p.circulo(mx, my, r, sombra)
    elif indice == DINOSAURIO:
        for y_p in (-28, -20):
            p.poligono([(-3, y_p + 3), (0, y_p - 3.5), (3, y_p + 3)], "#f3a83b", contorno, 0.9)
    elif indice == DASH:
        p.poligono([(-10, -32), (0, -14), (10, -32)], sombra, suave=True)
        p.ovalo(-6, -34, 6, -24, "#1e8de0")
    elif indice == ZORRO:
        p.ovalo(-5, -34, 5, -27, claro)
    elif indice in (0, 6):
        p.circulo(-4, -22, 4.0, sombra)


def _piernas(
    p: _Pincel, indice, pelaje, sombra, claro, contorno, paso, saltando, agachado
) -> None:
    calzado = {
        3: "#354052", GUERRERO: "#2a2140", NINJA: "#0f131c", ROBOT: "#3a4250",
        PINGUINO: "#f49c36", DASH: "#b88246",
    }
    if indice in (PANDA, PINGUINO):
        pelaje = sombra
    for lado in (-1, 1):
        if agachado:
            pts = [(lado * 7, -14), (lado * 15, -8), (lado * 12.5, -2)]
            pie = lado * 12.5
            desplazamiento = 0.0
        else:
            desplazamiento = (-6 if saltando else paso * 6) * lado
            pts = [(lado * 8, -13), (lado * 11, -3 + desplazamiento)]
            pie = lado * 11
        p.linea(pts, contorno, 9.6)
        p.linea(pts, pelaje, 7.0)
        p.ovalo(
            pie - 6.8, -5.8 + desplazamiento, pie + 6.8, 3.0 + desplazamiento,
            claro, contorno, 1.0,
        )
        if indice in calzado:
            p.ovalo(
                pie - 7.0, -3.2 + desplazamiento, pie + 7.2, 3.2 + desplazamiento,
                calzado[indice], contorno, 1.0,
            )
            if indice in (3, ROBOT):
                p.linea(
                    [(pie - 5, 2.2 + desplazamiento), (pie + 5, 2.2 + desplazamiento)],
                    "#f4f6f9", 1.8,
                )
        else:
            for dedo in (-2.2, 2.2):
                p.linea(
                    [(pie + dedo, desplazamiento), (pie + dedo, desplazamiento + 2.2)],
                    contorno, 1.2,
                )


# --- Colas y alas -----------------------------------------------------------------


def _cola(
    p: _Pincel, indice, vaiven, pelaje, sombra, claro, contorno, brazos=None, de_frente=False
) -> None:
    if indice == 0:
        pts = [(10, -14), (25, -21), (25 + vaiven, -34)]
        p.linea(pts, contorno, 9.5)
        p.linea(pts, pelaje, 6.5)
        p.circulo(25 + vaiven, -34, 3.5, claro)
    elif indice in (1, 4):
        pts = [(11, -13), (28, -19), (30 + vaiven, -41), (24, -44)]
        p.linea(pts, contorno, 8.2)
        p.linea(pts, pelaje, 5.2)
        if indice == 4:
            p.circulo(24, -44, 4.8, "#6e3820", contorno)
        elif indice == 1:
            p.circulo(28, -30, 2.4, sombra)
    elif indice == 2:
        pts = [(10, -12), (21, -8), (30, -12), (32, -21), (25 + vaiven, -25)]
        p.linea(pts, contorno, 4.6)
        p.linea(pts, "#eab0bd", 2.8)
    elif indice == ELEFANTE:
        pts = [(11, -13), (21, -9), (24 + vaiven * 0.4, -3)]
        p.linea(pts, contorno, 3.8)
        p.linea(pts, sombra, 2.2)
        p.circulo(24 + vaiven * 0.4, -3, 2.5, "#3d4654")
    elif indice == 6:
        p.circulo(14, -13, 5.2, sombra, contorno)
    elif indice == ZORRO:
        pts = [(10, -14), (26, -20), (29 + vaiven, -38)]
        p.linea(pts, contorno, 13.0)
        p.linea(pts, pelaje, 10.0)
        p.circulo(29 + vaiven, -39, 5.5, claro, contorno)
    elif indice == CONEJO:
        p.circulo(13.5, -13.5, 6.2, "#ffffff", contorno)
    elif indice == PANDA:
        p.circulo(13, -13.5, 4.5, sombra, contorno)
    elif indice == PINGUINO:
        p.poligono([(7, -10), (17, -5), (9, -2)], sombra, contorno)
    elif indice == DASH:
        _alas_dash(p, vaiven, pelaje, sombra, claro, contorno, brazos)
    elif indice == DINOSAURIO:
        p.poligono(
            [(9, -21), (30 + vaiven * 0.5, -11), (41 + vaiven, -6), (27, -4), (9, -9)],
            pelaje, contorno, suave=True,
        )
        for idx_p in range(3):
            xp = 15 + idx_p * 8
            yp = -18 + idx_p * 2.5
            p.poligono([(xp - 3, yp + 2), (xp, yp - 5), (xp + 3, yp + 2)], "#f3a83b", contorno)
    elif indice == 7:
        for lado in (-1, 1):
            p.poligono(
                [(lado * 10, -30), (lado * 19, -21), (lado * 13, -10)],
                sombra, contorno, suave=True,
            )


def _alas(p: _Pincel, tiempo: float, pelaje, sombra, claro, contorno) -> None:
    """Alas abiertas que aletean: tres plumas largas por lado, en abanico."""
    aleteo = math.sin(tiempo * 12) * 9
    for lado in (-1, 1):
        hombro = (lado * 10, -30)
        puntas = [
            (lado * 44, -44 - aleteo),
            (lado * 47, -30 - aleteo * 0.6),
            (lado * 40, -17 - aleteo * 0.2),
        ]
        p.poligono([hombro, *puntas, (lado * 12, -16)], sombra, contorno, suave=True)
        p.poligono(
            [(lado * 12, -29), (lado * 38, -40 - aleteo), (lado * 36, -24 - aleteo * 0.5),
             (lado * 13, -19)],
            pelaje, suave=True,
        )
        for pluma, punta in enumerate(puntas):
            p.linea([(lado * 20, -27 + pluma * 3), punta], claro, 1.5)


def _alas_dash(
    p: _Pincel, vaiven: float, pelaje, sombra, claro, contorno, brazos=None
) -> None:
    """Alitas redondeadas celestes que responden a brazos o baten rápido."""
    batido = math.sin(vaiven * 3.1) * 7
    for lado in (-1, 1):
        brazo = brazos[0 if lado == -1 else 1] if brazos else None
        punta_x, punta_y = (brazo[2], brazo[3]) if brazo else (lado * 33, -36 - batido)
        mid_x = lado * 12 + (punta_x - lado * 12) * 0.55
        mid_y = -28 + (punta_y + 28) * 0.55 - 7
        p.poligono(
            [(lado * 11, -29), (mid_x, mid_y), (punta_x, punta_y),
             (mid_x + lado * 1.5, mid_y + 12), (lado * 13, -18)],
            "#2fa0ea", contorno, suave=True,
        )
        p.poligono(
            [(lado * 12, -27), (mid_x, mid_y + 3), (punta_x - lado * 4, punta_y + 3),
             (lado * 14, -21)],
            "#7ad7ff", suave=True,
        )
    # Cola corta en abanico con pluma central clara.
    for lado in (-1, 1):
        p.poligono([(lado * 2, -10), (lado * 10, 3), (lado * 3, 1)], sombra, contorno)
        p.circulo(lado * 7.5, 1, 1.5, claro)


# --- Orejas y cabezas de animales -------------------------------------------------


def _orejas(p: _Pincel, indice, sombra, pelaje, claro, contorno, de_frente) -> None:
    if indice == DASH:
        # Mechón característico de tres plumitas en la coronilla.
        for dx, dy, tx, ty in ((-4, -61, -3, -71), (0, -62, 3, -74), (4, -61, 8, -70)):
            p.linea([(dx, dy), (tx, ty)], contorno, 5.2)
            p.linea([(dx, dy), (tx, ty)], "#64ccff", 3.0)
        return
    if indice == CONEJO:
        for lado in (-1, 1):
            p.poligono(
                [(lado * 5, -56), (lado * 3, -76), (lado * 8, -90), (lado * 13, -76),
                 (lado * 11, -56)],
                pelaje, contorno, suave=True,
            )
            p.poligono(
                [(lado * 6.5, -59), (lado * 5.5, -75), (lado * 8.5, -84), (lado * 11, -75),
                 (lado * 9.5, -59)],
                "#f5b6c4" if de_frente else sombra, suave=True,
            )
        return
    if indice == ELEFANTE:
        for lado in (-1, 1):
            p.poligono(
                [(lado * 12, -62), (lado * 28, -66), (lado * 32, -46), (lado * 23, -32),
                 (lado * 12, -38)],
                pelaje if de_frente else sombra, contorno, suave=True,
            )
            p.poligono(
                [(lado * 15, -57), (lado * 25, -59), (lado * 27, -46), (lado * 21, -37),
                 (lado * 14, -42)],
                "#ebb5c0" if de_frente else "#8593a3", suave=True,
            )
        return
    if indice == BUHO:
        # Penachos emplumados propios de búho, sin orejas de gato.
        for lado in (-1, 1):
            p.poligono(
                [(lado * 6, -57), (lado * 16, -71), (lado * 15, -52)], sombra, contorno,
            )
            p.poligono([(lado * 9, -59), (lado * 14, -67), (lado * 13, -57)], pelaje)
        return
    if indice == RANA:
        for lado in (-1, 1):
            p.circulo(lado * 9.5, -60, 7.2, pelaje, contorno)
        return
    if indice == PANDA:
        for lado in (-1, 1):
            p.circulo(lado * 14, -60, 7.0, sombra, contorno)
        return
    if indice == DINOSAURIO:
        for idx, (x, y) in enumerate(((-8, -62), (0, -65), (8, -62))):
            alto = 8.5 if idx == 1 else 6.5
            p.poligono([(x - 4, y + 3), (x, y - alto + 3), (x + 4, y + 3)], "#f3a83b", contorno)
        return
    if indice == ZORRO:
        for lado in (-1, 1):
            p.poligono([(lado * 17, -48), (lado * 16, -73), (lado * 3, -56)], pelaje, contorno)
            p.poligono(
                [(lado * 14, -53), (lado * 13.5, -65), (lado * 7, -56)],
                claro if de_frente else sombra,
            )
            p.poligono([(lado * 16.2, -66), (lado * 16, -73), (lado * 12, -67)], "#2a1e19")
        return
    if indice in (2, 6):
        radio = 10.5 if indice == 2 else 7.2
        for lado in (-1, 1):
            p.circulo(lado * 13.5, -59, radio, pelaje, contorno)
            p.circulo(
                lado * 13.5, -59, radio * 0.62,
                "#f2b4c0" if (de_frente or indice == 2) else sombra,
            )
        return
    if indice == 1:
        for lado in (-1, 1):
            p.poligono([(lado * 17, -49), (lado * 15, -71), (lado * 3, -57)], pelaje, contorno)
            p.poligono(
                [(lado * 14, -53), (lado * 13.5, -65), (lado * 7, -56)],
                "#f2b4c0" if de_frente else sombra,
            )
        return
    if indice == 4:
        # Melena frondosa en ondas redondeadas (no una sierra rígida).
        puntas = []
        for numero in range(32):
            angulo = numero * math.tau / 32
            radio = 26.5 if numero % 2 else 22.0
            puntas.append((math.cos(angulo) * radio, -47 + math.sin(angulo) * radio))
        p.poligono(puntas, "#8f4729", contorno, suave=True)
        p.ovalo(-20, -68, 20, -26, "#b45e30")
        for lado in (-1, 1):
            p.circulo(lado * 14, -60, 5.2, pelaje, contorno)
            p.circulo(lado * 14, -60, 2.8, claro)


def _cabeza_animal(
    p: _Pincel, indice, pelaje, sombra, claro, contorno, paso, de_frente
) -> None:
    if indice == 0:
        for lado in (-1, 1):
            caida = paso * lado * 2
            p.poligono(
                [(lado * 11, -59 + caida), (lado * 21, -55 + caida),
                 (lado * 21, -36 + caida), (lado * 12, -33 + caida)],
                sombra, contorno, suave=True,
            )
    # Cabeza principal con contorno cálido y sutil brillo superior.
    p.ovalo(-16.5, -62.5, 16.5, -32.5, pelaje, contorno, 1.3)
    p.ovalo(-10, -60.5, 5, -53.5, claro if indice not in (PINGUINO, PANDA) else "#4b5772")

    if not de_frente:
        if indice == 1:
            for alto in (-56, -49):
                p.linea([(-10, alto + 2), (0, alto - 1), (10, alto + 2)], sombra, 2.2)
        elif indice == ELEFANTE:
            p.linea([(0, -62), (-2, -67)], contorno, 2.2)
            p.linea([(0, -62), (2, -66)], contorno, 2.0)
        elif indice == DASH:
            p.poligono([(-8, -58), (0, -45), (8, -58)], sombra)
            p.linea([(-6, -42), (0, -39), (6, -42)], "#1e8de0", 1.8)
        elif indice == BUHO:
            for y_b in (-54, -47):
                p.linea([(-7, y_b + 1.5), (0, y_b - 1.5), (7, y_b + 1.5)], sombra, 1.8)
        elif indice == PANDA:
            p.ovalo(-13, -44, 13, -34, "#e6e6de")
        elif indice == PINGUINO:
            p.ovalo(-12, -60, 12, -46, "#38445c")
        elif indice in (2, 6):
            p.linea([(0, -62), (0, -66)], contorno, 2.0)
        return

    if indice == 1:
        for marca in range(3):
            p.linea([(-5 + marca * 5, -60), (-4 + marca * 4, -54)], sombra, 2.0)
    if indice in _CARAS:
        _CARAS[indice](p, pelaje, sombra, claro, contorno)
        return

    # Animales con hocico estándar (Perro, Gato, Ratón, León, Oso).
    if indice == 0:
        # Mancha simpática alrededor de un ojo.
        p.ovalo(-13, -57, -1, -46, sombra)
    _ojos(p, -53)
    _mejillas(p, -44, 10.5)
    p.ovalo(-9.5, -46.5, 9.5, -33, claro, contorno, 0.8)
    nariz = "#ee98ac" if indice == 2 else "#352a30"
    p.poligono([(-3.2, -43.5), (3.2, -43.5), (0, -39.5)], nariz, contorno, 0.7)
    p.linea([(0, -39.5), (0, -37)], contorno, 1.2)
    p.linea([(-4, -36), (-1.5, -34.2), (0, -36.5), (1.5, -34.2), (4, -36)], contorno, 1.2)
    if indice in (1, 2):
        for lado in (-1, 1):
            for altura in (-42, -38):
                p.linea([(lado * 8.5, altura), (lado * 21, altura - 2)], contorno, 1.0)


def _cara_elefante(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    _ojos(p, -54)
    _mejillas(p, -44, 11.5)
    # Mechón en la coronilla.
    p.linea([(0, -62), (-3, -68)], contorno, 2.2)
    p.linea([(0, -62), (2, -67)], contorno, 2.0)
    # Colmillos cortos y redondeados de marfil.
    for lado in (-1, 1):
        p.poligono(
            [(lado * 5, -40), (lado * 10, -33), (lado * 11, -28), (lado * 6.5, -31)],
            "#fbf3d8", contorno, suave=True,
        )
    # Trompa esculpida con curva suave y punta rosada.
    trompa = [(0, -45), (0, -34), (4, -26), (9, -27)]
    p.linea(trompa, contorno, 10.5)
    p.linea(trompa, pelaje, 8.0)
    p.circulo(9, -27, 3.6, "#ebb5c0", contorno, 0.8)
    for anillo in (-40, -35):
        p.linea([(-2.5, anillo), (2.5, anillo)], sombra, 1.2)


def _cara_buho(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    # Disco facial en forma de antifaz/corazón suave con borde único limpio.
    for lado in (-1, 1):
        p.circulo(lado * 6.5, -48, 8.6, contorno)
    p.ovalo(-8.2, -46.2, 8.2, -34.2, contorno)
    for lado in (-1, 1):
        p.circulo(lado * 6.5, -48, 7.4, claro)
    p.ovalo(-7.2, -45.2, 7.2, -35.2, claro)
    # Ojos ámbar grandes de búho.
    for lado in (-1, 1):
        p.circulo(lado * 6.5, -49, 5.2, "#f2b84b", contorno, 0.9)
        p.circulo(lado * 6.5, -49, 3.1, "#221b26")
        p.circulo(lado * 6.5 - 1.2, -50.5, 1.3, "#ffffff")
    # Pico dorado centrado en rombo limpio.
    p.poligono([(-3.5, -44), (0, -47), (3.5, -44), (0, -37.5)], "#e99636", contorno, 0.9)


def _cara_pinguino(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    p.ovalo(-13, -57, 1.5, -35, claro)
    p.ovalo(-1.5, -57, 13, -35, claro)
    p.ovalo(-9, -45, 9, -33, claro)
    _ojos(p, -52)
    _mejillas(p, -43, 9.5)
    p.poligono([(-5.2, -43), (5.2, -43), (0, -35.5)], "#f59d36", contorno, 0.9)


def _cara_rana(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    for lado in (-1, 1):
        p.circulo(lado * 9.5, -60, 5.2, "#fbf8ee", contorno, 0.9)
        p.circulo(lado * 9.5, -59.5, 2.8, "#1e2530")
        p.circulo(lado * 9.5 - 1.0, -61.0, 1.1, "#ffffff")
    p.ovalo(-11.5, -45, 11.5, -33, claro)
    _mejillas(p, -43, 10.5)
    p.linea([(-10, -42), (-4.5, -37), (4.5, -37), (10, -42)], contorno, 1.8)
    for lado in (-1, 1):
        p.circulo(lado * 2.5, -47.5, 1.1, contorno)


def _cara_zorro(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    # Mejillas peludas suaves que se unen en el hocico.
    for lado in (-1, 1):
        p.ovalo(lado * 6.8 - 7.4, -47.5, lado * 6.8 + 7.4, -34.5, claro)
    p.poligono([(-9.5, -43), (9.5, -43), (0, -33.5)], claro)
    _ojos(p, -54)
    for lado in (-1, 1):
        p.circulo(lado * 6.5, -56, 1.4, claro)
    p.ovalo(-3.0, -41.0, 3.0, -37.0, "#241b17", contorno, 0.7)
    p.linea([(-3.0, -35.5), (0, -34.2), (3.0, -35.5)], contorno, 1.1)


def _cara_panda(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    for lado in (-1, 1):
        p.ovalo(lado * 7.5 - 5.2, -57, lado * 7.5 + 5.2, -43.5, sombra)
    _ojos(p, -53)
    _mejillas(p, -42, 10.5)
    p.ovalo(-3.8, -43, 3.8, -38.2, sombra)
    p.linea([(-4, -35.5), (-1.5, -34), (0, -36), (1.5, -34), (4, -35.5)], contorno, 1.2)


def _cara_conejo(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    p.ovalo(-10, -47.5, 10, -33.5, claro)
    _ojos(p, -54)
    _mejillas(p, -44.5, 10.0)
    p.poligono([(-2.8, -45.5), (2.8, -45.5), (0, -41.8)], "#ee8aa0", contorno, 0.7)
    p.linea([(0, -41.8), (0, -39.5)], contorno, 1.1)
    # Dientecillos pequeños y proporcionados por encima del pañuelo.
    p.poligono(
        [(-2.4, -39.2), (2.4, -39.2), (2.0, -35.6), (-2.0, -35.6)],
        "#ffffff", contorno, 0.7,
    )
    p.linea([(0, -39.2), (0, -35.6)], contorno, 0.9)
    p.linea([(-4.2, -38.8), (-1.5, -37.2), (0, -39.3), (1.5, -37.2), (4.2, -38.8)], contorno, 1.1)
    for lado in (-1, 1):
        for altura in (-43, -39.5):
            p.linea([(lado * 8.5, altura), (lado * 19, altura - 2)], contorno, 0.9)


def _cara_dinosaurio(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    p.ovalo(-13.5, -48, 13.5, -32, claro, contorno, 0.8)
    _ojos(p, -56)
    _mejillas(p, -44, 10.5)
    for lado in (-1, 1):
        p.circulo(lado * 3.8, -44, 1.3, contorno)
    p.linea([(-8.5, -37.5), (0, -35.5), (8.5, -37.5)], contorno, 1.6)
    for x_d in (-5, 5):
        p.poligono([(x_d - 1.7, -37), (x_d + 1.7, -37), (x_d, -34.2)], "#ffffff", contorno, 0.6)


def _cara_dash(p: _Pincel, pelaje, sombra, claro, contorno) -> None:
    # Anillos oculares celestes suaves, mejillas y pico redondeado marrón-ámbar.
    for lado in (-1, 1):
        p.circulo(lado * 7.2, -52, 5.0, "#b9e8ff")
    _ojos(p, -56)
    _mejillas(p, -43.5, 11.0)
    p.poligono(
        [(-5.2, -45.5), (0, -48), (5.2, -45.5), (4.2, -40.5), (0, -38.5), (-4.2, -40.5)],
        "#a87039", contorno, suave=True,
    )
    p.ovalo(-3.4, -46.8, 3.4, -42.8, "#d49a5a")
    p.linea([(-3.5, -42.5), (0, -41.0), (3.5, -42.5)], contorno, 1.0)


_CARAS = {
    ELEFANTE: _cara_elefante,
    BUHO: _cara_buho,
    PINGUINO: _cara_pinguino,
    RANA: _cara_rana,
    ZORRO: _cara_zorro,
    PANDA: _cara_panda,
    CONEJO: _cara_conejo,
    DINOSAURIO: _cara_dinosaurio,
    DASH: _cara_dash,
}


def _ojos(p: _Pincel, alto: float = -53) -> None:
    for lado in (-1, 1):
        cx = lado * 6.8
        p.ovalo(cx - 3.3, alto - 0.5, cx + 3.3, alto + 7.2, "#fcfaf4")
        p.ovalo(cx - 2.3, alto + 1.0, cx + 2.3, alto + 6.4, "#202533")
        p.circulo(cx - 0.9, alto + 2.3, 1.1, "#ffffff")
        p.circulo(cx + 0.9, alto + 5.0, 0.55, "#ffffff")


def _mejillas(p: _Pincel, alto: float = -43, sep: float = 10.0) -> None:
    for lado in (-1, 1):
        p.ovalo(lado * sep - 2.8, alto - 1.5, lado * sep + 2.8, alto + 1.6, "#f59ca9")


# --- Humanos y héroes -------------------------------------------------------------


def _aura(p: _Pincel, tiempo: float, saltando: bool) -> None:
    """Llamas de energía suaves que suben alrededor del guerrero."""
    escala = 1.22 if saltando else 1.0
    pulso = math.sin(tiempo * 14) * 2.2
    for capa, (tono, borde, rx, ry) in enumerate(
        (("#75dcff", "#2ca2d6", 22, 34), ("#d3f6ff", "", 16, 28))
    ):
        puntos = []
        for k in range(20):
            angulo = math.pi / 2 + k / 20 * math.tau
            seno = math.sin(angulo)
            ondulacion = (1.0 + 0.14 * math.sin(angulo * 5 + tiempo * 16 + capa)) * escala
            subida = max(0.0, -seno) ** 1.4 * (9 + pulso) * (1 - capa * 0.4)
            puntos.append((
                math.cos(angulo) * rx * ondulacion,
                -33 + seno * ry * escala - subida,
            ))
        p.poligono(puntos, tono, borde, suave=True)


def _cintas(p: _Pincel, indice, vaiven, de_frente, contorno) -> None:
    """Cintas que ondean detrás de la cabeza: se ven sobre todo de espaldas."""
    if indice not in (GUERRERO, NINJA) or de_frente:
        return
    tono = "#e44b54" if indice == GUERRERO else "#d8434b"
    for desfase in (0, 4):
        pts = [(8, -55), (19, -50 + desfase), (29 + vaiven, -44 + desfase)]
        p.linea(pts, contorno, 4.6)
        p.linea(pts, tono, 2.8)


def _cabeza_humana(
    p: _Pincel, indice, pelaje, sombra, claro, contorno, tiempo, de_frente
) -> None:
    if indice == ROBOT:
        _cabeza_robot(p, pelaje, sombra, claro, contorno, tiempo, de_frente)
        return
    if indice == NINJA:
        p.ovalo(-16, -63, 16, -32.5, pelaje, contorno, 1.3)
        p.ovalo(-10, -60, 6, -54, "#4b597a")
        p.linea([(-15, -57), (15, -57)], contorno, 4.8)
        p.linea([(-15, -57), (15, -57)], "#d8434b", 3.0)
        if de_frente:
            p.ovalo(-12, -54.5, 12, -43, claro, contorno, 0.9)
            _ojos(p, -52.5)
            for lado in (-1, 1):
                p.linea([(lado * 4, -54.5), (lado * 10, -56.5)], "#0f131c", 1.8)
        else:
            p.linea([(-6, -42), (0, -40), (6, -42)], "#1a2030", 1.8)
        return

    # Orejas discretas para Persona y Guerrero.
    for lado in (-1, 1):
        p.circulo(lado * 15.5, -46.5, 3.5, claro, contorno)

    p.ovalo(-15.5, -62, 15.5, -32.5, claro, contorno, 1.3)
    if indice == GUERRERO:
        _pelo_de_punta(p, de_frente, contorno)
    else:
        _pelo_persona(p, de_frente, contorno)

    if not de_frente:
        return
    _ojos(p, -52.5)
    _mejillas(p, -43, 10.5)
    if indice == GUERRERO:
        for lado in (-1, 1):
            p.linea([(lado * 3.5, -54), (lado * 10, -57)], "#31284a", 2.2)
    else:
        for lado in (-1, 1):
            p.linea([(lado * 4, -55), (lado * 9.5, -56)], "#4a3832", 1.6)
    p.linea([(-3.5, -37), (0, -35.2), (4.5, -37.5)], "#674636", 1.4)
    if indice == 3:
        p.linea([(-1.5, -41.5), (0, -40.5), (1.5, -41.5)], "#d19370", 1.3)
    else:
        p.linea([(0, -43.5), (-1, -41.2), (1, -40.8)], "#c68f6e", 1.4)


def _pelo_persona(p: _Pincel, de_frente: bool, contorno: str) -> None:
    pelo, brillo = "#4f3d36", "#796054"
    if de_frente:
        p.poligono(
            [(-16, -50), (-15, -63), (0, -66), (15, -63), (16, -50),
             (9, -56), (2, -52), (-5, -56)],
            pelo, contorno, suave=True,
        )
        p.linea([(-7, -61), (0, -62.5), (7, -60)], brillo, 2.2)
    else:
        p.ovalo(-16, -65, 16, -34.5, pelo, contorno, 1.2)
        p.linea([(-8, -58), (0, -60), (8, -58)], brillo, 2.2)
        p.linea([(-6, -42), (0, -40), (6, -42)], "#372924", 1.6)


def _pelo_de_punta(p: _Pincel, de_frente: bool, contorno: str) -> None:
    """Pelo plateado-azulado en siete mechones limpios, con cinta roja."""
    tono, sombra = "#e5ecff", "#b3c0e6"
    if not de_frente:
        p.ovalo(-16, -63, 16, -34, tono, contorno, 1.2)
    puntos = []
    mechones = 7
    for k in range(mechones * 2 + 1):
        angulo = math.radians(198 + 144 * k / (mechones * 2))
        alto = 27.5 - 5.5 * abs(k / (mechones * 2) - 0.5) * 2
        radio = 14.5 if k % 2 == 0 else alto
        inclinacion = 3 if k % 2 else 0
        puntos.append(
            (math.cos(angulo) * radio + inclinacion, -53 + math.sin(angulo) * radio)
        )
    p.poligono(puntos, tono, contorno)
    for k in range(1, mechones * 2, 2):
        angulo = math.radians(198 + 144 * k / (mechones * 2))
        p.linea(
            [(math.cos(angulo) * 13, -53 + math.sin(angulo) * 13),
             (math.cos(angulo) * 21 + 2, -53 + math.sin(angulo) * 21)],
            "#ffffff", 1.5,
        )
    if not de_frente:
        # Mechones traseros integrados sin corte horizontal.
        p.poligono(
            [(-15, -44), (-13, -33), (-7, -37), (0, -31), (7, -37), (13, -33), (15, -44)],
            tono, contorno,
        )
        p.ovalo(-14.5, -62, 14.5, -39, tono)
        for lado in (-1, 0, 1):
            p.linea([(lado * 6, -42), (lado * 7.5, -34.5)], sombra, 1.5)
    p.linea([(-15, -55), (15, -55)], contorno, 4.6)
    p.linea([(-15, -55), (15, -55)], "#e44b54", 2.8)


def _cabeza_robot(
    p: _Pincel, pelaje, sombra, claro, contorno, tiempo, de_frente
) -> None:
    # Chasis octagonal suave con brillo en el borde superior.
    p.poligono(
        [(-13, -64), (13, -64), (17, -60), (17, -36), (13, -32), (-13, -32),
         (-17, -36), (-17, -60)],
        pelaje, contorno,
    )
    p.linea([(-11, -61), (11, -61)], claro, 2.0)
    for lado in (-1, 1):
        p.circulo(lado * 18, -48, 3.6, sombra, contorno)
    p.linea([(0, -64), (0, -72)], contorno, 2.8)
    encendida = math.sin(tiempo * 6) > 0
    luz = "#ff5f6d" if encendida else "#7dff9a"
    p.circulo(0, -74, 4.2, "#dff9ff" if not encendida else "#ffd6dc")
    p.circulo(0, -74, 2.8, luz, contorno)
    if de_frente:
        p.poligono([(-12.5, -56), (12.5, -56), (12.5, -43.5), (-12.5, -43.5)], "#192232", contorno)
        p.linea([(-10, -54), (-5, -45.5)], "#334766", 1.8)
        for lado in (-1, 1):
            p.circulo(lado * 5.8, -49.5, 3.2, "#4fefff")
            p.circulo(lado * 5.8 - 0.9, -50.8, 1.0, "#ffffff")
        for rejilla in (-4, 0, 4):
            p.linea([(rejilla, -40), (rejilla, -36)], contorno, 1.5)
    else:
        p.poligono([(-9.5, -58), (9.5, -58), (9.5, -40), (-9.5, -40)], claro, contorno)
        p.circulo(0, -49, 2.5, luz, contorno)
        for tornillo in (-6.5, 6.5):
            p.circulo(tornillo, -55, 1.2, contorno)
