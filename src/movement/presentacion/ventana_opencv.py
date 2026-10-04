"""Presentador con ventana de OpenCV: esqueletos, senales y accion vigente."""
from __future__ import annotations

from typing import Any, Callable

import cv2

from ..aplicacion.dto import EstadoSesion
from ..aplicacion.puertos import Presentador
from ..dominio.entidades import ESQUELETO, PersonaDetectada, PuntoClave
from ..dominio.valores import Accion
from .windows_api import (
    VK_F8,
    VK_F9,
    VK_F10,
    hacer_no_activable,
    recortar,
    tecla_pulsada,
    titulo_ventana_activa,
)

_COLORES_ACCION: dict[Accion, tuple[int, int, int]] = {
    Accion.NINGUNA: (160, 160, 160),
    Accion.IZQUIERDA: (255, 170, 60),
    Accion.DERECHA: (60, 200, 255),
    Accion.SALTAR: (80, 230, 120),
    Accion.AGACHARSE: (180, 120, 255),
    Accion.ESPACIO: (80, 220, 255),
}
_CONFIANZA_DIBUJO = 0.3
_FUENTE = cv2.FONT_HERSHEY_SIMPLEX


class VentanaOpenCV(Presentador):
    """Dibuja el estado sobre el fotograma y atiende las teclas de control."""

    def __init__(
        self,
        titulo: str = "Movement - control por pose",
        al_recalibrar: Callable[[], None] | None = None,
        al_alternar_teclado: Callable[[], bool] | None = None,
        siempre_encima: bool = True,
    ) -> None:
        self._titulo = titulo
        self._al_recalibrar = al_recalibrar
        self._al_alternar_teclado = al_alternar_teclado
        self._siempre_encima = siempre_encima
        self._ventana_creada = False
        self._aviso_foco_mostrado = False

    def mostrar(self, imagen: Any, estado: EstadoSesion) -> bool:
        lienzo = imagen.copy()
        acciones = {lectura.id_seguimiento: lectura.accion for lectura in estado.lecturas}
        for persona in estado.fotograma.personas:
            accion = acciones.get(persona.id_seguimiento, Accion.NINGUNA)
            self._dibujar_persona(lienzo, persona, accion)

        self._dibujar_panel(lienzo, estado)

        if not self._ventana_creada:
            cv2.namedWindow(self._titulo, cv2.WINDOW_NORMAL)
            if self._siempre_encima:
                cv2.setWindowProperty(self._titulo, cv2.WND_PROP_TOPMOST, 1)
            cv2.imshow(self._titulo, lienzo)
            # Hay que esperar a que la ventana exista para poder marcarla como no
            # activable; si no, se queda con el foco y el juego no recibe teclas.
            cv2.waitKey(1)
            hacer_no_activable(self._titulo)
            self._ventana_creada = True
        cv2.imshow(self._titulo, lienzo)
        return self._atender_teclas()

    def _atender_teclas(self) -> bool:
        # waitKey es obligatorio para que OpenCV redibuje, pero solo entrega
        # teclas si la ventana tiene el foco, y aqui nunca lo tiene: los atajos
        # reales se leen del teclado global.
        tecla = cv2.waitKey(1) & 0xFF
        if tecla in (27, ord("q")):
            return False
        if tecla == ord("r") and self._al_recalibrar is not None:
            self._al_recalibrar()
        elif tecla == ord("t") and self._al_alternar_teclado is not None:
            self._al_alternar_teclado()

        return self._atender_atajos_globales()

    def _atender_atajos_globales(self) -> bool:
        """F8 salir, F9 recalibrar, F10 teclado: funcionan sin foco."""
        if tecla_pulsada(VK_F8):
            return False
        if tecla_pulsada(VK_F9) and self._al_recalibrar is not None:
            self._al_recalibrar()
            print("Recalibrado: quedate quieto un momento en postura neutra.")
        if tecla_pulsada(VK_F10) and self._al_alternar_teclado is not None:
            activo = self._al_alternar_teclado()
            print(f"Envio de teclas: {'activado' if activo else 'desactivado'}")
        return True

    def _dibujar_persona(self, lienzo: Any, persona: PersonaDetectada, accion: Accion) -> None:
        color = _COLORES_ACCION[accion]
        pose = persona.pose

        for origen, destino in ESQUELETO:
            a, b = pose.punto(PuntoClave(origen)), pose.punto(PuntoClave(destino))
            if a.confianza < _CONFIANZA_DIBUJO or b.confianza < _CONFIANZA_DIBUJO:
                continue
            cv2.line(lienzo, (int(a.x), int(a.y)), (int(b.x), int(b.y)), color, 2)

        for punto in pose.puntos:
            if punto.confianza >= _CONFIANZA_DIBUJO:
                cv2.circle(lienzo, (int(punto.x), int(punto.y)), 3, color, -1)

        if persona.caja is not None:
            x1, y1, x2, y2 = (int(v) for v in persona.caja)
            cv2.rectangle(lienzo, (x1, y1), (x2, y2), color, 1)
            etiqueta = f"#{persona.id_seguimiento} {accion.value}"
            cv2.putText(lienzo, etiqueta, (x1, max(y1 - 8, 14)), _FUENTE, 0.6, color, 2)

    def _dibujar_panel(self, lienzo: Any, estado: EstadoSesion) -> None:
        alto, ancho = lienzo.shape[:2]
        superposicion = lienzo.copy()
        cv2.rectangle(superposicion, (0, 0), (ancho, 96), (18, 18, 18), -1)
        cv2.addWeighted(superposicion, 0.65, lienzo, 0.35, 0, lienzo)

        color = _COLORES_ACCION[estado.accion_emitida]
        emitidas = (
            " + ".join(accion.value.upper() for accion in estado.acciones_emitidas)
            or Accion.NINGUNA.value.upper()
        )
        cv2.putText(lienzo, f"ACCION: {emitidas}", (16, 36), _FUENTE, 0.9, color, 2)
        if estado.aviso_gesto:
            cv2.putText(
                lienzo, estado.aviso_gesto, (16, alto // 2 - 32),
                _FUENTE, 0.7, (60, 200, 255), 2,
            )
        if any(not lectura.calibrada for lectura in estado.lecturas):
            progreso = min(lectura.progreso_calibracion for lectura in estado.lecturas)
            cv2.putText(
                lienzo,
                f"CALIBRANDO {progreso:.0%}: quedate quieto en postura normal",
                (16, alto // 2),
                _FUENTE,
                0.8,
                (60, 200, 255),
                2,
            )

        if estado.segundos_para_activar > 0:
            cv2.putText(
                lienzo,
                f"Enfoca el juego: {estado.segundos_para_activar:3.0f}s",
                (ancho - 300, 36),
                _FUENTE,
                0.8,
                (60, 200, 255),
                2,
            )

        self._dibujar_foco(lienzo, ancho)

        estado_teclado = "ON" if estado.teclado_activo else "OFF"
        cv2.putText(
            lienzo,
            f"Personas: {estado.personas}  |  {estado.consenso.explicacion}",
            (16, 62),
            _FUENTE,
            0.55,
            (235, 235, 235),
            1,
        )
        cv2.putText(
            lienzo,
            f"FPS: {estado.fps:4.1f} ({estado.ms_proceso:3.0f} ms)  |  "
            f"Teclado: {estado_teclado}  |  "
            "[F8] salir  [F9] recalibrar  [F10] teclado",
            (16, 86),
            _FUENTE,
            0.5,
            (190, 190, 190),
            1,
        )

        for fila, lectura in enumerate(estado.lecturas):
            senal = lectura.senal
            texto = (
                f"#{lectura.id_seguimiento} x={senal.desplazamiento_x:+.2f} "
                f"y={senal.desplazamiento_y:+.2f} c={senal.compresion_torso:+.2f} "
                f"-> {lectura.accion.value}"
            )
            cv2.putText(
                lienzo,
                texto,
                (16, alto - 16 - fila * 22),
                _FUENTE,
                0.5,
                _COLORES_ACCION[lectura.accion],
                1,
            )

    def _dibujar_foco(self, lienzo: Any, ancho: int) -> None:
        """Indica que ventana recibira las teclas: la causa mas comun de fallo."""
        activa = titulo_ventana_activa()
        if not activa:
            return
        propia = activa == self._titulo
        color = (80, 80, 240) if propia else (80, 230, 120)
        texto = (
            "Foco: ESTA ventana (el juego no recibe teclas)"
            if propia
            else f"Foco: {recortar(activa)}"
        )
        cv2.putText(lienzo, texto, (ancho - 430, 62), _FUENTE, 0.5, color, 1)

        if propia and not self._aviso_foco_mostrado:
            self._aviso_foco_mostrado = True
            print()
            print(
                "AVISO: la vista previa tiene el foco, asi que las teclas no "
                "llegan al juego."
            )
            print("  Haz clic en la ventana del juego, o ejecuta con --sin-ventana.")

    def cerrar(self) -> None:
        if self._ventana_creada:
            cv2.destroyWindow(self._titulo)
            self._ventana_creada = False
