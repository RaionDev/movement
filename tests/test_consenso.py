"""Pruebas de las estrategias de consenso entre jugadores."""
from __future__ import annotations

from movement.dominio.servicios.consenso import (
    EstrategiaMayoria,
    EstrategiaPromedio,
    LecturaPersona,
    SelectorEstrategia,
)
from movement.dominio.servicios.interprete import InterpreteGestos
from movement.dominio.valores import (
    Accion,
    ConfiguracionConsenso,
    SenalMovimiento,
    UmbralesGesto,
    ZonaLateral,
)

UMBRALES = UmbralesGesto(lateral=0.3, salto=0.2, agacharse=0.25)
INTERPRETE = InterpreteGestos(UMBRALES)
CONSENSO = ConfiguracionConsenso(max_personas=3, umbral_mayoria=0.5)


def _lectura(
    id_: int, x: float = 0.0, y: float = 0.0, conf: float = 0.9, calibrada: bool = True
):
    senal = SenalMovimiento(desplazamiento_x=x, desplazamiento_y=y, confianza=conf)
    return LecturaPersona(
        id_,
        senal,
        INTERPRETE.interpretar_zona(senal),
        INTERPRETE.interpretar_vertical(senal),
        calibrada=calibrada,
    )


def test_el_selector_elige_segun_la_cantidad_de_personas() -> None:
    selector = SelectorEstrategia(INTERPRETE, CONSENSO)
    assert selector.para(1).nombre == "individual"
    assert selector.para(2).nombre == "promedio"
    assert selector.para(3).nombre == "mayoria"
    assert selector.para(5).nombre == "mayoria"


def test_una_persona_impone_su_accion() -> None:
    selector = SelectorEstrategia(INTERPRETE, CONSENSO)
    resultado = selector.para(1).decidir([_lectura(1, x=0.5)])
    assert resultado.zona is ZonaLateral.DERECHA


def test_dos_personas_opuestas_se_cancelan() -> None:
    estrategia = EstrategiaPromedio(INTERPRETE)
    resultado = estrategia.decidir([_lectura(1, x=0.5), _lectura(2, x=-0.5)])
    assert resultado.zona is ZonaLateral.CENTRO
    assert resultado.senal_combinada is not None
    assert abs(resultado.senal_combinada.desplazamiento_x) < 1e-9


def test_dos_personas_suman_inclinaciones_parciales() -> None:
    """Ambas lecturas hacia el mismo lado mantienen la decision al promediarse."""
    estrategia = EstrategiaPromedio(INTERPRETE)
    resultado = estrategia.decidir([_lectura(1, x=0.32), _lectura(2, x=0.34)])
    assert resultado.zona is ZonaLateral.DERECHA


def test_dos_personas_una_quieta_atenua_a_la_otra() -> None:
    estrategia = EstrategiaPromedio(INTERPRETE)
    resultado = estrategia.decidir([_lectura(1, x=0.5), _lectura(2, x=0.0)])
    assert resultado.zona is ZonaLateral.CENTRO


def test_tres_personas_deciden_por_mayoria() -> None:
    estrategia = EstrategiaMayoria(CONSENSO)
    lecturas = [_lectura(1, x=0.5), _lectura(2, x=0.5), _lectura(3, x=-0.5)]
    resultado = estrategia.decidir(lecturas)
    assert resultado.zona is ZonaLateral.DERECHA
    assert resultado.participantes == 3


def test_sin_mayoria_no_se_emite_accion() -> None:
    estrategia = EstrategiaMayoria(ConfiguracionConsenso(umbral_mayoria=0.5))
    lecturas = [_lectura(1, x=0.5), _lectura(2, x=-0.5), _lectura(3, y=0.5)]
    resultado = estrategia.decidir(lecturas)
    assert resultado.zona is ZonaLateral.CENTRO


def test_la_mayoria_puede_ser_no_hacer_nada() -> None:
    estrategia = EstrategiaMayoria(CONSENSO)
    lecturas = [_lectura(1, x=0.5), _lectura(2), _lectura(3)]
    resultado = estrategia.decidir(lecturas)
    assert resultado.zona is ZonaLateral.CENTRO


def test_el_canal_vertical_es_independiente_del_lateral() -> None:
    """Saltar estando en un carril no borra el carril: son canales distintos."""
    estrategia = EstrategiaMayoria(CONSENSO)
    lecturas = [_lectura(id_, x=0.5, y=0.5) for id_ in (1, 2, 3)]
    resultado = estrategia.decidir(lecturas)

    assert resultado.zona is ZonaLateral.DERECHA
    assert resultado.gesto is Accion.SALTAR


def test_lecturas_sin_confianza_se_ignoran() -> None:
    estrategia = EstrategiaMayoria(CONSENSO)
    resultado = estrategia.decidir([_lectura(1, x=0.5, conf=0.0)])
    assert resultado.zona is ZonaLateral.CENTRO


def test_personas_sin_calibrar_no_diluyen_ni_votan() -> None:
    promedio = EstrategiaPromedio(INTERPRETE)
    res_promedio = promedio.decidir([_lectura(1, x=0.5), _lectura(2, x=0.0, calibrada=False)])
    assert res_promedio.zona is ZonaLateral.DERECHA
    assert res_promedio.participantes == 1

    mayoria = EstrategiaMayoria(CONSENSO)
    res_mayoria = mayoria.decidir([
        _lectura(1, x=0.5),
        _lectura(2, x=0.0, calibrada=False),
        _lectura(3, x=0.0, calibrada=False),
    ])
    assert res_mayoria.zona is ZonaLateral.DERECHA
    assert res_mayoria.participantes == 1


def test_empate_exacto_en_mayoria_devuelve_neutro() -> None:
    estrategia = EstrategiaMayoria(ConfiguracionConsenso(umbral_mayoria=0.5))
    resultado = estrategia.decidir([_lectura(1, x=0.5, conf=0.9), _lectura(2, x=-0.5, conf=0.9)])
    assert resultado.zona is ZonaLateral.CENTRO
