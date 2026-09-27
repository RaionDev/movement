"""Presentador ampliado: muestra las senales crudas y cuanto falta para actuar."""
from __future__ import annotations

from typing import Any, Callable

import cv2

from ..aplicacion.dto import EstadoSesion
from ..dominio.servicios.consenso import LecturaPersona
from ..dominio.valores import Accion, SenalMovimiento, UmbralesGesto
from .ventana_opencv import _COLORES_ACCION, _FUENTE, VentanaOpenCV

_ANCHO_BARRA = 170
_ALTO_BARRA = 12
_GRIS = (110, 110, 110)
_BLANCO = (235, 235, 235)


class VentanaDiagnostico(VentanaOpenCV):
    """Anade a la vista normal un panel por jugador con barras de senal.

    Cada barra compara la senal con su umbral: cuando la barra llena el marco,
    el gesto se dispara. Sirve para calibrar los umbrales viendo el efecto real
    de cada movimiento antes de conectar el teclado.
    """

    def __init__(
        self,
        umbrales: UmbralesGesto,
        titulo: str = "Movement - diagnostico",
        al_recalibrar: Callable[[], None] | None = None,
        al_alternar_teclado: Callable[[], bool] | None = None,
        siempre_encima: bool = True,
    ) -> None:
        super().__init__(
            titulo=titulo,
            al_recalibrar=al_recalibrar,
            al_alternar_teclado=al_alternar_teclado,
            siempre_encima=siempre_encima,
        )
        self._umbrales = umbrales

    def _dibujar_panel(self, lienzo: Any, estado: EstadoSesion) -> None:
        super()._dibujar_panel(lienzo, estado)
        self._dibujar_tarjetas(lienzo, estado)
        self._dibujar_decision(lienzo, estado)

    def _dibujar_tarjetas(self, lienzo: Any, estado: EstadoSesion) -> None:
        alto_tarjeta = 112
        for fila, lectura in enumerate(estado.lecturas):
            x, y = 16, 110 + fila * (alto_tarjeta + 10)
            self._fondo(lienzo, x - 8, y - 22, _ANCHO_BARRA + 120, alto_tarjeta + 16)

            color = _COLORES_ACCION[lectura.accion]
            confianza = lectura.senal.confianza
            descartada = confianza < self._umbrales.confianza_minima
            cv2.putText(
                lienzo,
                f"Jugador #{lectura.id_seguimiento} -> {lectura.accion.value.upper()}"
                f"   conf={confianza:.2f}",
                (x, y - 6),
                _FUENTE,
                0.55,
                (80, 80, 240) if descartada else color,
                1,
            )
            if descartada:
                # Sin este aviso el gesto parece no detectarse, cuando en realidad
                # se mide bien y se descarta despues por falta de confianza.
                cv2.putText(
                    lienzo,
                    "confianza baja: no se emite nada",
                    (x + 250, y - 6),
                    _FUENTE,
                    0.45,
                    (80, 80, 240),
                    1,
                )
            self._barras(lienzo, x, y, lectura.senal)
            cv2.putText(
                lienzo,
                f"paso={lectura.senal.componente_posicion:+.2f} "
                f"incl={lectura.senal.componente_inclinacion:+.2f}  "
                f"altura={lectura.senal.desplazamiento_y:+.2f} "
                f"(torso={lectura.senal.compresion_torso:+.2f} solo informativo)",
                (x, y + 3 * (_ALTO_BARRA + 10) + 4),
                _FUENTE,
                0.4,
                _BLANCO,
                1,
            )

    def _barras(self, lienzo: Any, x: int, y: int, senal: SenalMovimiento) -> None:
        u = self._umbrales
        filas = (
            ("lateral", senal.desplazamiento_x, u.lateral, True),
            ("salto", senal.intensidad_salto, u.salto, False),
            ("agachar", senal.intensidad_agacharse, u.agacharse, False),
        )
        for indice, (etiqueta, valor, umbral, con_signo) in enumerate(filas):
            fila_y = y + indice * (_ALTO_BARRA + 10)
            cv2.putText(lienzo, etiqueta, (x, fila_y + 10), _FUENTE, 0.42, _BLANCO, 1)
            self._barra(lienzo, x + 62, fila_y, valor, umbral, con_signo)
            cv2.putText(
                lienzo,
                f"{valor:+.2f}",
                (x + 72 + _ANCHO_BARRA, fila_y + 10),
                _FUENTE,
                0.42,
                _BLANCO,
                1,
            )

    def _barra(
        self, lienzo: Any, x: int, y: int, valor: float, umbral: float, con_signo: bool
    ) -> None:
        """Dibuja el avance hacia el umbral; bidireccional para el eje lateral."""
        cv2.rectangle(lienzo, (x, y), (x + _ANCHO_BARRA, y + _ALTO_BARRA), _GRIS, 1)
        centro = x + _ANCHO_BARRA // 2 if con_signo else x
        alcance = _ANCHO_BARRA // 2 if con_signo else _ANCHO_BARRA

        proporcion = max(-1.0, min(1.0, valor / umbral if umbral else 0.0))
        extremo = int(centro + proporcion * alcance)
        listo = abs(proporcion) >= 1.0
        color = (80, 230, 120) if listo else (70, 170, 230)

        izquierda, derecha = sorted((centro, extremo))
        if derecha - izquierda >= 1:
            cv2.rectangle(lienzo, (izquierda, y + 1), (derecha, y + _ALTO_BARRA - 1), color, -1)
        if con_signo:
            cv2.line(lienzo, (centro, y), (centro, y + _ALTO_BARRA), _BLANCO, 1)

    def _dibujar_decision(self, lienzo: Any, estado: EstadoSesion) -> None:
        alto, ancho = lienzo.shape[:2]
        x = ancho - 340
        self._fondo(lienzo, x - 12, 104, 340, 112)

        cv2.putText(lienzo, "DECISION COLECTIVA", (x, 126), _FUENTE, 0.5, _BLANCO, 1)
        cv2.putText(
            lienzo,
            f"estrategia: {estado.consenso.estrategia} ({estado.consenso.participantes} jug.)",
            (x, 150),
            _FUENTE,
            0.45,
            _BLANCO,
            1,
        )
        cv2.putText(
            lienzo,
            f"tu carril: {estado.consenso.zona.name.lower()}"
            + (
                f"   personaje: {estado.carril_personaje.name.lower()}"
                if estado.carril_personaje is not None
                else ""
            ),
            (x, 166),
            _FUENTE,
            0.45,
            _BLANCO,
            1,
        )
        cv2.putText(
            lienzo,
            f"-> {estado.accion_emitida.value.upper()}"
            + ("  [ENVIADA]" if estado.disparo_nuevo else ""),
            (x, 190),
            _FUENTE,
            0.6,
            _COLORES_ACCION[estado.accion_emitida],
            2,
        )

        combinada = estado.consenso.senal_combinada
        if combinada is not None:
            cv2.putText(
                lienzo,
                f"promedio x={combinada.desplazamiento_x:+.2f} "
                f"y={combinada.desplazamiento_y:+.2f}",
                (x, 208),
                _FUENTE,
                0.42,
                _BLANCO,
                1,
            )
        elif estado.consenso.votos_zona:
            texto = " ".join(
                f"{zona.name[:3].lower()}:{peso:.1f}"
                for zona, peso in estado.consenso.votos_zona.items()
            )
            cv2.putText(lienzo, f"votos {texto}", (x, 208), _FUENTE, 0.42, _BLANCO, 1)

        if not estado.lecturas:
            cv2.putText(
                lienzo,
                "Sin personas en cuadro",
                (16, alto // 2),
                _FUENTE,
                0.8,
                (80, 80, 240),
                2,
            )

    @staticmethod
    def _fondo(lienzo: Any, x: int, y: int, ancho: int, alto: int) -> None:
        alto_img, ancho_img = lienzo.shape[:2]
        x, y = max(x, 0), max(y, 0)
        x2, y2 = min(x + ancho, ancho_img), min(y + alto, alto_img)
        if x2 <= x or y2 <= y:
            return
        recorte = lienzo[y:y2, x:x2]
        oscuro = recorte.copy()
        oscuro[:] = (22, 22, 22)
        cv2.addWeighted(oscuro, 0.6, recorte, 0.4, 0, recorte)
