"""Cada persona controla su propio corredor: sin cámara, modelo ni ventana."""

from __future__ import annotations

from collections.abc import Iterator

from conftest import construir_pose

from movement.aplicacion.casos_uso.procesar_fotograma import ProcesarFotograma
from movement.aplicacion.casos_uso.procesar_jugadores import ProcesarJugadores
from movement.aplicacion.casos_uso.seguir_jugadores import SeguirJugadores
from movement.dominio.entidades import FotogramaAnalizado, PersonaDetectada
from movement.dominio.puertos import DetectorPose, FuenteVideo
from movement.dominio.servicios.calibracion import CalibradorPersonas
from movement.dominio.servicios.carriles import SeguidorCarriles
from movement.dominio.servicios.consenso import SelectorEstrategia
from movement.dominio.servicios.estabilizador import EstabilizadorAcciones
from movement.dominio.servicios.interprete import InterpreteGestos
from movement.dominio.servicios.plazas import AsignadorPlazas
from movement.dominio.valores import Accion, ConfiguracionConsenso, UmbralesGesto

UMBRALES = UmbralesGesto(lateral=0.3, salto=0.2, agacharse=0.25)
CENTROS = (200.0, 500.0, 800.0)


def _procesador() -> ProcesarFotograma:
    interprete = InterpreteGestos(UMBRALES)
    return ProcesarFotograma(
        calibrador=CalibradorPersonas(UMBRALES, muestras_arranque=1),
        interprete=interprete,
        selector=SelectorEstrategia(interprete, ConfiguracionConsenso(max_personas=1)),
        estabilizador_vertical=EstabilizadorAcciones(1, 0.0, 0.0),
        estabilizador_lateral=EstabilizadorAcciones(1, 0.0, 0.0, repetir_sostenida=True),
        control_lateral=SeguidorCarriles(),
        max_personas=1,
    )


def _persona(id_: int, x: float, inclinacion: float = 0.0, y: float = 240.0) -> PersonaDetectada:
    return PersonaDetectada(
        id_, construir_pose(centro_x=x, centro_y=y, inclinacion=inclinacion), 0.9,
        (x - 60, 140, x + 60, 420),
    )


def _fotograma(indice: int, *personas: PersonaDetectada) -> FotogramaAnalizado:
    return FotogramaAnalizado(indice, indice * 0.1, list(personas), ancho=1000, alto=600)


def _jugadores(plazas: int = 3) -> ProcesarJugadores:
    return ProcesarJugadores(AsignadorPlazas(plazas), _procesador)


def _neutros(indice: int) -> FotogramaAnalizado:
    return _fotograma(indice, *(_persona(i + 1, x) for i, x in enumerate(CENTROS)))


def test_cada_jugador_mueve_solo_su_corredor():
    jugadores = _jugadores()
    jugadores.ejecutar(_neutros(0))
    resultado = jugadores.ejecutar(
        _fotograma(
            1,
            _persona(1, 200, inclinacion=-0.6),  # se inclina a su izquierda
            _persona(2, 500, y=200),  # salta
            _persona(3, 800),  # quieto
        )
    )
    assert [e.carril for e in resultado.estados] == [0, 1, 1]
    assert resultado.gestos == ((1, Accion.SALTAR),)
    assert all(e.presente and e.calibrado for e in resultado.estados)


def test_mientras_calibra_no_arrastra_al_corredor():
    resultado = ProcesarJugadores(
        AsignadorPlazas(1),
        lambda: ProcesarFotograma(
            calibrador=CalibradorPersonas(UMBRALES, muestras_arranque=5),
            interprete=InterpreteGestos(UMBRALES),
            selector=SelectorEstrategia(InterpreteGestos(UMBRALES), ConfiguracionConsenso()),
            estabilizador_vertical=EstabilizadorAcciones(1, 0.0, 0.0),
            estabilizador_lateral=EstabilizadorAcciones(1, 0.0, 0.0),
            control_lateral=SeguidorCarriles(),
        ),
    ).ejecutar(_fotograma(0, _persona(1, 500)))
    assert resultado.estados[0].presente and not resultado.estados[0].calibrado
    assert resultado.estados[0].carril is None


def test_perder_a_alguien_un_fotograma_no_borra_su_calibracion():
    jugadores = _jugadores()
    jugadores.ejecutar(_neutros(0))
    perdido = jugadores.ejecutar(_fotograma(1, _persona(1, 200), _persona(3, 800)))
    assert not perdido.estados[1].presente and perdido.estados[1].carril is None
    # Vuelve y salta enseguida: sin recalibrar, el gesto entra en el acto.
    resultado = jugadores.ejecutar(
        _fotograma(2, _persona(1, 200), _persona(2, 500, y=200), _persona(3, 800))
    )
    assert resultado.gestos == ((1, Accion.SALTAR),)


def test_el_agacharse_sostenido_se_informa_mientras_dura():
    jugadores = _jugadores(1)
    jugadores.ejecutar(_fotograma(0, _persona(1, 500)))
    abajo = [jugadores.ejecutar(_fotograma(i, _persona(1, 500, y=275))) for i in (1, 2, 3)]
    assert abajo[0].gestos == ((0, Accion.AGACHARSE),)
    assert abajo[2].gestos == ()
    assert abajo[2].estados[0].gesto is Accion.AGACHARSE


def test_configurar_cambia_las_plazas_de_la_tanda():
    jugadores = _jugadores()
    jugadores.configurar(2)
    resultado = jugadores.ejecutar(_neutros(0))
    assert jugadores.plazas == 2 and len(resultado.estados) == 2


class _DetectorGuion(DetectorPose):
    """Devuelve el fotograma preparado para cada índice."""

    def __init__(self, guion: list[FotogramaAnalizado]) -> None:
        self._guion = guion
        self.cerrado = False

    def analizar(self, imagen, indice, marca_tiempo):
        return self._guion[min(indice, len(self._guion) - 1)]

    def cerrar(self) -> None:
        self.cerrado = True


class _FuenteFija(FuenteVideo):
    def __init__(self, cantidad: int) -> None:
        self._cantidad = cantidad

    def fotogramas(self) -> Iterator[object]:
        yield from (object() for _ in range(self._cantidad))

    def cerrar(self) -> None:
        pass


def _salto_de_j2() -> list[FotogramaAnalizado]:
    salto = _fotograma(1, _persona(1, 200), _persona(2, 500, y=200), _persona(3, 800))
    return [_neutros(0), salto, _neutros(2)]


def test_los_gestos_se_acumulan_hasta_que_el_juego_los_lee():
    """El juego lee a 60 fps y el detector va a otro ritmo: nada se pierde entre medias."""
    seguidor = SeguirJugadores(
        lambda: _FuenteFija(0), lambda: _DetectorGuion(_salto_de_j2()), _jugadores()
    )
    for indice in range(3):
        seguidor.procesar(object(), indice, indice * 0.1)
    instantanea = seguidor.tomar()
    assert instantanea.gestos == ((1, Accion.SALTAR),)
    assert instantanea.numero == 3 and instantanea.fase == "activa"
    assert seguidor.tomar().gestos == ()


def test_las_ordenes_del_juego_se_aplican_en_el_hilo_de_analisis():
    seguidor = SeguirJugadores(
        lambda: _FuenteFija(0), lambda: _DetectorGuion([_neutros(0)]), _jugadores()
    )
    seguidor.configurar(1)
    seguidor.procesar(object(), 0, 0.0)
    assert len(seguidor.tomar().estados) == 1


def test_el_hilo_analiza_la_fuente_y_libera_el_detector():
    detector = _DetectorGuion(_salto_de_j2())
    vistas = []
    seguidor = SeguirJugadores(
        lambda: _FuenteFija(3),
        lambda: detector,
        _jugadores(),
        preparar_vista=lambda imagen, resultado: vistas.append(resultado) or "vista",
    )
    seguidor.iniciar()
    seguidor._hilo.join(timeout=5)
    instantanea = seguidor.tomar()
    assert instantanea.fase == "detenida" and instantanea.vista == "vista"
    assert len(vistas) == 3 and detector.cerrado


def test_un_fallo_al_abrir_la_camara_llega_a_la_ventana_en_vez_de_colgarla():
    def sin_camara():
        raise RuntimeError("No se pudo abrir la camara")

    seguidor = SeguirJugadores(sin_camara, lambda: _DetectorGuion([_neutros(0)]), _jugadores())
    seguidor.iniciar()
    seguidor._hilo.join(timeout=5)
    instantanea = seguidor.tomar()
    assert instantanea.fase == "error" and "camara" in instantanea.error
