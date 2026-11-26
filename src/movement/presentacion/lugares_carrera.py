"""Lugares que dan identidad a cada tramo y la meta: se ven una sola vez por carrera.

Un puente sobre un arroyo en el bosque, un molino al entrar al campo, una
avenida de farolillos al atardecer y el arco de meta. Son decorado: nada de esto
participa en las colisiones, que son cosa del dominio.

Cada lugar llega en un momento fijo de la carrera (fracción de su duración). El
puente y la meta están en el suelo del camino y se acercan al ritmo de los
obstáculos; el molino y los farolillos están en la hierba y van al de los
árboles, que tardan más en cruzar.
"""

from __future__ import annotations

import math

from .perspectiva import DESBORDE_SUELO, Perspectiva

ANTICIPACION_SUELO = 3.0
"""Igual que `Carrera.ANTICIPACION`: el puente avanza como un obstáculo."""

VELOCIDAD_HIERBA = 0.1
"""Igual que los árboles (`entorno_natural`): 10 s desde el horizonte."""

PUENTE = 0.2
MOLINO = 0.62
"""Ya en el campo: asoma por el horizonte 10 s antes, cuando el bosque ha quedado atrás."""
FAROLILLOS = (0.74, 0.93)
"""Inicio y fin de la avenida de farolillos."""

_FAROLES = 8
_BORDE_SENDERO = 0.86
_MEDIO_PUENTE = 0.32
"""Segundos que tarda en pasar bajo los pies la mitad del puente."""

_AGUA = ("#3f8fa8", "#7cc6d6", "#2b6f86")
_MADERA = ("#8a5a36", "#6a4228", "#b07a4a")
_BANDERINES = ("#ff6b6b", "#ffd36b", "#50edbe", "#8ba6ff", "#ff9bd2")


def profundidad_suelo(llegada: float, tiempo: float) -> float:
    """z de algo que está en el camino y pasa bajo el corredor en `llegada`."""
    avance = 1 - (llegada - tiempo) / ANTICIPACION_SUELO
    return math.copysign(abs(avance) ** 1.65, avance)


def profundidad_hierba(llegada: float, tiempo: float) -> float | None:
    """z de algo plantado en la hierba; `None` si aún no asoma o ya pasó."""
    fase = 1 - (llegada - tiempo) * VELOCIDAD_HIERBA
    return fase**1.6 if 0 <= fase < 1 else None


def llegadas_farolillos(duracion: float) -> tuple[float, ...]:
    inicio, fin = (f * duracion for f in FAROLILLOS)
    return tuple(inicio + (fin - inicio) * i / (_FAROLES - 1) for i in range(_FAROLES))


def dibujar_puente(
    lienzo, vista: Perspectiva, tiempo: float, duracion: float, indice: int
) -> None:
    """Arroyo de lado a lado de la pista y tablones sobre el camino."""
    llegada = PUENTE * duracion
    tope = 1 + DESBORDE_SUELO / vista.alto
    lejos = profundidad_suelo(llegada + _MEDIO_PUENTE, tiempo)
    cerca = profundidad_suelo(llegada - _MEDIO_PUENTE, tiempo)
    if lejos <= 0 or cerca >= tope + 0.4:
        return
    lejos, cerca = max(0.0, min(tope, lejos)), max(0.0, min(tope, cerca))
    if cerca - lejos < 0.002:
        return
    lienzo.grupo(f"puente-{indice}")
    izquierda, derecha = vista.x, vista.x + vista.ancho
    y_lejos, y_cerca = vista.punto(0, lejos)[1], vista.punto(0, cerca)[1]
    # El agua asoma un poco por fuera de los tablones: así se lee como arroyo.
    lienzo.create_rectangle(izquierda, y_lejos, derecha, y_cerca, fill=_AGUA[0], outline="")
    for numero in range(3):
        onda = (tiempo * 0.6 + numero / 3) % 1
        y = y_lejos + (y_cerca - y_lejos) * (0.2 + 0.6 * onda)
        lienzo.create_line(
            izquierda + 4, y, derecha - 4, y, fill=_AGUA[1], width=1, dash=(6, 10),
            dashoffset=-int(tiempo * 30) + numero * 5,
        )
    lienzo.create_line(izquierda, y_cerca, derecha, y_cerca, fill=_AGUA[2], width=2)
    # Tablero: algo más ancho que el camino, para que asome por los lados.
    ancho = 0.95
    lienzo.create_polygon(
        *vista.punto(-ancho, lejos), *vista.punto(ancho, lejos),
        *vista.punto(ancho, cerca), *vista.punto(-ancho, cerca),
        fill=_MADERA[0], outline=_MADERA[1],
    )
    for numero in range(1, 7):
        z = lejos + (cerca - lejos) * numero / 7
        lienzo.create_line(
            *vista.punto(-ancho, z), *vista.punto(ancho, z), fill=_MADERA[1], width=1
        )
    # Barandillas: un poste en cada esquina y el pasamanos entre ellos.
    for lado in (-1, 1):
        postes = []
        for z in (lejos, cerca):
            x, y = vista.punto(lado * ancho, z)
            alto = 8 + 26 * z
            grosor = 1 + 3 * z
            lienzo.create_rectangle(
                x - grosor, y - alto, x + grosor, y, fill=_MADERA[1], outline=""
            )
            postes.append((x, y - alto))
        lienzo.create_line(*postes[0], *postes[1], fill=_MADERA[2], width=1 + 2 * cerca)


def dibujar_molino(
    lienzo, vista: Perspectiva, tiempo: float, duracion: float, indice: int
) -> None:
    """Molino de aspas a la izquierda del camino al entrar al campo."""
    z = profundidad_hierba(MOLINO * duracion, tiempo)
    if z is None:
        return
    escala = 0.12 + 0.88 * z
    alto = 120 * escala
    radio_aspa = 52 * escala
    borde = abs(vista.punto(_BORDE_SENDERO, z)[0] - vista.centro)
    cx = vista.centro - (borde + radio_aspa + 6)
    if cx - radio_aspa < vista.x:
        return
    suelo = vista.horizonte + z * vista.alto
    base, techo = 20 * escala, 12 * escala
    lienzo.grupo(f"molino-{indice}")
    lienzo.create_oval(
        cx - base * 1.4, suelo - 4 * escala, cx + base * 1.4, suelo + 4 * escala,
        fill="#3e6a2c", outline="",
    )
    lienzo.create_polygon(
        cx - base, suelo, cx + base, suelo, cx + techo, suelo - alto, cx - techo, suelo - alto,
        fill="#efe6d2", outline="",
    )
    # Cara en sombra: el sol del campo viene de la derecha.
    lienzo.create_polygon(
        cx - base, suelo, cx - base * 0.35, suelo, cx - techo * 0.35, suelo - alto,
        cx - techo, suelo - alto, fill="#cdbfa3", outline="",
    )
    lienzo.create_rectangle(
        cx - 5 * escala, suelo - 18 * escala, cx + 5 * escala, suelo,
        fill="#6a4228", outline="",
    )
    lienzo.create_oval(
        cx - 4 * escala, suelo - alto * 0.62, cx + 4 * escala, suelo - alto * 0.62 + 8 * escala,
        fill="#5b4a3c", outline="",
    )
    lienzo.create_polygon(
        cx - techo * 1.5, suelo - alto, cx + techo * 1.5, suelo - alto,
        cx, suelo - alto - 22 * escala, fill="#a8483a", outline="",
    )
    eje = cx, suelo - alto - 4 * escala
    giro = tiempo * 1.4
    for numero in range(4):
        angulo = giro + numero * math.pi / 2
        dx, dy = math.cos(angulo), math.sin(angulo)
        # Vela: un trapecio a un lado del brazo, de un tercio a la punta.
        nx, ny = -dy, dx
        cerca, lejos, ancho = radio_aspa * 0.25, radio_aspa, radio_aspa * 0.22
        lienzo.create_polygon(
            eje[0] + dx * cerca, eje[1] + dy * cerca,
            eje[0] + dx * lejos, eje[1] + dy * lejos,
            eje[0] + dx * lejos + nx * ancho, eje[1] + dy * lejos + ny * ancho,
            eje[0] + dx * cerca + nx * ancho * 0.7, eje[1] + dy * cerca + ny * ancho * 0.7,
            fill="#f6efe0", outline="#6a4228",
        )
        lienzo.create_line(
            *eje, eje[0] + dx * lejos, eje[1] + dy * lejos, fill="#6a4228",
            width=max(1, round(3 * escala)),
        )
    lienzo.create_oval(
        eje[0] - 4 * escala, eje[1] - 4 * escala, eje[0] + 4 * escala, eje[1] + 4 * escala,
        fill="#4a3426", outline="",
    )


def dibujar_farolillos(
    lienzo, vista: Perspectiva, tiempo: float, duracion: float, indice: int
) -> None:
    """Avenida de postes con farolillos a ambos lados del camino."""
    lienzo.grupo(f"farolillos-{indice}")
    for numero, llegada in enumerate(llegadas_farolillos(duracion)):
        z = profundidad_hierba(llegada, tiempo)
        if z is None:
            continue
        escala = 0.12 + 0.88 * z
        suelo = vista.horizonte + z * vista.alto
        for lado in (-1, 1):
            x = vista.punto(lado * 0.97, z)[0]
            if not vista.x + 6 * escala < x < vista.x + vista.ancho - 6 * escala:
                continue
            alto = 70 * escala
            lienzo.create_line(x, suelo, x, suelo - alto, fill="#2a1e26", width=max(1, 3 * escala))
            gancho = x - lado * 10 * escala
            lienzo.create_line(
                x, suelo - alto, gancho, suelo - alto, fill="#2a1e26", width=max(1, 2 * escala)
            )
            # Parpadeo suave y distinto en cada farol, como una llama.
            llama = 0.85 + 0.15 * math.sin(tiempo * 9 + numero * 2.3 + lado)
            radio = 7 * escala * llama
            # Cuelga del gancho y se mece: un péndulo corto, cada uno a su ritmo.
            angulo = math.sin(tiempo * 2.3 + numero * 1.1 + lado) * 0.25
            farol = gancho + math.sin(angulo) * 9 * escala
            centro = suelo - alto + math.cos(angulo) * 9 * escala
            lienzo.create_oval(
                farol - radio * 1.9, centro - radio * 1.9, farol + radio * 1.9,
                centro + radio * 1.9, fill="#8a4a52", outline="",
            )
            lienzo.create_oval(
                farol - radio, centro - radio * 1.2, farol + radio, centro + radio * 1.2,
                fill=_BANDERINES[(numero + (lado > 0)) % 2] if numero % 3 else "#ffb35c",
                outline="#5a2a2a",
            )


def dibujar_meta(
    lienzo, vista: Perspectiva, tiempo: float, duracion: float, indice: int
) -> None:
    """Arco de meta con banderines; desaparece en cuanto el corredor lo cruza."""
    z = profundidad_suelo(duracion, tiempo)
    if not 0 < z <= 1.04:
        return
    escala = 0.14 + 0.86 * z
    lienzo.grupo(f"meta-{indice}")
    # Bien por encima de la cabeza: que no se confunda con una viga que esquivar.
    alto = 150 * escala
    franja = 24 * escala
    izquierda, suelo = vista.punto(-0.98, z)
    derecha = vista.punto(0.98, z)[0]
    grosor = max(1.5, 5 * escala)
    for x in (izquierda, derecha):
        lienzo.create_rectangle(
            x - grosor, suelo - alto, x + grosor, suelo, fill="#e9edf5", outline="#5b6578"
        )
    arriba = suelo - alto
    lienzo.create_rectangle(
        izquierda, arriba, derecha, arriba + franja, fill="#fff6dc", outline="#2a1b20"
    )
    # Cuadros de bandera a cuadros en los extremos del cartel.
    lado_cuadro = franja / 2
    for extremo, sentido in ((izquierda, 1), (derecha, -1)):
        for columna in range(3):
            for fila in range(2):
                if (columna + fila) % 2:
                    continue
                x = extremo + sentido * columna * lado_cuadro
                lienzo.create_rectangle(
                    x, arriba + fila * lado_cuadro, x + sentido * lado_cuadro,
                    arriba + (fila + 1) * lado_cuadro, fill="#1b1320", outline="",
                )
    lienzo.create_text(
        (izquierda + derecha) / 2, arriba + franja / 2, text="META", fill="#c0392b",
        font=("Segoe UI", max(6, round(15 * escala)), "bold"),
    )
    # Guirnalda de banderines colgando bajo el cartel, mecida por el viento.
    cuerda = arriba + franja
    piezas = 9
    paso = (derecha - izquierda) / piezas
    vaiven = math.sin(tiempo * 5) * 2 * escala
    for numero in range(piezas):
        x = izquierda + paso * numero
        comba = math.sin((numero + 0.5) / piezas * math.pi) * 8 * escala
        lienzo.create_polygon(
            x + paso * 0.1, cuerda + comba * 0.8,
            x + paso * 0.9, cuerda + comba * 0.8,
            x + paso / 2 + vaiven, cuerda + comba + 14 * escala,
            fill=_BANDERINES[numero % len(_BANDERINES)], outline="",
        )
