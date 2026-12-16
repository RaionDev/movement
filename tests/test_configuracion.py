"""Pruebas de carga y validacion de configuracion YAML y DTOs."""
from __future__ import annotations

from pathlib import Path

import pytest

from movement.aplicacion.dto import (
    ConfiguracionApp,
    ConfiguracionCamara,
    ConfiguracionEstabilidad,
    ConfiguracionModelo,
    ConfiguracionTeclado,
)
from movement.dominio.valores import ConfiguracionConsenso
from movement.infraestructura.configuracion import ConfiguracionYaml


def test_carga_configuracion_por_defecto_del_repositorio() -> None:
    ruta = Path(__file__).parents[1] / "config" / "config.yaml"
    cfg = ConfiguracionYaml(ruta).cargar()
    assert cfg.modo_lateral in ("carriles", "gestos")
    assert cfg.modelo.max_personas >= 1


def test_rechaza_claves_desconocidas_en_raiz(tmp_path: Path) -> None:
    ruta = tmp_path / "config.yaml"
    ruta.write_text("modo_latral: carriles\n", encoding="utf-8")
    with pytest.raises(ValueError, match="modo_latral"):
        ConfiguracionYaml(ruta).cargar()


def test_rechaza_yaml_que_no_sea_diccionario(tmp_path: Path) -> None:
    ruta = tmp_path / "config.yaml"
    ruta.write_text("- uno\n- dos\n", encoding="utf-8")
    with pytest.raises(ValueError, match="diccionario"):
        ConfiguracionYaml(ruta).cargar()


def test_valida_rangos_en_dtos_y_valores() -> None:
    with pytest.raises(ValueError):
        ConfiguracionCamara(ancho=0)
    with pytest.raises(ValueError):
        ConfiguracionModelo(tamano_entrada=-1)
    with pytest.raises(ValueError):
        ConfiguracionTeclado(modo="rafaga")
    with pytest.raises(ValueError):
        ConfiguracionEstabilidad(retardo_agacharse=-0.1)
    with pytest.raises(ValueError):
        ConfiguracionApp(modo_lateral="libre")
    with pytest.raises(ValueError):
        ConfiguracionConsenso(umbral_mayoria=0.0)
