"""Pruebas del filtro temporal de acciones."""
from __future__ import annotations

from movement.dominio.servicios.estabilizador import EstabilizadorAcciones
from movement.dominio.valores import Accion


def test_una_lectura_aislada_no_confirma_la_accion() -> None:
    estabilizador = EstabilizadorAcciones(fotogramas_confirmacion=2)
    assert estabilizador.procesar(Accion.SALTAR, 0.0) == (Accion.NINGUNA, False)


def test_dos_lecturas_seguidas_confirman_y_disparan() -> None:
    estabilizador = EstabilizadorAcciones(fotogramas_confirmacion=2)
    estabilizador.procesar(Accion.SALTAR, 0.0)
    assert estabilizador.procesar(Accion.SALTAR, 0.05) == (Accion.SALTAR, True)


def test_mantener_el_gesto_no_repite_el_disparo() -> None:
    estabilizador = EstabilizadorAcciones(fotogramas_confirmacion=1)
    estabilizador.procesar(Accion.SALTAR, 0.0)
    _, disparo = estabilizador.procesar(Accion.SALTAR, 0.1)
    assert disparo is False


def test_el_enfriamiento_bloquea_la_repeticion_inmediata() -> None:
    estabilizador = EstabilizadorAcciones(
        fotogramas_confirmacion=1, enfriamiento_segundos=1.0
    )
    assert estabilizador.procesar(Accion.SALTAR, 0.0)[1] is True
    estabilizador.procesar(Accion.NINGUNA, 0.1)
    assert estabilizador.procesar(Accion.SALTAR, 0.2)[1] is False
    assert estabilizador.procesar(Accion.SALTAR, 1.5)[1] is True


def test_reiniciar_limpia_el_estado() -> None:
    estabilizador = EstabilizadorAcciones(fotogramas_confirmacion=1)
    estabilizador.procesar(Accion.DERECHA, 0.0)
    estabilizador.reiniciar()
    assert estabilizador.accion_confirmada is Accion.NINGUNA


def test_no_se_encadena_una_accion_con_el_rebote_de_la_anterior() -> None:
    """Al caer de un salto el cuerpo queda bajo su linea base: no es agacharse."""
    estabilizador = EstabilizadorAcciones(
        fotogramas_confirmacion=1,
        enfriamiento_segundos=0.0,
        enfriamiento_entre_acciones=0.5,
    )
    assert estabilizador.procesar(Accion.SALTAR, 0.0)[1] is True
    assert estabilizador.procesar(Accion.AGACHARSE, 0.2)[1] is False
    assert estabilizador.procesar(Accion.AGACHARSE, 0.9)[1] is True


def test_un_solo_fotograma_basta_por_defecto() -> None:
    """Con pocos FPS un salto dura dos o tres fotogramas: no se puede exigir mas."""
    estabilizador = EstabilizadorAcciones()
    assert estabilizador.procesar(Accion.SALTAR, 0.0) == (Accion.SALTAR, True)


def _con_retardo(segundos: float = 0.25) -> EstabilizadorAcciones:
    return EstabilizadorAcciones(
        fotogramas_confirmacion=1,
        enfriamiento_segundos=0.0,
        enfriamiento_entre_acciones=0.0,
        retardos={Accion.AGACHARSE: segundos},
    )


def test_el_impulso_previo_al_salto_no_cuenta_como_agacharse() -> None:
    """Flexionar para tomar impulso baja el cuerpo, pero dura un instante."""
    estabilizador = _con_retardo()

    # Flexion de impulso: tres fotogramas hacia abajo en 0.15 s.
    for marca in (0.0, 0.05, 0.15):
        assert estabilizador.procesar(Accion.AGACHARSE, marca)[1] is False

    # Y entonces despega: lo unico que llega al juego es el salto.
    assert estabilizador.procesar(Accion.SALTAR, 0.2) == (Accion.SALTAR, True)


def test_agacharse_de_verdad_se_sostiene_y_entra() -> None:
    estabilizador = _con_retardo()
    estabilizador.procesar(Accion.AGACHARSE, 0.0)
    assert estabilizador.procesar(Accion.AGACHARSE, 0.3) == (Accion.AGACHARSE, True)


def test_el_salto_no_se_retrasa() -> None:
    """Un salto dura poco: esperar a confirmarlo seria perderlo."""
    estabilizador = _con_retardo()
    assert estabilizador.procesar(Accion.SALTAR, 0.0)[1] is True


def test_el_retardo_se_reinicia_al_soltar_el_gesto() -> None:
    estabilizador = _con_retardo()
    estabilizador.procesar(Accion.AGACHARSE, 0.0)
    estabilizador.procesar(Accion.NINGUNA, 0.1)
    assert estabilizador.procesar(Accion.AGACHARSE, 0.2)[1] is False
    assert estabilizador.procesar(Accion.AGACHARSE, 0.5)[1] is True


_OPUESTAS = {Accion.SALTAR: Accion.AGACHARSE, Accion.AGACHARSE: Accion.SALTAR}


def _vertical(enfriamiento_entre: float = 0.2) -> EstabilizadorAcciones:
    return EstabilizadorAcciones(
        fotogramas_confirmacion=1,
        enfriamiento_segundos=0.0,
        enfriamiento_entre_acciones=enfriamiento_entre,
        opuestas=_OPUESTAS,
    )


def test_incorporarse_tras_agacharse_no_es_un_salto() -> None:
    """Al levantarse el cuerpo rebota por encima de la postura neutra."""
    estabilizador = _vertical()
    assert estabilizador.procesar(Accion.AGACHARSE, 0.0)[1] is True

    # Se incorpora de golpe: el detector ve subir el cuerpo.
    assert estabilizador.procesar(Accion.SALTAR, 1.0)[1] is False
    # Y el rebote inmediato tampoco pasa: hay que volver al reposo primero.
    assert estabilizador.procesar(Accion.SALTAR, 1.05)[1] is False


def test_tras_pasar_por_reposo_el_salto_vuelve_a_entrar() -> None:
    estabilizador = _vertical()
    estabilizador.procesar(Accion.AGACHARSE, 0.0)
    estabilizador.procesar(Accion.NINGUNA, 1.0)

    assert estabilizador.procesar(Accion.SALTAR, 1.1)[1] is False  # enfriamiento
    assert estabilizador.procesar(Accion.SALTAR, 1.5)[1] is True


def test_el_enfriamiento_cuenta_desde_que_se_suelta_el_gesto() -> None:
    """Estar agachado un rato no debe consumir la pausa de seguridad."""
    estabilizador = _vertical()
    estabilizador.procesar(Accion.AGACHARSE, 0.0)
    for marca in (0.5, 1.0, 2.0):  # se mantiene agachado
        estabilizador.procesar(Accion.AGACHARSE, marca)
    estabilizador.procesar(Accion.NINGUNA, 2.1)  # se incorpora

    assert estabilizador.procesar(Accion.SALTAR, 2.2)[1] is False


def test_el_canal_lateral_repite_el_paso_pendiente() -> None:
    """Cruzar dos carriles son dos pulsaciones iguales seguidas."""
    lateral = EstabilizadorAcciones(
        fotogramas_confirmacion=1,
        enfriamiento_segundos=0.15,
        enfriamiento_entre_acciones=0.15,
        repetir_sostenida=True,
    )
    assert lateral.procesar(Accion.DERECHA, 0.0)[1] is True
    assert lateral.procesar(Accion.DERECHA, 0.05)[1] is False  # aun en enfriamiento
    assert lateral.procesar(Accion.DERECHA, 0.2)[1] is True


def test_un_gesto_sostenido_no_se_repite() -> None:
    estabilizador = _vertical()
    assert estabilizador.procesar(Accion.AGACHARSE, 0.0)[1] is True
    for marca in (0.5, 1.0, 2.0):
        assert estabilizador.procesar(Accion.AGACHARSE, marca)[1] is False
