"""Pruebas del control lateral por carriles."""
from __future__ import annotations

from movement.dominio.servicios.carriles import ControlLateralPorGestos, SeguidorCarriles
from movement.dominio.valores import Accion, ZonaLateral


def _mover(seguidor: SeguidorCarriles, zona: ZonaLateral) -> Accion:
    """Pide el paso pendiente y lo da por emitido."""
    accion = seguidor.accion_pendiente(zona)
    seguidor.confirmar(accion)
    return accion


def test_arranca_en_el_carril_central() -> None:
    assert SeguidorCarriles().carril is ZonaLateral.CENTRO


def test_apartarse_mueve_al_personaje() -> None:
    seguidor = SeguidorCarriles()
    assert _mover(seguidor, ZonaLateral.DERECHA) is Accion.DERECHA
    assert seguidor.carril is ZonaLateral.DERECHA


def test_volver_al_centro_devuelve_al_personaje() -> None:
    """El caso que falla sin estado: volver al centro tiene que emitir una tecla."""
    seguidor = SeguidorCarriles()
    _mover(seguidor, ZonaLateral.DERECHA)

    assert _mover(seguidor, ZonaLateral.CENTRO) is Accion.IZQUIERDA
    assert seguidor.carril is ZonaLateral.CENTRO


def test_quedarse_quieto_no_emite_nada() -> None:
    seguidor = SeguidorCarriles()
    _mover(seguidor, ZonaLateral.DERECHA)
    assert seguidor.accion_pendiente(ZonaLateral.DERECHA) is Accion.NINGUNA


def test_cruzar_de_un_extremo_al_otro_son_dos_pasos() -> None:
    seguidor = SeguidorCarriles()
    _mover(seguidor, ZonaLateral.IZQUIERDA)

    assert _mover(seguidor, ZonaLateral.DERECHA) is Accion.DERECHA
    assert seguidor.carril is ZonaLateral.CENTRO  # el juego solo salta un carril
    assert _mover(seguidor, ZonaLateral.DERECHA) is Accion.DERECHA
    assert seguidor.carril is ZonaLateral.DERECHA


def test_un_paso_no_confirmado_sigue_pendiente() -> None:
    """Si el estabilizador filtra la tecla, el paso se reintenta."""
    seguidor = SeguidorCarriles()
    assert seguidor.accion_pendiente(ZonaLateral.DERECHA) is Accion.DERECHA
    assert seguidor.accion_pendiente(ZonaLateral.DERECHA) is Accion.DERECHA
    assert seguidor.carril is ZonaLateral.CENTRO


def test_el_personaje_no_se_sale_de_los_carriles() -> None:
    seguidor = SeguidorCarriles()
    for _ in range(4):
        _mover(seguidor, ZonaLateral.DERECHA)
    assert seguidor.carril is ZonaLateral.DERECHA


def test_reiniciar_da_por_centrado_al_personaje() -> None:
    seguidor = SeguidorCarriles()
    _mover(seguidor, ZonaLateral.DERECHA)
    seguidor.reiniciar()
    assert seguidor.carril is ZonaLateral.CENTRO


def test_el_modo_gestos_no_recuerda_posicion() -> None:
    control = ControlLateralPorGestos()
    control.confirmar(Accion.DERECHA)
    assert control.accion_pendiente(ZonaLateral.CENTRO) is Accion.NINGUNA
    assert control.accion_pendiente(ZonaLateral.DERECHA) is Accion.DERECHA
