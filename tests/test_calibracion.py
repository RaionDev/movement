"""Pruebas del calibrador por persona."""
from __future__ import annotations

import pytest
from conftest import construir_pose

from movement.dominio.servicios.calibracion import CalibradorPersonas
from movement.dominio.valores import UmbralesGesto

UMBRALES = UmbralesGesto(lateral=0.3, salto=0.2, agacharse=0.25)


def _calibrador() -> CalibradorPersonas:
    return CalibradorPersonas(UMBRALES, muestras_arranque=1)


def test_la_primera_lectura_define_la_linea_base() -> None:
    calibrador = _calibrador()
    senal = calibrador.senal(1, construir_pose())
    assert senal.desplazamiento_x == 0.0
    assert senal.desplazamiento_y == 0.0


def test_moverse_a_la_derecha_da_desplazamiento_positivo() -> None:
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_x=320.0))
    senal = calibrador.senal(1, construir_pose(centro_x=370.0, altura_torso=100.0))
    assert senal.desplazamiento_x > 0.4


def test_saltar_da_desplazamiento_vertical_positivo() -> None:
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_y=240.0))
    senal = calibrador.senal(1, construir_pose(centro_y=200.0))
    assert senal.desplazamiento_y > 0.3


def test_la_compresion_de_torso_se_sigue_midiendo_como_dato() -> None:
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(altura_torso=100.0))
    senal = calibrador.senal(1, construir_pose(altura_torso=70.0))
    assert senal.compresion_torso > 0.25


def test_la_senal_es_independiente_de_la_distancia_a_la_camara() -> None:
    """Un mismo gesto a distinta escala produce la misma senal normalizada."""
    cerca, lejos = _calibrador(), _calibrador()
    cerca.senal(1, construir_pose(centro_x=320.0, altura_torso=200.0))
    lejos.senal(1, construir_pose(centro_x=320.0, altura_torso=50.0))

    senal_cerca = cerca.senal(1, construir_pose(centro_x=420.0, altura_torso=200.0))
    senal_lejos = lejos.senal(1, construir_pose(centro_x=345.0, altura_torso=50.0))
    assert abs(senal_cerca.desplazamiento_x - senal_lejos.desplazamiento_x) < 1e-6


def test_cada_persona_tiene_su_propia_linea_base() -> None:
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_x=200.0))
    calibrador.senal(2, construir_pose(centro_x=600.0))

    assert calibrador.senal(1, construir_pose(centro_x=200.0)).desplazamiento_x == 0.0
    assert calibrador.senal(2, construir_pose(centro_x=600.0)).desplazamiento_x == 0.0


def test_olvidar_descarta_a_quien_salio_de_escena() -> None:
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_x=200.0))
    calibrador.olvidar({2})
    assert calibrador.calibrado(1) is False


def test_el_reposo_adapta_la_linea_base_pero_el_gesto_no() -> None:
    calibrador = CalibradorPersonas(
        UMBRALES, adaptativa=True, factor_adaptacion=0.5, muestras_arranque=1
    )
    calibrador.senal(1, construir_pose(centro_x=320.0))

    for _ in range(5):
        senal = calibrador.senal(1, construir_pose(centro_x=370.0))
    # Al mantener el gesto la senal no se desvanece: la base queda congelada.
    assert senal.desplazamiento_x > 0.4


def test_inclinar_el_torso_activa_el_lateral_sin_mover_los_pies() -> None:
    """Las caderas no se mueven: el gesto se ve en los hombros y en la inclinacion."""
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_x=320.0))
    senal = calibrador.senal(1, construir_pose(centro_x=320.0, inclinacion=0.4))

    assert senal.componente_inclinacion > 0.3
    assert senal.desplazamiento_x > UMBRALES.lateral


def test_inclinarse_al_otro_lado_da_signo_negativo() -> None:
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_x=320.0))
    senal = calibrador.senal(1, construir_pose(centro_x=320.0, inclinacion=-0.4))
    assert senal.desplazamiento_x < -UMBRALES.lateral


def test_se_toma_el_gesto_mas_marcado_y_no_la_suma() -> None:
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_x=320.0))
    senal = calibrador.senal(1, construir_pose(centro_x=350.0, inclinacion=0.5))

    componentes = (senal.componente_posicion, senal.componente_inclinacion)
    assert all(componente > 0.0 for componente in componentes)
    assert senal.desplazamiento_x == max(componentes)
    assert senal.desplazamiento_x < sum(componentes)


def test_una_postura_ladeada_en_reposo_no_dispara() -> None:
    """Si te calibras algo ladeado, esa inclinacion pasa a ser tu neutro."""
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(inclinacion=0.15))
    senal = calibrador.senal(1, construir_pose(inclinacion=0.15))
    assert abs(senal.desplazamiento_x) < 1e-9


def test_un_gesto_lento_no_es_absorbido_por_la_linea_base() -> None:
    """Fuera de la zona de reposo la referencia se congela y el gesto persiste."""
    calibrador = CalibradorPersonas(
        UMBRALES, adaptativa=True, factor_adaptacion=0.5, muestras_arranque=1
    )
    calibrador.senal(1, construir_pose(centro_x=320.0))

    for paso in range(1, 7):  # la inclinacion crece poco a poco
        senal = calibrador.senal(1, construir_pose(centro_x=320.0, inclinacion=0.06 * paso))

    assert senal.desplazamiento_x > UMBRALES.lateral


def test_agacharse_flexionando_las_rodillas_baja_la_referencia() -> None:
    """El torso no se acorta: lo que delata el gesto es que los hombros bajan."""
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_y=240.0, altura_torso=100.0))
    senal = calibrador.senal(1, construir_pose(centro_y=290.0, altura_torso=100.0))

    assert senal.compresion_torso == 0.0
    assert senal.desplazamiento_y < 0
    assert senal.intensidad_agacharse > UMBRALES.agacharse


def test_encorvarse_cuenta_porque_tambien_baja_los_hombros() -> None:
    """No hace falta una regla aparte: encorvarse desciende la referencia."""
    calibrador = _calibrador()
    calibrador.senal(1, construir_pose(centro_y=240.0, altura_torso=100.0))
    senal = calibrador.senal(1, construir_pose(centro_y=240.0, altura_torso=40.0))

    assert senal.intensidad_agacharse > UMBRALES.agacharse


def test_funciona_con_las_caderas_fuera_del_encuadre() -> None:
    """De cerca las caderas se salen del cuadro y el detector las inventa."""
    calibrador = _calibrador()
    sin_caderas = dict(confianza_caderas=0.05, ancho_hombros=80.0, altura_torso=100.0)

    calibrador.senal(1, construir_pose(centro_y=240.0, **sin_caderas))
    senal = calibrador.senal(1, construir_pose(centro_y=280.0, **sin_caderas))

    # La escala pasa a ser el ancho de hombros, que si es visible y estable.
    assert senal.confianza > 0.0
    assert senal.intensidad_agacharse > UMBRALES.agacharse


def test_sin_caderas_no_se_inventa_inclinacion() -> None:
    calibrador = _calibrador()
    sin_caderas = dict(confianza_caderas=0.05)

    calibrador.senal(1, construir_pose(centro_x=320.0, **sin_caderas))
    senal = calibrador.senal(1, construir_pose(centro_x=320.0, inclinacion=0.5, **sin_caderas))

    assert senal.componente_inclinacion == 0.0
    assert senal.componente_posicion > 0.0  # los hombros si se desplazaron


def test_sin_hombros_fiables_no_hay_senal() -> None:
    calibrador = _calibrador()
    assert calibrador.senal(1, construir_pose(confianza=0.05)).valida is False


def test_la_referencia_se_promedia_al_arrancar_y_no_emite_senal() -> None:
    """Mientras se fija la referencia no hay que disparar nada."""
    calibrador = CalibradorPersonas(UMBRALES, muestras_arranque=4)
    for _ in range(4):
        senal = calibrador.senal(1, construir_pose(centro_y=240.0))
        assert senal.desplazamiento_y == 0.0
    assert calibrador.calibrado(1) is True


def test_la_referencia_fija_no_se_mueve_aunque_te_quedes_agachado() -> None:
    """El caso que rompia: quedarse abajo arrastraba la referencia."""
    calibrador = CalibradorPersonas(UMBRALES, muestras_arranque=1)
    calibrador.senal(1, construir_pose(centro_y=240.0))

    for _ in range(40):  # mucho rato agachado
        calibrador.senal(1, construir_pose(centro_y=290.0))

    # Al volver a la postura inicial la senal es cero: no parece un salto.
    senal = calibrador.senal(1, construir_pose(centro_y=240.0))
    assert abs(senal.desplazamiento_y) < 1e-9


def test_el_modo_adaptativo_si_sigue_al_jugador_en_reposo() -> None:
    calibrador = CalibradorPersonas(
        UMBRALES, adaptativa=True, factor_adaptacion=0.5, muestras_arranque=1
    )
    calibrador.senal(1, construir_pose(centro_y=240.0))

    for _ in range(10):  # desplazamiento pequeno, dentro de la zona de reposo
        calibrador.senal(1, construir_pose(centro_y=241.0))

    senal = calibrador.senal(1, construir_pose(centro_y=241.0))
    assert abs(senal.desplazamiento_y) < 0.005


def test_moverse_durante_calibracion_reinicia_el_tramo() -> None:
    calibrador = CalibradorPersonas(UMBRALES, muestras_arranque=4)
    for _ in range(3):
        calibrador.senal(1, construir_pose())
    calibrador.senal(1, construir_pose(centro_x=360))
    assert calibrador.progreso(1) == 0.25
    for _ in range(3):
        calibrador.senal(1, construir_pose(centro_x=360))
    assert calibrador.calibrado(1)
    assert calibrador.senal(1, construir_pose(centro_x=360)).desplazamiento_x == 0


def test_deriva_lenta_no_se_confunde_con_reposo() -> None:
    calibrador = CalibradorPersonas(UMBRALES, muestras_arranque=12)
    for paso in range(12):
        calibrador.senal(1, construir_pose(centro_x=320 + paso * 2))
    assert not calibrador.calibrado(1)


def test_perder_confianza_reinicia_solo_la_calibracion_pendiente() -> None:
    calibrador = CalibradorPersonas(UMBRALES, muestras_arranque=2)
    calibrador.senal(1, construir_pose())
    calibrador.senal(1, construir_pose(confianza=0.05))
    assert calibrador.progreso(1) == 0
    for _ in range(2):
        calibrador.senal(1, construir_pose())
    calibrador.senal(1, construir_pose(confianza=0.05))
    assert calibrador.calibrado(1)


@pytest.mark.parametrize("tolerancia", [0, -0.1, float("nan"), float("inf")])
def test_tolerancia_debe_ser_positiva_y_finita(tolerancia: float) -> None:
    with pytest.raises(ValueError, match="tolerancia_movimiento"):
        CalibradorPersonas(UMBRALES, tolerancia_movimiento=tolerancia)


def test_referencia_no_expone_la_base_mutable_y_se_borra_al_reiniciar():
    calibrador = CalibradorPersonas(UMBRALES, muestras_arranque=2)
    pose = construir_pose(centro_x=320)
    assert calibrador.referencia(1) is None
    calibrador.senal(1, pose)
    assert calibrador.referencia(1) is None
    calibrador.senal(1, pose)
    referencia = calibrador.referencia(1)
    assert referencia.x == pose.centro_hombros.x
    assert referencia.y == pose.centro_hombros.y
    calibrador.senal(1, construir_pose(centro_x=400))
    assert calibrador.referencia(1) == referencia
    calibrador.reiniciar()
    assert calibrador.referencia(1) is None
