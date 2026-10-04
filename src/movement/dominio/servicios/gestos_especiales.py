"""Atajos corporales que no dependen de una postura previamente calibrada."""
from __future__ import annotations

from dataclasses import dataclass
from math import hypot, isfinite

from ..entidades import PersonaDetectada, Pose, PuntoClave
from ..valores import ConfiguracionGestosEspeciales


@dataclass(frozen=True)
class ResultadoGestoEspecial:
    bloquear: bool = False
    recalibrar: bool = False
    espacio: bool = False
    aviso: str = ""


class GestosEspeciales:
    """Un operador hace los atajos; no se suman poses de distintos jugadores.

    Se elige la persona de mayor caja y se mantiene su ID durante el gesto.
    Tras espacio se exige reposo visible antes de aceptar otra pulsacion.
    """

    def __init__(self, configuracion: ConfiguracionGestosEspeciales) -> None:
        self._cfg = configuracion
        self.reiniciar()

    def reiniciar(self) -> None:
        self._id: int | None = None
        self._candidato = ""
        self._inicio: float | None = None
        self._reposo: float | None = None
        self._ultima: float | None = None
        self._esperando_bajar = False
        self._espacio_bloqueado = False

    def procesar(
        self, personas: list[PersonaDetectada], marca: float
    ) -> ResultadoGestoEspecial:
        if not self._cfg.activo:
            return ResultadoGestoEspecial()
        if self._ultima is not None and (marca - self._ultima > 1 or marca < self._ultima):
            self._inicio = self._reposo = None
        self._ultima = marca
        persona = next((p for p in personas if p.id_seguimiento == self._id), None)
        if persona is None:
            self._inicio = self._reposo = None
            persona = max(personas, key=self._prioridad, default=None)
            self._id = persona.id_seguimiento if persona else None
        postura = self._postura(persona.pose) if persona else "desconocida"

        if self._esperando_bajar:
            if postura != "reposo":
                self._reposo = None
                return ResultadoGestoEspecial(True, aviso="Baja los brazos y quedate quieto")
            if self._reposo is None:
                self._reposo = marca
            restante = self._cfg.segundos_preparacion - (marca - self._reposo)
            if restante > 0:
                return ResultadoGestoEspecial(True, aviso=f"Recalibrar en {restante:.1f}s")
            self.reiniciar()
            return ResultadoGestoEspecial(recalibrar=True, aviso="Capturando postura neutra")

        if postura == "reposo":
            if self._reposo is None:
                self._reposo = marca
            if marca - self._reposo >= self._cfg.segundos_rearmar:
                self._espacio_bloqueado = False
                self._id = None
        else:
            self._reposo = None

        if postura not in ("recalibrar", "espacio"):
            self._candidato = ""
            self._inicio = None
            return ResultadoGestoEspecial()
        if postura == "espacio" and self._espacio_bloqueado:
            return ResultadoGestoEspecial(True, aviso="Separa y baja las manos para repetir")
        if self._candidato != postura or self._inicio is None:
            self._candidato, self._inicio = postura, marca
        duracion = (
            self._cfg.segundos_recalibrar if postura == "recalibrar"
            else self._cfg.segundos_espacio
        )
        progreso = min((marca - self._inicio) / duracion, 1)
        if progreso < 1:
            return ResultadoGestoEspecial(True, aviso=f"{postura.upper()} {progreso:.0%}")
        self._inicio = None
        if postura == "recalibrar":
            self._esperando_bajar = True
            return ResultadoGestoEspecial(True, aviso="Baja los brazos y quedate quieto")
        self._espacio_bloqueado = True
        return ResultadoGestoEspecial(True, espacio=True, aviso="ESPACIO")

    def _postura(self, pose: Pose) -> str:
        claves = (PuntoClave.HOMBRO_IZQ, PuntoClave.HOMBRO_DER,
                  PuntoClave.MUNECA_IZQ, PuntoClave.MUNECA_DER)
        puntos = [pose.punto(c) for c in claves]
        if any(
            not all(isfinite(v) for v in (p.x, p.y, p.confianza))
            or p.confianza < self._cfg.confianza_minima for p in puntos
        ):
            return "desconocida"
        # El ancho de hombros evita depender de caderas ocultas o de la base vieja.
        escala = pose.ancho_hombros
        if escala <= 1e-6:
            return "desconocida"
        izq, der = puntos[2:]
        centro = pose.centro_hombros
        if all(p.y < min(puntos[0].y, puntos[1].y) - 0.6 * escala for p in (izq, der)):
            return "recalibrar"
        juntas = hypot(izq.x - der.x, izq.y - der.y) < 0.35 * escala
        pecho = all(
            0.05 * escala < p.y - centro.y < 0.9 * escala
            and abs(p.x - centro.x) < 0.6 * escala for p in (izq, der)
        )
        if juntas and pecho:
            return "espacio"
        if not juntas and all(p.y > centro.y + 0.35 * escala for p in (izq, der)):
            return "reposo"
        return "otra"

    @staticmethod
    def _prioridad(persona: PersonaDetectada) -> float:
        if persona.caja is None:
            return persona.confianza
        x1, y1, x2, y2 = persona.caja
        return abs((x2 - x1) * (y2 - y1))
