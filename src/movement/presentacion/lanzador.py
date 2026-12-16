"""Menú inicial gráfico (y de consola) para elegir modo, cámara y opciones de Movement."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

MODOS: tuple[tuple[str, str, str], ...] = (
    ("carrera_3d", "Carrera 3D (WebGL2)", "Juego de carriles en 3D en el navegador (por defecto)"),
    ("carrera_2d", "Carrera 2D (Tkinter)", "Ventana clásica 2D ligera de 1 a 3 corredores"),
    ("externo", "Juego externo (Subway Surfers)", "Convierte tu postura en pulsaciones de flechas"),
    ("diagnostico", "Diagnóstico de cámara", "Vista previa con esqueletos y señales, sin teclas"),
)

ENTRADAS: tuple[tuple[str, str], ...] = (
    ("teclado", "Teclado"),
    ("camara", "Cámara"),
    ("video", "Archivo de vídeo"),
)

DISPOSITIVOS: tuple[tuple[str, str], ...] = (
    ("", "Según config/config.yaml"),
    ("cpu", "CPU"),
    ("cuda", "CUDA (GPU)"),
)


@dataclass(frozen=True)
class CamaraDisponible:
    """Cámara detectada en el sistema junto a su etiqueta legible."""

    indice: int
    etiqueta: str


@dataclass(frozen=True)
class OpcionesInicio:
    """Selección completa realizada en el menú de inicio."""

    modo: str = "carrera_3d"
    entrada: str = "teclado"
    camara: int = 0
    video: str = ""
    jugadores: int = 3
    dispositivo: str = ""
    rapido: bool = False
    sin_teclado: bool = False
    sin_ventana: bool = False
    solo_camara: bool = False


def _raiz_repo() -> Path:
    candidata = Path(__file__).resolve().parents[3]
    if (candidata / "carrera.py").is_file() and (candidata / "jugar.py").is_file():
        return candidata
    return Path.cwd()


def extraer_indice_camara(texto: str) -> int | None:
    """Obtiene el índice numérico desde una etiqueta como '1 · Cámara 1 (640×480)'."""
    limpio = texto.strip()
    if not limpio:
        return None
    cabeza = limpio.split("·", 1)[0].strip().split()[0]
    try:
        valor = int(cabeza)
    except ValueError:
        return None
    return valor if valor >= 0 else None


def _probar_camara_opencv(indice: int) -> tuple[int, int] | None:
    import cv2

    logging_mod = getattr(getattr(cv2, "utils", None), "logging", None)
    if logging_mod is not None and hasattr(logging_mod, "setLogLevel"):
        logging_mod.setLogLevel(0)

    captura = None
    try:
        if os.name == "nt" and hasattr(cv2, "CAP_DSHOW"):
            captura = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
        if captura is None or not captura.isOpened():
            if captura is not None:
                captura.release()
            captura = cv2.VideoCapture(indice)
        if not captura.isOpened():
            return None
        ancho = int(captura.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        alto = int(captura.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        return ancho, alto
    finally:
        if captura is not None:
            captura.release()


def detectar_camaras(
    max_indices: int = 6,
    probador: Callable[[int], tuple[int, int] | None] | None = None,
) -> list[CamaraDisponible]:
    """Explora los primeros índices y devuelve las cámaras disponibles."""
    comprobar = probador or _probar_camara_opencv
    encontradas: list[CamaraDisponible] = []
    for indice in range(max_indices):
        tamano = comprobar(indice)
        if tamano is None:
            continue
        ancho, alto = tamano
        etiqueta = (
            f"{indice} · Cámara {indice} ({ancho}×{alto})"
            if ancho > 0 and alto > 0
            else f"{indice} · Cámara {indice}"
        )
        encontradas.append(CamaraDisponible(indice=indice, etiqueta=etiqueta))
    return encontradas


def validar_opciones(opciones: OpcionesInicio) -> str | None:
    """Devuelve un mensaje de error en español si la combinación no es válida."""
    modos_validos = {clave for clave, _, _ in MODOS}
    entradas_validas = {clave for clave, _ in ENTRADAS}
    if opciones.modo not in modos_validos:
        return f"Modo desconocido: {opciones.modo}"
    if opciones.entrada not in entradas_validas:
        return f"Entrada desconocida: {opciones.entrada}"
    if opciones.modo in ("externo", "diagnostico") and opciones.entrada == "teclado":
        return "Este modo requiere cámara o archivo de vídeo."
    if opciones.entrada == "camara" and opciones.camara < 0:
        return "El índice de cámara debe ser 0 o mayor."
    if opciones.entrada == "video" and not opciones.video.strip():
        return "Indica un archivo de vídeo válido."
    if opciones.jugadores not in (1, 2, 3):
        return "La cantidad de jugadores debe estar entre 1 y 3."
    return None


def construir_comando(
    opciones: OpcionesInicio,
    python_exe: str = sys.executable,
    raiz: Path | None = None,
) -> list[str]:
    """Construye el comando exacto para iniciar el modo elegido."""
    error = validar_opciones(opciones)
    if error is not None:
        raise ValueError(error)

    base = _raiz_repo() if raiz is None else Path(raiz)
    if opciones.modo in ("carrera_3d", "carrera_2d"):
        cmd = [python_exe, str(base / "carrera.py"), "--jugadores", str(opciones.jugadores)]
        if opciones.modo == "carrera_2d":
            cmd.append("--2d")
        if opciones.entrada == "camara":
            cmd.extend(["--camara", str(opciones.camara)])
        elif opciones.entrada == "video":
            cmd.extend(["--video", opciones.video.strip()])
        if opciones.entrada != "teclado":
            if opciones.dispositivo:
                cmd.extend(["--dispositivo", opciones.dispositivo])
            if opciones.rapido:
                cmd.append("--rapido")
        return cmd

    if opciones.modo == "externo":
        cmd = [python_exe, str(base / "jugar.py"), "--max-personas", str(opciones.jugadores)]
        if opciones.entrada == "camara":
            cmd.extend(["--camara", str(opciones.camara)])
        elif opciones.entrada == "video":
            cmd.extend(["--video", opciones.video.strip()])
        if opciones.dispositivo:
            cmd.extend(["--dispositivo", opciones.dispositivo])
        if opciones.rapido:
            cmd.append("--rapido")
        if opciones.sin_teclado:
            cmd.append("--sin-teclado")
        if opciones.sin_ventana:
            cmd.append("--sin-ventana")
        return cmd

    cmd = [
        python_exe,
        str(base / "herramientas" / "probar_camara.py"),
        "--max-personas",
        str(opciones.jugadores),
    ]
    if opciones.entrada == "camara":
        cmd.extend(["--camara", str(opciones.camara)])
    elif opciones.entrada == "video":
        cmd.extend(["--video", opciones.video.strip()])
    if opciones.dispositivo:
        cmd.extend(["--dispositivo", opciones.dispositivo])
    if opciones.solo_camara:
        cmd.append("--solo-camara")
    return cmd


class VentanaLanzador:
    """Ventana Tkinter para configurar modo, cámara y opciones antes de lanzar."""

    def __init__(self, detectar: Callable[[], list[CamaraDisponible]] = detectar_camaras) -> None:
        import tkinter as tk
        from tkinter import filedialog, ttk

        self._tk = tk
        self._ttk = ttk
        self._filedialog = filedialog
        self._detectar = detectar
        self._resultado: OpcionesInicio | None = None
        self._detectando = False

        self._ventana = tk.Tk()
        self._ventana.title("Movement · Lanzador")
        self._ventana.configure(bg="#0b1220")
        self._ventana.resizable(False, False)
        self._ventana.protocol("WM_DELETE_WINDOW", self._cancelar)

        self._modo_var = tk.StringVar(value="carrera_3d")
        self._entrada_var = tk.StringVar(value="teclado")
        self._camara_var = tk.StringVar(value="0")
        self._video_var = tk.StringVar(value="")
        self._jugadores_var = tk.IntVar(value=3)
        self._disp_label_var = tk.StringVar(value=DISPOSITIVOS[0][1])
        self._rapido_var = tk.BooleanVar(value=False)
        self._sin_teclado_var = tk.BooleanVar(value=False)
        self._sin_ventana_var = tk.BooleanVar(value=False)
        self._solo_camara_var = tk.BooleanVar(value=False)
        self._estado_cam_var = tk.StringVar(value="Buscando cámaras…")
        self._error_var = tk.StringVar(value="")
        self._comando_var = tk.StringVar(value="")

        self._construir_ui()
        self._ventana.bind("<Return>", lambda _e: self._iniciar())
        self._ventana.bind("<Escape>", lambda _e: self._cancelar())
        for var in (
            self._modo_var,
            self._entrada_var,
            self._camara_var,
            self._video_var,
            self._jugadores_var,
            self._disp_label_var,
            self._rapido_var,
            self._sin_teclado_var,
            self._sin_ventana_var,
            self._solo_camara_var,
        ):
            var.trace_add("write", lambda *_a: self._refrescar())

        self._refrescar()
        self._buscar_camaras_async()

    def _construir_ui(self) -> None:
        tk = self._tk
        ttk = self._ttk

        estilo = ttk.Style(self._ventana)
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        estilo.configure(
            "TCombobox",
            fieldbackground="#0d1d1b",
            background="#1d3a34",
            foreground="#eaf1fb",
        )

        marco = tk.Frame(
            self._ventana,
            bg="#142c29",
            padx=24,
            pady=18,
            highlightbackground="#50edbe",
            highlightthickness=2,
        )
        marco.pack(padx=18, pady=18, fill="both", expand=True)

        tk.Label(
            marco, text="M O V E M E N T", bg="#142c29", fg="#50edbe",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")
        tk.Label(
            marco, text="Elige modo y cámara", bg="#142c29", fg="#f3f2df",
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        # --- Bloque 1: Modo ---
        caja_modo = self._seccion(marco, "1. Modo de ejecución")
        for clave, titulo, desc in MODOS:
            fila = tk.Frame(caja_modo, bg="#0d1d1b")
            fila.pack(fill="x", pady=2)
            tk.Radiobutton(
                fila, text=titulo, value=clave, variable=self._modo_var,
                bg="#0d1d1b", fg="#eaf1fb", selectcolor="#1d3a34",
                activebackground="#0d1d1b", activeforeground="#ffffff",
                font=("Segoe UI", 10, "bold"), anchor="w", cursor="hand2",
            ).pack(side="left")
            tk.Label(
                fila, text=f"· {desc}", bg="#0d1d1b", fg="#9bb0c9", font=("Segoe UI", 9)
            ).pack(side="left", padx=(6, 0))

        # --- Bloque 2: Entrada y cámara ---
        caja_ent = self._seccion(marco, "2. Control y cámara")
        fila_ent = tk.Frame(caja_ent, bg="#0d1d1b")
        fila_ent.pack(fill="x", pady=(2, 6))
        self._radios_entrada: dict[str, tk.Radiobutton] = {}
        for clave, titulo in ENTRADAS:
            rb = tk.Radiobutton(
                fila_ent, text=titulo, value=clave, variable=self._entrada_var,
                bg="#0d1d1b", fg="#eaf1fb", selectcolor="#1d3a34",
                activebackground="#0d1d1b", activeforeground="#ffffff",
                font=("Segoe UI", 10, "bold"), cursor="hand2",
            )
            rb.pack(side="left", padx=(0, 16))
            self._radios_entrada[clave] = rb

        fila_cam = tk.Frame(caja_ent, bg="#0d1d1b")
        fila_cam.pack(fill="x", pady=2)
        tk.Label(
            fila_cam, text="Cámara:", bg="#0d1d1b", fg="#d1e6c4", width=9, anchor="w",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        self._combo_camara = ttk.Combobox(
            fila_cam, textvariable=self._camara_var, width=30
        )
        self._combo_camara.pack(side="left", padx=(0, 8))
        self._btn_detectar = tk.Button(
            fila_cam, text="Detectar cámaras", command=self._buscar_camaras_async,
            bg="#29453b", fg="#f3f2df", activebackground="#3d6a59",
            activeforeground="#ffffff", relief="flat", padx=10, pady=3,
            font=("Segoe UI", 9, "bold"), cursor="hand2",
        )
        self._btn_detectar.pack(side="left")

        tk.Label(
            caja_ent, textvariable=self._estado_cam_var, bg="#0d1d1b", fg="#ffd36b",
            font=("Segoe UI", 8), anchor="w",
        ).pack(fill="x", pady=(2, 6))

        fila_vid = tk.Frame(caja_ent, bg="#0d1d1b")
        fila_vid.pack(fill="x", pady=2)
        tk.Label(
            fila_vid, text="Vídeo:", bg="#0d1d1b", fg="#d1e6c4", width=9, anchor="w",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        self._entry_video = tk.Entry(
            fila_vid, textvariable=self._video_var, width=32,
            bg="#142c29", fg="#eaf1fb", insertbackground="#eaf1fb",
            relief="flat", font=("Segoe UI", 9),
        )
        self._entry_video.pack(side="left", padx=(0, 8), ipady=3)
        self._btn_video = tk.Button(
            fila_vid, text="Examinar…", command=self._elegir_video,
            bg="#29453b", fg="#f3f2df", activebackground="#3d6a59",
            activeforeground="#ffffff", relief="flat", padx=10, pady=3,
            font=("Segoe UI", 9, "bold"), cursor="hand2",
        )
        self._btn_video.pack(side="left")

        # --- Bloque 3: Opciones ---
        caja_opc = self._seccion(marco, "3. Opciones")
        fila_sup = tk.Frame(caja_opc, bg="#0d1d1b")
        fila_sup.pack(fill="x", pady=2)
        tk.Label(
            fila_sup, text="Jugadores:", bg="#0d1d1b", fg="#d1e6c4",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        for num in (1, 2, 3):
            tk.Radiobutton(
                fila_sup, text=str(num), value=num, variable=self._jugadores_var,
                bg="#0d1d1b", fg="#eaf1fb", selectcolor="#1d3a34",
                activebackground="#0d1d1b", font=("Segoe UI", 9, "bold"), cursor="hand2",
            ).pack(side="left", padx=4)

        tk.Label(
            fila_sup, text="Dispositivo:", bg="#0d1d1b", fg="#d1e6c4",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(18, 6))
        self._combo_disp = ttk.Combobox(
            fila_sup,
            textvariable=self._disp_label_var,
            values=[etq for _, etq in DISPOSITIVOS],
            state="readonly",
            width=22,
        )
        self._combo_disp.pack(side="left")

        fila_chk = tk.Frame(caja_opc, bg="#0d1d1b")
        fila_chk.pack(fill="x", pady=(6, 0))
        self._chk_rapido = self._check(
            fila_chk, "Modo rápido (baja latencia CPU)", self._rapido_var
        )
        self._chk_sin_teclado = self._check(
            fila_chk, "Sin enviar teclas", self._sin_teclado_var
        )
        self._chk_sin_ventana = self._check(
            fila_chk, "Sin vista previa", self._sin_ventana_var
        )
        self._chk_solo_camara = self._check(
            fila_chk, "Solo vídeo (sin modelo)", self._solo_camara_var
        )

        # --- Vista previa comando + acciones ---
        tk.Label(
            marco, textvariable=self._comando_var, bg="#0b1220", fg="#8fd4c0",
            font=("Consolas", 8), anchor="w", padx=10, pady=6, wraplength=540, justify="left",
        ).pack(fill="x", pady=(10, 4))

        tk.Label(
            marco, textvariable=self._error_var, bg="#142c29", fg="#ff9b8a",
            font=("Segoe UI", 9, "bold"), anchor="w",
        ).pack(fill="x")

        pie = tk.Frame(marco, bg="#142c29")
        pie.pack(fill="x", pady=(8, 0))
        tk.Button(
            pie, text="Salir (Esc)", command=self._cancelar,
            bg="#29453b", fg="#f3f2df", activebackground="#3d6a59",
            relief="flat", padx=14, pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2",
        ).pack(side="left")
        tk.Button(
            pie, text="INICIAR  →", command=self._iniciar,
            bg="#a4d295", fg="#142c29", activebackground="#c3e8b6",
            relief="flat", padx=24, pady=8, font=("Segoe UI", 11, "bold"), cursor="hand2",
        ).pack(side="right")

    def _seccion(self, padre, titulo: str):
        tk = self._tk
        tk.Label(
            padre, text=titulo, bg="#142c29", fg="#a4d295",
            font=("Segoe UI", 10, "bold"), anchor="w",
        ).pack(fill="x", pady=(8, 3))
        caja = tk.Frame(
            padre, bg="#0d1d1b", padx=12, pady=8,
            highlightbackground="#29453b", highlightthickness=1,
        )
        caja.pack(fill="x")
        return caja

    def _check(self, padre, texto: str, variable):
        tk = self._tk
        chk = tk.Checkbutton(
            padre, text=texto, variable=variable,
            bg="#0d1d1b", fg="#eaf1fb", selectcolor="#1d3a34",
            activebackground="#0d1d1b", activeforeground="#ffffff",
            font=("Segoe UI", 9), cursor="hand2",
        )
        chk.pack(side="left", padx=(0, 10))
        return chk

    def _buscar_camaras_async(self) -> None:
        if self._detectando:
            return
        self._detectando = True
        self._estado_cam_var.set("Buscando cámaras disponibles…")
        self._btn_detectar.configure(state="disabled")

        def tarea() -> None:
            try:
                encontradas = self._detectar()
            except Exception:
                encontradas = []
            try:
                self._ventana.after(0, lambda: self._aplicar_camaras(encontradas))
            except Exception:
                pass

        threading.Thread(target=tarea, name="lanzador-camaras", daemon=True).start()

    def _aplicar_camaras(self, encontradas: list[CamaraDisponible]) -> None:
        self._detectando = False
        self._btn_detectar.configure(state="normal")
        if encontradas:
            etiquetas = [cam.etiqueta for cam in encontradas]
            self._combo_camara.configure(values=etiquetas)
            actual = extraer_indice_camara(self._camara_var.get())
            coincide = next((c.etiqueta for c in encontradas if c.indice == actual), None)
            self._camara_var.set(coincide or etiquetas[0])
            plural = "cámara detectada" if len(encontradas) == 1 else "cámaras detectadas"
            self._estado_cam_var.set(f"{len(encontradas)} {plural}")
        else:
            self._combo_camara.configure(values=["0", "1", "2"])
            self._estado_cam_var.set(
                "Sin cámaras detectadas automáticamente · puedes escribir el índice (0, 1, …)"
            )
        self._refrescar()

    def _elegir_video(self) -> None:
        ruta = self._filedialog.askopenfilename(
            title="Seleccionar archivo de vídeo",
            filetypes=[("Vídeos", "*.mp4 *.avi *.mkv *.mov *.webm"), ("Todos", "*.*")],
        )
        if ruta:
            self._video_var.set(ruta)
            self._entrada_var.set("video")

    def _leer_opciones(self) -> OpcionesInicio | None:
        disp_map = {etq: clave for clave, etq in DISPOSITIVOS}
        indice_cam = extraer_indice_camara(self._camara_var.get())
        if self._entrada_var.get() == "camara" and indice_cam is None:
            return None
        return OpcionesInicio(
            modo=self._modo_var.get(),
            entrada=self._entrada_var.get(),
            camara=0 if indice_cam is None else indice_cam,
            video=self._video_var.get(),
            jugadores=self._jugadores_var.get(),
            dispositivo=disp_map.get(self._disp_label_var.get(), ""),
            rapido=self._rapido_var.get(),
            sin_teclado=self._sin_teclado_var.get(),
            sin_ventana=self._sin_ventana_var.get(),
            solo_camara=self._solo_camara_var.get(),
        )

    def _refrescar(self) -> None:
        modo = self._modo_var.get()
        requiere_video_o_cam = modo in ("externo", "diagnostico")
        if requiere_video_o_cam and self._entrada_var.get() == "teclado":
            self._entrada_var.set("camara")
            return

        self._radios_entrada["teclado"].configure(
            state="disabled" if requiere_video_o_cam else "normal"
        )
        ent = self._entrada_var.get()
        self._combo_camara.configure(state="normal" if ent == "camara" else "disabled")
        self._btn_detectar.configure(
            state="normal" if (ent == "camara" and not self._detectando) else "disabled"
        )
        self._entry_video.configure(state="normal" if ent == "video" else "disabled")
        self._btn_video.configure(state="normal" if ent == "video" else "disabled")

        usa_modelo = ent != "teclado"
        self._combo_disp.configure(state="readonly" if usa_modelo else "disabled")
        self._chk_rapido.configure(
            state="normal" if (modo != "diagnostico" and usa_modelo) else "disabled"
        )
        self._chk_sin_teclado.configure(state="normal" if modo == "externo" else "disabled")
        self._chk_sin_ventana.configure(state="normal" if modo == "externo" else "disabled")
        self._chk_solo_camara.configure(
            state="normal" if modo == "diagnostico" else "disabled"
        )

        opciones = self._leer_opciones()
        if opciones is None:
            self._error_var.set("Escribe un índice numérico de cámara válido (0, 1, …).")
            self._comando_var.set("")
            return
        error = validar_opciones(opciones)
        if error is not None:
            self._error_var.set(error)
            self._comando_var.set("")
            return
        self._error_var.set("")
        cmd = construir_comando(opciones, python_exe="python")
        # Mostrar ruta relativa al repositorio para que el comando sea fácil de leer.
        raiz = _raiz_repo()
        visibles = [
            str(Path(arg).relative_to(raiz)) if i == 1 and str(arg).startswith(str(raiz)) else arg
            for i, arg in enumerate(cmd)
        ]
        self._comando_var.set("Comando: " + subprocess.list2cmdline(visibles))

    def _iniciar(self) -> None:
        opciones = self._leer_opciones()
        if opciones is None:
            self._error_var.set("Escribe un índice numérico de cámara válido (0, 1, …).")
            return
        error = validar_opciones(opciones)
        if error is not None:
            self._error_var.set(error)
            return
        self._resultado = opciones
        self._ventana.destroy()

    def _cancelar(self) -> None:
        self._resultado = None
        self._ventana.destroy()

    def ejecutar(self) -> OpcionesInicio | None:
        self._ventana.mainloop()
        return self._resultado


def _menu_consola() -> OpcionesInicio | None:
    print("\n=== Movement · Menú de inicio ===")
    for idx, (_, titulo, desc) in enumerate(MODOS, start=1):
        print(f"  {idx}. {titulo} — {desc}")
    sel = input("Elige modo [1-4, Enter=1, q=salir]: ").strip().lower()
    if sel == "q":
        return None
    modo_idx = int(sel) - 1 if sel.isdigit() and 1 <= int(sel) <= len(MODOS) else 0
    modo = MODOS[modo_idx][0]

    if modo in ("externo", "diagnostico"):
        ent_sel = input("Entrada: 1) Cámara  2) Vídeo [1]: ").strip()
        entrada = "video" if ent_sel == "2" else "camara"
    else:
        ent_sel = input("Entrada: 1) Teclado  2) Cámara  3) Vídeo [1]: ").strip()
        entrada = {"2": "camara", "3": "video"}.get(ent_sel, "teclado")

    camara = 0
    video = ""
    if entrada == "camara":
        print("Buscando cámaras...")
        encontradas = detectar_camaras()
        if encontradas:
            for cam in encontradas:
                print(f"  - {cam.etiqueta}")
        else:
            print("  (no se detectaron cámaras automáticamente)")
        c_in = input(f"Índice de cámara [{encontradas[0].indice if encontradas else 0}]: ").strip()
        camara = int(c_in) if c_in.isdigit() else (encontradas[0].indice if encontradas else 0)
    elif entrada == "video":
        video = input("Ruta del vídeo (ej. muestras/tres.mp4): ").strip()

    j_in = input("Jugadores [1-3, Enter=3]: ").strip()
    jugadores = int(j_in) if j_in in ("1", "2", "3") else 3

    disp = ""
    rapido = False
    if entrada != "teclado":
        disp = input("Dispositivo (Enter=config.yaml, cpu, cuda): ").strip()
        if modo != "diagnostico":
            rapido = input("¿Modo rápido CPU? (s/N): ").strip().lower() == "s"

    sin_teclado = False
    sin_ventana = False
    solo_camara = False
    if modo == "externo":
        sin_teclado = input("¿Sin enviar teclas? (s/N): ").strip().lower() == "s"
        sin_ventana = input("¿Sin ventana previa? (s/N): ").strip().lower() == "s"
    elif modo == "diagnostico":
        solo_camara = input("¿Solo vídeo sin modelo YOLO? (s/N): ").strip().lower() == "s"

    opciones = OpcionesInicio(
        modo=modo,
        entrada=entrada,
        camara=camara,
        video=video,
        jugadores=jugadores,
        dispositivo=disp,
        rapido=rapido,
        sin_teclado=sin_teclado,
        sin_ventana=sin_ventana,
        solo_camara=solo_camara,
    )
    error = validar_opciones(opciones)
    if error is not None:
        print(f"Error: {error}")
        return None
    return opciones


def _parsear(argumentos: list[str] | None = None) -> argparse.Namespace:
    analizador = argparse.ArgumentParser(
        prog="iniciar",
        description="Menú interactivo para elegir modo, cámara y opciones de Movement.",
    )
    analizador.add_argument(
        "--consola",
        action="store_true",
        help="Muestra el menú en terminal en lugar de abrir la ventana gráfica",
    )
    return analizador.parse_args(argumentos)


def main(argumentos: list[str] | None = None) -> int:
    args = _parsear(argumentos)
    opciones: OpcionesInicio | None = None
    if args.consola:
        opciones = _menu_consola()
    else:
        try:
            opciones = VentanaLanzador().ejecutar()
        except Exception:
            opciones = _menu_consola()

    if opciones is None:
        return 0

    raiz = _raiz_repo()
    cmd = construir_comando(opciones, raiz=raiz)
    return subprocess.run(cmd, cwd=raiz, check=False).returncode
