"""Utilidades de Windows (user32 via ctypes) para la vista previa.

La vista previa comparte pantalla con el juego, y en Windows las pulsaciones
sinteticas van siempre a la ventana activa. Si la ventana de OpenCV toma el
foco, el juego deja de recibir las teclas aunque la deteccion funcione
perfectamente. Aqui se marca esa ventana como "no activable" y se consulta
quien tiene el foco para poder avisar al usuario.

Tambien expone atajos de teclado globales: como la ventana no puede recibir el
foco, `cv2.waitKey` nunca ve una tecla, y los comandos de la sesion tienen que
leerse directamente del estado del teclado.

Fuera de Windows todas las funciones son inocuas.
"""
from __future__ import annotations

import sys

_WS_EX_NOACTIVATE = 0x08000000
_GWL_EXSTYLE = -20
_LONGITUD_TITULO = 256


def es_windows(plataforma: str | None = None) -> bool:
    return (plataforma or sys.platform).startswith("win")


def _user32():
    """Devuelve user32 o None si la API no esta disponible."""
    if not es_windows():
        return None
    try:
        import ctypes

        return ctypes.windll.user32
    except (ImportError, AttributeError, OSError):  # pragma: no cover - solo Windows
        return None


def hacer_no_activable(titulo: str) -> bool:
    """Impide que la ventana reciba el foco, incluso al hacerle clic.

    Devuelve True si se pudo aplicar. Con WS_EX_NOACTIVATE la ventana sigue
    siendo visible y se puede arrastrar, pero nunca le roba el foco al juego.
    """
    user32 = _user32()
    if user32 is None:
        return False
    try:
        ventana = user32.FindWindowW(None, titulo)
        if not ventana:
            return False
        estilo = user32.GetWindowLongW(ventana, _GWL_EXSTYLE)
        user32.SetWindowLongW(ventana, _GWL_EXSTYLE, estilo | _WS_EX_NOACTIVATE)
        return True
    except Exception:  # pragma: no cover - la vista previa nunca debe tumbar la sesion
        return False


def titulo_ventana_activa() -> str:
    """Titulo de la ventana que tiene el foco, o cadena vacia si no se sabe."""
    user32 = _user32()
    if user32 is None:
        return ""
    try:
        import ctypes

        ventana = user32.GetForegroundWindow()
        if not ventana:
            return ""
        bufer = ctypes.create_unicode_buffer(_LONGITUD_TITULO)
        user32.GetWindowTextW(ventana, bufer, _LONGITUD_TITULO)
        return bufer.value
    except Exception:  # pragma: no cover
        return ""


def recortar(titulo: str, maximo: int = 28) -> str:
    """Acorta un titulo largo para que quepa en el panel de la ventana."""
    if not titulo:
        return "desconocida"
    return titulo if len(titulo) <= maximo else titulo[: maximo - 3] + "..."


# Codigos de tecla virtual de Windows para los atajos de la sesion.
VK_F8 = 0x77
VK_F9 = 0x78
VK_F10 = 0x79

_estado_previo: dict[int, bool] = {}


def tecla_pulsada(codigo_virtual: int) -> bool:
    """True solo en el momento en que la tecla pasa de suelta a pulsada.

    Se consulta el estado global del teclado porque la vista previa no tiene
    foco: es la unica forma de que los atajos funcionen mientras juegas.
    """
    user32 = _user32()
    if user32 is None:
        return False
    try:
        # El bit mas significativo indica que la tecla esta pulsada ahora mismo.
        pulsada = bool(user32.GetAsyncKeyState(codigo_virtual) & 0x8000)
    except Exception:  # pragma: no cover
        return False

    flanco = pulsada and not _estado_previo.get(codigo_virtual, False)
    _estado_previo[codigo_virtual] = pulsada
    return flanco


def reiniciar_atajos() -> None:
    """Olvida el estado de las teclas (util entre sesiones y en pruebas)."""
    _estado_previo.clear()
