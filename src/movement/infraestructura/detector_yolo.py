"""Adaptador de DetectorPose sobre Ultralytics YOLO-pose con seguimiento."""
from __future__ import annotations

from ..aplicacion.dto import ConfiguracionModelo
from ..dominio.entidades import FotogramaAnalizado, PersonaDetectada, Pose, Punto, PuntoClave
from ..dominio.puertos import DetectorPose, Imagen

_TOTAL_PUNTOS = len(PuntoClave)


def _dejar_un_nucleo_libre() -> None:
    """En CPU el modelo usa todos los núcleos y deja sin ninguno a la ventana.

    El juego dibuja en el hilo principal: con todos los núcleos ocupados por la
    inferencia, la ventana se atascaba a ratos aunque el análisis fuera fluido.
    Un núcleo menos apenas se nota en los fps del modelo.
    """
    import os

    import torch

    nucleos = os.cpu_count() or 2
    if nucleos > 2:
        torch.set_num_threads(nucleos - 1)


class DetectorYoloPose(DetectorPose):
    """Detecta poses COCO-17 y mantiene la identidad de cada persona.

    Usa `model.track` para que los identificadores sobrevivan entre fotogramas;
    sin identidad estable no se podria calibrar a cada jugador por separado.
    """

    def __init__(self, configuracion: ConfiguracionModelo) -> None:
        from ultralytics import YOLO  # importacion diferida: carga lenta

        self._configuracion = configuracion
        self._modelo = YOLO(configuracion.pesos)
        if configuracion.dispositivo:
            self._modelo.to(configuracion.dispositivo)
        if not str(configuracion.dispositivo or "cpu").startswith("cuda"):
            _dejar_un_nucleo_libre()

    def analizar(self, imagen: Imagen, indice: int, marca_tiempo: float) -> FotogramaAnalizado:
        cfg = self._configuracion
        alto, ancho = imagen.shape[:2]

        resultados = self._modelo.track(
            imagen,
            persist=True,
            tracker=cfg.rastreador,
            conf=cfg.confianza_minima,
            iou=cfg.iou,
            imgsz=cfg.tamano_entrada,
            max_det=max(cfg.max_personas * 2, cfg.max_personas),
            classes=[0],  # unicamente la clase "persona"
            verbose=cfg.verbose,
        )

        personas = self._extraer(resultados[0]) if resultados else []
        return FotogramaAnalizado(
            indice=indice,
            marca_tiempo=marca_tiempo,
            personas=personas,
            ancho=ancho,
            alto=alto,
        )

    def _extraer(self, resultado) -> list[PersonaDetectada]:
        puntos_clave = getattr(resultado, "keypoints", None)
        if puntos_clave is None or puntos_clave.xy is None:
            return []

        coordenadas = puntos_clave.xy.cpu().numpy()
        confianzas = (
            puntos_clave.conf.cpu().numpy() if puntos_clave.conf is not None else None
        )

        cajas = getattr(resultado, "boxes", None)
        ids = self._ids(cajas, len(coordenadas))
        conf_cajas = (
            cajas.conf.cpu().numpy() if cajas is not None and cajas.conf is not None else None
        )
        xyxy = cajas.xyxy.cpu().numpy() if cajas is not None and cajas.xyxy is not None else None

        personas: list[PersonaDetectada] = []
        for posicion, esqueleto in enumerate(coordenadas):
            if len(esqueleto) != _TOTAL_PUNTOS:
                continue
            conf_puntos = confianzas[posicion] if confianzas is not None else None
            pose = Pose(
                puntos=[
                    Punto(
                        x=float(punto[0]),
                        y=float(punto[1]),
                        confianza=float(conf_puntos[i]) if conf_puntos is not None else 1.0,
                    )
                    for i, punto in enumerate(esqueleto)
                ]
            )
            personas.append(
                PersonaDetectada(
                    id_seguimiento=ids[posicion],
                    pose=pose,
                    confianza=float(conf_cajas[posicion]) if conf_cajas is not None else 1.0,
                    caja=tuple(float(v) for v in xyxy[posicion]) if xyxy is not None else None,
                )
            )
        return personas

    @staticmethod
    def _ids(cajas, cantidad: int) -> list[int]:
        """Identificadores del rastreador; si no hay, numeros negativos por orden.

        ByteTrack tarda un fotograma en confirmar cada pista y entretanto no da
        identificador. Numerar por orden del detector con 0, 1, 2... chocaba con
        los identificadores reales (que empiezan en 1) y mezclaba la calibracion
        de dos personas; los negativos dejan claro que son anonimos.
        """
        if cajas is not None and getattr(cajas, "id", None) is not None:
            return [int(valor) for valor in cajas.id.cpu().numpy()]
        return [-(posicion + 1) for posicion in range(cantidad)]

    def cerrar(self) -> None:
        self._modelo = None
