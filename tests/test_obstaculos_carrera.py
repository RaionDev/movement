"""Aspecto de obstáculos y animales: variados, estables y dibujables."""
from __future__ import annotations

import pytest

from movement.dominio.servicios.carrera import Carrera, ObstaculoCarrera
from movement.presentacion.obstaculos_carrera import (
    _DIBUJOS,
    ASPECTOS,
    asignar_aspectos,
    dibujar_obstaculo,
)
from movement.presentacion.pintor_entorno import ESPECIES, pintar_animal


class LienzoContador:
    """Cuenta las figuras por tipo; basta para comprobar que todo se dibuja."""

    def __init__(self) -> None:
        self.figuras: list[str] = []

    def __getattr__(self, nombre: str):
        if nombre.startswith("create_"):
            return lambda *coordenadas, **opciones: self.figuras.append(nombre)
        raise AttributeError(nombre)


def test_cada_ambiente_tiene_un_aspecto_para_cada_tipo() -> None:
    for tipo, por_bioma in ASPECTOS.items():
        assert len(por_bioma) == 3, tipo
        assert all(por_bioma), tipo


def test_el_aspecto_depende_del_ambiente_en_que_llega() -> None:
    obstaculos = [ObstaculoCarrera(t, 1, "valla") for t in (5.0, 30.0, 55.0)]
    assert asignar_aspectos(obstaculos, 60.0) == ("tronco", "cerca", "muro")


def test_las_variantes_salen_por_turnos_sin_repetirse_seguidas() -> None:
    obstaculos = [ObstaculoCarrera(5.0 + i * 0.5, 0, "bloque") for i in range(8)]
    aspectos = asignar_aspectos(obstaculos, 60.0)
    assert aspectos[:4] == ASPECTOS["bloque"][0]
    assert all(a != b for a, b in zip(aspectos, aspectos[1:], strict=False))


def test_una_carrera_muestra_muchos_dibujos_distintos() -> None:
    carrera = Carrera(duracion=60.0)
    aspectos = asignar_aspectos(carrera.obstaculos, carrera.duracion)
    assert len(aspectos) == len(carrera.obstaculos)
    assert len(set(aspectos)) >= 12


def test_todos_los_aspectos_tienen_dibujo() -> None:
    nombres = {a for por_bioma in ASPECTOS.values() for v in por_bioma for a in v}
    assert nombres == set(_DIBUJOS)


@pytest.mark.parametrize(
    "aspecto", sorted({a for por_bioma in ASPECTOS.values() for v in por_bioma for a in v})
)
def test_el_numero_de_figuras_no_depende_de_la_escala(aspecto: str) -> None:
    # El lienzo reciclado reordena todo si un grupo cambia de número de figuras.
    cuentas = []
    for escala in (0.14, 0.5, 1.0):
        lienzo = LienzoContador()
        dibujar_obstaculo(lienzo, aspecto, 100, 200, 120 * escala, 44 * escala, escala)
        cuentas.append(lienzo.figuras)
    assert cuentas[0] == cuentas[1] == cuentas[2]
    assert len(cuentas[0]) > 3


@pytest.mark.parametrize("bioma", range(3))
def test_los_animales_tienen_transparencia_binaria(bioma: int) -> None:
    for especie in range(len(ESPECIES[bioma])):
        imagen = pintar_animal(bioma, especie, 19, 0, 30.0)
        histograma = imagen.getchannel("A").histogram()
        assert histograma[0] and histograma[255]
        assert not any(histograma[1:255])


class LienzoCoordenadas:
    """Guarda las coordenadas de cada figura para medir lo que ocupa el dibujo."""

    def __init__(self) -> None:
        self.puntos: list[tuple[float, float]] = []
        self.figuras = 0

    def __getattr__(self, nombre: str):
        if nombre.startswith("create_"):
            return self._crear
        raise AttributeError(nombre)

    def _crear(self, *coordenadas, **opciones) -> None:
        self.figuras += 1
        self.puntos.extend(zip(coordenadas[::2], coordenadas[1::2], strict=True))

    def caja(self) -> tuple[float, float, float, float]:
        xs, ys = zip(*self.puntos, strict=True)
        return min(xs), min(ys), max(xs), max(ys)


@pytest.mark.parametrize(
    "aspecto", sorted({a for por_bioma in ASPECTOS.values() for v in por_bioma for a in v})
)
def test_la_animacion_no_cambia_la_silueta_del_obstaculo(aspecto: str) -> None:
    # Solo se mueven adornos: la forma que el jugador lee para decidir el gesto
    # se queda quieta y el número de figuras no cambia (lienzo reciclado).
    medidas = []
    for tiempo in (0.0, 0.37, 1.1, 2.9, 7.3):
        lienzo = LienzoCoordenadas()
        dibujar_obstaculo(lienzo, aspecto, 300, 400, 120, 70, 1.0, tiempo)
        medidas.append((lienzo.figuras, lienzo.caja()))
    figuras = {cuenta for cuenta, _ in medidas}
    assert len(figuras) == 1
    referencia = medidas[0][1]
    for _, caja in medidas:
        assert all(abs(a - b) <= 6 for a, b in zip(caja, referencia, strict=True))


@pytest.mark.parametrize("aspecto", ["banderines", "farolillos", "roca", "piedras", "rama"])
def test_los_adornos_se_mueven(aspecto: str) -> None:
    dibujos = []
    for tiempo in (0.0, 0.5):
        lienzo = LienzoCoordenadas()
        dibujar_obstaculo(lienzo, aspecto, 300, 400, 120, 70, 1.0, tiempo)
        dibujos.append(lienzo.puntos)
    assert dibujos[0] != dibujos[1]
