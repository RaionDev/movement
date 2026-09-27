"""Pruebas del interprete de gestos."""
from __future__ import annotations

from movement.dominio.servicios.interprete import InterpreteGestos
from movement.dominio.valores import Accion, SenalMovimiento, UmbralesGesto

UMBRALES = UmbralesGesto(lateral=0.3, salto=0.2, agacharse=0.25, histeresis=0.6)


def _interprete() -> InterpreteGestos:
    return InterpreteGestos(UMBRALES)


def test_senal_en_reposo_no_produce_accion() -> None:
    accion = _interprete().interpretar(SenalMovimiento(confianza=0.9))
    assert accion is Accion.NINGUNA


def test_desplazamiento_positivo_es_derecha() -> None:
    senal = SenalMovimiento(desplazamiento_x=0.45, confianza=0.9)
    assert _interprete().interpretar(senal) is Accion.DERECHA


def test_desplazamiento_negativo_es_izquierda() -> None:
    senal = SenalMovimiento(desplazamiento_x=-0.45, confianza=0.9)
    assert _interprete().interpretar(senal) is Accion.IZQUIERDA


def test_el_salto_tiene_prioridad_sobre_el_lateral() -> None:
    senal = SenalMovimiento(desplazamiento_x=0.5, desplazamiento_y=0.3, confianza=0.9)
    assert _interprete().interpretar(senal) is Accion.SALTAR


def test_la_compresion_de_torso_no_decide_nada() -> None:
    """Quedo como dato de diagnostico; lo que manda es el descenso del cuerpo."""
    senal = SenalMovimiento(compresion_torso=0.9, confianza=0.9)
    assert _interprete().interpretar(senal) is Accion.NINGUNA


def test_confianza_baja_se_descarta() -> None:
    senal = SenalMovimiento(desplazamiento_x=0.9, confianza=0.1)
    assert _interprete().interpretar(senal) is Accion.NINGUNA


def test_la_histeresis_mantiene_la_accion_activa() -> None:
    interprete = _interprete()
    senal_debil = SenalMovimiento(desplazamiento_x=0.2, confianza=0.9)

    assert interprete.interpretar(senal_debil) is Accion.NINGUNA
    assert interprete.interpretar(senal_debil, Accion.DERECHA) is Accion.DERECHA


def test_la_histeresis_suelta_la_accion_al_volver_al_centro() -> None:
    senal = SenalMovimiento(desplazamiento_x=0.1, confianza=0.9)
    assert _interprete().interpretar(senal, Accion.DERECHA) is Accion.NINGUNA


def test_bajar_el_cuerpo_es_agacharse() -> None:
    senal = SenalMovimiento(desplazamiento_y=-0.4, confianza=0.9)
    assert _interprete().interpretar(senal) is Accion.AGACHARSE


def test_subir_el_cuerpo_es_saltar() -> None:
    senal = SenalMovimiento(desplazamiento_y=0.4, confianza=0.9)
    assert _interprete().interpretar(senal) is Accion.SALTAR


def test_un_descenso_leve_no_dispara_nada() -> None:
    senal = SenalMovimiento(desplazamiento_y=-0.1, confianza=0.9)
    assert _interprete().interpretar(senal) is Accion.NINGUNA
