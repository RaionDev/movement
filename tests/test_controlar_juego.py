"""Pruebas del bucle de sesion con dobles de camara, detector y teclado."""
from __future__ import annotations

from collections.abc import Iterator

from conftest import construir_pose, construir_pose_brazos

from movement.aplicacion.casos_uso.controlar_juego import ControlarJuego
from movement.aplicacion.casos_uso.procesar_fotograma import ProcesarFotograma
from movement.dominio.entidades import FotogramaAnalizado, PersonaDetectada
from movement.dominio.puertos import DetectorPose, FuenteVideo
from movement.dominio.servicios.calibracion import CalibradorPersonas
from movement.dominio.servicios.carriles import SeguidorCarriles
from movement.dominio.servicios.consenso import SelectorEstrategia
from movement.dominio.servicios.estabilizador import EstabilizadorAcciones
from movement.dominio.servicios.gestos_especiales import GestosEspeciales
from movement.dominio.servicios.interprete import InterpreteGestos
from movement.dominio.valores import (
    Accion,
    ConfiguracionConsenso,
    ConfiguracionGestosEspeciales,
    UmbralesGesto,
)
from movement.infraestructura.teclado import TecladoSimulado

UMBRALES = UmbralesGesto(lateral=0.3, salto=0.2, agacharse=0.25)


class _FuenteFalsa(FuenteVideo):
    """Entrega tantos fotogramas vacios como se le pidan."""

    def __init__(self, cantidad: int) -> None:
        self._cantidad = cantidad
        self.cerrada = False

    def fotogramas(self) -> Iterator[object]:
        for _ in range(self._cantidad):
            yield object()

    def cerrar(self) -> None:
        self.cerrada = True


class _DetectorFalso(DetectorPose):
    """Coloca a un jugador quieto y luego desplazado a su derecha."""

    def analizar(self, imagen: object, indice: int, marca_tiempo: float) -> FotogramaAnalizado:
        centro_x = 320.0 if indice == 0 else 390.0
        persona = PersonaDetectada(
            id_seguimiento=1,
            pose=construir_pose(centro_x=centro_x),
            confianza=0.9,
            caja=(centro_x - 60, 140, centro_x + 60, 420),
        )
        return FotogramaAnalizado(indice, marca_tiempo, [persona], ancho=640, alto=480)


def _procesador() -> ProcesarFotograma:
    interprete = InterpreteGestos(UMBRALES)
    return ProcesarFotograma(
        calibrador=CalibradorPersonas(UMBRALES, muestras_arranque=1),
        interprete=interprete,
        selector=SelectorEstrategia(interprete, ConfiguracionConsenso()),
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
    )


def _sesion(
    retraso: float, fotogramas: int = 4, retraso_recalibracion: float = 0.0
) -> tuple[ControlarJuego, TecladoSimulado, _FuenteFalsa]:
    fuente, teclado = _FuenteFalsa(fotogramas), TecladoSimulado()
    caso = ControlarJuego(
        fuente=fuente,
        detector=_DetectorFalso(),
        procesador=_procesador(),
        controlador=teclado,
        retraso_activacion=retraso,
        retraso_recalibracion=retraso_recalibracion,
    )
    return caso, teclado, fuente


def test_sin_retraso_el_gesto_llega_al_teclado() -> None:
    caso, teclado, _ = _sesion(retraso=0.0)
    caso.ejecutar()
    assert Accion.DERECHA in teclado.historial


def test_durante_la_cuenta_atras_no_se_envian_teclas() -> None:
    """Da tiempo a enfocar el juego sin mandarle pulsaciones sueltas."""
    caso, teclado, _ = _sesion(retraso=60.0)
    caso.ejecutar()
    assert teclado.historial == []


def test_el_teclado_desactivado_no_emite_nada() -> None:
    caso, teclado, _ = _sesion(retraso=0.0)
    caso.alternar_teclado()
    caso.ejecutar()
    assert teclado.historial == []


def test_al_terminar_se_liberan_los_recursos() -> None:
    caso, _, fuente = _sesion(retraso=0.0, fotogramas=2)
    caso.ejecutar()
    assert fuente.cerrada is True


def test_dos_pasos_seguidos_llegan_como_dos_pulsaciones() -> None:
    """Cruzar dos carriles necesita dos teclas iguales, sin filtrar la segunda."""
    teclado = TecladoSimulado()
    for _ in range(2):
        teclado.aplicar(Accion.DERECHA)
    assert teclado.historial == [Accion.DERECHA, Accion.DERECHA]


def test_tras_recalibrar_hay_margen_sin_teclas() -> None:
    """F9 da tiempo a colocarse: hasta que pasa, no se envia nada."""
    caso, teclado, _ = _sesion(retraso=0.0, retraso_recalibracion=60.0)
    caso.recalibrar()
    caso.ejecutar()
    assert teclado.historial == []


def test_sin_margen_de_recalibracion_se_sigue_teclando() -> None:
    caso, teclado, _ = _sesion(retraso=0.0, retraso_recalibracion=0.0)
    caso.recalibrar()
    caso.ejecutar()
    assert Accion.DERECHA in teclado.historial


def _ejecutar_brazos(
    monkeypatch, secuencia, activo=True, retraso=0, retraso_recalibracion=0.0
):
    from movement.aplicacion.casos_uso import controlar_juego

    reloj = iter([0] + [t for t, _, _ in secuencia for _ in range(2)])
    monkeypatch.setattr(controlar_juego.time, "perf_counter", lambda: next(reloj))

    class DetectorBrazos(DetectorPose):
        def analizar(self, imagen, indice, marca_tiempo):
            _, gesto, x = secuencia[indice]
            return FotogramaAnalizado(indice, marca_tiempo, [
                PersonaDetectada(1, construir_pose_brazos(gesto, centro_x=x))
            ])

    procesador = _procesador()
    procesador.ejecutar(FotogramaAnalizado(0, 0, [PersonaDetectada(1, construir_pose())]))
    teclado = TecladoSimulado()
    caso = ControlarJuego(
        _FuenteFalsa(len(secuencia)), DetectorBrazos(), procesador, teclado,
        teclado_activo=activo, retraso_activacion=retraso,
        retraso_recalibracion=retraso_recalibracion,
        gestos_especiales=GestosEspeciales(ConfiguracionGestosEspeciales()),
    )
    caso.ejecutar()
    return teclado.historial


def test_recalibracion_corporal_captura_nueva_posicion_solo_con_brazos_bajos(monkeypatch):
    secuencia = [(t, "recalibrar", 500) for t in (0, 0.6, 1.3, 1.5)]
    secuencia += [(t, "reposo", 500) for t in (1.7, 2.3, 2.8, 3)]
    secuencia += [(3.2, "reposo", 570)]
    assert _ejecutar_brazos(monkeypatch, secuencia) == [Accion.DERECHA]


def test_espacio_no_emite_flechas_aunque_la_referencia_este_desajustada(monkeypatch):
    secuencia = [(t, "espacio", 500) for t in (0, 0.3, 0.6, 0.9)]
    assert _ejecutar_brazos(monkeypatch, secuencia) == [Accion.ESPACIO]


def test_espacio_respeta_teclado_desactivado_y_cuenta_atras(monkeypatch):
    secuencia = [(t, "espacio", 500) for t in (0, 0.3, 0.6)]
    assert _ejecutar_brazos(monkeypatch, secuencia, activo=False) == []
    assert _ejecutar_brazos(monkeypatch, secuencia, retraso=5) == []


def test_recalibracion_corporal_no_anade_retraso_de_f9(monkeypatch):
    secuencia = [(t, "recalibrar", 500) for t in (0, 0.6, 1.3, 1.5)]
    secuencia += [(t, "reposo", 500) for t in (1.7, 2.3, 2.8, 3)]
    secuencia += [(3.2, "reposo", 570)]
    assert _ejecutar_brazos(monkeypatch, secuencia, retraso_recalibracion=5.0) == [Accion.DERECHA]
