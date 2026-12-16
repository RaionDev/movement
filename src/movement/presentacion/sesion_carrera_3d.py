"""Estado y orquestación de Carrera Movement para el visor 3D WebGL2."""

from __future__ import annotations

import io
import math
import threading
from collections.abc import Callable
from dataclasses import asdict
from time import perf_counter

from ..aplicacion.casos_uso.guardar_jugadores import GuardarJugadores
from ..aplicacion.casos_uso.seguir_jugadores import InstantaneaJugadores, SeguirJugadores
from ..dominio.servicios.carrera import AnunciadorLider, Carrera, nivel_racha
from ..dominio.servicios.torneo import Participante, Torneo
from ..dominio.valores import Accion
from ..entorno import archivo_registro_carrera
from .brazos_camara import Brazos, leer_brazos, suavizar_brazo
from .escenario_carrera import DURACION_LLEGADA, FRENADA, GIRO_LLEGADA, recorrido_frenado
from .obstaculos_carrera import asignar_aspectos
from .personajes_carrera import NOMBRES_AVATARES, pose_celebracion
from .rendimiento_carrera import ProtectorFluidez, RegistroRendimiento
from .temas_carrera import NOMBRES_TRAMOS, tema_ronda
from .ventana_carrera import (
    CALIBRACION,
    COLORES,
    CONTROLES,
    PRESENTACION_CAMARA,
    PRESENTACION_TECLADO,
)

_ACCIONES_TECLADO = {
    "izquierda": Accion.IZQUIERDA,
    "derecha": Accion.DERECHA,
    "saltar": Accion.SALTAR,
    "agacharse": Accion.AGACHARSE,
}


class SesionCarrera3D:
    """Mantiene la simulación de torneo y carrera independiente del transporte HTTP."""

    def __init__(
        self,
        crear_carrera: Callable[..., Carrera],
        jugadores: int = 3,
        control: SeguirJugadores | None = None,
        registros: GuardarJugadores | None = None,
        modalidad: str = "teclado",
        reloj: Callable[[], float] = perf_counter,
    ) -> None:
        self._lock = threading.RLock()
        self._cond_cambio = threading.Condition(self._lock)
        self._version = 0
        self._reloj = reloj
        self._crear_carrera = crear_carrera
        self._jugadores = jugadores
        self._control = control
        self._registros = registros
        self._modalidad = modalidad
        self._duracion_presentacion = (
            PRESENTACION_CAMARA if control is not None else PRESENTACION_TECLADO
        )
        self._carrera = crear_carrera(jugadores)
        self._aspectos: tuple[tuple, dict] = ((), {})
        self._torneo: Torneo | None = None
        self._iniciada = False
        self._esperando = False
        self._registrada = False
        self._presentacion = 0.0
        self._llegada = 0.0
        self._titulo_tanda = ""
        self._tema = "natural"
        self._ganador_tanda: Participante | None = None
        self._participantes_tanda: tuple[Participante, ...] = tuple(
            Participante(f"Jugador {i + 1}", i) for i in range(jugadores)
        )
        self._marcas_tanda: dict[str, str] = {}
        self._anunciador = AnunciadorLider()
        self._aviso: tuple[str, float] = ("", 0.0)
        self._fluidez = ProtectorFluidez()
        self._rendimiento = RegistroRendimiento()
        self._sostenidos: set[int] = set()
        self._camara = InstantaneaJugadores()
        self._brazos_camara: dict[int, Brazos] = {}
        self._brazos_suavizados: dict[tuple[int, int], tuple[float, float, float, float]] = {}
        self._numero_brazos = -1
        self._numero_vista = -1
        self._numero_jpeg = -1
        self._vista_pendiente: object | None = None
        self._vista_jpeg: bytes | None = None
        self._ultimo = self._reloj()

    # --- Ciclo de vida y notificación -----------------------------------------

    def _notificar_cambio(self) -> None:
        with self._lock:
            self._version += 1
            self._cond_cambio.notify_all()

    def version_actual(self) -> int:
        with self._lock:
            return self._version

    def esperar_cambio(
        self, version_vista: int, timeout: float, detener: threading.Event | None = None
    ) -> int:
        with self._cond_cambio:
            if self._version == version_vista and (detener is None or not detener.is_set()):
                self._cond_cambio.wait(timeout=timeout)
            return self._version

    def despertar_esperas(self) -> None:
        self._notificar_cambio()

    def iniciar(self) -> None:
        if self._control is not None:
            self._control.iniciar()
        with self._lock:
            self._ultimo = self._reloj()
            self._notificar_cambio()

    def detener(self) -> None:
        if self._control is not None:
            self._control.detener()
        self.despertar_esperas()
        ruta = archivo_registro_carrera()
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            self._rendimiento.guardar(ruta)
        except OSError:
            pass

    def imagen_camara_jpeg(self) -> bytes | None:
        with self._lock:
            vista = self._vista_pendiente
            numero = self._numero_vista
            if vista is None:
                return None
            if numero == self._numero_jpeg and self._vista_jpeg is not None:
                return self._vista_jpeg
        buf = io.BytesIO()
        vista.convert("RGB").save(buf, format="JPEG", quality=75)
        datos = buf.getvalue()
        with self._lock:
            if self._numero_vista == numero:
                self._numero_jpeg = numero
                self._vista_jpeg = datos
        return datos

    # --- Simulación -----------------------------------------------------------

    def avanzar(self, intervalo: float | None = None, ahora: float | None = None) -> None:
        with self._lock:
            reloj_ahora = self._reloj() if ahora is None else ahora
            if intervalo is None:
                intervalo = max(0.0, reloj_ahora - self._ultimo)
            self._ultimo = reloj_ahora
            transcurrido = min(0.05, max(0.0, intervalo))

            if self._control is not None:
                self._leer_camara()

            if self._iniciada and not self._esperando and not self._carrera.terminada:
                inicio = self._camara.inicio_analisis
                atrasada = (
                    self._control is not None
                    and self._camara.fase == "activa"
                    and (inicio is None or reloj_ahora - inicio > 0.75)
                )
                motivo_anterior = self._fluidez.motivo
                transcurrido = self._fluidez.paso(intervalo, atrasada)
                if self._fluidez.motivo and self._fluidez.motivo != motivo_anterior:
                    self._rendimiento.proteccion(
                        self._carrera.duracion - self._carrera.tiempo, self._fluidez.motivo
                    )
                if self._fluidez.motivo:
                    self._aviso = (self._fluidez.motivo + " · carrera detenida", reloj_ahora + 0.4)
                    self._sostenidos.clear()

            if self._control is not None:
                self._actualizar_brazos(transcurrido if not self._carrera.pausada else 0.0)

            if self._acepta_entradas():
                for plaza, accion in self._camara.gestos:
                    if plaza < self._jugadores:
                        self._carrera.actuar(plaza, accion)

            if (
                self._iniciada
                and not self._carrera.pausada
                and not self._esperando
                and not self._fluidez.motivo
            ):
                if self._presentacion < self._duracion_presentacion:
                    self._presentacion = min(
                        self._duracion_presentacion, self._presentacion + transcurrido
                    )
                    if (
                        self._control is not None
                        and self._presentacion < self._duracion_presentacion - CALIBRACION
                    ):
                        self._control.recalibrar()
                else:
                    self._sostener_entradas()
                    self._carrera.avanzar(transcurrido)
                    self._anunciar_lider(reloj_ahora)

                if self._carrera.terminada:
                    self._llegada += transcurrido
                if self._carrera.terminada and not self._registrada and self._torneo is not None:
                    self._ganador_tanda = self._torneo.registrar(self._carrera)
                    self._registrada = True
                    self._guardar_resultados()

    def _leer_camara(self) -> None:
        anterior = self._camara.numero
        self._camara = self._control.tomar()
        if self._camara.numero != anterior:
            self._brazos_camara = {
                e.plaza: leer_brazos(e.persona.pose)
                for e in self._camara.estados
                if e.presente and e.persona is not None
            }
            self._notificar_cambio()
        if self._camara.vista is not None and self._camara.vista is not self._vista_pendiente:
            self._vista_pendiente = self._camara.vista
            self._numero_vista += 1

    def _actualizar_brazos(self, paso: float) -> None:
        ahora = self._reloj()
        activos = (
            self._camara.fase == "activa"
            and self._camara.inicio_analisis is not None
            and ahora - self._camara.inicio_analisis < 0.75
        )
        tiempo = self._carrera.tiempo
        for indice in range(self._jugadores):
            brazos = self._brazos_camara.get(indice) if activos else None
            corredor = self._carrera.corredores[indice]
            saltando = corredor.gesto is Accion.SALTAR
            agachado = corredor.gesto is Accion.AGACHARSE
            figura = self._participantes_tanda[indice].avatar
            for numero, lado in enumerate((-1, 1)):
                balanceo = (5 if saltando else math.sin(tiempo * 17) * 5) * lado
                reposo = (lado * 12, -19, lado * 15, -12 + balanceo)
                if agachado:
                    reposo = (lado * 15, -17, lado * 14, -10)
                if figura == 17:
                    batido = math.sin(math.sin(tiempo * 9) * 5 * 3.1) * 7
                    reposo = (lado * 20, -33, lado * 33, -36 - batido)
                destino = brazos[numero] if brazos and brazos[numero] is not None else reposo
                clave = (indice, lado)
                self._brazos_suavizados[clave] = suavizar_brazo(
                    self._brazos_suavizados.get(clave, reposo), destino, paso
                )

    def _sostener_entradas(self) -> None:
        for jugador in tuple(self._sostenidos):
            if jugador < self._jugadores:
                self._carrera.sostener(jugador, Accion.AGACHARSE)
        for estado in self._camara.estados[: self._jugadores]:
            if estado.gesto is Accion.AGACHARSE:
                self._carrera.sostener(estado.plaza, Accion.AGACHARSE)
            if estado.carril is None:
                continue
            carril = self._carrera.corredores[estado.plaza].carril
            for _ in range(2):
                if estado.carril == carril:
                    break
                accion = Accion.DERECHA if estado.carril > carril else Accion.IZQUIERDA
                self._carrera.actuar(estado.plaza, accion)
                carril = self._carrera.corredores[estado.plaza].carril

    def _anunciar_lider(self, ahora: float) -> None:
        nuevo = self._anunciador.actualizar(self._carrera.lideres)
        if nuevo is not None and not self._carrera.terminada:
            nombre = self._participantes_tanda[nuevo].nombre
            self._aviso = (f"¡Ahora lidera {nombre}!", ahora + 2.0)

    def _acepta_entradas(self) -> bool:
        return (
            self._iniciada
            and not self._esperando
            and self._presentacion >= self._duracion_presentacion
            and not self._carrera.pausada
            and not self._carrera.terminada
            and not self._fluidez.motivo
        )

    # --- Comandos del usuario -------------------------------------------------

    def aplicar_comando(self, comando: dict) -> dict:
        with self._lock:
            resultado = self._ejecutar_comando(comando)
            if resultado.get("ok"):
                self._notificar_cambio()
            return resultado

    def _ejecutar_comando(self, comando: dict) -> dict:
        tipo = comando.get("tipo")
        if tipo == "comenzar_torneo":
            return self._cmd_comenzar_torneo(comando)
        if tipo == "empezar_tanda":
            self._empezar_tanda()
            return {"ok": True}
        if tipo == "accion":
            return self._cmd_accion(comando)
        if tipo == "sostener":
            jugador = comando.get("jugador")
            if isinstance(jugador, int) and 0 <= jugador < self._jugadores:
                if comando.get("activo"):
                    self._sostenidos.add(jugador)
                else:
                    self._sostenidos.discard(jugador)
            return {"ok": True}
        if tipo == "pausar":
            if self._acepta_entradas() or self._carrera.pausada:
                self._carrera.pausada = not self._carrera.pausada
                self._ultimo = self._reloj()
            return {"ok": True}
        if tipo == "repetir":
            self._repetir_carrera()
            return {"ok": True}
        if tipo == "continuar":
            self._cmd_continuar()
            return {"ok": True}
        if tipo == "menu":
            self._volver_menu()
            return {"ok": True}
        if tipo == "recalibrar":
            if self._control is not None:
                self._control.recalibrar()
                self._aviso = ("Recalibrando: quedaos quietos un momento", self._reloj() + 2.5)
            return {"ok": True}
        return {"ok": False, "error": f"Comando desconocido: {tipo}"}

    def _cmd_comenzar_torneo(self, comando: dict) -> dict:
        try:
            por_tanda = int(comando.get("por_tanda", 3))
            crudos = comando.get("participantes") or []
            participantes = [
                Participante(str(fila.get("nombre", "")).strip(), int(fila.get("avatar", 0)))
                for fila in crudos
            ]
            self._torneo = Torneo(participantes, por_tanda)
        except (TypeError, ValueError) as error:
            return {"ok": False, "error": str(error)}
        if self._registros is not None:
            self._registros.inscribir(participantes, self._modalidad)
        self._preparar_tanda()
        return {"ok": True}

    def _cmd_accion(self, comando: dict) -> dict:
        if not self._acepta_entradas():
            return {"ok": True}
        jugador = comando.get("jugador")
        nombre = comando.get("accion")
        accion = _ACCIONES_TECLADO.get(str(nombre))
        if not isinstance(jugador, int) or not 0 <= jugador < self._jugadores or accion is None:
            return {"ok": False, "error": "Acción o jugador inválido"}
        self._carrera.actuar(jugador, accion)
        return {"ok": True}

    def _cmd_continuar(self) -> None:
        if not self._iniciada:
            return
        if self._esperando:
            self._empezar_tanda()
            return
        if not self._carrera.terminada:
            return
        if self._llegada < DURACION_LLEGADA:
            self._llegada = DURACION_LLEGADA
        elif self._torneo is not None and not self._torneo.terminada:
            self._preparar_tanda()
        else:
            self._volver_menu()

    def _preparar_tanda(self) -> None:
        torneo = self._torneo
        if torneo is None:
            return
        self._marcas_tanda = {}
        self._fluidez = ProtectorFluidez()
        self._tema = tema_ronda(torneo.nombre_ronda)
        self._titulo_tanda = (
            torneo.nombre_ronda
            if torneo.total_tandas == 1
            else f"{torneo.nombre_ronda}  ·  Tanda {torneo.numero_tanda} de {torneo.total_tandas}"
        )
        self._ganador_tanda = None
        self._esperando = True
        self._participantes_tanda = torneo.tanda
        self._jugadores = len(self._participantes_tanda)
        self._carrera = self._crear_carrera(self._jugadores, semilla=torneo.semilla_circuito)
        self._registrada = False
        self._presentacion = 0.0
        self._llegada = 0.0
        self._anunciador.reiniciar()
        self._iniciada = True
        self._sostenidos.clear()
        self._brazos_suavizados.clear()
        self._ultimo = self._reloj()

    def _empezar_tanda(self) -> None:
        if not (self._iniciada and self._esperando):
            return
        self._esperando = False
        if self._control is not None:
            self._control.configurar(self._jugadores)
        self._ultimo = self._reloj()

    def _repetir_carrera(self) -> None:
        if not self._iniciada or self._esperando or self._torneo is None:
            return
        if self._registrada:
            if not self._torneo.puede_repetir:
                return
            self._torneo.repetir_ultima()
        self._preparar_tanda()

    def _volver_menu(self) -> None:
        self._iniciada = False
        self._esperando = False
        self._torneo = None
        self._sostenidos.clear()
        self._carrera = self._crear_carrera(self._jugadores)

    def _guardar_resultados(self) -> None:
        if self._registros is None:
            return
        self._marcas_tanda = self._registros.registrar(
            [
                (p, c.puntos, c.monedas, c.mejor_racha)
                for p, c in zip(self._participantes_tanda, self._carrera.corredores, strict=True)
            ],
            self._modalidad,
        )

    # --- Serialización --------------------------------------------------------

    def _aspecto(self, obstaculo) -> str:
        if self._aspectos[0] is not self._carrera.obstaculos:
            reparto = {}
            for jugador in {o.jugador for o in self._carrera.obstaculos}:
                propios = [o for o in self._carrera.obstaculos if o.jugador == jugador]
                dibujos = asignar_aspectos(propios, self._carrera.duracion)
                reparto.update(zip(propios, dibujos, strict=True))
            self._aspectos = self._carrera.obstaculos, reparto
        return self._aspectos[1][obstaculo]

    def _estado_camara_jugador(self, indice: int) -> str:
        if self._camara.fase in ("cargando", "error"):
            return self._camara.fase
        estados = self._camara.estados
        if indice >= len(estados) or not estados[indice].presente:
            return "ausente"
        if estados[indice].calibrado:
            return "lista"
        colocandose = (
            self._iniciada and self._duracion_presentacion - self._presentacion > CALIBRACION
        )
        return "visto" if colocandose else "calibrando"

    def _fase_actual(self) -> str:
        if not self._iniciada:
            return "menu"
        if self._esperando:
            return "espera"
        if self._presentacion < self._duracion_presentacion:
            return "presentacion"
        if not self._carrera.terminada:
            return "corriendo"
        if self._llegada < DURACION_LLEGADA:
            return "llegada"
        if self._torneo is not None and self._torneo.terminada:
            return "podio"
        return "resultado"

    def estado_publico(self) -> dict:
        with self._lock:
            ahora = self._reloj()
            carrera = self._carrera
            tiempo_visual = carrera.tiempo + recorrido_frenado(self._llegada)
            celebrar = max(0.0, self._llegada - FRENADA)
            fiesta = celebrar - GIRO_LLEGADA
            ganadores = set(carrera.ganadores)
            lideres = set(carrera.lideres)
            aviso_texto, aviso_hasta = self._aviso
            if ahora >= aviso_hasta:
                aviso_texto = ""

            corredores = []
            obstaculos = []
            monedas = []
            for indice, corredor in enumerate(carrera.corredores):
                part = self._participantes_tanda[indice]
                pose = (
                    pose_celebracion(part.avatar, fiesta, (indice + 1) in ganadores)
                    if fiesta > 0
                    else None
                )
                brazos = (
                    [
                        list(self._brazos_suavizados[(indice, -1)]),
                        list(self._brazos_suavizados[(indice, 1)]),
                    ]
                    if (indice, -1) in self._brazos_suavizados
                    and (indice, 1) in self._brazos_suavizados
                    and self._control is not None
                    and self._camara.fase == "activa"
                    and not celebrar
                    and self._presentacion >= self._duracion_presentacion
                    else None
                )
                estado_cam = self._estado_camara_jugador(indice) if self._control else ""
                carril_cam = (
                    self._camara.estados[indice].carril
                    if self._control is not None and indice < len(self._camara.estados)
                    else None
                )
                corredores.append(
                    {
                        "nombre": part.nombre,
                        "avatar": part.avatar,
                        "carril": corredor.carril,
                        "gesto": corredor.gesto.value,
                        "fin_gesto": corredor.fin_gesto,
                        "puntos": corredor.puntos,
                        "aciertos": corredor.aciertos,
                        "choques": corredor.choques,
                        "monedas": corredor.monedas,
                        "racha": corredor.racha,
                        "mejor_racha": corredor.mejor_racha,
                        "nivel_racha": nivel_racha(corredor.racha),
                        "golpe": corredor.golpe_hasta > tiempo_visual,
                        "lider": indice in lideres,
                        "empate": len(lideres) > 1,
                        "lider_por_racha": carrera.lider_por_racha and indice in lideres,
                        "ganador": (indice + 1) in ganadores,
                        "celebracion": asdict(pose) if pose is not None else None,
                        "brazos": brazos,
                        "estado_camara": estado_cam,
                        "carril_camara": carril_cam,
                    }
                )
                obstaculos.append(
                    [
                        {
                            "llegada": o.llegada,
                            "carril": o.carril,
                            "tipo": o.tipo,
                            "aspecto": self._aspecto(o),
                            "transversal": o.ocupa_todos_los_carriles,
                        }
                        for o in carrera.visibles(indice)
                    ]
                )
                monedas.append(
                    [
                        {"llegada": m.llegada, "carril": m.carril}
                        for m in carrera.monedas_visibles(indice)
                    ]
                )

            torneo = self._torneo
            ultima_tanda = (
                [
                    {
                        "nombre": r.participante.nombre,
                        "avatar": r.participante.avatar,
                        "puntos": r.puntos,
                        "choques": r.choques,
                        "marca": self._marcas_tanda.get(r.participante.nombre, ""),
                    }
                    for r in torneo.ultima_tanda
                ]
                if torneo is not None
                else []
            )
            podio = (
                [
                    {
                        "nombre": r.participante.nombre,
                        "avatar": r.participante.avatar,
                        "puntos": r.puntos,
                        "celebracion": asdict(
                            pose_celebracion(
                                r.participante.avatar, max(0.0, fiesta) + p * 0.3, p == 0
                            )
                        ),
                    }
                    for p, r in enumerate(torneo.podio)
                ]
                if torneo is not None
                else []
            )
            clasificacion = (
                [
                    {"nombre": r.participante.nombre, "puntos": r.puntos}
                    for r in torneo.clasificacion
                ]
                if torneo is not None
                else []
            )
            perfiles = (
                [asdict(m) for m in self._registros.marcas] if self._registros is not None else []
            )

            return {
                "fase": self._fase_actual(),
                "modalidad": self._modalidad,
                "pausada": carrera.pausada,
                "titulo_tanda": self._titulo_tanda,
                "tema": self._tema,
                "nombres_tramos": list(NOMBRES_TRAMOS[self._tema]),
                "jugadores": self._jugadores,
                "duracion": carrera.duracion,
                "tiempo": carrera.tiempo,
                "tiempo_visual": tiempo_visual,
                "anticipacion": carrera.ANTICIPACION,
                "duracion_gesto": carrera.DURACION_GESTO,
                "presentacion": self._presentacion,
                "duracion_presentacion": self._duracion_presentacion,
                "calibracion_ventana": CALIBRACION,
                "llegada": self._llegada,
                "duracion_llegada": DURACION_LLEGADA,
                "frenada": FRENADA,
                "giro_llegada": GIRO_LLEGADA,
                "aviso": aviso_texto,
                "fluidez_motivo": self._fluidez.motivo,
                "ganador_tanda": self._ganador_tanda.nombre if self._ganador_tanda else None,
                "siguiente_etiqueta": (
                    ""
                    if torneo is None
                    else (
                        torneo.nombre_ronda
                        if torneo.total_tandas == 1
                        else f"{torneo.nombre_ronda} · Tanda {torneo.numero_tanda} "
                        f"de {torneo.total_tandas}"
                    )
                ),
                "siguiente_contrarreloj": (
                    " · ".join(p.nombre for p in torneo.tanda)
                    if torneo is not None and torneo.contrarreloj and not torneo.terminada
                    else ""
                ),
                "puede_repetir": bool(torneo is not None and torneo.puede_repetir),
                "registro_error": self._registros.error if self._registros is not None else "",
                "avatares": list(NOMBRES_AVATARES),
                "colores": list(COLORES),
                "controles": list(CONTROLES),
                "perfiles": perfiles,
                "participantes": [
                    {"nombre": p.nombre, "avatar": p.avatar} for p in self._participantes_tanda
                ],
                "corredores": corredores,
                "obstaculos": obstaculos,
                "monedas": monedas,
                "ultima_tanda": ultima_tanda,
                "podio": podio,
                "clasificacion": clasificacion,
                "marcas_tanda": dict(self._marcas_tanda),
                "camara": {
                    "activa": self._control is not None,
                    "fase": self._camara.fase,
                    "error": self._camara.error,
                    "numero": self._numero_vista,
                },
            }
