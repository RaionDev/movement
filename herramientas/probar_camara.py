"""Herramienta de diagnostico: mira lo que ve la camara y que accion decidiria.

No envia ninguna tecla al sistema: sirve para comprobar la camara, verificar
que YOLO-pose detecta a los jugadores y ajustar los umbrales viendo en vivo
cuanto falta para que cada gesto se dispare.

Uso:
    python herramientas/probar_camara.py                 # diagnostico completo
    python herramientas/probar_camara.py --solo-camara   # solo video, sin modelo
    python herramientas/probar_camara.py --video demo.mp4
    python herramientas/probar_camara.py --camara 1 --dispositivo cuda
"""
from __future__ import annotations

import argparse
import logging
import sys
import time
from dataclasses import replace
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from movement.aplicacion.dto import ConfiguracionApp  # noqa: E402
from movement.entorno import verificar_python  # noqa: E402
from movement.infraestructura.configuracion import ConfiguracionYaml  # noqa: E402
from movement.infraestructura.contenedor import Contenedor  # noqa: E402

_RUTA_CONFIG = RAIZ / "config" / "config.yaml"


def _parsear(argumentos: list[str] | None = None) -> argparse.Namespace:
    analizador = argparse.ArgumentParser(
        prog="probar_camara",
        description="Vista previa de la camara con la accion que se ejecutaria.",
    )
    analizador.add_argument("--config", type=Path, help="Archivo YAML alternativo")
    analizador.add_argument("--camara", type=int, help="Indice de la camara")
    analizador.add_argument("--video", type=str, help="Archivo de video en vez de la camara")
    analizador.add_argument("--pesos", type=str, help="Pesos de YOLO-pose")
    analizador.add_argument("--dispositivo", type=str, help="cpu, cuda o cuda:0")
    analizador.add_argument("--max-personas", type=int, help="Jugadores a considerar")
    analizador.add_argument(
        "--solo-camara",
        action="store_true",
        help="Muestra el video sin cargar el modelo (para verificar la camara)",
    )
    analizador.add_argument("--debug", action="store_true", help="Registro detallado")
    return analizador.parse_args(argumentos)


def _configuracion(args: argparse.Namespace) -> ConfiguracionApp:
    ruta = args.config or (_RUTA_CONFIG if _RUTA_CONFIG.exists() else None)
    cfg = ConfiguracionYaml(ruta).cargar()

    cambios_modelo = {}
    if args.pesos:
        cambios_modelo["pesos"] = args.pesos
    if args.dispositivo:
        cambios_modelo["dispositivo"] = args.dispositivo
    if args.max_personas:
        cambios_modelo["max_personas"] = args.max_personas

    return replace(
        cfg,
        camara=cfg.camara if args.camara is None else replace(cfg.camara, indice=args.camara),
        modelo=replace(cfg.modelo, **cambios_modelo) if cambios_modelo else cfg.modelo,
        consenso=(
            replace(cfg.consenso, max_personas=args.max_personas)
            if args.max_personas
            else cfg.consenso
        ),
        teclado=replace(cfg.teclado, activo=False),  # el diagnostico nunca teclea
        mostrar_ventana=True,
    )


def _solo_camara(configuracion: ConfiguracionApp, ruta_video: str | None) -> int:
    """Muestra el video crudo con FPS: descarta problemas de camara antes que nada."""
    import cv2

    contenedor = Contenedor(configuracion, ruta_video=ruta_video)
    fuente = contenedor.construir_fuente()
    titulo = "Movement - solo camara ([q] salir)"
    marcas: list[float] = []

    print("Mostrando el video crudo. Pulsa 'q' para salir.")
    try:
        for imagen in fuente.fotogramas():
            marcas.append(time.perf_counter())
            del marcas[:-30]
            fps = (
                (len(marcas) - 1) / (marcas[-1] - marcas[0])
                if len(marcas) > 1 and marcas[-1] > marcas[0]
                else 0.0
            )
            alto, ancho = imagen.shape[:2]
            cv2.putText(
                imagen,
                f"{ancho}x{alto}  FPS: {fps:4.1f}",
                (16, 36),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (80, 230, 120),
                2,
            )
            cv2.imshow(titulo, imagen)
            if (cv2.waitKey(1) & 0xFF) in (27, ord("q")):
                break
    finally:
        fuente.cerrar()
        cv2.destroyAllWindows()
    return 0


def main(argumentos: list[str] | None = None) -> int:
    args = _parsear(argumentos)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    try:
        verificar_python()
        configuracion = _configuracion(args)
        if args.solo_camara:
            return _solo_camara(configuracion, args.video)

        contenedor = Contenedor(configuracion, ruta_video=args.video, diagnostico=True)
        caso_uso = contenedor.construir_caso_uso()
        print(
            "Diagnostico activo (no se envian teclas).\n"
            "  Colocate en postura neutra unos segundos para calibrar.\n"
            "  Las barras muestran cuanto falta para disparar cada gesto.\n"
            "  Teclas: [q] salir  [r] recalibrar"
        )
        caso_uso.ejecutar()
    except KeyboardInterrupt:
        print("\nInterrumpido por el usuario.")
    except (RuntimeError, FileNotFoundError, ValueError) as error:
        logging.getLogger("movement").error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
