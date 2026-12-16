"""Conserva perfiles y resultados completos sin depender del almacenamiento."""
from __future__ import annotations

from dataclasses import replace

from ...dominio.servicios.marcas import MarcaPersonal, clave_nombre, comparar_marca
from ...dominio.servicios.torneo import Participante
from .. import puertos


class GuardarJugadores:
    def __init__(self, repositorio: puertos.RepositorioJugadores) -> None:
        self._repositorio = repositorio
        self.marcas: list[MarcaPersonal] = []
        self.error = ""
        self._legible = True
        try:
            self.marcas = repositorio.cargar()
        except (OSError, ValueError):
            self._legible = False
            self.error = "No se pueden leer los jugadores; el archivo se conservará sin cambios."

    def buscar(self, nombre: str, modalidad: str) -> MarcaPersonal | None:
        return next((m for m in self.marcas if clave_nombre(m.nombre) == clave_nombre(nombre)
                     and m.modalidad == modalidad), None)

    def inscribir(self, participantes: list[Participante], modalidad: str) -> None:
        for p in participantes:
            anterior = self.buscar(p.nombre, modalidad)
            nueva = (replace(anterior, nombre=p.nombre, avatar=p.avatar) if anterior
                     else MarcaPersonal(p.nombre, p.avatar, modalidad))
            self._poner(nueva)
        self._guardar()

    def registrar(self, resultados: list[tuple[Participante, int, int, int]],
                  modalidad: str) -> dict[str, str]:
        avisos = {}
        for p, puntos, monedas, racha in resultados:
            anterior = self.buscar(p.nombre, modalidad) or MarcaPersonal(
                p.nombre, p.avatar, modalidad)
            avisos[p.nombre] = comparar_marca(anterior.puntos, puntos)
            self._poner(anterior.actualizar(p, puntos, monedas, racha))
        self._guardar()
        return avisos

    def _poner(self, nueva: MarcaPersonal) -> None:
        self.marcas = [m for m in self.marcas if not (
            clave_nombre(m.nombre) == clave_nombre(nueva.nombre) and m.modalidad == nueva.modalidad
        )] + [nueva]

    def _guardar(self) -> None:
        if not self._legible:
            return
        try:
            self._repositorio.guardar(self.marcas)
            self.error = ""
        except OSError:
            self.error = "No se pudo guardar en disco. Las marcas siguen en memoria."
