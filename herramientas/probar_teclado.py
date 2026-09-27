"""Comprueba que las teclas llegan al juego, sin usar la camara.

Es el primer paso para probar con un juego real: si esta herramienta no mueve
al personaje, el problema esta en el envio de teclas (foco de ventana o
permisos) y no en la deteccion de pose.

Uso:
    python herramientas/probar_teclado.py                  # secuencia completa
    python herramientas/probar_teclado.py --accion saltar  # una sola accion
    python herramientas/probar_teclado.py --repeticiones 3 --pausa 1.5
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from movement.dominio.valores import Accion  # noqa: E402
from movement.entorno import verificar_python  # noqa: E402
from movement.infraestructura.configuracion import ConfiguracionYaml  # noqa: E402
from movement.infraestructura.teclado import TecladoDirectInput  # noqa: E402

_RUTA_CONFIG = RAIZ / "config" / "config.yaml"
_SECUENCIA = (Accion.IZQUIERDA, Accion.DERECHA, Accion.SALTAR, Accion.AGACHARSE)


def _parsear(argumentos: list[str] | None = None) -> argparse.Namespace:
    analizador = argparse.ArgumentParser(
        prog="probar_teclado",
        description="Envia las teclas del juego para verificar que llegan.",
    )
    analizador.add_argument("--config", type=Path, help="Archivo YAML alternativo")
    analizador.add_argument(
        "--accion",
        choices=[accion.value for accion in _SECUENCIA],
        help="Envia solo esta accion en lugar de la secuencia completa",
    )
    analizador.add_argument("--repeticiones", type=int, default=1, help="Vueltas a la secuencia")
    analizador.add_argument("--pausa", type=float, default=1.2, help="Segundos entre teclas")
    analizador.add_argument(
        "--cuenta-atras", type=float, default=5.0, help="Segundos para enfocar el juego"
    )
    return analizador.parse_args(argumentos)


def main(argumentos: list[str] | None = None) -> int:
    args = _parsear(argumentos)
    try:
        verificar_python()
        ruta = args.config or (_RUTA_CONFIG if _RUTA_CONFIG.exists() else None)
        configuracion = ConfiguracionYaml(ruta).cargar()
        controlador = TecladoDirectInput(configuracion.teclado)
    except (RuntimeError, FileNotFoundError, ValueError, ImportError) as error:
        print(f"ERROR: {error}")
        return 1

    acciones = (Accion(args.accion),) if args.accion else _SECUENCIA
    teclas = ", ".join(f"{a.value}={configuracion.teclado.teclas.get(a.value)}" for a in acciones)
    print(f"Modo '{configuracion.teclado.modo}'. Teclas: {teclas}")
    print("Haz clic AHORA en la ventana del juego. Empiezo en...")

    for restante in range(int(args.cuenta_atras), 0, -1):
        print(f"  {restante}")
        time.sleep(1.0)

    try:
        for vuelta in range(max(args.repeticiones, 1)):
            for accion in acciones:
                print(f"  [{vuelta + 1}] -> {accion.value.upper()}")
                controlador.aplicar(accion)
                time.sleep(args.pausa)
                # Se vuelve a neutro para que el modo 'pulso' registre el cambio.
                controlador.aplicar(Accion.NINGUNA)
    except KeyboardInterrupt:
        print("\nInterrumpido por el usuario.")
    finally:
        controlador.soltar_todo()

    print(
        "\nSi el personaje no reacciono, revisa:\n"
        "  1. El juego debe tener el foco (haz clic en su ventana, no en la consola).\n"
        "  2. Si el juego o el emulador corre como administrador, abre esta consola\n"
        "     tambien como administrador: Windows bloquea el envio de teclas desde\n"
        "     un proceso con menos privilegios.\n"
        "  3. Comprueba que el juego usa las flechas; si no, cambia 'teclado.teclas'\n"
        "     en config/config.yaml."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
