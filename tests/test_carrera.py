"""Reglas de la carrera sin ventana, cámara ni pesos del modelo."""

from __future__ import annotations

import pytest

from movement.dominio.servicios.carrera import (
    PUNTOS_MONEDA,
    AnunciadorLider,
    Carrera,
    MonedaCarrera,
    ObstaculoCarrera,
    nivel_racha,
)
from movement.dominio.valores import Accion


def carrera_con_obstaculo(tipo: str) -> Carrera:
    carrera = Carrera()
    carrera.obstaculos = (ObstaculoCarrera(4.0, 1, tipo),)
    carrera.monedas = ()
    return carrera


def test_controles_independientes_y_limites_de_carril():
    carrera = Carrera()
    for _ in range(4):
        carrera.actuar(0, Accion.IZQUIERDA)
        carrera.actuar(2, Accion.DERECHA)
    assert [c.carril for c in carrera.corredores] == [0, 1, 2]


@pytest.mark.parametrize("tipo,accion", [("valla", Accion.SALTAR), ("arco", Accion.AGACHARSE)])
def test_gesto_correcto_esquiva_y_otro_jugador_choca(tipo, accion):
    carrera = carrera_con_obstaculo(tipo)
    carrera.avanzar(3.5)
    carrera.actuar(0, accion)
    carrera.actuar(2, Accion.IZQUIERDA)
    carrera.avanzar(0.5)
    assert [c.puntos for c in carrera.corredores] == [10, -20, -20]
    carrera.avanzar(0.1)
    assert [c.puntos for c in carrera.corredores] == [10, -20, -20]


@pytest.mark.parametrize("tipo,accion", [("valla", Accion.SALTAR), ("arco", Accion.AGACHARSE)])
def test_obstaculo_transversal_exige_gesto_en_los_tres_carriles(tipo, accion):
    carrera = carrera_con_obstaculo(tipo)
    carrera.actuar(0, Accion.IZQUIERDA)
    carrera.actuar(2, Accion.DERECHA)
    carrera.avanzar(3.5)
    for jugador in range(3):
        carrera.actuar(jugador, accion)
    carrera.avanzar(0.5)
    assert [c.puntos for c in carrera.corredores] == [10, 10, 10]


@pytest.mark.parametrize("tipo", ["valla", "arco"])
def test_cambiar_de_carril_no_evade_obstaculo_transversal(tipo):
    carrera = carrera_con_obstaculo(tipo)
    carrera.actuar(0, Accion.IZQUIERDA)
    carrera.actuar(2, Accion.DERECHA)
    carrera.avanzar(4)
    assert [c.choques for c in carrera.corredores] == [1, 1, 1]


def test_barril_solo_bloquea_su_carril():
    carrera = carrera_con_obstaculo("bloque")
    carrera.actuar(0, Accion.IZQUIERDA)
    carrera.actuar(2, Accion.DERECHA)
    carrera.avanzar(4)
    assert [c.puntos for c in carrera.corredores] == [10, -20, 10]


@pytest.mark.parametrize(
    "tipo,accion",
    [
        ("bloque", Accion.SALTAR),
        ("bloque", Accion.AGACHARSE),
        ("valla", Accion.AGACHARSE),
        ("arco", Accion.SALTAR),
    ],
)
def test_gesto_incorrecto_no_evade(tipo, accion):
    carrera = carrera_con_obstaculo(tipo)
    carrera.avanzar(3.5)
    carrera.actuar(0, accion)
    carrera.avanzar(0.5)
    assert carrera.corredores[0].choques == 1


def test_cruce_se_evalua_en_su_instante_aunque_el_fotograma_llegue_tarde():
    carrera = carrera_con_obstaculo("valla")
    carrera.avanzar(3.5)
    carrera.actuar(0, Accion.SALTAR)
    carrera.avanzar(2)
    assert carrera.corredores[0].puntos == 10
    assert carrera.corredores[0].gesto is Accion.NINGUNA


def test_salto_temprano_expira_y_no_se_extiende_al_repetir():
    carrera = carrera_con_obstaculo("valla")
    carrera.avanzar(3)
    carrera.actuar(0, Accion.SALTAR)
    carrera.avanzar(0.5)
    carrera.actuar(0, Accion.SALTAR)
    carrera.avanzar(0.5)
    assert carrera.corredores[0].choques == 1


def test_pausa_congela_tiempo_y_entradas():
    carrera = Carrera()
    carrera.actuar(0, Accion.SALTAR)
    carrera.pausada = True
    carrera.avanzar(10)
    carrera.actuar(0, Accion.DERECHA)
    assert carrera.tiempo == 0
    assert carrera.corredores[0].carril == 1
    assert carrera.corredores[0].gesto is Accion.SALTAR


def test_final_conserva_resultados_y_admite_empates():
    carrera = Carrera(duracion=5)
    carrera.actuar(0, Accion.IZQUIERDA)
    carrera.avanzar(100)
    puntos = [c.puntos for c in carrera.corredores]
    carril = carrera.corredores[0].carril
    carrera.actuar(0, Accion.DERECHA)
    carrera.avanzar(100)
    assert carrera.terminada
    assert carrera.tiempo == 5
    assert [c.puntos for c in carrera.corredores] == puntos
    assert carrera.corredores[0].carril == carril
    assert Carrera().ganadores == [1, 2, 3]


def test_circuito_reproducible_y_visibilidad_anticipada():
    carrera = Carrera()
    assert carrera.obstaculos == Carrera().obstaculos
    assert carrera.monedas == Carrera().monedas
    assert carrera.visibles() == ()
    carrera.avanzar(1)
    primero = next(o for o in carrera.obstaculos if o.jugador == 0)
    assert carrera.visibles(0) == (primero,)


def recorrido(carrera: Carrera, jugador: int):
    return [o for o in carrera.obstaculos if o.jugador == jugador]


def test_cada_jugador_tiene_su_recorrido_igual_de_exigente():
    carrera = Carrera(3, semilla=11)
    recorridos = [recorrido(carrera, j) for j in range(3)]
    # Mismos instantes y misma cantidad de cada tipo: nadie lo tiene más fácil.
    assert len({tuple(o.llegada for o in r) for r in recorridos}) == 1
    assert len({tuple(sorted(o.tipo for o in r)) for r in recorridos}) == 1
    # Pero el orden y los carriles cambian: no se puede copiar al vecino.
    assert len({tuple((o.tipo, o.carril) for o in r) for r in recorridos}) == 3
    assert {o.tipo for o in recorridos[0]} == {"bloque", "valla", "arco"}


def test_el_recorrido_de_una_pista_no_depende_de_cuantos_corran():
    assert recorrido(Carrera(3, semilla=4), 0) == recorrido(Carrera(1, semilla=4), 0)


def test_cada_jugador_solo_ve_sus_obstaculos():
    carrera = Carrera(3, semilla=2)
    carrera.avanzar(2)
    for jugador in range(3):
        assert carrera.visibles(jugador)
        assert all(o.jugador == jugador for o in carrera.visibles(jugador))
        assert all(m.jugador == jugador for m in carrera.monedas_visibles(jugador))


def test_las_monedas_llegan_entre_obstaculos_y_a_la_vez_para_todos():
    carrera = Carrera(3, semilla=5)
    llegadas = sorted({o.llegada for o in carrera.obstaculos})
    por_jugador = [[m.llegada for m in carrera.monedas if m.jugador == j] for j in range(3)]
    assert por_jugador[0] and por_jugador[0] == por_jugador[1] == por_jugador[2]
    for t in por_jugador[0]:
        antes = max(a for a in llegadas if a < t)
        despues = min(a for a in llegadas if a > t)
        assert t == pytest.approx((antes + despues) / 2)


def test_la_moneda_se_recoge_estando_en_su_carril():
    carrera = Carrera()
    carrera.obstaculos = ()
    carrera.monedas = (MonedaCarrera(2.0, 0), MonedaCarrera(3.0, 1, jugador=1))
    carrera.actuar(0, Accion.IZQUIERDA)
    carrera.actuar(0, Accion.SALTAR)  # saltando también se recoge
    carrera.avanzar(5)
    a, b, c = carrera.corredores
    assert (a.monedas, a.puntos) == (1, PUNTOS_MONEDA)
    # La segunda es solo del jugador 1: el 2, aunque esté en ese carril, no la ve.
    assert (b.monedas, b.puntos) == (1, PUNTOS_MONEDA)
    assert (c.monedas, c.puntos) == (0, 0)
    assert a.racha == 0  # las monedas no cuentan para la racha


@pytest.mark.parametrize("jugadores", [0, 4])
def test_rechaza_cantidad_de_jugadores_invalida(jugadores):
    with pytest.raises(ValueError):
        Carrera(jugadores)


@pytest.mark.parametrize("tiempo", [-1, float("inf"), float("nan")])
def test_rechaza_tiempo_invalido(tiempo):
    with pytest.raises(ValueError):
        Carrera().avanzar(tiempo)


def _sostener_hasta(carrera: Carrera, jugador: int, hasta: float) -> None:
    while carrera.tiempo < hasta:
        carrera.sostener(jugador, Accion.AGACHARSE)
        carrera.avanzar(1 / 60)


def test_agacharse_sostenido_aguanta_hasta_que_pasa_la_tuberia():
    """Delante de la cámara uno se queda abajo; el gesto no puede caducar solo."""
    carrera = carrera_con_obstaculo("arco")
    carrera.avanzar(2.9)
    carrera.actuar(0, Accion.AGACHARSE)
    carrera.actuar(1, Accion.AGACHARSE)
    _sostener_hasta(carrera, 0, 4.1)  # el jugador 2 se agacha pero no sostiene
    assert carrera.corredores[0].choques == 0
    assert carrera.corredores[1].choques == 1


def test_al_dejar_de_sostener_el_agacharse_termina_enseguida():
    carrera = Carrera()
    carrera.actuar(0, Accion.AGACHARSE)
    _sostener_hasta(carrera, 0, 2.0)
    carrera.avanzar(Carrera.MARGEN_SOSTENIDO + 0.01)
    assert carrera.corredores[0].gesto is Accion.NINGUNA


def test_sostener_no_inicia_gestos_ni_prolonga_el_salto():
    carrera = Carrera()
    carrera.sostener(0, Accion.AGACHARSE)
    assert carrera.corredores[0].gesto is Accion.NINGUNA
    carrera.actuar(0, Accion.SALTAR)
    fin = carrera.corredores[0].fin_gesto
    carrera.avanzar(0.5)
    carrera.sostener(0, Accion.SALTAR)
    carrera.sostener(0, Accion.AGACHARSE)
    assert carrera.corredores[0].fin_gesto == fin


def test_saltar_interrumpe_un_agacharse_en_curso():
    """El salto llega al incorporarse, antes de que caduque el agacharse."""
    carrera = carrera_con_obstaculo("valla")
    carrera.avanzar(3.3)
    carrera.actuar(0, Accion.AGACHARSE)
    carrera.avanzar(0.3)
    carrera.actuar(0, Accion.SALTAR)
    carrera.avanzar(0.5)
    assert carrera.corredores[0].aciertos == 1


def carrera_con_bloques(*llegadas: float) -> Carrera:
    """Bloques en el carril central: quien se aparta los supera, quien no, choca."""
    carrera = Carrera()
    carrera.obstaculos = tuple(ObstaculoCarrera(t, 1, "bloque") for t in llegadas)
    carrera.monedas = ()
    return carrera


def test_la_racha_cuenta_aciertos_seguidos_y_un_choque_la_corta():
    carrera = carrera_con_bloques(4.0, 5.0, 6.0, 7.0)
    carrera.actuar(0, Accion.IZQUIERDA)
    carrera.avanzar(6.5)
    assert carrera.corredores[0].racha == 3
    assert carrera.corredores[1].racha == 0
    carrera.actuar(0, Accion.DERECHA)
    carrera.avanzar(1)
    assert carrera.corredores[0].racha == 0
    assert carrera.corredores[0].aciertos == 3


@pytest.mark.parametrize("racha,nivel", [(0, 0), (2, 0), (3, 1), (4, 1), (5, 2), (9, 2), (10, 3)])
def test_nivel_de_racha(racha, nivel):
    assert nivel_racha(racha) == nivel


def test_sin_obstaculos_resueltos_no_hay_lider():
    carrera = carrera_con_bloques(4.0)
    carrera.avanzar(3)
    assert carrera.lideres == ()


def test_si_empatan_todos_no_hay_lider():
    carrera = carrera_con_bloques(4.0)
    carrera.avanzar(5)
    assert [c.puntos for c in carrera.corredores] == [-20, -20, -20]
    assert carrera.lideres == ()


def test_con_un_solo_jugador_no_hay_lider():
    carrera = Carrera(jugadores=1)
    carrera.avanzar(5)
    assert carrera.lideres == ()


def test_lider_y_empate_en_cabeza():
    carrera = carrera_con_bloques(4.0)
    carrera.actuar(0, Accion.IZQUIERDA)
    carrera.actuar(2, Accion.DERECHA)
    carrera.avanzar(4.5)
    assert carrera.lideres == (0, 2)
    carrera.obstaculos = (*carrera.obstaculos, ObstaculoCarrera(5.0, 2, "bloque"))
    carrera.avanzar(1)
    assert carrera.lideres == (0,)


def test_el_anunciador_avisa_solo_de_lideres_nuevos_en_solitario():
    anunciador = AnunciadorLider()
    assert anunciador.actualizar(()) is None
    # El primer líder no se anuncia: la carrera acaba de empezar.
    assert anunciador.actualizar((1,)) is None
    assert anunciador.actualizar((1,)) is None
    assert anunciador.actualizar((0, 1)) is None
    # Deshacer el empate a favor del mismo no repite el aviso.
    assert anunciador.actualizar((1,)) is None
    assert anunciador.actualizar((0,)) == 0
    assert anunciador.actualizar((0, 2)) is None
    assert anunciador.actualizar((2,)) == 2


def test_tras_un_empate_inicial_el_primer_lider_si_se_anuncia():
    anunciador = AnunciadorLider()
    assert anunciador.actualizar((0, 1, 2)) is None
    assert anunciador.actualizar((2,)) == 2
    anunciador.reiniciar()
    assert anunciador.actualizar((1,)) is None


def test_a_igualdad_de_puntos_lidera_la_mejor_racha():
    carrera = carrera_con_bloques(4.0)
    carrera.avanzar(5)
    a, b, c = carrera.corredores
    a.puntos, b.puntos, c.puntos = 50, 50, 10
    a.racha, b.racha = 2, 5
    assert carrera.lideres == (1,)
    assert carrera.lider_por_racha
    assert carrera.ganadores == [2]
    b.racha = 2
    assert carrera.lideres == (0, 1)
    assert not carrera.lider_por_racha
    b.puntos = 60
    assert carrera.lideres == (1,) and not carrera.lider_por_racha
