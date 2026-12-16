"""Objetos de transferencia entre la aplicacion y las capas externas."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite

from ..dominio.entidades import FotogramaAnalizado
from ..dominio.servicios.consenso import LecturaPersona, ResultadoConsenso
from ..dominio.valores import (
    Accion,
    ConfiguracionConsenso,
    ConfiguracionGestosEspeciales,
    UmbralesGesto,
    ZonaLateral,
)


@dataclass(frozen=True)
class ConfiguracionCamara:
    indice: int = 0
    ancho: int = 1280
    alto: int = 720
    fps: int = 30
    espejo: bool = True
    """Voltea la imagen para que el jugador se vea como en un espejo."""

    lectura_en_hilo: bool = True
    """Lee en un hilo aparte y descarta los fotogramas atrasados.

    Sin esto la latencia crece sin parar cuando el detector va mas lento que la
    camara, que es lo normal en CPU.
    """

    def __post_init__(self) -> None:
        if self.ancho <= 0 or self.alto <= 0 or self.fps <= 0:
            raise ValueError("Las dimensiones y los fps de la camara deben ser positivos")


@dataclass(frozen=True)
class ConfiguracionModelo:
    pesos: str = "yolo11n-pose.pt"
    dispositivo: str = "cpu"
    confianza_minima: float = 0.5
    iou: float = 0.5
    max_personas: int = 3
    rastreador: str = "bytetrack.yaml"
    tamano_entrada: int = 640
    verbose: bool = False

    def __post_init__(self) -> None:
        if not isfinite(self.confianza_minima) or not 0.0 < self.confianza_minima <= 1.0:
            raise ValueError("confianza_minima del modelo debe estar en (0, 1]")
        if not isfinite(self.iou) or not 0.0 < self.iou <= 1.0:
            raise ValueError("iou debe estar en (0, 1]")
        if self.max_personas < 1:
            raise ValueError("max_personas del modelo debe ser al menos 1")
        if self.tamano_entrada <= 0:
            raise ValueError("tamano_entrada debe ser positivo")


@dataclass(frozen=True)
class ConfiguracionTeclado:
    activo: bool = True
    modo: str = "pulso"
    """'pulso' envia una pulsacion por gesto; 'sostenido' mantiene la tecla."""

    duracion_pulso: float = 0.05
    retraso_inicio: float = 5.0
    """Segundos antes de empezar a teclear: tiempo para enfocar el juego."""

    retraso_recalibracion: float = 5.0
    """Segundos de margen tras pulsar F9 antes de volver a teclear.

    Da tiempo a que todos se coloquen y se queden quietos; la postura de
    referencia se captura al terminar esta cuenta atras, no al pulsar la tecla.
    """

    teclas: dict[str, str] = field(
        default_factory=lambda: {
            Accion.IZQUIERDA.value: "left",
            Accion.DERECHA.value: "right",
            Accion.SALTAR.value: "up",
            Accion.AGACHARSE.value: "down",
            Accion.ESPACIO.value: "space",
        }
    )

    def __post_init__(self) -> None:
        if self.modo not in ("pulso", "sostenido"):
            raise ValueError(f"Modo de teclado desconocido: '{self.modo}'")
        for nombre in ("duracion_pulso", "retraso_inicio", "retraso_recalibracion"):
            valor = getattr(self, nombre)
            if not isfinite(valor) or valor < 0:
                raise ValueError(f"{nombre} debe ser finito y no negativo")


@dataclass(frozen=True)
class ConfiguracionCalibracion:
    """Como se captura y se mantiene la postura de referencia de cada jugador."""

    modo: str = "fija"
    """'fija' congela la referencia tras capturarla; 'adaptativa' la va siguiendo.

    Fija es lo que quieren los juegos: si la referencia persigue al jugador,
    quedarse agachado un rato la arrastra hacia abajo y volver a la postura
    normal se lee como un salto.
    """

    muestras_arranque: int = 12
    """Fotogramas que se promedian al principio para fijar la referencia."""

    tolerancia_movimiento: float = 0.08
    """Variacion maxima respecto al inicio del tramo, en fracciones del torso."""

    factor_adaptacion: float = 0.04
    """Solo en modo adaptativo: cuanto sigue la referencia al jugador en reposo."""

    def __post_init__(self) -> None:
        if self.modo not in ("fija", "adaptativa"):
            raise ValueError(f"Modo de calibracion desconocido: '{self.modo}'")
        if self.muestras_arranque < 1:
            raise ValueError("muestras_arranque debe ser al menos 1")
        if not isfinite(self.tolerancia_movimiento) or self.tolerancia_movimiento <= 0:
            raise ValueError("tolerancia_movimiento debe ser positiva y finita")


@dataclass(frozen=True)
class ConfiguracionEstabilidad:
    fotogramas_confirmacion: int = 1
    enfriamiento_segundos: float = 0.35
    enfriamiento_entre_acciones: float = 0.2
    enfriamiento_lateral: float = 0.15
    """Pausa minima entre cambios de carril; no afecta a saltar ni agacharse."""

    recuperacion_gesto: float = 0.25
    """Cuanto se ignora el canal lateral despues de un gesto vertical.

    Incorporarse tras agacharse no es instantaneo: durante un momento el torso
    sigue a medio camino y la zona leida no es la real, asi que el personaje
    volveria al carril central por su cuenta.
    """
    retardo_agacharse: float = 0.25
    """Cuanto hay que sostener el descenso para que cuente como agacharse.

    Filtra la flexion previa al salto, que es un descenso igual de pronunciado
    pero mucho mas breve.
    """

    def __post_init__(self) -> None:
        if self.fotogramas_confirmacion < 1:
            raise ValueError("fotogramas_confirmacion debe ser al menos 1")
        for nombre in (
            "enfriamiento_segundos",
            "enfriamiento_entre_acciones",
            "enfriamiento_lateral",
            "recuperacion_gesto",
            "retardo_agacharse",
        ):
            valor = getattr(self, nombre)
            if not isfinite(valor) or valor < 0:
                raise ValueError(f"{nombre} debe ser finito y no negativo")


@dataclass(frozen=True)
class ConfiguracionApp:
    """Configuracion completa de una sesion."""

    camara: ConfiguracionCamara = field(default_factory=ConfiguracionCamara)
    modelo: ConfiguracionModelo = field(default_factory=ConfiguracionModelo)
    teclado: ConfiguracionTeclado = field(default_factory=ConfiguracionTeclado)
    umbrales: UmbralesGesto = field(default_factory=UmbralesGesto)
    consenso: ConfiguracionConsenso = field(default_factory=ConfiguracionConsenso)
    estabilidad: ConfiguracionEstabilidad = field(default_factory=ConfiguracionEstabilidad)
    calibracion: ConfiguracionCalibracion = field(default_factory=ConfiguracionCalibracion)
    gestos_especiales: ConfiguracionGestosEspeciales = field(
        default_factory=ConfiguracionGestosEspeciales
    )
    modo_lateral: str = "carriles"
    """'carriles' mantiene al personaje en el mismo carril que el jugador;
    'gestos' emite la direccion tal cual, para juegos sin carriles."""

    mostrar_ventana: bool = True
    ventana_siempre_encima: bool = True
    """Mantiene la vista previa sobre el juego sin robarle el foco."""

    def __post_init__(self) -> None:
        if self.modo_lateral not in ("carriles", "gestos"):
            raise ValueError(f"modo_lateral desconocido: '{self.modo_lateral}'")


@dataclass(frozen=True)
class ResultadoFotograma:
    """Lo que hay que enviar al juego tras procesar un fotograma."""

    lecturas: list[LecturaPersona] = field(default_factory=list)
    consenso: ResultadoConsenso = field(default_factory=ResultadoConsenso)
    acciones: list[Accion] = field(default_factory=list)
    """Acciones a emitir ahora, en orden. Puede haber una de cada canal."""

    carril_personaje: ZonaLateral | None = None

    zona_jugador: ZonaLateral = ZonaLateral.CENTRO
    """Donde esta el jugador, sin pasos ni enfriamientos de por medio.

    Se congela mientras hay un gesto vertical y durante la recuperacion, igual
    que el canal lateral. Un juego propio que mueve al corredor directamente al
    carril (la carrera) la usa en vez de `carril_personaje`, que avanza un paso
    cada vez con su enfriamiento porque esta pensado para teclear en un juego
    externo.
    """

    gesto_vigente: Accion = Accion.NINGUNA
    """Gesto vertical que sigue en curso, aunque su tecla ya se emitiera antes.

    Un juego que necesita saber que el jugador sigue agachado no puede
    deducirlo de `acciones`, que solo trae el disparo inicial.
    """

    @property
    def hay_disparo(self) -> bool:
        return bool(self.acciones)

    @property
    def accion_principal(self) -> Accion:
        return self.acciones[0] if self.acciones else Accion.NINGUNA


@dataclass(frozen=True)
class EstadoSesion:
    """Instantanea del sistema tras procesar un fotograma."""

    fotograma: FotogramaAnalizado
    lecturas: list[LecturaPersona]
    consenso: ResultadoConsenso
    acciones_emitidas: list[Accion] = field(default_factory=list)
    fps: float = 0.0
    ms_proceso: float = 0.0
    """Milisegundos que ha costado analizar este fotograma y decidir la accion."""

    teclado_activo: bool = True
    carril_personaje: ZonaLateral | None = None
    """Carril en el que el sistema cree que esta el personaje del juego."""

    segundos_para_activar: float = 0.0
    aviso_gesto: str = ""
    """Cuenta atras restante antes de que empiecen a enviarse teclas."""

    @property
    def personas(self) -> int:
        return self.fotograma.cantidad_personas

    @property
    def disparo_nuevo(self) -> bool:
        return bool(self.acciones_emitidas)

    @property
    def accion_emitida(self) -> Accion:
        return self.acciones_emitidas[0] if self.acciones_emitidas else Accion.NINGUNA
