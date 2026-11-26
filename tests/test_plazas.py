"""Reparto de personas entre las pistas, sin cámara ni modelo."""

from __future__ import annotations

import pytest
from conftest import construir_pose

from movement.dominio.entidades import FotogramaAnalizado, PersonaDetectada
from movement.dominio.servicios.plazas import AsignadorPlazas

ANCHO = 1000


def _persona(id_: int, x: float, tamano: float = 100.0) -> PersonaDetectada:
    return PersonaDetectada(
        id_seguimiento=id_,
        pose=construir_pose(centro_x=x),
        confianza=0.9,
        caja=(x - tamano / 2, 100, x + tamano / 2, 100 + tamano * 3),
    )


def _fotograma(marca: float, *personas: PersonaDetectada) -> FotogramaAnalizado:
    return FotogramaAnalizado(0, marca, list(personas), ancho=ANCHO, alto=600)


def _ids(asignacion) -> dict[int, int]:
    return {plaza: p.id_seguimiento for plaza, p in asignacion.personas.items()}


def test_tres_personas_se_reparten_de_izquierda_a_derecha():
    asignador = AsignadorPlazas(3)
    asignacion = asignador.asignar(
        _fotograma(0, _persona(7, 820), _persona(4, 180), _persona(9, 500))
    )
    assert _ids(asignacion) == {0: 4, 1: 9, 2: 7}
    assert asignacion.nuevas == {0, 1, 2}


def test_el_orden_se_respeta_aunque_todos_esten_a_un_lado():
    """Repartir por cercanía al tercio de cada pista desordenaría a los jugadores."""
    asignacion = AsignadorPlazas(3).asignar(
        _fotograma(0, _persona(1, 100), _persona(2, 250), _persona(3, 400))
    )
    assert _ids(asignacion) == {0: 1, 1: 2, 2: 3}


def test_la_plaza_sigue_a_la_persona_aunque_se_mueva_y_se_crucen():
    asignador = AsignadorPlazas(2)
    asignador.asignar(_fotograma(0, _persona(1, 300), _persona(2, 700)))
    asignacion = asignador.asignar(_fotograma(0.1, _persona(1, 620), _persona(2, 380)))
    assert _ids(asignacion) == {0: 1, 1: 2}
    assert asignacion.nuevas == frozenset()


def test_si_el_rastreador_cambia_el_identificador_conserva_la_plaza_y_la_calibracion():
    asignador = AsignadorPlazas(3)
    asignador.asignar(_fotograma(0, _persona(1, 180), _persona(2, 500), _persona(3, 820)))
    asignacion = asignador.asignar(
        _fotograma(0.2, _persona(1, 180), _persona(14, 520), _persona(3, 820))
    )
    assert _ids(asignacion) == {0: 1, 1: 14, 2: 3}
    assert asignacion.nuevas == frozenset()


def test_un_desconocido_lejos_no_roba_una_plaza_reservada():
    asignador = AsignadorPlazas(2)
    asignador.asignar(_fotograma(0, _persona(1, 250), _persona(2, 750)))
    # El jugador 1 desaparece un instante y alguien entra por el otro extremo.
    asignacion = asignador.asignar(_fotograma(0.5, _persona(2, 750), _persona(8, 980)))
    assert _ids(asignacion) == {1: 2}


def test_pasado_el_olvido_la_plaza_queda_libre_para_otra_persona():
    asignador = AsignadorPlazas(2, olvido=1.0)
    asignador.asignar(_fotograma(0, _persona(1, 250), _persona(2, 750)))
    asignador.asignar(_fotograma(0.5, _persona(2, 750)))
    asignador.asignar(_fotograma(1.2, _persona(2, 750)))
    asignacion = asignador.asignar(_fotograma(1.6, _persona(2, 750), _persona(8, 600)))
    assert _ids(asignacion) == {0: 8, 1: 2}
    assert asignacion.nuevas == {0}


def test_con_mas_personas_que_plazas_juegan_las_mas_cercanas_a_la_camara():
    asignacion = AsignadorPlazas(2).asignar(
        _fotograma(
            0,
            _persona(1, 200, tamano=150),
            _persona(2, 500, tamano=40),  # alguien al fondo
            _persona(3, 800, tamano=140),
        )
    )
    assert _ids(asignacion) == {0: 1, 1: 3}


def test_identificadores_anonimos_conservan_la_plaza_por_cercania():
    """Sin rastreo el detector numera por orden y esos números no identifican a nadie."""
    asignador = AsignadorPlazas(2)
    asignador.asignar(_fotograma(0, _persona(-1, 250), _persona(-2, 750)))
    asignacion = asignador.asignar(_fotograma(0.1, _persona(-1, 760), _persona(-2, 240)))
    assert {plaza: p.caja[0] + 50 for plaza, p in asignacion.personas.items()} == {0: 240, 1: 760}
    assert asignacion.nuevas == frozenset()


def test_reiniciar_cambia_las_plazas_y_vuelve_a_repartir():
    asignador = AsignadorPlazas(3)
    asignador.asignar(_fotograma(0, _persona(1, 180), _persona(2, 500), _persona(3, 820)))
    asignador.reiniciar(plazas=1)
    asignacion = asignador.asignar(_fotograma(0.1, _persona(1, 180), _persona(2, 500)))
    assert len(asignacion.personas) == 1
    assert asignacion.nuevas == {0}
    with pytest.raises(ValueError):
        asignador.reiniciar(plazas=0)
