"""Carga de la configuracion desde YAML con valores por defecto seguros."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from pathlib import Path
from typing import Any, TypeVar

import yaml

from ..aplicacion.dto import (
    ConfiguracionApp,
    ConfiguracionCalibracion,
    ConfiguracionCamara,
    ConfiguracionEstabilidad,
    ConfiguracionModelo,
    ConfiguracionTeclado,
)
from ..aplicacion.puertos import RepositorioConfiguracion
from ..dominio.valores import ConfiguracionConsenso, ConfiguracionGestosEspeciales, UmbralesGesto

T = TypeVar("T")

_CLAVES_RAIZ = frozenset({
    "camara",
    "modelo",
    "teclado",
    "umbrales",
    "consenso",
    "estabilidad",
    "calibracion",
    "gestos_especiales",
    "modo_lateral",
    "mostrar_ventana",
    "ventana_siempre_encima",
})


def _construir(tipo: type[T], datos: Mapping[str, Any] | None) -> T:
    """Crea una dataclass rechazando claves desconocidas del archivo."""
    if datos is None:
        return tipo()  # type: ignore[call-arg]
    if not isinstance(datos, Mapping):
        raise ValueError(f"La seccion de {tipo.__name__} debe ser un diccionario")
    if not datos:
        return tipo()  # type: ignore[call-arg]
    if not is_dataclass(tipo):
        raise TypeError(f"{tipo!r} no es una dataclass")
    validos = {campo.name for campo in fields(tipo)}
    desconocidas = set(datos) - validos
    if desconocidas:
        raise ValueError(
            f"Claves no reconocidas para {tipo.__name__}: {', '.join(sorted(desconocidas))}"
        )
    return tipo(**{clave: valor for clave, valor in datos.items()})  # type: ignore[call-arg]


class ConfiguracionYaml(RepositorioConfiguracion):
    """Lee `config/config.yaml`; si no existe, usa los valores por defecto."""

    def __init__(self, ruta: str | Path | None = None) -> None:
        self._ruta = Path(ruta) if ruta else None

    def cargar(self) -> ConfiguracionApp:
        datos: Mapping[str, Any] = {}
        if self._ruta is not None:
            if not self._ruta.exists():
                raise FileNotFoundError(f"No existe el archivo de configuracion: {self._ruta}")
            leido = yaml.safe_load(self._ruta.read_text(encoding="utf-8"))
            if leido is not None:
                if not isinstance(leido, Mapping):
                    raise ValueError("El archivo de configuracion debe ser un diccionario YAML")
                desconocidas = set(leido) - _CLAVES_RAIZ
                if desconocidas:
                    raise ValueError(
                        "Claves no reconocidas en la configuracion: "
                        + ", ".join(sorted(desconocidas))
                    )
                datos = leido

        return ConfiguracionApp(
            camara=_construir(ConfiguracionCamara, datos.get("camara")),
            modelo=_construir(ConfiguracionModelo, datos.get("modelo")),
            teclado=_construir(ConfiguracionTeclado, datos.get("teclado")),
            umbrales=_construir(UmbralesGesto, datos.get("umbrales")),
            consenso=_construir(ConfiguracionConsenso, datos.get("consenso")),
            estabilidad=_construir(ConfiguracionEstabilidad, datos.get("estabilidad")),
            calibracion=_construir(ConfiguracionCalibracion, datos.get("calibracion")),
            gestos_especiales=_construir(
                ConfiguracionGestosEspeciales, datos.get("gestos_especiales")
            ),
            modo_lateral=str(datos.get("modo_lateral", "carriles")),
            mostrar_ventana=bool(datos.get("mostrar_ventana", True)),
            ventana_siempre_encima=bool(datos.get("ventana_siempre_encima", True)),
        )
