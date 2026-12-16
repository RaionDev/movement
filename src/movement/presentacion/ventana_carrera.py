"""Runner dibujado con Tk: teclado local o cámara, sin enviar teclas globales."""

from __future__ import annotations

import math
import tkinter as tk
from collections.abc import Callable
from time import perf_counter
from tkinter import font as tkfont
from tkinter import ttk

from PIL import ImageTk

from ..aplicacion.casos_uso.guardar_jugadores import GuardarJugadores
from ..aplicacion.casos_uso.seguir_jugadores import InstantaneaJugadores, SeguirJugadores
from ..dominio.servicios.carrera import AnunciadorLider, Carrera
from ..dominio.servicios.torneo import Participante, Torneo
from ..dominio.valores import Accion
from ..entorno import archivo_registro_carrera
from .brazos_camara import leer_brazos
from .entorno_natural import radio_arbol, tamano_fondo
from .escenario_carrera import DURACION_LLEGADA, EscenarioCarrera
from .lienzo_reciclado import LienzoReciclado
from .personajes_carrera import (
    NOMBRES_AVATARES,
    dibujar_avatar,
    dibujar_retrato,
    pose_celebracion,
)
from .perspectiva import MARCAS_BIOMA, Perspectiva, bioma, paso_fondo
from .pintor_entorno import PintorEntorno
from .rendimiento_carrera import ProtectorFluidez, RegistroRendimiento
from .temas_carrera import NOMBRES_TRAMOS, tema_ronda

COLORES = ("#50edbe", "#8ba6ff", "#ffca70")
CONTROLES = (
    "←  →   /   ↑ salto   ↓ agacharse",
    "A  D   /   W salto   S agacharse",
    "J  L   /   I salto   K agacharse",
)
TECLAS = (
    ("Left", "Right", "Up", "Down"),
    ("a", "d", "w", "s"),
    ("j", "l", "i", "k"),
)
PRESENTACION_TECLADO = 3.0
PRESENTACION_CAMARA = 5.0
"""Con cámara hace falta tiempo para colocarse y quedarse quieto mientras se calibra."""

CALIBRACION = 2.5
"""Últimos segundos de la presentación con cámara: la postura se captura aquí."""

PASO_MAXIMO = 0.05
"""Lo más que avanza la carrera en un fotograma, aunque haya tardado más.

Si la ventana se atasca (el modelo de la cámara acaparando la CPU, Windows
ocupado), la carrera va más despacio un momento en vez de saltar hacia delante:
con 0,1 s por fotograma, unos cuantos tirones seguidos dejaban los obstáculos
mucho más cerca de lo que se había visto y los jugadores chocaban sin poder
reaccionar. A 60 fps un fotograma dura 0,017 s, así que normalmente no se nota.
"""

_ESTADO_CAMARA = {
    "cargando": ("Cámara: preparando…", "#9fb0c6"),
    "error": ("Cámara no disponible · usa el teclado", "#ff9b8a"),
    "ausente": ("Cámara: no te veo", "#ff9b8a"),
    "visto": ("Cámara: te veo", "#9fd0ff"),
    "calibrando": ("Cámara: quieto, calibrando…", "#ffd36b"),
    "lista": ("Cámara: lista", "#9dff9a"),
}

_SITIOS = {
    1: ("en el centro",),
    2: ("a la izquierda", "a la derecha"),
    3: ("a la izquierda", "en el centro", "a la derecha"),
}
"""Dónde se coloca cada jugador ante la cámara, según cuántos corren."""


def _etiqueta_tanda(torneo: Torneo) -> str:
    """«Final», o la ronda y qué tanda de ella toca: «Semifinal · Tanda 2 de 3»."""
    if torneo.total_tandas == 1:
        return torneo.nombre_ronda
    return f"{torneo.nombre_ronda}  ·  Tanda {torneo.numero_tanda} de {torneo.total_tandas}"


class VentanaCarrera:
    def __init__(
        self,
        crear_carrera: Callable[..., Carrera],
        jugadores: int = 3,
        control: SeguirJugadores | None = None,
        registros: GuardarJugadores | None = None,
        modalidad: str = "teclado",
    ) -> None:
        self._registros = registros
        self._modalidad = modalidad
        self._marcas_tanda = {}
        self._control = control
        self._camara = InstantaneaJugadores()
        self._brazos_camara = {}
        self._numero_brazos = -1
        self._vista_camara = None
        self._ultima_vista: object | None = None
        self._aviso = ("", 0.0)
        self._duracion_presentacion = PRESENTACION_CAMARA if control else PRESENTACION_TECLADO
        self._crear_carrera = crear_carrera
        self._jugadores = jugadores
        self._carrera = crear_carrera(jugadores)
        self._iniciada = False
        self._pulsadas: set[str] = set()
        self._ventana = tk.Tk()
        self._ventana.title("Movement · Carrera")
        self._ventana.geometry("1140x760")
        self._ventana.minsize(960, 660)
        lienzo_tk = tk.Canvas(self._ventana, bg="#0b1220", highlightthickness=0)
        lienzo_tk.pack(fill="both", expand=True)
        self._lienzo = LienzoReciclado(lienzo_tk)
        self._pintor = PintorEntorno(lienzo_tk)
        self._escenario = EscenarioCarrera(self._lienzo, self._pintor)
        self._paso_animacion = 0.016
        self._ventana.bind("<KeyPress>", self._pulsar)
        self._ventana.bind("<KeyRelease>", self._soltar)
        self._ventana.bind("<FocusOut>", self._perder_foco)
        self._ultimo = perf_counter()
        self._rendimiento = RegistroRendimiento()
        self._fluidez = ProtectorFluidez()
        self._torneo = None
        self._registrada = False
        self._presentacion = 0.0
        self._llegada = 0.0
        self._anunciador = AnunciadorLider()
        self._esperando = False
        self._titulo_tanda = ""
        self._ganador_tanda = None
        self._boton_empezar = tk.Button(
            self._ventana,
            text="EMPEZAR  →",
            command=self._empezar_tanda,
            bg="#a4d295",
            fg="#142c29",
            activebackground="#c3e8b6",
            font=("Segoe UI", 14, "bold"),
            relief="flat",
            padx=30,
            pady=8,
            cursor="hand2",
        )
        self._boton_repetir = tk.Button(
            self._ventana,
            text="↻  Repetir carrera  (V)",
            command=self._repetir_carrera,
            bg="#29453b",
            fg="#f3f2df",
            activebackground="#3d6a59",
            activeforeground="#ffffff",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=16,
            pady=5,
            cursor="hand2",
        )
        self._sitios: dict[tk.Button, tuple[float, float] | None] = {}
        self._participantes_tanda = tuple(
            Participante(f"Jugador {i + 1}", i) for i in range(jugadores)
        )
        self._crear_menu()

    def _crear_menu(self) -> None:
        self._menu = tk.Frame(
            self._ventana,
            bg="#142c29",
            padx=28,
            pady=18,
            highlightbackground="#8bc58a",
            highlightthickness=2,
        )
        tk.Label(
            self._menu,
            text="Organiza la carrera",
            bg="#142c29",
            fg="#f3f2df",
            font=("Segoe UI", 21, "bold"),
        ).pack()
        tk.Label(
            self._menu,
            text="Escribe cuántos participan · Eliminatorias: el mejor de cada carrera "
            "pasa de ronda",
            bg="#142c29",
            fg="#bad0bc",
            font=("Segoe UI", 11),
        ).pack(pady=6)
        opciones = tk.Frame(self._menu, bg="#142c29")
        opciones.pack(pady=6)
        self._cantidad = tk.StringVar(value=str(self._jugadores))
        self._por_tanda = tk.StringVar(value="3")
        self._cantidad_inscritos = self._jugadores
        self._pagina_inscripcion = 0
        self._inscripciones = {}
        self._indices_visibles = []
        tk.Label(opciones, text="Participantes", bg="#142c29", fg="#d1e6c4").pack(
            side="left", padx=6
        )
        tk.Entry(opciones, textvariable=self._cantidad, width=7).pack(side="left", padx=6)
        tk.Button(opciones, text="Aplicar", command=self._aplicar_cantidad).pack(
            side="left", padx=6
        )
        tk.Label(opciones, text="Por carrera", bg="#142c29", fg="#d1e6c4").pack(side="left", padx=6)
        ttk.Combobox(
            opciones, textvariable=self._por_tanda, values=(1, 2, 3), state="readonly", width=3
        ).pack(side="left", padx=6)
        self._filas_participantes = []
        self._nombres, self._avatares, self._etiquetas, self._vistas_avatar = [], [], [], []
        self._selectores_nombre = []
        self._etiquetas_marca = []
        self._botones_avatar = []
        self._galeria = None
        self._fila_galeria = 0
        self._ocupados_galeria: dict[str, str] = {}
        filas = tk.Frame(self._menu, bg="#142c29")
        filas.pack(pady=2)
        for i in range(4):
            fila = tk.Frame(filas, bg="#142c29")
            fila.grid(row=i, column=0, pady=1)
            etiqueta = tk.Label(fila, width=4, bg="#142c29", fg="#c8dfba")
            etiqueta.pack(side="left")
            # El retrato es el propio selector: se elige viendo la cara, no un nombre.
            vista = tk.Canvas(
                fila,
                width=76,
                height=76,
                bg="#29453b",
                highlightthickness=2,
                highlightbackground="#3d6a59",
                cursor="hand2",
            )
            vista.pack(side="left", padx=6)
            vista.bind("<Button-1>", lambda e, fila=i: self._abrir_galeria(fila))
            nombre = tk.StringVar()
            avatar = tk.StringVar()
            perfil = tk.Frame(fila, bg="#142c29")
            perfil.pack(side="left", padx=6)
            selector = ttk.Combobox(perfil, textvariable=nombre, width=18,
                                    font=("Segoe UI", 12))
            selector.pack()
            selector.bind("<<ComboboxSelected>>", lambda e, fila=i: self._cargar_jugador(fila))
            etiqueta_marca = tk.Label(perfil, bg="#142c29", fg="#ffd36b",
                                      font=("Segoe UI", 9))
            etiqueta_marca.pack()
            self._selectores_nombre.append(selector)
            self._etiquetas_marca.append(etiqueta_marca)
            nombre.trace_add("write", lambda *args, fila=i: self._mostrar_marca(fila))
            boton = tk.Button(
                fila,
                width=13,
                anchor="w",
                font=("Segoe UI", 11, "bold"),
                bg="#29453b",
                fg="#f3f2df",
                activebackground="#3d6a59",
                activeforeground="#ffffff",
                relief="flat",
                cursor="hand2",
                command=lambda fila=i: self._abrir_galeria(fila),
            )
            boton.pack(side="left", padx=6)
            self._botones_avatar.append(boton)
            self._nombres.append(nombre)
            self._avatares.append(avatar)
            self._etiquetas.append(etiqueta)
            self._vistas_avatar.append(vista)
            self._filas_participantes.append(fila)
        paginas = tk.Frame(self._menu, bg="#142c29")
        paginas.pack(pady=4)
        tk.Button(paginas, text="← Anterior", command=lambda: self._cambiar_pagina(-1)).pack(
            side="left"
        )
        self._etiqueta_pagina = tk.Label(paginas, bg="#142c29", fg="#bad0bc", width=22)
        self._etiqueta_pagina.pack(side="left", padx=8)
        tk.Button(paginas, text="Siguiente →", command=lambda: self._cambiar_pagina(1)).pack(
            side="left"
        )
        self._seleccion_menu = tk.StringVar()
        tk.Label(
            self._menu,
            textvariable=self._seleccion_menu,
            bg="#142c29",
            fg="#edc896",
            font=("Segoe UI", 10),
            wraplength=550,
        ).pack(pady=6)
        tk.Button(
            self._menu,
            text="COMENZAR TORNEO  →",
            command=self._comenzar,
            bg="#a4d295",
            fg="#142c29",
            font=("Segoe UI", 12, "bold"),
            relief="flat",
            padx=24,
            pady=10,
        ).pack()
        tk.Label(
            self._menu,
            text="Mismo recorrido para todas las carreras · Con 1 por carrera es una contrarreloj",
            bg="#142c29",
            fg="#9ab4a2",
            font=("Segoe UI", 10),
        ).pack(pady=(10, 0))
        self._elegir_jugadores(self._jugadores)
        self._actualizar_perfiles()
        self._menu.place(relx=0.5, rely=0.5, anchor="center")

    def _actualizar_perfiles(self) -> None:
        nombres = sorted({m.nombre for m in self._registros.marcas}, key=str.casefold) if (
            self._registros) else []
        for fila, selector in enumerate(self._selectores_nombre):
            selector.configure(values=nombres)
            self._mostrar_marca(fila)
        if self._registros and self._registros.error:
            self._seleccion_menu.set(self._registros.error)

    def _mostrar_marca(self, fila: int) -> None:
        if fila >= len(self._nombres):
            return
        marca = self._registros.buscar(self._nombres[fila].get(), self._modalidad) if (
            self._registros) else None
        texto = "Sin carreras · " + self._modalidad
        if marca and marca.puntos is not None:
            texto = (f"Récord {marca.puntos} · {marca.carreras} carreras\n"
                     f"Racha {marca.racha} · Monedas {marca.monedas}")
        self._etiquetas_marca[fila].configure(text=texto)

    def _cargar_jugador(self, fila: int) -> None:
        if not self._registros:
            return
        nombre = self._nombres[fila].get()
        marca = self._registros.buscar(nombre, self._modalidad)
        if marca is None:
            marca = next((m for m in self._registros.marcas if m.nombre == nombre), None)
        if marca:
            avatar = NOMBRES_AVATARES[marca.avatar]
            if avatar not in self._ocupados(fila):
                self._avatares[fila].set(avatar)
                self._actualizar_avatar(fila)
            else:
                self._seleccion_menu.set("Su avatar está ocupado; elige otro para esta carrera.")
        self._mostrar_marca(fila)

    def _guardar_resultados(self) -> None:
        if not self._registros:
            return
        self._marcas_tanda = self._registros.registrar([
            (p, c.puntos, c.monedas, c.mejor_racha)
            for p, c in zip(self._participantes_tanda, self._carrera.corredores, strict=True)
        ], self._modalidad)

    def _actualizar_avatar(self, fila: int) -> None:
        vista = self._vistas_avatar[fila]
        vista.delete("all")
        nombre = self._avatares[fila].get()
        dibujar_retrato(vista, NOMBRES_AVATARES.index(nombre), 39, 38)
        self._botones_avatar[fila].configure(text=f"  {nombre}   ▾")

    def _abrir_galeria(self, fila: int) -> None:
        if self._galeria is None:
            self._crear_galeria()
        self._fila_galeria = fila
        indice = self._indices_visibles[fila]
        quien = self._nombres[fila].get().strip() or f"Jugador {indice + 1}"
        self._titulo_galeria.configure(text=f"Elige personaje para {quien}")
        self._ocupados_galeria = self._ocupados(fila)
        self._marcar_galeria()
        self._galeria.place(relx=0.5, rely=0.5, anchor="center")
        self._galeria.lift()

    def _crear_galeria(self) -> None:
        """Los dieciocho avatares a la vista; se crea una vez y se reutiliza."""
        fondo, celda_fondo = "#10241f", "#1d3a34"
        galeria = tk.Frame(
            self._ventana,
            bg=fondo,
            padx=22,
            pady=16,
            highlightbackground="#ffd36b",
            highlightthickness=2,
        )
        self._titulo_galeria = tk.Label(
            galeria, bg=fondo, fg="#f3f2df", font=("Segoe UI", 17, "bold")
        )
        self._titulo_galeria.pack(pady=(0, 10))
        rejilla = tk.Frame(galeria, bg=fondo)
        rejilla.pack()
        self._celdas_galeria = {}
        self._rotulos_galeria: dict[str, tk.Label] = {}
        self._retratos_galeria: dict[str, tk.Canvas] = {}
        for numero, nombre in enumerate(NOMBRES_AVATARES):
            celda = tk.Frame(
                rejilla,
                bg=celda_fondo,
                padx=5,
                pady=5,
                highlightthickness=3,
                highlightbackground=celda_fondo,
                cursor="hand2",
            )
            celda.grid(row=numero // 6, column=numero % 6, padx=4, pady=4)
            retrato = tk.Canvas(
                celda, width=88, height=88, bg="#29453b", highlightthickness=0, cursor="hand2"
            )
            retrato.pack()
            dibujar_retrato(retrato, numero, 44, 46, 1.6)
            rotulo = tk.Label(
                celda, text=nombre, bg=celda_fondo, fg="#e8f0dc", font=("Segoe UI", 10, "bold")
            )
            rotulo.pack(pady=(4, 0))
            for parte in (celda, retrato, rotulo):
                parte.bind("<Button-1>", lambda e, n=nombre: self._elegir_avatar(n))
                parte.bind("<Enter>", lambda e, n=nombre: self._marcar_galeria(n))
                parte.bind("<Leave>", lambda e: self._marcar_galeria())
            self._celdas_galeria[nombre] = celda
            self._rotulos_galeria[nombre] = rotulo
            self._retratos_galeria[nombre] = retrato
        tk.Button(
            galeria,
            text="Cancelar  (Esc)",
            command=self._cerrar_galeria,
            bg="#29453b",
            fg="#f3f2df",
            relief="flat",
            padx=14,
            pady=4,
        ).pack(pady=(12, 0))
        self._galeria = galeria

    def _marcar_galeria(self, encima: str | None = None) -> None:
        """Dorado el actual, verde el que está bajo el ratón, apagados los ocupados."""
        actual = self._avatares[self._fila_galeria].get()
        for nombre, celda in self._celdas_galeria.items():
            ocupado = nombre in self._ocupados_galeria
            if nombre == actual:
                borde = "#ffd36b"
            elif nombre == encima and not ocupado:
                borde = "#8bc58a"
            else:
                borde = "#1d3a34"
            celda.configure(highlightbackground=borde, cursor="arrow" if ocupado else "hand2")
            self._rotulos_galeria[nombre].configure(
                text=f"de {self._ocupados_galeria[nombre][:9]}" if ocupado else nombre,
                fg="#6f817b" if ocupado else "#e8f0dc",
            )
            self._retratos_galeria[nombre].configure(bg="#15211e" if ocupado else "#29453b")

    def _ocupados(self, fila: int) -> dict[str, str]:
        """Personajes que ya tienen otros inscritos, con el nombre de quien los tiene.

        Con más inscritos que personajes no se puede evitar repetir: nada se bloquea.
        """
        if self._cantidad_inscritos > len(NOMBRES_AVATARES):
            return {}
        self._guardar_pagina()
        propio = self._indices_visibles[fila]
        return {
            avatar: nombre.strip() or f"Jugador {indice + 1}"
            for indice, (nombre, avatar) in self._inscripciones.items()
            if indice != propio and indice < self._cantidad_inscritos
        }

    def _repartir_personajes(self, cantidad: int) -> None:
        """Da a cada inscrito nuevo el primer personaje que nadie tenga."""
        usados = {
            avatar for indice, (_, avatar) in self._inscripciones.items() if indice < cantidad
        }
        for indice in range(cantidad):
            if indice in self._inscripciones:
                continue
            libres = [nombre for nombre in NOMBRES_AVATARES if nombre not in usados]
            avatar = libres[0] if libres else NOMBRES_AVATARES[indice % len(NOMBRES_AVATARES)]
            usados.add(avatar)
            self._inscripciones[indice] = f"Jugador {indice + 1}", avatar

    def _elegir_avatar(self, nombre: str) -> None:
        if nombre in self._ocupados_galeria:
            self._titulo_galeria.configure(
                text=f"{nombre} ya es de {self._ocupados_galeria[nombre]}: elige otro"
            )
            return
        self._avatares[self._fila_galeria].set(nombre)
        self._actualizar_avatar(self._fila_galeria)
        self._cerrar_galeria()

    def _galeria_abierta(self) -> bool:
        return self._galeria is not None and bool(self._galeria.winfo_manager())

    def _cerrar_galeria(self) -> None:
        if self._galeria is not None:
            self._galeria.place_forget()

    def _guardar_pagina(self) -> None:
        for fila, indice in enumerate(self._indices_visibles):
            self._inscripciones[indice] = self._nombres[fila].get(), self._avatares[fila].get()

    def _mostrar_pagina(self) -> None:
        inicio = self._pagina_inscripcion * 4
        self._indices_visibles = list(range(inicio, min(inicio + 4, self._cantidad_inscritos)))
        for fila, marco in enumerate(self._filas_participantes):
            if fila >= len(self._indices_visibles):
                marco.grid_remove()
                continue
            indice = self._indices_visibles[fila]
            nombre, avatar = self._inscripciones.get(
                indice, (f"Jugador {indice + 1}", NOMBRES_AVATARES[indice % len(NOMBRES_AVATARES)])
            )
            self._nombres[fila].set(nombre)
            self._avatares[fila].set(avatar)
            self._etiquetas[fila].configure(text=f"{indice + 1}.")
            self._actualizar_avatar(fila)
            marco.grid()
        paginas = (self._cantidad_inscritos + 3) // 4
        self._etiqueta_pagina.configure(text=f"Página {self._pagina_inscripcion + 1} de {paginas}")

    def _cambiar_pagina(self, paso: int) -> None:
        self._guardar_pagina()
        ultima = (self._cantidad_inscritos - 1) // 4
        self._pagina_inscripcion = max(0, min(ultima, self._pagina_inscripcion + paso))
        self._mostrar_pagina()

    def _aplicar_cantidad(self) -> bool:
        try:
            cantidad = int(self._cantidad.get())
            if cantidad < 1:
                raise ValueError
        except ValueError:
            self._seleccion_menu.set("Escribe una cantidad entera mayor que cero.")
            return False
        self._elegir_jugadores(cantidad)
        return True

    def _elegir_jugadores(self, cantidad: int) -> None:
        self._guardar_pagina()
        self._cantidad.set(str(cantidad))
        self._cantidad_inscritos = cantidad
        self._repartir_personajes(cantidad)
        self._pagina_inscripcion = 0
        self._jugadores = min(cantidad, int(self._por_tanda.get()))
        self._carrera = self._crear_carrera(self._jugadores)
        self._participantes_tanda = tuple(
            Participante(f"Jugador {i + 1}", i) for i in range(self._jugadores)
        )
        self._mostrar_pagina()
        self._seleccion_menu.set(
            "Escribe los nombres y elige sus personajes (cada uno el suyo). "
            "Los grupos se sortearán al comenzar."
        )

    def _comenzar(self) -> None:
        if self._iniciada and self._esperando:
            self._empezar_tanda()
            return
        if self._iniciada and self._carrera.terminada:
            if self._llegada < DURACION_LLEGADA:
                # ENTER durante la celebración: directo al resultado, sin saltarlo.
                self._llegada = DURACION_LLEGADA
            elif self._torneo and not self._torneo.terminada:
                self._preparar_tanda()
            else:
                self._volver_menu()
            return
        if not self._aplicar_cantidad():
            return
        self._cerrar_galeria()
        try:
            participantes = []
            for i in range(self._cantidad_inscritos):
                nombre, avatar = self._inscripciones.get(
                    i, (f"Jugador {i + 1}", NOMBRES_AVATARES[i % len(NOMBRES_AVATARES)])
                )
                participantes.append(Participante(nombre.strip(), NOMBRES_AVATARES.index(avatar)))
            self._torneo = Torneo(participantes, int(self._por_tanda.get()))
        except ValueError as error:
            self._seleccion_menu.set(str(error))
            return
        if self._registros:
            self._registros.inscribir(participantes, self._modalidad)
        self._menu.place_forget()
        self._ventana.focus_set()
        self._preparar_tanda()

    def _preparar_tanda(self) -> None:
        """Muestra quién es J1, J2 y J3 y espera a que alguien pulse Empezar."""
        torneo = self._torneo
        self._marcas_tanda = {}
        self._fluidez = ProtectorFluidez()
        self._pintor.elegir_tema(tema_ronda(torneo.nombre_ronda))
        self._titulo_tanda = _etiqueta_tanda(torneo)
        self._ganador_tanda = None
        self._esperando = True
        self._participantes_tanda = torneo.tanda
        self._jugadores = len(self._participantes_tanda)
        self._carrera = self._crear_carrera(self._jugadores, semilla=self._torneo.semilla_circuito)
        self._registrada = False
        self._presentacion = 0.0
        self._llegada = 0.0
        self._anunciador.reiniciar()
        self._iniciada = True
        self._pulsadas.clear()
        self._escenario.reiniciar()
        self._ultimo = perf_counter()

    def _colocar(self, boton: tk.Button, sitio: tuple[float, float] | None) -> None:
        """Muestra el botón centrado en `sitio`, u oculto con None; solo si cambia."""
        if self._sitios.get(boton) == sitio:
            return
        if sitio is None:
            boton.place_forget()
        else:
            boton.place(x=sitio[0], y=sitio[1], anchor="center")
        self._sitios[boton] = sitio

    def _repetir_carrera(self) -> None:
        """Vuelve a la espera de la misma tanda, como si no se hubiera corrido.

        Si ya estaba anotada en el torneo se deshace; si se corta a mitad de
        carrera, aún no contaba para nada.
        """
        if not self._iniciada or self._esperando or self._torneo is None:
            return
        if self._registrada:
            if not self._torneo.puede_repetir:
                return
            self._torneo.repetir_ultima()
        self._colocar(self._boton_repetir, None)
        self._preparar_tanda()

    def _empezar_tanda(self) -> None:
        if not (self._iniciada and self._esperando):
            return
        self._esperando = False
        self._colocar(self._boton_empezar, None)
        self._ventana.focus_set()
        if self._control is not None:
            # Las pistas se reparten ahora, con todos ya colocados: mientras se
            # movían buscando su sitio, la cámara los habría asignado mal.
            self._control.configurar(self._jugadores)
        self._ultimo = perf_counter()

    def _volver_menu(self) -> None:
        self._iniciada = False
        self._esperando = False
        self._torneo = None
        self._colocar(self._boton_empezar, None)
        self._colocar(self._boton_repetir, None)
        self._elegir_jugadores(self._cantidad_inscritos)
        self._actualizar_perfiles()
        self._menu.place(relx=0.5, rely=0.5, anchor="center")

    def ejecutar(self) -> None:
        try:
            if self._control is not None:
                self._control.iniciar()
            self._actualizar()
            self._ventana.mainloop()
        finally:
            if self._control is not None:
                self._control.detener()
            self._pintor.cerrar()
            ruta = archivo_registro_carrera()
            try:
                ruta.parent.mkdir(parents=True, exist_ok=True)
                self._rendimiento.guardar(ruta)
            except OSError:
                pass

    def _pulsar(self, evento: tk.Event) -> None:
        tecla = evento.keysym
        if len(tecla) == 1:
            tecla = tecla.lower()
        if not self._iniciada and tecla not in ("Return", "Escape"):
            if isinstance(self._ventana.focus_get(), (tk.Entry, ttk.Combobox)):
                return
        if tecla in self._pulsadas:
            return
        self._pulsadas.add(tecla)
        if tecla == "Escape" and self._galeria_abierta():
            self._cerrar_galeria()
        elif self._galeria_abierta():
            return
        elif tecla == "Escape":
            self._ventana.destroy()
        elif tecla == "F9" and self._control is not None:
            self._recalibrar_camara()
        elif tecla in tuple("1234567") and not self._iniciada:
            self._elegir_jugadores(int(tecla))
        elif tecla == "Return" and (
            not self._iniciada or self._esperando or self._carrera.terminada
        ):
            self._comenzar()
        elif tecla.lower() == "p" and self._acepta_entradas():
            self._carrera.pausada = not self._carrera.pausada
            self._ultimo = perf_counter()
        elif tecla == "v" and self._iniciada and not self._esperando:
            self._repetir_carrera()
        elif tecla.lower() == "r":
            self._volver_menu()
        elif self._acepta_entradas():
            acciones = (Accion.IZQUIERDA, Accion.DERECHA, Accion.SALTAR, Accion.AGACHARSE)
            for jugador, teclas in enumerate(TECLAS[: self._jugadores]):
                if tecla in teclas:
                    self._carrera.actuar(jugador, acciones[teclas.index(tecla)])

    def _soltar(self, evento: tk.Event) -> None:
        tecla = evento.keysym.lower() if len(evento.keysym) == 1 else evento.keysym
        self._pulsadas.discard(tecla)

    def _perder_foco(self, evento: tk.Event) -> None:
        # Pasar de un botón al lienzo es un cambio interno, no abandonar el juego.
        self._ventana.after_idle(self._comprobar_foco)

    def _comprobar_foco(self) -> None:
        try:
            enfocado = self._ventana.focus_displayof()
        except KeyError:
            # La lista desplegable de un Combobox es un widget interno de Tk que
            # tkinter no conoce: si tiene el foco, sigue siendo esta ventana.
            return
        if enfocado is not None:
            return
        if self._control is not None:
            # Con cámara nadie toca el teclado: pausar al perder el foco dejaría
            # la partida parada hasta que alguien fuera a pulsar P.
            self._pulsadas.clear()
            return
        self._pulsadas.clear()
        if self._iniciada:
            self._carrera.pausada = True
            self._rendimiento.foco(self._carrera.duracion - self._carrera.tiempo)

    def _actualizar(self) -> None:
        ahora = perf_counter()
        # Un bloqueo de la ventana no debe consumir segundos de reacción.
        intervalo = ahora - self._ultimo
        transcurrido = min(PASO_MAXIMO, intervalo)
        self._ultimo = ahora
        if self._control is not None:
            self._leer_camara()
        if self._iniciada and not self._esperando and not self._carrera.terminada:
            inicio = self._camara.inicio_analisis
            atrasada = (self._control is not None and self._camara.fase == "activa"
                        and (inicio is None or ahora - inicio > 0.75))
            motivo_anterior = self._fluidez.motivo
            transcurrido = self._fluidez.paso(intervalo, atrasada)
            if self._fluidez.motivo and self._fluidez.motivo != motivo_anterior:
                self._rendimiento.proteccion(
                    self._carrera.duracion - self._carrera.tiempo, self._fluidez.motivo
                )
            if self._fluidez.motivo:
                self._aviso = (self._fluidez.motivo + " · carrera detenida", ahora + 0.4)
                self._pulsadas.clear()
        self._paso_animacion = transcurrido
        if self._acepta_entradas():
            for plaza, accion in self._camara.gestos:
                if plaza < self._jugadores:
                    self._carrera.actuar(plaza, accion)
        if (self._iniciada and not self._carrera.pausada and not self._esperando
                and not self._fluidez.motivo):
            if self._presentacion < self._duracion_presentacion:
                self._presentacion = min(
                    self._duracion_presentacion, self._presentacion + transcurrido
                )
                if (
                    self._control is not None
                    and self._presentacion < self._duracion_presentacion - CALIBRACION
                ):
                    # Mientras la gente se coloca no vale ninguna postura: la
                    # referencia se captura con todos ya quietos.
                    self._control.recalibrar()
            else:
                self._sostener_entradas()
                self._carrera.avanzar(transcurrido)
                self._anunciar_lider()
            if self._carrera.terminada:
                # Cruzar la meta, frenar y celebrar antes de que salga el podio.
                self._llegada += transcurrido
            if self._carrera.terminada and not self._registrada and self._torneo:
                self._ganador_tanda = self._torneo.registrar(self._carrera)
                self._registrada = True
                self._guardar_resultados()
        self._dibujar()
        # Tk repinta el lienzo después, cuando queda ocioso. Forzarlo aquí hace
        # que su coste cuente al calcular la espera: sin esto cada fotograma
        # duraba 16,7 ms más el repintado entero y el juego no pasaba de ~35 fps.
        self._ventana.update_idletasks()
        coste_ms = (perf_counter() - ahora) * 1000
        if self._iniciada and not self._carrera.pausada:
            self._rendimiento.fotograma(
                self._carrera.duracion - self._carrera.tiempo, intervalo * 1000, coste_ms
            )
        self._ventana.after(max(1, round(1000 / 60 - coste_ms)), self._actualizar)

    def _anunciar_lider(self) -> None:
        nuevo = self._anunciador.actualizar(self._carrera.lideres)
        if nuevo is not None and not self._carrera.terminada:
            nombre = self._participantes_tanda[nuevo].nombre
            self._aviso = (f"¡Ahora lidera {nombre}!", perf_counter() + 2.0)

    def _ancho_titulo(self, texto: str) -> int:
        if not hasattr(self, "_fuente_titulo"):
            self._fuente_titulo = tkfont.Font(root=self._ventana, font=("Segoe UI", 28, "bold"))
        return self._fuente_titulo.measure(texto)

    def _acepta_entradas(self) -> bool:
        return (
            self._iniciada
            and not self._esperando
            and self._presentacion >= self._duracion_presentacion
            and not self._carrera.pausada
            and not self._carrera.terminada
            and not self._fluidez.motivo
        )

    def _leer_camara(self) -> None:
        self._camara = self._control.tomar()
        if self._camara.numero != self._numero_brazos:
            self._numero_brazos = self._camara.numero
            self._brazos_camara = {
                e.plaza: leer_brazos(e.persona.pose) for e in self._camara.estados
                if e.presente and e.persona is not None
            }
        if self._camara.vista is not None and self._camara.vista is not self._ultima_vista:
            self._ultima_vista = self._camara.vista
            self._vista_camara = ImageTk.PhotoImage(self._camara.vista, master=self._ventana)

    def _sostener_entradas(self) -> None:
        """Lo que depende de mantener una postura o una tecla, en cada fotograma."""
        for jugador, teclas in enumerate(TECLAS[: self._jugadores]):
            if teclas[3] in self._pulsadas:
                self._carrera.sostener(jugador, Accion.AGACHARSE)
        for estado in self._camara.estados[: self._jugadores]:
            if estado.gesto is Accion.AGACHARSE:
                self._carrera.sostener(estado.plaza, Accion.AGACHARSE)
            # La cámara dice en qué pista está la persona; el corredor va hasta
            # ella. Así el juego nunca se desincroniza aunque ignore una orden.
            if estado.carril is None:
                continue
            carril = self._carrera.corredores[estado.plaza].carril
            for _ in range(2):
                if estado.carril == carril:
                    break
                accion = Accion.DERECHA if estado.carril > carril else Accion.IZQUIERDA
                self._carrera.actuar(estado.plaza, accion)
                carril = self._carrera.corredores[estado.plaza].carril

    def _recalibrar_camara(self) -> None:
        self._control.recalibrar()
        self._aviso = ("Recalibrando: quedaos quietos un momento", perf_counter() + 2.5)

    def _texto(
        self,
        x: float,
        y: float,
        texto: str,
        tamano: int = 12,
        color: str = "#eaf1fb",
        ancla: str = "w",
    ) -> None:
        self._lienzo.create_text(
            x, y, text=texto, fill=color, anchor=ancla, font=("Segoe UI", tamano, "bold")
        )

    def _dibujar(self) -> None:
        lienzo = self._lienzo
        lienzo.delete("all")
        ancho = max(960, lienzo.winfo_width())
        alto = max(660, lienzo.winfo_height())
        progreso = self._carrera.tiempo / self._carrera.duracion
        actual = bioma(progreso)
        nombres_tramos = NOMBRES_TRAMOS[self._pintor.tema]
        self._texto(30, 30, "M O V E M E N T", 12, "#50edbe")
        self._texto(30, 69, nombres_tramos[actual], 28)
        siguiente = (nombres_tramos[actual + 1].lower()
                     if actual < len(nombres_tramos) - 1 else "meta")
        self._texto(36 + self._ancho_titulo(nombres_tramos[actual]), 76,
                    f"→ {siguiente}", 11, "#8495af")
        modo = "CÁMARA" if self._control else "TECLADO LOCAL"
        estado = f"INSCRIPCIÓN  /  {modo}"
        if self._iniciada and self._torneo:
            estado = f"{self._titulo_tanda.upper()}  /  {modo}"
        self._texto(ancho - 30, 32, estado, 10, "#8495af", "e")
        restante = max(0, math.ceil(self._carrera.duracion - self._carrera.tiempo))
        self._texto(ancho - 30, 72, f"{restante:02d} s", 28, ancla="e")
        lienzo.create_rectangle(30, 107, ancho - 30, 110, fill="#26344a", outline="")
        lienzo.create_rectangle(
            30, 107, 30 + (ancho - 60) * progreso, 110, fill="#50edbe", outline=""
        )
        # Marcas donde cambia el ambiente: se ve cuánto falta para el siguiente.
        for marca in MARCAS_BIOMA:
            mx = 30 + (ancho - 60) * marca
            lienzo.create_rectangle(mx - 1, 104, mx + 1, 113, fill="#8495af", outline="")
        if self._control is not None:
            self._dibujar_camara(ancho)
        espacio = (ancho - 60) / self._jugadores
        vista = Perspectiva(0, espacio - 20, 215, alto - 125)
        self._pintor.preparar(
            *tamano_fondo(vista), radio_arbol(vista.ancho), paso_fondo(progreso)
        )
        for indice in range(self._jugadores):
            self._dibujar_pista(30 + indice * espacio, espacio - 12, alto, indice)
        self._texto(
            30,
            alto - 62,
            "En un carril: esquiva     Bajo y a lo ancho: salta     Viga en alto: agáchate",
            11,
            "#b4c4d9",
        )
        self._texto(
            30,
            alto - 32,
            "+10 al superar  ·  −20 al chocar  ·  +5 por moneda  ·  Pasa de ronda el mejor",
            10,
            "#8495af",
        )
        self._texto(
            ancho - 30, alto - 32, "P pausa   /   V repetir   /   R menú   /   Esc salir", 10,
            "#8495af", "e",
        )
        lienzo.grupo("cartel")
        con_cartel = self._iniciada and not self._esperando and (
            self._carrera.pausada
            or (self._carrera.terminada and self._llegada >= DURACION_LLEGADA)
        )
        if not con_cartel:
            self._colocar(self._boton_repetir, None)
        if not self._iniciada:
            pass
        elif self._esperando:
            self._cartel_espera(ancho, alto, espacio)
        elif self._carrera.terminada and self._llegada < DURACION_LLEGADA:
            pass
        elif self._carrera.terminada:
            if self._torneo and self._torneo.terminada:
                self._dibujar_podio(ancho, alto)
            else:
                self._cartel_resultado(ancho, alto)
        elif self._carrera.pausada:
            self._cartel(
                ancho,
                alto,
                "Carrera en pausa",
                "Vuelve a la ventana cuando estés listo",
                "P continuar   /   V repetir carrera",
            )

        self._dibujar_cuenta(ancho, alto)
        self._lienzo.finalizar()

    def _dibujar_cuenta(self, ancho: float, alto: float) -> None:
        """Saludo, instrucciones y 3-2-1: siempre los mismos textos, vacíos si no tocan."""
        self._lienzo.grupo("cuenta")
        aviso, numero = "", ""
        corriendo = self._iniciada and not self._esperando
        if corriendo and not self._carrera.pausada and not self._carrera.terminada:
            falta = self._duracion_presentacion - self._presentacion
            if falta > 0:
                if self._control is not None and falta > CALIBRACION:
                    aviso = "¡Cada uno en su sitio!"
                elif self._control is not None:
                    aviso = "¡Quietos! Calibrando…"
                else:
                    aviso = "¡Hola!" if self._presentacion < 1.6 else "¡Preparados!"
                numero = str(math.ceil(falta)) if falta <= 3 else ""
            elif self._carrera.tiempo < 0.7:
                numero = "¡YA!"
        texto_aviso, hasta = self._aviso
        if not aviso and perf_counter() < hasta:
            aviso = texto_aviso
        centro, medio = ancho / 2, alto * 0.42
        for dx, tono in ((2, "#0b1220"), (0, "#fff6dc")):
            self._texto(centro + dx, medio - 70 + dx, aviso, 16, tono, "center")
        for dx, tono in ((4, "#0b1220"), (0, "#ffd36b")):
            self._texto(centro + dx, medio + dx, numero, 64, tono, "center")

    def _cartel_espera(self, ancho: float, alto: float, espacio: float) -> None:
        """Antes de cada tanda: quién es J1, J2 y J3, encima de su pista."""
        lienzo = self._lienzo
        arriba, abajo = 222, 222 + 282
        lienzo.create_rectangle(
            40, arriba, ancho - 40, abajo, fill="#0b1220", outline="#50edbe", width=2
        )
        self._texto(ancho / 2, arriba + 30, self._titulo_tanda, 20, ancla="center")
        if self._control is not None:
            indicacion = "Colocaos delante de la cámara de izquierda a derecha, como las pistas"
        else:
            indicacion = "Cada jugador con sus teclas; las pistas van de izquierda a derecha"
        self._texto(ancho / 2, arriba + 60, indicacion, 11, "#b4c4d9", "center")
        for indice, participante in enumerate(self._participantes_tanda):
            centro = 30 + indice * espacio + (espacio - 12) / 2
            color = COLORES[indice]
            self._texto(centro, arriba + 98, f"J{indice + 1}", 22, color, "center")
            self._texto(centro, arriba + 128, participante.nombre, 15, ancla="center")
            if self._control is None:
                detalle, tono = CONTROLES[indice], "#a8b9ce"
            else:
                detalle, tono = f"Ponte {_SITIOS[self._jugadores][indice]}", "#ffd36b"
            self._texto(centro, arriba + 154, detalle, 10, tono, "center")
        self._texto(ancho / 2, abajo - 18, "o pulsa ENTER", 10, "#8495af", "center")
        self._colocar(self._boton_empezar, (ancho / 2, abajo - 56))

    def _cartel_resultado(self, ancho: float, alto: float) -> None:
        """Resultado de la tanda recién corrida y quién pasa de ronda."""
        torneo = self._torneo
        filas = [
            (f"{puesto}.  {r.participante.nombre}",
             f"{r.puntos} pts · {self._marcas_tanda.get(r.participante.nombre, '')}")
            for puesto, r in enumerate(torneo.ultima_tanda, start=1)
        ]
        if self._ganador_tanda is not None:
            detalle = f"¡{self._ganador_tanda.nombre} pasa de ronda!   Siguiente: "
            detalle += _etiqueta_tanda(torneo)
        else:
            detalle = "Siguiente: " + " · ".join(p.nombre for p in torneo.tanda)
        if self._registros and self._registros.error:
            detalle = self._registros.error
        self._cartel(
            ancho, alto, self._titulo_tanda, detalle,
            "ENTER para continuar   /   V repetir   /   R menú", filas,
        )

    def _dibujar_podio(self, ancho: float, alto: float) -> None:
        """Podio final: el campeón en el centro, segundo a la izquierda, tercero a la derecha."""
        lienzo = self._lienzo
        torneo = self._torneo
        lienzo.create_rectangle(
            30, 122, ancho - 30, alto - 88, fill="#0b1220", outline="#ffd36b", width=2
        )
        podio = torneo.podio
        titulo = "Clasificación final"
        if podio and not torneo.contrarreloj:
            titulo = f"¡{podio[0].participante.nombre} gana el torneo!"
        self._texto(ancho / 2, 160, titulo, 26, "#ffd36b", "center")
        base = alto - 190
        fiesta = max(0.0, self._llegada - DURACION_LLEGADA)
        escalones = (
            (0, ancho / 2, 150, "#ffd36b", "#a8801f"),
            (1, ancho / 2 - 210, 112, "#d6dde8", "#8a96a8"),
            (2, ancho / 2 + 210, 88, "#e0a46b", "#9a6334"),
        )
        for puesto, cx, altura, tono, sombra in escalones:
            if puesto >= len(podio):
                continue
            resultado = podio[puesto]
            arriba = base - altura
            lienzo.create_rectangle(
                cx - 95, arriba, cx + 95, base, fill=tono, outline=sombra, width=3
            )
            self._texto(cx, arriba + 26, str(puesto + 1), 26, "#2a1b20", "center")
            self._texto(cx, arriba + 56, resultado.participante.nombre, 13, "#2a1b20", "center")
            self._texto(cx, arriba + 76, f"{resultado.puntos} pts", 10, "#3a2a20", "center")
            # Cada uno celebra a su manera; el campeón con más energía.
            pose = pose_celebracion(
                resultado.participante.avatar, fiesta + puesto * 0.3, puesto == 0
            )
            dibujar_avatar(
                lienzo,
                resultado.participante.avatar,
                cx + pose.desplazamiento,
                arriba - 4 - pose.elevacion,
                fiesta,
                False,
                pose.en_el_aire,
                COLORES[puesto % len(COLORES)],
                de_frente=pose.de_frente,
                saludar=pose.estilo in ("saludo", "saltitos"),
                giro=pose.giro,
                tamano=1.5,
                celebracion=pose.estilo,
            )
        for fila, (nombre, aviso) in enumerate(self._marcas_tanda.items()):
            self._texto(ancho / 2, 195 + fila * 18, f"{nombre}: {aviso}",
                        10, "#ffd36b", "center")
        if self._registros and self._registros.error:
            self._texto(ancho / 2, 250, self._registros.error, 10, "#ff9b8a", "center")
        resto = torneo.clasificacion[3:9]
        lista = "   ·   ".join(
            f"{puesto}. {r.participante.nombre}" for puesto, r in enumerate(resto, start=4)
        )
        if len(torneo.clasificacion) > 9:
            lista += "   ·   …"
        self._texto(ancho / 2, base + 26, lista, 11, "#b4c4d9", "center")
        self._texto(
            ancho / 2, base + 62, "ENTER o R: volver al menú   /   V repetir la final", 12,
            "#50edbe", "center",
        )
        self._colocar(self._boton_repetir, (ancho - 160, 160))

    def _dibujar_camara(self, ancho: float) -> None:
        """Miniatura de la cámara en la cabecera: así se sabe quién es quién."""
        lienzo = self._lienzo
        lienzo.grupo("camara")
        centro = ancho / 2
        lienzo.create_rectangle(
            centro - 92, 6, centro + 92, 103, fill="#060b14", outline="#26344a", width=2
        )
        if self._vista_camara is not None:
            lienzo.create_image(centro, 54, image=self._vista_camara)
        fase = self._camara.fase
        if fase == "activa":
            texto, tono = "0: tu centro · punto blanco: tú", "#b4c4d9"
        elif fase == "error":
            texto, tono = self._camara.error[:60], "#ff9b8a"
        else:
            texto, tono = "Abriendo cámara y modelo…", "#9fb0c6"
        self._texto(centro + 100, 98, texto, 8, tono, "w")

    def _dibujar_pista(self, x: float, ancho: float, alto: float, indice: int) -> None:
        lienzo = self._lienzo
        lienzo.grupo(f"marcador-{indice}")
        corredor = self._carrera.corredores[indice]
        color = COLORES[indice]
        arriba, abajo = 215, alto - 125
        golpe = corredor.golpe_hasta > self._carrera.tiempo
        # El color del fondo no cambia al chocar: las esquinas redondeadas de la
        # pista están pintadas sobre él. Lo que se enciende es el borde.
        lienzo.create_rectangle(
            x, 128, x + ancho, alto - 93, fill="#121f32",
            outline="#ff6b6b" if golpe else "#1d2c44", width=2,
        )
        lienzo.create_rectangle(x, 128, x + ancho, 132, fill=color, outline="")
        self._texto(
            x + 16,
            151,
            f"J{indice + 1} · {self._participantes_tanda[indice].nombre[:12]}",
            12,
            color,
        )
        self._texto(x + ancho - 16, 151, f"{corredor.puntos} pts", 16, ancla="e")
        if self._control is None:
            self._texto(x + 16, 179, CONTROLES[indice], 10, "#a8b9ce")
        else:
            estado_camara = self._estado_camara(indice)
            texto, tono = _ESTADO_CAMARA[estado_camara]
            if estado_camara == "lista":
                carril = self._camara.estados[indice].carril
                if carril is not None:
                    texto = "Cámara: " + ("izquierda", "centro", "derecha")[carril]
            self._texto(x + 16, 179, texto, 10, tono)
        self._texto(
            x + 16,
            199,
            f"Superados {corredor.aciertos}  /  Choques {corredor.choques}  /  "
            f"Monedas {corredor.monedas}",
            9,
            "#8495af",
        )
        paso = self._paso_animacion if not self._carrera.pausada else 0.0
        self._escenario.dibujar(
            x + 4,
            ancho - 8,
            arriba,
            abajo,
            self._carrera,
            indice,
            color,
            paso,
            avatar=self._participantes_tanda[indice].avatar,
            brazos=(self._brazos_camara.get(indice)
                    if self._control is not None and self._camara.fase == "activa"
                    and self._camara.inicio_analisis is not None
                    and perf_counter() - self._camara.inicio_analisis < 0.75 else None),
            # La animación de saludo dura 3 s; con cámara se estira a la presentación.
            presentacion=(
                self._presentacion * PRESENTACION_TECLADO / self._duracion_presentacion
                if self._iniciada
                else 0.0
            ),
            llegada=self._llegada,
        )

    def _estado_camara(self, indice: int) -> str:
        if self._camara.fase in ("cargando", "error"):
            return self._camara.fase
        estados = self._camara.estados
        if indice >= len(estados) or not estados[indice].presente:
            return "ausente"
        if estados[indice].calibrado:
            return "lista"
        colocandose = (
            self._iniciada
            and self._duracion_presentacion - self._presentacion > CALIBRACION
        )
        return "visto" if colocandose else "calibrando"

    def _cartel(
        self,
        ancho: float,
        alto: float,
        titulo: str,
        detalle: str,
        pie: str,
        filas: list[tuple[str, str]] | None = None,
    ) -> None:
        filas = filas or []
        centro, medio = ancho / 2, alto / 2
        extra = 50 * len(filas)
        self._lienzo.create_rectangle(
            centro - 340,
            medio - 90 - extra / 2,
            centro + 340,
            medio + 90 + extra / 2,
            fill="#0b1220",
            outline="#50edbe",
            width=2,
        )
        arriba = medio - extra / 2
        self._texto(centro, arriba - 42, titulo, 24, ancla="center")
        medallas = ("#ffd36b", "#d6dde8", "#e0a46b")
        for numero, (nombre, puntos) in enumerate(filas):
            y = arriba + 2 + numero * 50
            tono = medallas[numero] if numero < len(medallas) else "#b4c4d9"
            self._texto(centro, y, nombre, 14, tono, "center")
            self._texto(centro, y + 20, puntos, 11, tono, "center")
        self._texto(centro, arriba + extra + 5, detalle, 13, "#b4c4d9", "center")
        self._texto(centro, arriba + extra + 48, pie, 12, "#50edbe", "center")
        self._colocar(self._boton_repetir, (centro, medio + 90 + extra / 2 + 30))
