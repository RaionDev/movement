# Videojuego propio (`carrera.py`)

Runner local de 1 a 3 corredores simultaneos sin consenso: cada persona controla su propia pista (`ProcesarJugadores` crea un `ProcesarFotograma` independiente por pista). Conserva calibracion congelada, histeresis, `retardo_agacharse` y congelacion lateral.

## Modulos principales

- **Dominio**: `carrera.py` (reglas, obstaculos, gestos, puntos), `torneo.py` (eliminatorias), `plazas.py` (`AsignadorPlazas`), `marcas.py` (perfiles y marcas personales).
- **Aplicacion**: `procesar_jugadores.py`, `seguir_jugadores.py`, `guardar_jugadores.py`.
- **Infraestructura**: `vista_previa.py` (miniatura con color por pista), `jugadores_json.py`.
- **Presentacion 2D (Tkinter)**: `ventana_carrera.py`, `escenario_carrera.py`, `entorno_natural.py`, `pintor_entorno.py`, `perspectiva.py`, `personajes_carrera.py`, `lienzo_reciclado.py`, `obstaculos_carrera.py`, `lugares_carrera.py`, `temas_carrera.py`, `brazos_camara.py`, `rendimiento_carrera.py`, `cli_carrera.py`.
- **Presentacion 3D (WebGL2 local)**: `servidor_carrera_3d.py`, `sesion_carrera_3d.py`, `presentacion/web3d/`.

## Control con camara

- **Identidad (`AsignadorPlazas`)**: asigna pista una sola vez al aparecer la persona por posicion horizontal (izquierda de la imagen en espejo = pista izquierda) y luego sigue por ID de rastreo (evita intercambios al esquivar). Si ByteTrack pierde y renumera a alguien, una persona nueva donde estaba el ausente conserva su pista y calibracion. Los IDs negativos son anonimos (no se recuerdan, solo por cercania).
- **Aislamiento de procesador**: cada `ProcesarFotograma` ve a su persona con ID fijo `0` para ser inmune a renumeraciones. Si alguien falta en un fotograma, su procesador **no se llama** para no borrar la calibracion (con 3 personas en escena el detector pierde a alguien a menudo).
- **Carril absoluto**: `EstadoJugador.carril` toma `ResultadoFotograma.zona_jugador` (no `carril_personaje`, cuyo `enfriamiento_lateral` hacia llegar tarde al cruzar dos carriles), respetando congelaciones por gesto vertical y `recuperacion_gesto`. Sin calibracion devuelve `None` para no arrastrar al corredor sin motivo.
- **Gestos sostenidos**: `Carrera.sostener()` prolonga el agacharse mientras la camara informe gesto vigente (evita cortar a los 0,8 s bajo una tuberia). Repetir el mismo gesto no prolonga (evita autorrepeticion del teclado), pero cambiar de gesto si (saltar al incorporarse).
- **Hilo de analisis (`SeguirJugadores`)**: abre camara y modelo dentro del hilo (un fallo llega como `fase="error"` sin colgar la ventana), deja el resultado en un buzon sin bloquear, acumula gestos hasta que el juego los lee y aplica `configurar`/`recalibrar` al empezar el siguiente fotograma.

## Torneo, flujo y ritmo de fotogramas

- **Torneo (`Torneo`)**: `repartir` crea tandas parejas (ej. 7 de 3 en 3 -> 3, 2, 2); solo el ganador de cada tanda avanza. Una sola tanda = final; un corredor/tanda = contrarreloj de una ronda.
  - Desempate por racha final (igual que `Carrera.lideres`, los choques no desempatan) y luego orden de tanda, nunca azar.
  - `repetir_ultima` deshace la ultima tanda registrada para repetirla con `V`.
  - `validar_personajes` exige personajes distintos mientras haya suficientes (la galeria apaga los ocupados).
  - `clasificacion` ordena finalistas y luego eliminados de la ronda mas avanzada a la primera.
- **Espera y presentacion**: la tanda no arranca hasta pulsar Empezar o `Enter`. Con camara, `configurar` se llama al pulsar Empezar (no al preparar la tanda, mientras la gente busca su sitio). La presentacion con camara dura 5 s: primeros 2,5 s reiniciando calibracion mientras se colocan y ultimos 2,5 s capturando con todos quietos. Perder foco no pausa con camara.
- **Paso maximo y CPU**: `PASO_MAXIMO` (0,05 s) evita saltos bruscos de obstaculos cuando el modelo acapara CPU; `DetectorYoloPose` limita hilos CPU a `max(1, min(4, nucleos // 2))`.

## Recorridos, monedas, lider y rachas

- **Recorridos (`ObstaculoCarrera.jugador`)**: mismos instantes y cantidades por tipo para todos, barajados en carriles con `Random(f"{semilla}-{jugador}")` (la pista 1 es igual corran 1 o 3; `jugador=None` se comparte en pruebas).
- **Monedas (`MonedaCarrera`, `PUNTOS_MONEDA`, `PROBABILIDAD_MONEDA`)**: van entre obstaculos en carril al azar por jugador; se recogen estando en su carril (salte o se agache) y no afectan la racha. Las pruebas que fijan `obstaculos` a mano deben vaciar tambien `monedas`.
- **Lider y rachas**: `Carrera.lideres` resuelve empates por racha y no devuelve lider antes del primer obstaculo o en empate total. Insignias: `1º`, `1º EMPATE`, `1º POR RACHA` (`lider_por_racha`). `AnunciadorLider` solo avisa cuando pasa a liderar en solitario alguien distinto al ultimo anunciado. `Corredor.racha` y `nivel_racha` activan efectos con numero fijo de figuras (3 pisadas brillantes, 5 estela, 10 confeti).

## Rendimiento de dibujo 2D (Tkinter) y diseno visual

Tk repinta todo el lienzo en cada fotograma (mediciones A/B en el mismo proceso; ~5 ms ruido entre ejecuciones):

- **Fondo prerrenderizado (`pintor_entorno.py`)**: se pinta con Pillow en un hilo aparte y se muestra opaco por pista (13 ms vs 21 ms vectorial); los 25 pasos de mezcla se generan por adelantado y al redimensionar se reutiliza un instante el tamaño anterior (evita ~130 ms en el hilo de Tk).
- **Transparencia binaria**: los sprites evitan alfa parcial por software (~2,5 ms de ahorro con 30 arboles).
- **`LienzoReciclado`**: identifica figuras por `(grupo, tipo, indice)`. Ordenar arboles por profundidad mantiene el orden sin reordenar; cada grupo debe dibujar siempre el mismo numero de figuras (textos vacios o sin relleno si no tocan).
- **`update_idletasks()`**: `_actualizar` lo llama tras dibujar para que el repintado cuente en la espera del fotograma (supera el tope de ~35 fps).
- **Ambiente y obstaculos**: los arboles toman el ambiente al asomar (10 s en cruzar). El dominio distingue `bloque`, `valla` y `arco`; `obstaculos_carrera.asignar_aspectos` rota dibujos por ambiente sin repetir seguido y manteniendo silueta legible (`ALTURA_BLOQUE` 1,5; `ALTURA_VIGA` 1,6 a altura de cabeza). `dibujar_obstaculo` solo anima adornos (`test_obstaculos_carrera` verifica silueta y figuras constantes). Animales siempre fuera de `_BORDE_SENDERO`.
- **Lugares, meta y llegada (`lugares_carrera.py`)**: puente, molino, avenida de farolillos y meta alta son decorado sin colisiones. Al acabar el tiempo el paisaje frena (`recorrido_frenado`), cada personaje celebra (`personajes_carrera.CELEBRACIONES`, `pose_celebracion`) hasta `DURACION_LLEGADA` y los avisos (+10/−20) usan un reloj independiente sin frenado.
