"""Lugares especiales y meta: cada uno en su tramo y solo mientras se ve."""
from __future__ import annotations

import pytest

from movement.presentacion.escenario_carrera import recorrido_frenado
from movement.presentacion.lugares_carrera import (
    FAROLILLOS,
    MOLINO,
    PUENTE,
    VELOCIDAD_HIERBA,
    dibujar_farolillos,
    dibujar_meta,
    dibujar_molino,
    dibujar_puente,
    llegadas_farolillos,
    profundidad_hierba,
    profundidad_suelo,
)
from movement.presentacion.perspectiva import Perspectiva, bioma


class LienzoContador:
    def __init__(self) -> None:
        self.figuras: list[str] = []

    def grupo(self, nombre: str) -> None:
        pass

    def __getattr__(self, nombre: str):
        if nombre.startswith("create_"):
            return lambda *coordenadas, **opciones: self.figuras.append(nombre)
        raise AttributeError(nombre)


VISTA = Perspectiva(0, 300, 215, 600)


def figuras(dibujar, tiempo: float, duracion: float = 60.0) -> int:
    lienzo = LienzoContador()
    dibujar(lienzo, VISTA, tiempo, duracion, 0)
    return len(lienzo.figuras)


def test_cada_lugar_esta_en_su_ambiente() -> None:
    assert bioma(PUENTE) == 0
    # El molino asoma 10 s antes de llegar: debe asomar ya en el campo.
    assert bioma(MOLINO - 1 / VELOCIDAD_HIERBA / 60) == 1
    assert bioma(MOLINO) == 1
    assert all(bioma(f) == 2 for f in FAROLILLOS)


def test_la_profundidad_en_el_suelo_llega_al_corredor_en_su_momento() -> None:
    assert profundidad_suelo(10.0, 10.0) == pytest.approx(1.0)
    assert profundidad_suelo(10.0, 7.0) == pytest.approx(0.0)
    assert profundidad_suelo(10.0, 5.0) < 0


def test_lo_plantado_en_la_hierba_solo_existe_mientras_cruza() -> None:
    assert profundidad_hierba(30.0, 19.0) is None
    assert profundidad_hierba(30.0, 20.0) == pytest.approx(0.0)
    assert profundidad_hierba(30.0, 30.0) is None


def test_los_farolillos_forman_una_avenida_ordenada() -> None:
    llegadas = llegadas_farolillos(60.0)
    assert llegadas[0] == pytest.approx(FAROLILLOS[0] * 60)
    assert llegadas[-1] == pytest.approx(FAROLILLOS[1] * 60)
    assert list(llegadas) == sorted(llegadas)


@pytest.mark.parametrize(
    "dibujar,cuando",
    [
        (dibujar_puente, PUENTE * 60),
        (dibujar_molino, MOLINO * 60 - 4),
        (dibujar_farolillos, 50.0),
        (dibujar_meta, 59.0),
    ],
)
def test_cada_lugar_se_dibuja_solo_en_su_momento(dibujar, cuando: float) -> None:
    assert figuras(dibujar, cuando) > 3
    assert figuras(dibujar, 2.0) == 0


def test_la_meta_desaparece_al_cruzarla() -> None:
    assert figuras(dibujar_meta, 60.0) > 0
    assert figuras(dibujar_meta, 60.0 + recorrido_frenado(3.0)) == 0


def test_tras_la_meta_se_frena_hasta_pararse() -> None:
    assert recorrido_frenado(0.0) == 0
    avances = [recorrido_frenado(s / 10) for s in range(40)]
    pasos = [b - a for a, b in zip(avances, avances[1:], strict=False)]
    assert all(b < a for a, b in zip(pasos, pasos[1:], strict=False))
    assert recorrido_frenado(10.0) == pytest.approx(recorrido_frenado(20.0), abs=1e-6)
