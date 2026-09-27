"""Pruebas de las utilidades de foco que no dependen de la API de Windows."""
from __future__ import annotations

from movement.presentacion.windows_api import (
    es_windows,
    hacer_no_activable,
    recortar,
    reiniciar_atajos,
    tecla_pulsada,
    titulo_ventana_activa,
)
from movement.presentacion.windows_api import VK_F8


def test_detecta_la_plataforma() -> None:
    assert es_windows("win32") is True
    assert es_windows("linux") is False


def test_recortar_deja_intactos_los_titulos_cortos() -> None:
    assert recortar("Subway Surfers") == "Subway Surfers"


def test_recortar_acorta_los_titulos_largos() -> None:
    recortado = recortar("Una ventana con un titulo muy largo", maximo=20)
    assert len(recortado) == 20
    assert recortado.endswith("...")


def test_un_titulo_vacio_se_describe_como_desconocido() -> None:
    assert recortar("") == "desconocida"


def test_las_funciones_nunca_lanzan_excepciones() -> None:
    """La vista previa no debe tumbar la sesion si la API falla o no existe."""
    assert isinstance(hacer_no_activable("ventana inexistente 12345"), bool)
    assert isinstance(titulo_ventana_activa(), str)


def test_los_atajos_globales_nunca_lanzan() -> None:
    reiniciar_atajos()
    assert isinstance(tecla_pulsada(VK_F8), bool)
