"""Registra pausas reales sin escribir en disco durante la partida."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path


class RegistroRendimiento:
    def __init__(self) -> None:
        self._eventos: deque[dict] = deque(maxlen=300)

    def fotograma(self, restante: float, intervalo_ms: float, dibujo_ms: float) -> None:
        if intervalo_ms >= 100 or dibujo_ms >= 100:
            self._eventos.append(
                {
                    "evento": "tiron",
                    "restante_s": round(restante, 2),
                    "intervalo_ms": round(intervalo_ms, 2),
                    "dibujo_ms": round(dibujo_ms, 2),
                }
            )

    def proteccion(self, restante: float, motivo: str) -> None:
        self._eventos.append({"evento": "proteccion_fluidez",
                              "restante_s": round(restante, 2), "motivo": motivo})

    def foco(self, restante: float) -> None:
        self._eventos.append({"evento": "perdida_foco", "restante_s": round(restante, 2)})

    def guardar(self, ruta: Path) -> None:
        ruta.write_text(
            json.dumps(list(self._eventos), ensure_ascii=False, indent=2), encoding="utf-8"
        )


class ProtectorFluidez:
    """Descarta tiempo invisible y espera estabilidad sin recuperar tiempo perdido."""

    def __init__(self) -> None:
        self.motivo = ""
        self._estable = 0.0

    def paso(self, intervalo: float, camara_atrasada: bool = False) -> float:
        if intervalo >= 0.15 or camara_atrasada:
            self.motivo = "Esperando cámara" if camara_atrasada else "Recuperando fluidez"
            self._estable = 0.0
            return 0.0
        if self.motivo:
            self._estable += max(0.0, intervalo)
            if self._estable < 0.35:
                return 0.0
            self.motivo = ""
        return min(0.05, max(0.0, intervalo))
