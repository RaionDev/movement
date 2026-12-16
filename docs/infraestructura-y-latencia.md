# Infraestructura, latencia y configuracion

Criterios de rendimiento, controles globales, diagnostico, configuracion y puntos de extension.

## Latencia

Es el criterio rector en las decisiones de infraestructura, por orden de impacto:

1. **Fotogramas encolados**: `CamaraOpenCV` lee en un hilo aparte y descarta lo no consumido. Leer en el bucle principal cuando el detector es mas lento que la camara acumula fotogramas y dispara la latencia sin techo.
2. **Tiempo del modelo**: `modelo.tamano_entrada` domina el coste; `--rapido` lo baja a 416 junto con la resolucion de captura y desactiva la ventana.
3. **Bloqueos en el bucle**: el pulso de teclado programa la subida de la tecla en lugar de usar `sleep` (evita sumar la pausa a cada accion).
4. **Filtros del dominio**: solo `retardo_agacharse` introduce latencia deliberada; los enfriamientos no retrasan el primer disparo.

`EstadoSesion.ms_proceso` mide el ciclo completo (detector + decision) y se muestra en el panel junto al FPS.

## Atajos globales, cuentas atras y ventanas

- **Atajos (`F8` salir, `F9` recalibrar, `F10` activar/desactivar teclado)**: se leen con `GetAsyncKeyState` (`presentacion/windows_api.py`) porque la ventana no puede tener el foco y `cv2.waitKey` solo entrega teclas a la ventana activa.
- **`AtajosGlobales` (`presentacion/atajos.py`)**: implementa `Presentador`, asi que tambien funciona sin ventana (`--rapido`, `--sin-ventana`), donde es el unico control disponible.
- **Cuenta atras de `F9`**: abre `teclado.retraso_recalibracion` (5 s), durante los cuales reinicia la calibracion cada fotograma sin enviar teclas para capturar la referencia con los jugadores ya quietos.
- **Cuenta atras inicial**: `teclado.retraso_inicio` (5 s) calibra sin teclear para dar tiempo a enfocar el juego.
- **Vista previa**: usa `WND_PROP_TOPMOST` para mantenerse encima sin robar el foco (hacer clic en ella si lo roba).

## Herramientas de diagnostico (`herramientas/`)

- `probar_camara.py`: fuerza `teclado.activo = False` (nunca envia teclas). Muestra barras de senal por jugador (cuanto falta para disparar el gesto), estrategia de consenso y accion decidida para calibrar umbrales.
- `probar_teclado.py`: envia una secuencia de teclas sin camara para validar el juego objetivo.
- Para controlar un juego real hay que ejecutar `jugar.py` o `python -m movement`.

## Configuracion (`config/config.yaml`)

- Mapea uno a uno las dataclasses de `aplicacion/dto.py` y `dominio/valores.py`.
- Las claves desconocidas provocan un error explicito en lugar de ignorarse.
- Los argumentos de consola prevalecen sobre el archivo YAML.
- **Ajustes frecuentes**:
  - Sube `umbrales.*` si el sistema reacciona de mas.
  - Baja `estabilidad.enfriamiento_segundos` si los gestos se sienten lentos.
  - Usa `teclado.modo: sostenido` solo en juegos que requieran mantener pulsada la tecla.

## Puntos de extension

- **Nuevo tipo de entrada** (mando, raton, otro juego): implementa `ControladorEntrada` en `infraestructura/` y registralo en `infraestructura/contenedor.py`.
- **Otro modelo de pose**: implementa `DetectorPose` devolviendo el esqueleto COCO-17; no cambia nada mas.
