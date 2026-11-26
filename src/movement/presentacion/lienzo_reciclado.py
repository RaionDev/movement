"""Conserva dibujos por grupo para que un obstáculo no reconstruya el resto."""

from __future__ import annotations

import tkinter as tk
from tkinter import font
from typing import Any


class LienzoReciclado:
    def __init__(self, lienzo: tk.Canvas) -> None:
        self._lienzo = lienzo
        self._objetos: dict[tuple, tuple[int, tuple, dict]] = {}
        self._contadores: dict[tuple, int] = {}
        self._grupo = "general"
        self._usados: list[tuple] = []
        self._anteriores: list[tuple] = []
        self._ocultos: set[tuple] = set()
        self._fuentes: dict[tuple, font.Font] = {}

    def __getattr__(self, nombre: str) -> Any:
        if nombre.startswith("create_"):
            return lambda *coordenadas, **opciones: self._crear(nombre, coordenadas, opciones)
        return getattr(self._lienzo, nombre)

    def grupo(self, nombre: str) -> None:
        self._grupo = nombre

    def delete(self, etiqueta: str) -> None:
        if etiqueta != "all":
            raise ValueError("Solo se admite reiniciar el fotograma completo.")
        self._contadores.clear()
        self._usados.clear()
        self._grupo = "general"

    def _crear(self, tipo: str, coordenadas: tuple, opciones: dict) -> int:
        descriptor = opciones.get("font")
        if isinstance(descriptor, tuple):
            if descriptor not in self._fuentes:
                self._fuentes[descriptor] = font.Font(root=self._lienzo, font=descriptor)
            opciones["font"] = self._fuentes[descriptor]
        contador = (self._grupo, tipo)
        indice = self._contadores.get(contador, 0)
        self._contadores[contador] = indice + 1
        clave = (*contador, indice)
        self._usados.append(clave)
        if clave in self._objetos:
            identificador, posicion, estilo = self._objetos[clave]
            if posicion != coordenadas:
                self._lienzo.coords(identificador, *coordenadas)
            cambios = {k: v for k, v in opciones.items() if estilo.get(k) != v}
            for k in estilo.keys() - opciones.keys():
                cambios[k] = self._lienzo.itemconfigure(identificador, k)[3]
            if clave in self._ocultos:
                cambios["state"] = opciones.get("state", "normal")
                self._ocultos.remove(clave)
            if cambios:
                self._lienzo.itemconfigure(identificador, **cambios)
        else:
            identificador = getattr(self._lienzo, tipo)(*coordenadas, **opciones)
        self._objetos[clave] = identificador, coordenadas, opciones
        return identificador

    def finalizar(self) -> None:
        usados = set(self._usados)
        for clave in set(self._anteriores) - usados:
            self._lienzo.itemconfigure(self._objetos[clave][0], state="hidden")
            self._ocultos.add(clave)
        if self._usados != self._anteriores:
            # Cambiar la visibilidad no debe alterar el orden de profundidad.
            for clave in self._usados:
                self._lienzo.tag_raise(self._objetos[clave][0])
        self._anteriores = self._usados.copy()
