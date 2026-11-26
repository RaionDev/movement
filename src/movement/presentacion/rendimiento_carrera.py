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

    def foco(self, restante: float) -> None:
        self._eventos.append({"evento": "perdida_foco", "restante_s": round(restante, 2)})

    def guardar(self, ruta: Path) -> None:
        ruta.write_text(
            json.dumps(list(self._eventos), ensure_ascii=False, indent=2), encoding="utf-8"
        )
