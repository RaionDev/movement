"""Sendero en perspectiva y animaciones; las colisiones pertenecen al dominio."""

from __future__ import annotations

import math
import tkinter as tk
from pathlib import Path

from ..dominio.servicios.carrera import PUNTOS_MONEDA, Carrera, nivel_racha
from ..dominio.valores import Accion
from .brazos_camara import Brazos, suavizar_brazo
from .entorno_natural import dibujar_entorno, mezclar_color
from .lugares_carrera import dibujar_meta
from .obstaculos_carrera import asignar_aspectos, dibujar_obstaculo
from .personajes_carrera import dibujar_avatar, pose_celebracion
from .perspectiva import Perspectiva, bioma, paso_fondo
from .pintor_entorno import PintorEntorno, paleta
from .temas_carrera import NOMBRES_TRAMOS

FRENADA = 0.9
"""Segundos que el corredor sigue avanzando tras cruzar la meta mientras frena."""

GIRO_LLEGADA = 1.0
"""Lo que tarda en darse la vuelta hacia la cámara antes de celebrar."""

DURACION_LLEGADA = FRENADA + GIRO_LLEGADA + 1.6
"""Desde que acaba el tiempo hasta que aparece el podio."""

ALTURA_BLOQUE = 1.5
"""Lo que se esquiva es alto: por encima de la cintura del corredor.

Con la altura de una valla, un barril parecía algo que se podía saltar, y saltar
no sirve: solo vale cambiar de carril.
"""

ANCHO_BLOQUE = 0.095
"""Media anchura del obstáculo de carril, en fracción de la pista: ocupa su carril."""

ALTURA_VIGA = 1.6
"""Las vigas de agacharse van a la altura de la cabeza del corredor.

Con la altura de un obstáculo bajo, la viga quedaba a la altura del pecho y
parecía algo que se podía saltar. Lo que cuelga de ella (hojas, cartel,
banderines) queda algo más abajo y deja claro que hay que agacharse.
"""

_CONFETI = ("#ff6b6b", "#ffd36b", "#50edbe", "#8ba6ff", "#ff9bd2", "#fff6dc")
_PIEZAS_CONFETI = 14
_DURACION_FIESTA = 1.3


def recorrido_frenado(segundos: float) -> float:
    """Tiempo de carrera que aún se recorre al frenar, `segundos` después de la meta."""
    constante = FRENADA * 0.5
    return constante * (1 - math.exp(-segundos / constante))


def _hex(color) -> str:
    return "#" + "".join(f"{round(c):02x}" for c in color)


class EscenarioCarrera:
    def __init__(self, lienzo, pintor: PintorEntorno) -> None:
        self._lienzo = lienzo
        self._pintor = pintor
        self._brazos = {}
        self._posiciones: dict[int, float] = {}
        self._marcadores: dict[int, tuple[int, int]] = {}
        self._avisos: dict[int, tuple[str, str, float]] = {}
        self._fiestas: dict[int, float] = {}
        self._destellos: dict[int, float] = {}
        self._monedas: dict[int, int] = {}
        self._aspectos: tuple[tuple, dict] = ((), {})
        self._caminos: dict[int, str] = {}
        recursos = Path(__file__).with_name("recursos")
        self._estrella = tk.PhotoImage(master=lienzo, file=str(recursos / "estrella.png"))
        self._estrella = self._estrella.subsample(16)
        self._humo = tk.PhotoImage(master=lienzo, file=str(recursos / "humo.png"))
        self._humo = self._humo.subsample(12)

    def reiniciar(self) -> None:
        """Nueva tanda: nadie arrastra posiciones, avisos ni fiestas de la anterior."""
        self._brazos.clear()
        self._posiciones.clear()
        self._marcadores.clear()
        self._avisos.clear()
        self._fiestas.clear()
        self._destellos.clear()
        self._monedas.clear()

    def dibujar(
        self,
        x: float,
        ancho: float,
        arriba: float,
        abajo: float,
        carrera: Carrera,
        indice: int,
        color: str,
        paso: float,
        avatar: int | None = None,
        presentacion: float = 3.0,
        llegada: float = 0.0,
        brazos: Brazos | None = None,
    ) -> None:
        """`llegada`: segundos desde que acabó el tiempo; 0 mientras se corre."""
        lienzo = self._lienzo
        # Tras la meta el reloj de la carrera se para, pero el paisaje sigue
        # pasando un momento mientras el corredor frena.
        tiempo = carrera.tiempo + recorrido_frenado(llegada)
        # Los avisos siguen su propio reloj, que no frena: si no, el último «−20»
        # se quedaría congelado sobre el corredor durante toda la celebración.
        reloj = carrera.tiempo + llegada
        corredor = carrera.corredores[indice]
        self._registrar_marcador(indice, corredor, reloj)
        golpe = max(0.0, corredor.golpe_hasta - tiempo) / 0.4
        # Un temblor breve de toda la pista hace que el choque se sienta.
        temblor = math.sin(tiempo * 70) * 5 * golpe if paso else 0.0
        vista = Perspectiva(x + temblor, ancho, arriba, abajo)
        lienzo.grupo(f"fondo-{indice}")
        dibujar_entorno(lienzo, self._pintor, vista, tiempo, carrera.duracion, indice)
        dibujar_meta(lienzo, vista, tiempo, carrera.duracion, indice)
        self._dibujar_monedas(vista, carrera, indice, tiempo)
        for numero, obstaculo in enumerate(reversed(carrera.visibles(indice))):
            aspecto = self._aspecto(carrera, obstaculo)
            lienzo.grupo(f"obstaculo-{indice}-{numero}-{aspecto}")
            avance = 1 - (obstaculo.llegada - tiempo) / carrera.ANTICIPACION
            z = avance**1.65
            transversal = obstaculo.ocupa_todos_los_carriles
            cx, y = vista.punto(0 if transversal else (obstaculo.carril - 1) * 0.5, z)
            escala = 0.14 + 0.86 * z
            # Lo que se esquiva cambia algo de tamaño: no todos los barriles son iguales.
            talla = 1.0 if transversal else 0.88 + 0.24 * (obstaculo.llegada * 3.7 % 1)
            mitad = ancho * (0.34 if transversal else ANCHO_BLOQUE) * escala * talla
            alzado = {"arco": ALTURA_VIGA, "bloque": ALTURA_BLOQUE}.get(obstaculo.tipo, 1)
            altura = 44 * escala * talla * alzado
            dibujar_obstaculo(lienzo, aspecto, cx, y, mitad, altura, escala, tiempo)
            if avance > 0.3:
                rotulo = {"bloque": "ESQUIVA", "valla": "SALTA", "arco": "AGÁCHATE"}
                color_rotulo = {
                    "bloque": "#ffe6a7", "valla": "#b7f7c9", "arco": "#b8e4ff"
                }[obstaculo.tipo]
                for dx, tono in ((1.5, "#1b1320"), (0, color_rotulo)):
                    lienzo.create_text(
                        cx + dx,
                        y - altura - 16 + dx,
                        text=rotulo[obstaculo.tipo],
                        fill=tono,
                        font=("Segoe UI", 10, "bold"),
                    )
        lienzo.grupo(f"personaje-{indice}")
        destino, suelo = vista.punto((corredor.carril - 1) * 0.5, 1)
        previo = self._posiciones.get(indice, destino)
        # El choque se decide con el carril al instante; esto es solo el dibujo.
        # Más lento (constante 18) tardaba 0,13 s en llegar y parecía que el
        # corredor respondía tarde al esquivar.
        cx = previo + (destino - previo) * (1 - math.exp(-30 * paso))
        self._posiciones[indice] = cx
        saltando = corredor.gesto is Accion.SALTAR
        agachado = corredor.gesto is Accion.AGACHARSE
        fase = max(0, min(1, 1 - (corredor.fin_gesto - carrera.tiempo) / carrera.DURACION_GESTO))
        salto = math.sin(fase * math.pi) * 65 if saltando else 0
        balanceo = math.sin(tiempo * 17) if presentacion >= 3 else 0
        figura = indice if avatar is None else avatar
        celebrar = max(0.0, llegada - FRENADA)
        ganador = indice + 1 in carrera.ganadores
        fiesta = celebrar - GIRO_LLEGADA
        # Cada personaje celebra a su manera, una vez se ha girado hacia la cámara.
        pose = pose_celebracion(figura, fiesta, ganador) if fiesta > 0 else None
        if celebrar:
            balanceo, agachado = 0, False
            salto = pose.elevacion if pose else 0
            saltando = pose.en_el_aire if pose else False
            if pose:
                cx += pose.desplazamiento
        y = suelo - salto - (0 if agachado else abs(balanceo) * 3)
        # La sombra se encoge al saltar: es lo que da la sensación de altura.
        sombra = self._pintor.sombra(round(46 * (1 - min(salto, 65) / 65 * 0.45)))
        lienzo.create_image(cx, suelo + 2, image=sombra)
        lienzo.grupo(f"polvo-{indice}")
        if tiempo > 0 and not saltando and llegada < FRENADA * 0.6:
            for particula in range(3):
                edad = (tiempo * 3 + particula / 3) % 1
                lienzo.create_image(cx - 24 + particula * 20, suelo - edad * 23, image=self._humo)
        corriendo = presentacion >= 3 and not celebrar and not carrera.pausada
        nivel = nivel_racha(corredor.racha) if corriendo else 0
        camino = self._camino(tiempo, carrera.duracion)
        self._dibujar_racha(indice, nivel, cx, y, suelo, color, camino, tiempo, saltando)
        lienzo.grupo(f"cuerpo-{indice}")
        estilo = ""
        if celebrar:
            # La presentación al revés: de espaldas, se gira hacia la cámara.
            vuelta = min(1.0, celebrar / GIRO_LLEGADA)
            animacion, de_frente, saludar = celebrar, vuelta > 0.5, False
            giro = max(0.12, abs(math.cos(vuelta * math.pi)))
            if pose:
                estilo, de_frente, giro = pose.estilo, pose.de_frente, pose.giro
                saludar = estilo in ("saludo", "saltitos")
        else:
            vuelta = max(0.0, min(1.0, (presentacion - 1.6) / 1.2))
            animacion = presentacion if presentacion < 3 else tiempo
            de_frente, saludar = presentacion < 2.2, presentacion < 1.6
            giro = max(0.12, abs(math.cos(vuelta * math.pi)))
        brazos_visuales = None
        if (not celebrar and presentacion >= 3
                and (brazos is not None or (indice, -1) in self._brazos)):
            actuales = []
            for numero, lado in enumerate((-1, 1)):
                balanceo = (5 if saltando else math.sin(tiempo * 17) * 5) * lado
                reposo = (lado * 12, -19, lado * 15, -12 + balanceo)
                if agachado:
                    reposo = (lado * 15, -17, lado * 14, -10)
                if figura == 17:
                    batido = math.sin(math.sin(tiempo * 9) * 5 * 3.1) * 7
                    reposo = (lado * 20, -33, lado * 33, -36 - batido)
                destino = brazos[numero] if brazos and brazos[numero] is not None else reposo
                clave = (indice, lado)
                actual = suavizar_brazo(self._brazos.get(clave, reposo), destino, paso)
                self._brazos[clave] = actual
                actuales.append(actual)
            brazos_visuales = tuple(actuales)
        dibujar_avatar(
            lienzo,
            figura,
            cx,
            y,
            animacion,
            agachado,
            saltando,
            color,
            de_frente=de_frente,
            saludar=saludar,
            giro=giro,
            tamano=1.2,
            celebracion=estilo,
            brazos=brazos_visuales,
        )
        lienzo.grupo(f"confeti-{indice}")
        if celebrar > GIRO_LLEGADA and ganador:
            self._dibujar_confeti(cx, suelo - 70, (celebrar - GIRO_LLEGADA) % 1.4, indice)
        elif 0 <= reloj - self._fiestas.get(indice, -9.0) < _DURACION_FIESTA:
            self._dibujar_confeti(cx, y - 50, reloj - self._fiestas[indice], indice)
        lienzo.grupo(f"destello-{indice}")
        edad_destello = reloj - self._destellos.get(indice, -9.0)
        if 0 <= edad_destello < 0.35:
            self._dibujar_destello(cx, y - 40, edad_destello)
        lienzo.grupo(f"golpe-{indice}")
        if corredor.golpe_hasta > tiempo:
            for numero in range(5):
                angulo = numero * math.tau / 5 + tiempo * 8
                lienzo.create_image(
                    cx + math.cos(angulo) * 32,
                    y - 60 + math.sin(angulo) * 20,
                    image=self._estrella,
                )
        self._dibujar_aviso(indice, cx, y, reloj)
        self._dibujar_rotulos(vista, indice, carrera.tiempo / carrera.duracion, carrera)

    def _aspecto(self, carrera: Carrera, obstaculo) -> str:
        # Se reparten una vez por carrera y por pista: cada corredor tiene su
        # recorrido, y los turnos de dibujos deben ir por el suyo para que no le
        # salga el mismo dos veces seguidas.
        if self._aspectos[0] is not carrera.obstaculos:
            reparto = {}
            for jugador in {o.jugador for o in carrera.obstaculos}:
                propios = [o for o in carrera.obstaculos if o.jugador == jugador]
                dibujos = asignar_aspectos(propios, carrera.duracion)
                reparto.update(zip(propios, dibujos, strict=True))
            self._aspectos = carrera.obstaculos, reparto
        return self._aspectos[1][obstaculo]

    def _dibujar_monedas(self, vista: Perspectiva, carrera: Carrera, indice: int, tiempo):
        """Monedas doradas que giran sobre su carril, flotando un poco sobre el suelo.

        Se dibujan antes que los obstáculos: siempre están entre dos, así que
        cualquier obstáculo que se les cruce en pantalla está más cerca.
        """
        lienzo = self._lienzo
        for numero, moneda in enumerate(reversed(carrera.monedas_visibles(indice))):
            lienzo.grupo(f"moneda-{indice}-{numero}")
            avance = 1 - (moneda.llegada - tiempo) / carrera.ANTICIPACION
            z = max(0.0, avance) ** 1.65
            cx, suelo = vista.punto((moneda.carril - 1) * 0.5, z)
            escala = 0.14 + 0.86 * z
            radio = 14 * escala
            alto = suelo - (22 + 4 * math.sin(tiempo * 4 + moneda.llegada)) * escala
            # Al girar se ve de canto: la anchura sigue al coseno del giro.
            giro = max(0.18, abs(math.cos(tiempo * 5 + moneda.llegada * 3)))
            lienzo.create_oval(
                cx - radio * 0.9, suelo - 3 * escala, cx + radio * 0.9, suelo + 3 * escala,
                fill="#3b2930", outline="",
            )
            # Canto en relieve cuando la moneda está de lado.
            canto = (1.0 - giro) * 2.5 * escala
            lienzo.create_oval(
                cx - radio * giro - canto, alto - radio,
                cx + radio * giro + canto, alto + radio,
                fill="#b87e14", outline="#6e480a", width=max(1, round(2 * escala)),
            )
            lienzo.create_oval(
                cx - radio * giro, alto - radio, cx + radio * giro, alto + radio,
                fill="#f5bc32", outline="#8c5d10", width=max(1, round(2 * escala)),
            )
            lienzo.create_oval(
                cx - radio * giro * 0.62, alto - radio * 0.62, cx + radio * giro * 0.62,
                alto + radio * 0.62, fill="#ffe066", outline="",
            )
            lienzo.create_line(
                cx - radio * giro * 0.25, alto - radio * 0.35, cx - radio * giro * 0.25,
                alto + radio * 0.35, fill="#fff6c4", width=max(1, round(2 * escala)),
            )

    def _dibujar_destello(self, cx: float, y: float, edad: float) -> None:
        """Chispas doradas que salen del corredor al coger una moneda."""
        for numero in range(8):
            angulo = numero * math.tau / 8
            cerca, lejos = 22 + edad * 70, 30 + edad * 90
            self._lienzo.create_line(
                cx + math.cos(angulo) * cerca, y + math.sin(angulo) * cerca * 0.7,
                cx + math.cos(angulo) * lejos, y + math.sin(angulo) * lejos * 0.7,
                fill="#ffd95a" if numero % 2 else "#fff3b8", width=3,
            )

    def _registrar_marcador(self, indice: int, corredor, tiempo: float) -> None:
        aciertos, choques = self._marcadores.get(indice, (corredor.aciertos, corredor.choques))
        if corredor.choques > choques:
            self._avisos[indice] = ("−20", "#ff7b7b", tiempo)
        elif corredor.aciertos > aciertos:
            self._avisos[indice] = ("+10", "#9dff9a", tiempo)
            # Cada decena seguida se celebra: confeti y el aviso en dorado.
            if corredor.racha >= 10 and corredor.racha // 10 > (corredor.racha - 1) // 10:
                self._avisos[indice] = (f"¡RACHA ×{corredor.racha}!", "#ffd36b", tiempo)
                self._fiestas[indice] = tiempo
        self._marcadores[indice] = corredor.aciertos, corredor.choques
        monedas = self._monedas.get(indice, corredor.monedas)
        if corredor.monedas > monedas:
            self._destellos[indice] = tiempo
            # Un choque o un acierto en el mismo instante tiene prioridad en el aviso.
            if self._avisos.get(indice, ("", "", -9.0))[2] != tiempo:
                self._avisos[indice] = (f"+{PUNTOS_MONEDA}", "#ffd95a", tiempo)
        self._monedas[indice] = corredor.monedas

    def _camino(self, tiempo: float, duracion: float) -> str:
        paso = paso_fondo(min(1.0, tiempo / duracion))
        if paso not in self._caminos:
            self._caminos[paso] = _hex(paleta(paso)["camino_cerca"])
        return self._caminos[paso]

    def _dibujar_racha(
        self,
        indice: int,
        nivel: int,
        cx: float,
        y: float,
        suelo: float,
        color: str,
        camino: str,
        tiempo: float,
        saltando: bool,
    ) -> None:
        """Pisadas que brillan desde el nivel 1 de racha y estela desde el 2.

        Siempre las mismas figuras, sin relleno si no tocan: la racha sube y se
        corta a menudo, y el lienzo reordenaría todo en cada cambio.
        """
        lienzo = self._lienzo
        lienzo.grupo(f"racha-{indice}")
        brillo = mezclar_color(color, "#ffffff", 0.5)
        # Estela: trazos del color del jugador que se quedan atrás a los lados.
        for numero in range(6):
            lado = -1 if numero % 2 else 1
            edad = (tiempo * 2.6 + numero / 6) % 1
            x = cx + lado * (24 + (numero // 2) * 7)
            arriba = y - 66 + (numero // 2) * 14 + edad * 34
            tono = mezclar_color(brillo, camino, edad) if nivel >= 2 else ""
            lienzo.create_line(x, arriba, x, arriba + 10 + edad * 16, fill=tono, width=3)
        # Pisadas: cada pie se enciende al apoyarse y se apaga al levantarse.
        paso = math.sin(tiempo * 17)
        for lado in (-1, 1):
            apoyo = max(0.0, paso * lado) if nivel >= 1 and not saltando else 0.0
            for escala, mezcla in ((1.8, 0.65), (1.0, 0.0)):
                tono = mezclar_color(camino, brillo, apoyo * (1 - mezcla)) if apoyo else ""
                ancho, alto = 9 * escala, 3.5 * escala
                x = cx + lado * 9
                lienzo.create_oval(
                    x - ancho, suelo - alto, x + ancho, suelo + alto, fill=tono, outline=""
                )

    def _dibujar_confeti(self, cx: float, cy: float, edad: float, indice: int) -> None:
        """Estallido de papelitos que salen hacia fuera y caen."""
        for numero in range(_PIEZAS_CONFETI):
            angulo = numero * math.tau / _PIEZAS_CONFETI + indice
            fuerza = 70 + (numero * 37 % 30)
            x = cx + math.cos(angulo) * fuerza * edad
            y = cy - math.sin(angulo) * fuerza * edad * 0.8 + 90 * edad * edad
            giro = edad * 9 + numero
            dx, dy = math.cos(giro) * 4, math.sin(giro) * 2 + 2
            self._lienzo.create_polygon(
                x - dx, y - dy, x + dx, y - dy, x + dx * 0.6, y + dy, x - dx * 0.6, y + dy,
                fill=_CONFETI[numero % len(_CONFETI)], outline="",
            )

    def _dibujar_aviso(self, indice: int, cx: float, y: float, tiempo: float) -> None:
        # Siempre el mismo número de textos (vacíos si no hay aviso): que el
        # lienzo no tenga que reordenar todas las figuras al aparecer uno.
        self._lienzo.grupo(f"aviso-{indice}")
        texto, tono, inicio = self._avisos.get(indice, ("", "#ffffff", -9.0))
        edad = tiempo - inicio
        if not 0 <= edad < 0.9:
            texto = ""
        alto = y - 92 - edad * 40
        tamano = 18 if edad < 0.12 else 15
        for dx, relleno in ((2, "#1b1320"), (0, tono)):
            self._lienzo.create_text(
                cx + dx, alto + dx, text=texto, fill=relleno, font=("Segoe UI", tamano, "bold")
            )

    def _dibujar_rotulos(
        self, vista: Perspectiva, indice: int, progreso: float, carrera: Carrera
    ) -> None:
        lienzo = self._lienzo
        lienzo.grupo(f"rotulos-{indice}")
        nombre = NOMBRES_TRAMOS[self._pintor.tema][bioma(progreso)].upper()
        racha = carrera.corredores[indice].racha
        for dx, tono in ((1, "#1b1320"), (0, "#fff6dc")):
            lienzo.create_text(
                vista.x + 14 + dx, vista.arriba + 14 + dx, text=nombre, anchor="w",
                fill=tono, font=("Segoe UI", 9, "bold"),
            )
            lienzo.create_text(
                vista.x + vista.ancho - 14 + dx, vista.arriba + 14 + dx,
                text=f"RACHA ×{racha}" if racha >= 3 else "", anchor="e",
                fill=tono if dx else "#ffd36b", font=("Segoe UI", 10, "bold"),
            )
        # Insignia de primer puesto en el centro de la cabecera; los empates se dicen.
        lideres = carrera.lideres
        insignia = ""
        if indice in lideres:
            insignia = "★ 1º" if len(lideres) == 1 else "★ 1º EMPATE"
            # Empatados a puntos: se dice que va delante por la racha.
            if carrera.lider_por_racha:
                insignia = "★ 1º POR RACHA"
        media = 26 if len(lideres) == 1 else 46
        if insignia.endswith("RACHA"):
            media = 58
        # Segunda fila: en la primera no cabe junto al ambiente y la racha.
        centro, alto = vista.centro, vista.arriba + 40
        lienzo.create_rectangle(
            centro - media, alto - 10, centro + media, alto + 10,
            fill="#ffd36b" if insignia else "", outline="#7a5418" if insignia else "",
        )
        lienzo.create_text(
            centro, alto, text=insignia, fill="#3a2410", font=("Segoe UI", 9, "bold")
        )
