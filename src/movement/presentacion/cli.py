"""Interfaz de linea de comandos de la aplicacion."""
from __future__ import annotations

import argparse
import logging
from dataclasses import replace
from pathlib import Path

from ..aplicacion.dto import ConfiguracionApp
from ..entorno import verificar_python
from ..infraestructura.configuracion import ConfiguracionYaml
from ..infraestructura.contenedor import Contenedor

_RUTA_CONFIG_POR_DEFECTO = Path("config/config.yaml")


def _parsear(argumentos: list[str] | None = None) -> argparse.Namespace:
    analizador = argparse.ArgumentParser(
        prog="movement",
        description="Controla Subway Surfers con los movimientos de 1 a 3 personas.",
    )
    analizador.add_argument("--config", type=Path, help="Ruta del archivo YAML de configuracion")
    analizador.add_argument("--camara", type=int, help="Indice de la camara a usar")
    analizador.add_argument("--video", type=str, help="Archivo de video en lugar de la camara")
    analizador.add_argument(
        "--pesos", type=str, help="Pesos de YOLO-pose (por ej. yolo11s-pose.pt)"
    )
    analizador.add_argument("--dispositivo", type=str, help="cpu, cuda o cuda:0")
    analizador.add_argument(
        "--max-personas", type=int, help="Cantidad maxima de jugadores a considerar"
    )
    analizador.add_argument(
        "--sin-teclado",
        action="store_true",
        help="Analiza y muestra el resultado sin enviar teclas al sistema",
    )
    analizador.add_argument(
        "--sin-ventana", action="store_true", help="Ejecuta sin ventana grafica"
    )
    analizador.add_argument(
        "--retraso-inicio",
        type=float,
        help="Segundos antes de empezar a teclear, para enfocar la ventana del juego",
    )
    analizador.add_argument(
        "--rapido",
        action="store_true",
        help="Prioriza la latencia: menos resolucion, modelo mas pequeno y sin ventana",
    )
    analizador.add_argument("--debug", action="store_true", help="Registro detallado")
    return analizador.parse_args(argumentos)


def _aplicar_argumentos(cfg: ConfiguracionApp, args: argparse.Namespace) -> ConfiguracionApp:
    """Los argumentos de consola tienen prioridad sobre el archivo YAML."""
    camara = cfg.camara if args.camara is None else replace(cfg.camara, indice=args.camara)

    cambios_modelo = {}
    if args.pesos:
        cambios_modelo["pesos"] = args.pesos
    if args.dispositivo:
        cambios_modelo["dispositivo"] = args.dispositivo
    if args.max_personas:
        cambios_modelo["max_personas"] = args.max_personas
    modelo = replace(cfg.modelo, **cambios_modelo) if cambios_modelo else cfg.modelo

    consenso = (
        replace(cfg.consenso, max_personas=args.max_personas) if args.max_personas else cfg.consenso
    )
    cambios_teclado = {}
    if args.sin_teclado:
        cambios_teclado["activo"] = False
    if args.retraso_inicio is not None:
        cambios_teclado["retraso_inicio"] = args.retraso_inicio
    teclado = replace(cfg.teclado, **cambios_teclado) if cambios_teclado else cfg.teclado

    ajustada = replace(
        cfg,
        camara=camara,
        modelo=modelo,
        consenso=consenso,
        teclado=teclado,
        mostrar_ventana=cfg.mostrar_ventana and not args.sin_ventana,
    )
    return _preset_rapido(ajustada) if args.rapido else ajustada


def _preset_rapido(cfg: ConfiguracionApp) -> ConfiguracionApp:
    """Todo lo que baja la latencia a costa de precision y de la vista previa.

    Analizar menos pixeles es lo que mas acorta el tiempo por fotograma, y
    dibujar la ventana cuesta varios milisegundos que se suman a cada accion.
    """
    return replace(
        cfg,
        camara=replace(cfg.camara, ancho=640, alto=480),
        modelo=replace(cfg.modelo, tamano_entrada=416),
        mostrar_ventana=False,
    )


def main(argumentos: list[str] | None = None) -> int:
    args = _parsear(argumentos)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    try:
        verificar_python()
    except RuntimeError as error:
        logging.getLogger("movement").error("%s", error)
        return 1

    ruta = args.config or (_RUTA_CONFIG_POR_DEFECTO if _RUTA_CONFIG_POR_DEFECTO.exists() else None)
    configuracion = _aplicar_argumentos(ConfiguracionYaml(ruta).cargar(), args)

    contenedor = Contenedor(configuracion, ruta_video=args.video)
    caso_uso = contenedor.construir_caso_uso()

    registro = logging.getLogger("movement")
    registro.info("Iniciando. Colocate frente a la camara en postura neutra para calibrar.")
    if configuracion.teclado.activo and configuracion.teclado.retraso_inicio > 0:
        registro.info(
            "Tienes %.0f s para hacer clic en la ventana del juego antes de que "
            "empiecen a enviarse teclas.",
            configuracion.teclado.retraso_inicio,
        )
    try:
        caso_uso.ejecutar()
    except KeyboardInterrupt:
        logging.getLogger("movement").info("Interrumpido por el usuario.")
    except (RuntimeError, FileNotFoundError) as error:
        logging.getLogger("movement").error("%s", error)
        return 1
    return 0
