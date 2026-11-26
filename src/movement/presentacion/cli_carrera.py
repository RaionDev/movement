"""Línea de comandos del videojuego propio (`python carrera.py`)."""

from __future__ import annotations

import argparse
import logging
from dataclasses import replace
from pathlib import Path

from ..entorno import verificar_python

_RUTA_CONFIG_POR_DEFECTO = Path("config/config.yaml")


def _parsear(argumentos: list[str] | None = None) -> argparse.Namespace:
    analizador = argparse.ArgumentParser(
        prog="carrera",
        description="Movement: carrera de hasta tres corredores, por teclado o por cámara.",
    )
    analizador.add_argument("--jugadores", type=int, choices=(1, 2, 3), default=3)
    analizador.add_argument(
        "--camara",
        type=int,
        nargs="?",
        const=-1,
        metavar="INDICE",
        help="Cada persona frente a la cámara controla su corredor. "
        "Sin índice usa el de config/config.yaml",
    )
    analizador.add_argument("--video", type=str, help="Archivo de video en lugar de la cámara")
    analizador.add_argument("--config", type=Path, help="Ruta del archivo YAML de configuración")
    analizador.add_argument("--pesos", type=str, help="Pesos de YOLO-pose, p. ej. yolo11s-pose.pt")
    analizador.add_argument("--dispositivo", type=str, help="cpu, cuda o cuda:0")
    return analizador.parse_args(argumentos)


def main(argumentos: list[str] | None = None) -> int:
    args = _parsear(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        verificar_python()
    except RuntimeError as error:
        logging.getLogger("movement").error("%s", error)
        return 1

    from ..infraestructura.contenedor import construir_carrera

    configuracion = None
    if args.camara is not None or args.video:
        # La configuración solo hace falta con cámara: YAML y modelo no se tocan
        # al jugar por teclado.
        from ..infraestructura.configuracion import ConfiguracionYaml

        ruta = args.config or (
            _RUTA_CONFIG_POR_DEFECTO if _RUTA_CONFIG_POR_DEFECTO.exists() else None
        )
        configuracion = ConfiguracionYaml(ruta).cargar()
        if args.camara is not None and args.camara >= 0:
            configuracion = replace(
                configuracion, camara=replace(configuracion.camara, indice=args.camara)
            )
        cambios = {
            clave: valor
            for clave, valor in (("pesos", args.pesos), ("dispositivo", args.dispositivo))
            if valor
        }
        # Tres jugadores más quien pase por detrás: el detector no debe quedarse corto.
        cambios["max_personas"] = max(configuracion.modelo.max_personas, args.jugadores)
        configuracion = replace(configuracion, modelo=replace(configuracion.modelo, **cambios))

    construir_carrera(
        args.jugadores,
        camara=args.camara is not None,
        configuracion=configuracion,
        ruta_video=args.video,
    ).ejecutar()
    return 0
