"""Evita reconstrucciones al entrar obstáculos y efectos en la escena."""
from __future__ import annotations

from movement.presentacion.lienzo_reciclado import LienzoReciclado


class LienzoPrueba:
    def __init__(self):
        self.creados = 0
        self.estados = {}
        self.orden = []

    def create_oval(self, *coordenadas, **opciones):
        self.creados += 1
        self.estados[self.creados] = "normal"
        return self.creados

    create_rectangle = create_oval

    def coords(self, *argumentos):
        pass

    def itemconfigure(self, identificador, **opciones):
        if "state" in opciones:
            self.estados[identificador] = opciones["state"]

    def tag_raise(self, identificador):
        self.orden.append(identificador)


def dibujar(lienzo, obstaculo):
    lienzo.delete("all")
    if obstaculo:
        lienzo.grupo("obstaculo")
        lienzo.create_rectangle(0, 0, 10, 10, fill="red")
    lienzo.grupo("corredor")
    corredor = lienzo.create_oval(0, 0, 20, 20, fill="blue")
    lienzo.finalizar()
    return corredor


def test_entrar_y_salir_obstaculo_conserva_el_corredor_y_reutiliza_el_obstaculo():
    base = LienzoPrueba()
    lienzo = LienzoReciclado(base)
    corredor = dibujar(lienzo, False)
    for _ in range(100):
        assert dibujar(lienzo, True) == corredor
        assert base.estados[2] == "normal"
        assert dibujar(lienzo, False) == corredor
        assert base.estados[2] == "hidden"
    assert base.creados == 2


def test_orden_de_profundidad_y_fotograma_estable_no_reordena():
    base = LienzoPrueba()
    lienzo = LienzoReciclado(base)
    dibujar(lienzo, False)
    dibujar(lienzo, True)
    assert base.orden[-2:] == [2, 1]
    anteriores = len(base.orden)
    dibujar(lienzo, True)
    assert len(base.orden) == anteriores
