"""Prueba de integracion del caso de uso, sin camara ni modelo reales."""
from __future__ import annotations

from conftest import construir_pose

from movement.aplicacion.casos_uso.procesar_fotograma import ProcesarFotograma
from movement.dominio.entidades import FotogramaAnalizado, PersonaDetectada
from movement.dominio.servicios.calibracion import CalibradorPersonas
from movement.dominio.servicios.carriles import SeguidorCarriles
from movement.dominio.servicios.consenso import SelectorEstrategia
from movement.dominio.servicios.estabilizador import EstabilizadorAcciones
from movement.dominio.servicios.interprete import InterpreteGestos
from movement.dominio.valores import Accion, ConfiguracionConsenso, UmbralesGesto

UMBRALES = UmbralesGesto(lateral=0.3, salto=0.2, agacharse=0.25)


def _procesador(max_personas: int = 3) -> ProcesarFotograma:
    interprete = InterpreteGestos(UMBRALES)
    return ProcesarFotograma(
        calibrador=CalibradorPersonas(UMBRALES, muestras_arranque=1),
        interprete=interprete,
        selector=SelectorEstrategia(interprete, ConfiguracionConsenso(max_personas=max_personas)),
        estabilizador_vertical=EstabilizadorAcciones(
            fotogramas_confirmacion=1,
            enfriamiento_segundos=0.0,
            enfriamiento_entre_acciones=0.0,
        ),
        estabilizador_lateral=EstabilizadorAcciones(
            fotogramas_confirmacion=1,
            enfriamiento_segundos=0.0,
            enfriamiento_entre_acciones=0.0,
        ),
        control_lateral=SeguidorCarriles(),
        max_personas=max_personas,
    )


def _fotograma(
    indice: int, marca: float, centros: dict[int, float], centro_y: float = 240.0
) -> FotogramaAnalizado:
    personas = [
        PersonaDetectada(
            id_seguimiento=id_,
            pose=construir_pose(centro_x=x, centro_y=centro_y),
            confianza=0.9,
            caja=(x - 60, 140, x + 60, 420),
        )
        for id_, x in centros.items()
    ]
    return FotogramaAnalizado(indice=indice, marca_tiempo=marca, personas=personas)


def test_un_jugador_que_se_inclina_dispara_la_accion() -> None:
    procesador = _procesador()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))  # calibracion
    resultado = procesador.ejecutar(_fotograma(1, 0.1, {1: 380.0}))

    assert resultado.consenso.estrategia == "individual"
    assert resultado.acciones == [Accion.DERECHA]


def test_dos_jugadores_en_desacuerdo_no_emiten_nada() -> None:
    procesador = _procesador()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 200.0, 2: 600.0}))
    resultado = procesador.ejecutar(_fotograma(1, 0.1, {1: 260.0, 2: 540.0}))

    assert resultado.consenso.estrategia == "promedio"
    assert resultado.acciones == []


def test_tres_jugadores_deciden_por_mayoria() -> None:
    procesador = _procesador()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 200.0, 2: 400.0, 3: 600.0}))
    resultado = procesador.ejecutar(_fotograma(1, 0.1, {1: 260.0, 2: 460.0, 3: 540.0}))

    assert resultado.consenso.estrategia == "mayoria"
    assert resultado.acciones == [Accion.DERECHA]


def test_se_ignoran_las_personas_que_exceden_el_maximo() -> None:
    procesador = _procesador(max_personas=2)
    resultado = procesador.ejecutar(_fotograma(0, 0.0, {1: 200.0, 2: 400.0, 3: 600.0}))
    assert len(resultado.lecturas) == 2


def test_reiniciar_vuelve_a_calibrar() -> None:
    procesador = _procesador()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))
    procesador.reiniciar()
    resultado = procesador.ejecutar(_fotograma(1, 0.1, {1: 380.0}))

    assert resultado.acciones == []  # la nueva posicion pasa a ser la neutra
    assert resultado.lecturas[0].senal.desplazamiento_x == 0.0


def test_volver_al_centro_devuelve_al_personaje_a_su_carril() -> None:
    """Sin esto el personaje se queda en el carril al que lo mandaste."""
    procesador = _procesador()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))  # calibracion

    assert procesador.ejecutar(_fotograma(1, 0.1, {1: 390.0})).acciones == [Accion.DERECHA]

    resultado = procesador.ejecutar(_fotograma(2, 0.2, {1: 320.0}))
    assert resultado.consenso.zona.name == "CENTRO"
    assert resultado.acciones == [Accion.IZQUIERDA]


def test_quedarse_en_el_mismo_carril_no_repite_la_tecla() -> None:
    procesador = _procesador()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))
    procesador.ejecutar(_fotograma(1, 0.1, {1: 390.0}))

    assert procesador.ejecutar(_fotograma(2, 0.2, {1: 390.0})).acciones == []


def test_saltar_no_borra_el_carril_en_el_que_estas() -> None:
    procesador = _procesador()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))
    procesador.ejecutar(_fotograma(1, 0.1, {1: 390.0}))  # se mueve a la derecha

    # Salta sin dejar de estar a la derecha: se atiende el salto...
    alto = _fotograma(2, 0.2, {1: 390.0}, centro_y=180.0)
    resultado = procesador.ejecutar(alto)
    assert resultado.acciones == [Accion.SALTAR]
    assert resultado.consenso.zona.name == "DERECHA"

    # ...y el carril sigue siendo el derecho, asi que no se corrige nada.
    assert procesador.ejecutar(_fotograma(3, 0.3, {1: 390.0})).acciones == []


def _procesador_realista() -> ProcesarFotograma:
    """Con los enfriamientos de verdad, para ver como interactuan los canales."""
    interprete = InterpreteGestos(UMBRALES)
    return ProcesarFotograma(
        calibrador=CalibradorPersonas(UMBRALES, muestras_arranque=1),
        interprete=interprete,
        selector=SelectorEstrategia(interprete, ConfiguracionConsenso()),
        estabilizador_vertical=EstabilizadorAcciones(
            fotogramas_confirmacion=1,
            enfriamiento_segundos=0.35,
            enfriamiento_entre_acciones=0.2,
        ),
        estabilizador_lateral=EstabilizadorAcciones(
            fotogramas_confirmacion=1,
            enfriamiento_segundos=0.15,
            enfriamiento_entre_acciones=0.15,
            repetir_sostenida=True,
        ),
        control_lateral=SeguidorCarriles(),
    )


def test_cambiar_de_carril_no_bloquea_el_salto_que_viene_detras() -> None:
    """Los dos canales se estabilizan por separado: no se estorban."""
    procesador = _procesador_realista()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))

    assert procesador.ejecutar(_fotograma(1, 0.10, {1: 390.0})).acciones == [Accion.DERECHA]
    salto = _fotograma(2, 0.15, {1: 390.0}, centro_y=180.0)
    assert procesador.ejecutar(salto).acciones == [Accion.SALTAR]


def test_en_mitad_de_un_salto_no_se_cambia_de_carril() -> None:
    """Saltando el torso cambia de forma y la lectura lateral no es fiable."""
    procesador = _procesador_realista()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))

    # Salta y se aparta a la derecha en el mismo fotograma.
    salto = _fotograma(1, 0.1, {1: 390.0}, centro_y=180.0)
    assert procesador.ejecutar(salto).acciones == [Accion.SALTAR]

    # Al aterrizar sigue a la derecha, y solo entonces se corrige el carril.
    resultado = procesador.ejecutar(_fotograma(2, 0.6, {1: 390.0}))
    assert resultado.acciones == [Accion.DERECHA]
    assert resultado.carril_personaje.name == "DERECHA"


def test_cruzar_de_un_extremo_al_otro_manda_dos_pulsaciones() -> None:
    """Sin repetir el paso pendiente, el personaje se quedaria a medio camino."""
    procesador = _procesador_realista()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))
    assert procesador.ejecutar(_fotograma(1, 0.1, {1: 250.0})).acciones == [Accion.IZQUIERDA]

    primero = procesador.ejecutar(_fotograma(2, 0.4, {1: 390.0}))
    assert primero.acciones == [Accion.DERECHA]
    assert primero.carril_personaje.name == "CENTRO"

    segundo = procesador.ejecutar(_fotograma(3, 0.6, {1: 390.0}))
    assert segundo.acciones == [Accion.DERECHA]
    assert segundo.carril_personaje.name == "DERECHA"


def test_al_llegar_al_carril_deja_de_pulsar() -> None:
    procesador = _procesador_realista()
    procesador.ejecutar(_fotograma(0, 0.0, {1: 320.0}))
    procesador.ejecutar(_fotograma(1, 0.1, {1: 390.0}))

    for indice, marca in enumerate((0.5, 0.8, 1.2), start=2):
        assert procesador.ejecutar(_fotograma(indice, marca, {1: 390.0})).acciones == []
