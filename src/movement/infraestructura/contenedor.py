"""Contenedor de dependencias: unico lugar donde se eligen implementaciones."""
from __future__ import annotations

from ..aplicacion.casos_uso.controlar_juego import ControlarJuego
from ..aplicacion.casos_uso.procesar_fotograma import ProcesarFotograma
from ..aplicacion.casos_uso.procesar_jugadores import ProcesarJugadores
from ..aplicacion.casos_uso.seguir_jugadores import SeguirJugadores
from ..aplicacion.dto import ConfiguracionApp
from ..aplicacion.puertos import Presentador
from ..dominio.puertos import ControladorEntrada, DetectorPose, FuenteVideo
from ..dominio.servicios.calibracion import CalibradorPersonas
from ..dominio.servicios.carriles import (
    ControlLateral,
    ControlLateralPorGestos,
    SeguidorCarriles,
)
from ..dominio.servicios.consenso import SelectorEstrategia
from ..dominio.servicios.estabilizador import EstabilizadorAcciones
from ..dominio.servicios.gestos_especiales import GestosEspeciales
from ..dominio.servicios.interprete import InterpreteGestos
from ..dominio.servicios.plazas import AsignadorPlazas
from ..dominio.valores import Accion
from ..entorno import directorio_datos


def construir_carrera(
    jugadores: int = 3,
    camara: bool = False,
    configuracion: ConfiguracionApp | None = None,
    ruta_video: str | None = None,
    modo_2d: bool = False,
    puerto: int = 0,
    abrir_navegador: bool = True,
):
    """Compone la carrera en 3D (WebGL2 por defecto) o en 2D (`modo_2d=True`).

    Sin cámara no se importa ni se inicializa nada de OpenCV ni del modelo: el
    juego por teclado arranca al instante y no necesita pesos.
    """
    from ..aplicacion.casos_uso.guardar_jugadores import GuardarJugadores
    from ..dominio.servicios.carrera import Carrera
    from ..presentacion.ventana_carrera import COLORES
    from .jugadores_json import JugadoresJSON

    control = None
    if camara or ruta_video:
        contenedor = Contenedor(configuracion or ConfiguracionApp(), ruta_video=ruta_video)
        control = contenedor.construir_seguidor_jugadores(jugadores, COLORES)

    ruta = directorio_datos() / "jugadores.json"
    registros = GuardarJugadores(JugadoresJSON(ruta))
    modalidad = "video" if ruta_video else "camara" if camara else "teclado"
    if modo_2d:
        from ..presentacion.ventana_carrera import VentanaCarrera

        return VentanaCarrera(
            Carrera, jugadores, control=control, registros=registros, modalidad=modalidad
        )
    from ..presentacion.servidor_carrera_3d import ServidorCarrera3D
    from ..presentacion.sesion_carrera_3d import SesionCarrera3D

    sesion = SesionCarrera3D(
        Carrera, jugadores, control=control, registros=registros, modalidad=modalidad
    )
    return ServidorCarrera3D(sesion, puerto=puerto, abrir_navegador=abrir_navegador)


class Contenedor:
    """Construye el grafo de objetos a partir de la configuracion.

    Las capas internas reciben siempre puertos; los detalles concretos
    (OpenCV, Ultralytics, pydirectinput) se resuelven unicamente aqui.
    """

    def __init__(
        self,
        configuracion: ConfiguracionApp,
        ruta_video: str | None = None,
        diagnostico: bool = False,
    ) -> None:
        self._configuracion = configuracion
        self._ruta_video = ruta_video
        self._diagnostico = diagnostico

    def construir_seguidor_jugadores(self, plazas: int, colores) -> SeguirJugadores:
        """Un procesador independiente por pista, analizando en segundo plano."""
        from .vista_previa import VistaPreviaJugadores

        return SeguirJugadores(
            crear_fuente=lambda: self.construir_fuente(en_bucle=True),
            crear_detector=self.construir_detector,
            procesador=ProcesarJugadores(
                AsignadorPlazas(plazas),
                # La carrera es un juego de carriles sea cual sea `modo_lateral`.
                lambda: self.construir_procesador(
                    control_lateral=SeguidorCarriles(), max_personas=1
                ),
            ),
            preparar_vista=VistaPreviaJugadores(colores),
        )

    def construir_procesador(
        self,
        control_lateral: ControlLateral | None = None,
        max_personas: int | None = None,
    ) -> ProcesarFotograma:
        cfg = self._configuracion
        interprete = InterpreteGestos(cfg.umbrales)
        calibrador = CalibradorPersonas(
            cfg.umbrales,
            adaptativa=cfg.calibracion.modo == "adaptativa",
            factor_adaptacion=cfg.calibracion.factor_adaptacion,
            muestras_arranque=cfg.calibracion.muestras_arranque,
            tolerancia_movimiento=cfg.calibracion.tolerancia_movimiento,
        )
        selector = SelectorEstrategia(interprete, cfg.consenso)
        vertical = EstabilizadorAcciones(
            fotogramas_confirmacion=cfg.estabilidad.fotogramas_confirmacion,
            enfriamiento_segundos=cfg.estabilidad.enfriamiento_segundos,
            enfriamiento_entre_acciones=cfg.estabilidad.enfriamiento_entre_acciones,
            retardos={Accion.AGACHARSE: cfg.estabilidad.retardo_agacharse},
            opuestas={
                Accion.SALTAR: Accion.AGACHARSE,
                Accion.AGACHARSE: Accion.SALTAR,
            },
        )
        # El canal lateral no necesita retardos: el seguidor de carriles ya
        # evita repetir un paso que no toca.
        lateral = EstabilizadorAcciones(
            fotogramas_confirmacion=cfg.estabilidad.fotogramas_confirmacion,
            enfriamiento_segundos=cfg.estabilidad.enfriamiento_lateral,
            enfriamiento_entre_acciones=cfg.estabilidad.enfriamiento_lateral,
            # Cruzar dos carriles son dos pulsaciones iguales seguidas.
            repetir_sostenida=True,
        )
        return ProcesarFotograma(
            calibrador=calibrador,
            interprete=interprete,
            selector=selector,
            estabilizador_vertical=vertical,
            estabilizador_lateral=lateral,
            control_lateral=control_lateral or self.construir_control_lateral(),
            max_personas=max_personas or cfg.consenso.max_personas,
            recuperacion_gesto=cfg.estabilidad.recuperacion_gesto,
        )

    def construir_control_lateral(self) -> ControlLateral:
        modo = self._configuracion.modo_lateral
        if modo == "gestos":
            return ControlLateralPorGestos()
        if modo != "carriles":
            raise ValueError(
                f"modo_lateral desconocido: '{modo}'. Usa 'carriles' o 'gestos'."
            )
        return SeguidorCarriles()

    def construir_fuente(self, en_bucle: bool = False) -> FuenteVideo:
        from .camara_opencv import CamaraOpenCV, VideoArchivoOpenCV

        if self._ruta_video:
            return VideoArchivoOpenCV(
                self._ruta_video, espejo=self._configuracion.camara.espejo, en_bucle=en_bucle
            )
        return CamaraOpenCV(self._configuracion.camara)

    def construir_detector(self) -> DetectorPose:
        from .detector_yolo import DetectorYoloPose

        return DetectorYoloPose(self._configuracion.modelo)

    def construir_controlador(self) -> ControladorEntrada:
        from .teclado import TecladoDirectInput, TecladoSimulado

        if not self._configuracion.teclado.activo:
            return TecladoSimulado()
        return TecladoDirectInput(self._configuracion.teclado)

    def construir_caso_uso(self) -> ControlarJuego:
        caso = ControlarJuego(
            fuente=self.construir_fuente(),
            detector=self.construir_detector(),
            procesador=self.construir_procesador(),
            controlador=self.construir_controlador(),
            presentador=None,
            gestos_especiales=GestosEspeciales(self._configuracion.gestos_especiales),
            teclado_activo=self._configuracion.teclado.activo,
            retraso_activacion=(
                self._configuracion.teclado.retraso_inicio
                if self._configuracion.teclado.activo
                else 0.0
            ),
            retraso_recalibracion=self._configuracion.teclado.retraso_recalibracion,
        )
        caso.asignar_presentador(self._construir_presentador(caso))
        return caso

    def _construir_presentador(self, caso: ControlarJuego) -> Presentador:
        from ..presentacion.atajos import AtajosGlobales
        from ..presentacion.compuesto import PresentadorMultiple, RegistroDisparos
        from ..presentacion.consola import ConsolaSimple

        if not self._configuracion.mostrar_ventana:
            # Sin ventana (--rapido, --sin-ventana) los atajos globales son el
            # unico control posible: hay que engancharlos igualmente.
            vista = RegistroDisparos() if self._diagnostico else ConsolaSimple()
            return PresentadorMultiple(
                [
                    vista,
                    AtajosGlobales(
                        al_recalibrar=caso.recalibrar,
                        al_alternar_teclado=caso.alternar_teclado,
                    ),
                ]
            )

        if self._diagnostico:
            from ..presentacion.ventana_diagnostico import VentanaDiagnostico

            ventana = VentanaDiagnostico(
                umbrales=self._configuracion.umbrales,
                al_recalibrar=caso.recalibrar,
                al_alternar_teclado=caso.alternar_teclado,
                siempre_encima=self._configuracion.ventana_siempre_encima,
            )
            return PresentadorMultiple([ventana, RegistroDisparos()])

        from ..presentacion.ventana_opencv import VentanaOpenCV

        return VentanaOpenCV(
            al_recalibrar=caso.recalibrar,
            al_alternar_teclado=caso.alternar_teclado,
            siempre_encima=self._configuracion.ventana_siempre_encima,
        )
