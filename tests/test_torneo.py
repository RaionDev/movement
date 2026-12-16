"""Torneo por eliminatorias: tandas, rondas, final, podio y validación."""

from __future__ import annotations

import pytest

from movement.dominio.servicios.carrera import Carrera
from movement.dominio.servicios.torneo import (
    Participante,
    ResultadoParticipante,
    Torneo,
    ordenar_tanda,
    repartir,
)


def correr(torneo: Torneo, puntos=None) -> Participante | None:
    """Corre la tanda actual; por defecto gana el último de la tanda."""
    carrera = Carrera(len(torneo.tanda))
    carrera.avanzar(60)
    for i, corredor in enumerate(carrera.corredores):
        corredor.puntos = puntos[i] if puntos else i * 10
    return torneo.registrar(carrera)


def personas(cantidad: int) -> list[Participante]:
    return [Participante(f"Persona {i}", i % 11) for i in range(cantidad)]


@pytest.mark.parametrize(
    "cantidad,por_tanda,tamanos",
    [
        (7, 3, [3, 2, 2]),
        (4, 3, [2, 2]),
        (3, 3, [3]),
        (5, 2, [2, 2, 1]),
        (103, 3, [3] * 33 + [2] * 2),
    ],
)
def test_las_tandas_son_lo_mas_parejas_posible(cantidad, por_tanda, tamanos):
    assert [len(t) for t in repartir(tuple(range(cantidad)), por_tanda)] == tamanos


def test_el_ganador_de_cada_tanda_pasa_a_la_siguiente_ronda():
    torneo = Torneo(personas(7), semilla=17)
    assert torneo.nombre_ronda == "Semifinal"
    ganadores = []
    for _ in range(3):
        ultimo = torneo.tanda[-1]
        assert correr(torneo) == ultimo
        ganadores.append(ultimo)
    # Tres ganadores caben en una carrera: esa es la final.
    assert torneo.ronda == 2 and torneo.es_final and torneo.nombre_ronda == "Final"
    assert torneo.tanda == tuple(ganadores)
    campeon = correr(torneo, [5, 30, 20])
    assert campeon == ganadores[1]
    assert torneo.terminada
    assert [r.participante for r in torneo.podio] == [ganadores[1], ganadores[2], ganadores[0]]
    assert len(torneo.clasificacion) == 7


def test_con_pocos_inscritos_la_unica_carrera_es_la_final():
    torneo = Torneo(personas(3), semilla=2)
    assert torneo.es_final and torneo.total_tandas == 1
    correr(torneo)
    assert torneo.terminada
    assert len(torneo.podio) == 3


def test_una_final_de_dos_saca_el_tercero_de_las_semifinales():
    torneo = Torneo(personas(4), semilla=3)
    assert len(torneo.tanda) == 2
    perdedores = []
    for puntos in ([10, 40], [70, 20]):
        tanda = torneo.tanda
        correr(torneo, puntos)
        perdedores.append((tanda[puntos.index(min(puntos))], min(puntos)))
    assert torneo.es_final and len(torneo.tanda) == 2
    correr(torneo)
    tercero = max(perdedores, key=lambda par: par[1])[0]
    assert torneo.podio[2].participante == tercero


def test_muchos_inscritos_llegan_a_un_unico_campeon():
    torneo = Torneo(personas(103), semilla=4)
    rondas = []
    while not torneo.terminada:
        rondas.append((torneo.ronda, torneo.total_tandas))
        correr(torneo)
    tandas_por_ronda = dict(rondas)
    assert tandas_por_ronda == {1: 35, 2: 12, 3: 4, 4: 2, 5: 1}
    assert len(torneo.clasificacion) == 103
    assert len({r.participante for r in torneo.clasificacion}) == 103


def test_el_campeon_es_el_primero_de_la_clasificacion():
    torneo = Torneo(personas(9), semilla=8)
    campeon = None
    while not torneo.terminada:
        campeon = correr(torneo)
    assert torneo.clasificacion[0].participante == campeon


def test_contrarreloj_con_un_corredor_por_tanda():
    torneo = Torneo(personas(4), por_tanda=1, semilla=1)
    assert torneo.contrarreloj and torneo.nombre_ronda == "Contrarreloj"
    for puntos in (30, 10, 50, 20):
        assert correr(torneo, [puntos]) is None
    assert torneo.terminada and torneo.ronda == 1
    assert [r.puntos for r in torneo.podio] == [50, 30, 20]


def test_desempate_por_menos_choques_y_luego_por_orden():
    a, b, c = personas(3)
    resultados = [
        ResultadoParticipante(a, 50, 2),
        ResultadoParticipante(b, 50, 1),
        ResultadoParticipante(c, 50, 1),
    ]
    assert [r.participante for r in ordenar_tanda(resultados)] == [b, c, a]


def test_rechaza_registrar_carrera_incompleta_o_duplicada():
    torneo = Torneo(personas(6))
    carrera = Carrera(len(torneo.tanda))
    with pytest.raises(ValueError):
        torneo.registrar(carrera)
    carrera.avanzar(60)
    torneo.registrar(carrera)
    with pytest.raises(ValueError):
        torneo.registrar(carrera)


@pytest.mark.parametrize(
    "nombre,avatar", [("", 0), (" ", 0), ("x" * 19, 0), ("Ana", 18), ("Ana", -1)]
)
def test_rechaza_participantes_invalidos(nombre, avatar):
    with pytest.raises(ValueError):
        Participante(nombre, avatar)


def test_rechaza_nombres_repetidos():
    with pytest.raises(ValueError):
        Torneo([Participante("Ana", 0), Participante("ANA", 1)])


def test_cada_uno_con_su_personaje_mientras_haya_para_todos():
    with pytest.raises(ValueError, match="personaje distinto"):
        Torneo([Participante("Ana", 0), Participante("Luis", 0)])
    # Con más inscritos que personajes no queda otra que repetir.
    gente = [Participante(f"P{i}", i % 18) for i in range(19)]
    assert len(Torneo(gente).participantes) == 19


def test_a_igualdad_de_puntos_pasa_la_mejor_racha():
    torneo = Torneo(personas(3), semilla=5)
    carrera = Carrera(3)
    carrera.avanzar(60)
    for corredor, racha in zip(carrera.corredores, (2, 7, 4), strict=True):
        corredor.puntos, corredor.racha = 100, racha
    assert torneo.registrar(carrera) == torneo.ultima_tanda[0].participante
    assert [r.racha for r in torneo.ultima_tanda] == [7, 4, 2]


def test_repetir_la_ultima_tanda_deja_el_torneo_como_antes():
    torneo = Torneo(personas(7), semilla=9)
    correr(torneo)
    correr(torneo)
    tanda, ronda, resultados = torneo.tanda, torneo.ronda, list(torneo.resultados)
    assert not torneo.es_final
    correr(torneo)  # cierra la ronda: la siguiente es la final
    assert torneo.es_final and torneo.puede_repetir
    torneo.repetir_ultima()
    assert (torneo.tanda, torneo.ronda, torneo.resultados) == (tanda, ronda, resultados)
    assert not torneo.puede_repetir
    with pytest.raises(ValueError):
        torneo.repetir_ultima()
    # Se vuelve a correr con otro resultado y el torneo sigue con normalidad.
    ganador = correr(torneo, [50, 0, 0][: len(tanda)])
    assert ganador == tanda[0]
    assert torneo.es_final and ganador in torneo.tanda


def test_se_puede_repetir_la_final():
    torneo = Torneo(personas(3), semilla=1)
    correr(torneo, [0, 10, 20])
    assert torneo.terminada
    torneo.repetir_ultima()
    assert not torneo.terminada and torneo.es_final
    correr(torneo, [30, 10, 20])
    assert torneo.podio[0].puntos == 30


def test_sorteo_reproducible_y_circuito_compartido():
    gente = personas(20)
    primero = Torneo(gente, semilla=6)
    segundo = Torneo(gente, semilla=6)
    distinto = Torneo(gente, semilla=7)
    assert primero.orden_sorteado == segundo.orden_sorteado
    assert primero.orden_sorteado != tuple(gente)
    assert primero.orden_sorteado != distinto.orden_sorteado
    assert primero.semilla_circuito == segundo.semilla_circuito
    assert primero.semilla_circuito != distinto.semilla_circuito
    # Todas las tandas recorren lo mismo: la pista 1 es igual con uno que con tres.
    def pista(carrera):
        return [o for o in carrera.obstaculos if o.jugador == 0]

    assert pista(Carrera(3, semilla=primero.semilla_circuito)) == pista(
        Carrera(1, semilla=primero.semilla_circuito)
    )


def test_rechaza_torneo_vacio():
    with pytest.raises(ValueError):
        Torneo([])
