"""Archivo local versionado; sustitución atómica para no dejar JSON incompleto."""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from ..aplicacion.puertos import RepositorioJugadores
from ..dominio.servicios.marcas import MarcaPersonal, clave_nombre
from ..dominio.servicios.torneo import Participante


class JugadoresJSON(RepositorioJugadores):
    def __init__(self, ruta: Path) -> None:
        self.ruta = ruta

    def cargar(self) -> list[MarcaPersonal]:
        if not self.ruta.exists():
            return []
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
            if datos["version"] != 1:
                raise ValueError("Versión de jugadores desconocida")
            marcas = [MarcaPersonal(**fila) for fila in datos["jugadores"]]
            claves = set()
            for m in marcas:
                Participante(m.nombre, m.avatar)
                if not isinstance(m.modalidad, str) or not m.modalidad:
                    raise ValueError("Modalidad inválida")
                if m.puntos is not None and type(m.puntos) is not int:
                    raise ValueError("Puntuación inválida")
                if any(type(n) is not int or n < 0 for n in (m.carreras, m.monedas, m.racha)):
                    raise ValueError("Contadores inválidos")
                clave = (clave_nombre(m.nombre), m.modalidad)
                if clave in claves:
                    raise ValueError("Perfil duplicado")
                claves.add(clave)
            return marcas
        except (KeyError, TypeError, AttributeError, UnicodeError) as error:
            raise ValueError("Archivo de jugadores inválido") from error

    def guardar(self, marcas: list[MarcaPersonal]) -> None:
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.ruta.parent, delete=False
            ) as archivo:
                temporal = Path(archivo.name)
                json.dump({"version": 1, "jugadores": [asdict(m) for m in marcas]},
                          archivo, ensure_ascii=False, indent=2)
                archivo.flush()
                os.fsync(archivo.fileno())
            os.replace(temporal, self.ruta)
        finally:
            if temporal is not None:
                temporal.unlink(missing_ok=True)
