"""Atajos con poses sinteticas y reloj determinista."""
from __future__ import annotations

import pytest
from conftest import construir_pose_brazos

from movement.dominio.entidades import PersonaDetectada
from movement.dominio.servicios.gestos_especiales import GestosEspeciales
from movement.dominio.valores import ConfiguracionGestosEspeciales


def _personas(gesto, id_=1, **parametros):
    return [PersonaDetectada(id_, construir_pose_brazos(gesto, **parametros))]


def test_recalibrar_espera_a_bajar_brazos_y_prepararse():
    servicio = GestosEspeciales(ConfiguracionGestosEspeciales())
    for marca in (0, 0.6, 1.3, 1.8):
        resultado = servicio.procesar(_personas("recalibrar"), marca)
        assert resultado.bloquear and not resultado.recalibrar
    for marca in (2, 2.6):
        assert not servicio.procesar(_personas("reposo"), marca).recalibrar
    resultado = servicio.procesar(_personas("reposo"), 3.1)
    assert resultado.recalibrar and not resultado.bloquear
    assert not servicio.procesar(_personas("reposo"), 3.2).recalibrar


def test_espacio_una_vez_hasta_separar_y_bajar_manos():
    servicio = GestosEspeciales(ConfiguracionGestosEspeciales())
    assert not servicio.procesar(_personas("espacio"), 0).espacio
    assert servicio.procesar(_personas("espacio"), 0.3).espacio
    for marca in (0.5, 1, 1.5):
        assert not servicio.procesar(_personas("espacio"), marca).espacio
    servicio.procesar(_personas("reposo"), 1.6)
    servicio.procesar(_personas("reposo"), 2)
    servicio.procesar(_personas("espacio"), 2.1)
    assert servicio.procesar(_personas("espacio"), 2.4).espacio


@pytest.mark.parametrize("gesto", ["recalibrar", "espacio"])
def test_confianza_baja_o_perdida_interrumpe_confirmacion(gesto):
    servicio = GestosEspeciales(ConfiguracionGestosEspeciales())
    servicio.procesar(_personas(gesto), 0)
    servicio.procesar(_personas(gesto, confianza=0.1), 0.2)
    resultado = servicio.procesar(_personas(gesto), 0.5)
    assert not resultado.espacio and "0%" in resultado.aviso
    servicio.procesar([], 0.6)
    assert "0%" in servicio.procesar(_personas(gesto), 0.8).aviso


def test_no_acumula_tiempo_de_personas_distintas():
    servicio = GestosEspeciales(ConfiguracionGestosEspeciales())
    servicio.procesar(_personas("espacio", id_=1), 0)
    assert not servicio.procesar(_personas("espacio", id_=2), 0.3).espacio


def test_no_confirma_tras_un_intervalo_sin_fotogramas():
    servicio = GestosEspeciales(ConfiguracionGestosEspeciales())
    servicio.procesar(_personas("espacio"), 0)
    assert not servicio.procesar(_personas("espacio"), 5).espacio


def test_perder_deteccion_no_rearma_espacio():
    servicio = GestosEspeciales(ConfiguracionGestosEspeciales())
    servicio.procesar(_personas("espacio"), 0)
    assert servicio.procesar(_personas("espacio"), 0.3).espacio
    servicio.procesar([], 0.5)
    servicio.procesar(_personas("espacio"), 0.7)
    assert not servicio.procesar(_personas("espacio"), 1).espacio


def test_desactivado_no_bloquea():
    servicio = GestosEspeciales(ConfiguracionGestosEspeciales(activo=False))
    assert not servicio.procesar(_personas("recalibrar"), 0).bloquear


@pytest.mark.parametrize("ancho", [40, 80, 160])
def test_independiente_de_posicion_y_distancia(ancho):
    servicio = GestosEspeciales(ConfiguracionGestosEspeciales())
    personas = _personas("espacio", ancho_hombros=ancho, centro_x=600, centro_y=500)
    servicio.procesar(personas, 0)
    assert servicio.procesar(personas, 0.3).espacio
