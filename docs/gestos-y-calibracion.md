# Gestos, calibracion y consenso

Logica pura del dominio para convertir posturas en acciones (`jugar.py` y base de `carrera.py`).

## Consenso entre jugadores (`dominio/servicios/consenso.py`)

- **1 persona**: su accion es directamente la del sistema.
- **2 personas**: se promedian las *senales continuas* antes de aplicar umbrales; gestos opuestos se cancelan y se suavizan las diferencias entre jugadores.
- **3 o mas**: vota la mayoria ponderada por la confianza de deteccion; si ninguna accion alcanza el umbral, no se envia nada.

## Atajos de brazos (`GestosEspeciales`)

Procesados en `ControlarJuego` antes de los canales normales. No usan linea base: comparan munecas y hombros normalizados por el ancho de hombros.

- **Ambas manos arriba**: solicita recalibrar; espera brazos bajos y un tiempo de preparacion antes de reiniciar el procesador.
- **Manos juntas frente al pecho**: emite `Accion.ESPACIO` una sola vez hasta volver a reposo visible. Usa pulso siempre, incluso en modo sostenido.
- **Bloqueo**: mientras un atajo bloquea, no se procesan gestos normales ni se captura referencia. Su configuracion vive en `gestos_especiales`.

## Dos canales: posicion lateral y gesto vertical

Los juegos de carriles responden a posiciones en lo lateral y a gestos puntuales en lo vertical. `InterpreteGestos` produce dos salidas por persona:

- `interpretar_zona()` -> `ZonaLateral` (`IZQUIERDA`, `CENTRO`, `DERECHA`), con histeresis para no oscilar en el borde.
- `interpretar_vertical()` -> `Accion` (`SALTAR`, `AGACHARSE`, `NINGUNA`).

El consenso decide ambos canales por separado para que saltar no borre el carril actual. Luego `SeguidorCarriles` compara la zona del jugador con el carril estimado del personaje y emite **un paso cada vez** hasta igualarlos (sin ese estado, volver al centro no emitiria tecla).

- **Avance confirmado**: el carril solo avanza con `confirmar()` cuando la tecla se emite de verdad, reintentando pasos filtrados en el fotograma siguiente. `F9` recalibra y da el personaje por centrado si se desincroniza (choque o tecla ignorada). `modo_lateral: gestos` en YAML recupera el modo sin estado para juegos sin carriles.
- **Estabilizadores independientes**: cada canal tiene su `EstabilizadorAcciones` para que un cambio de carril no bloquee un salto inmediato. `ResultadoFotograma.acciones` devuelve una lista (puede emitir gesto + paso en un fotograma).
- **Congelacion durante gesto vertical**: mientras hay un gesto vertical **crudo** del consenso (no solo confirmado, porque agacharse tarda `retardo_agacharse` y el torso ya esta flexionado), el canal lateral se detiene y no se pierde el paso pendiente (entra al terminar).
- **Congelacion de zona y recuperacion**: la zona de cada persona se congela mientras su gesto vertical esta activo (al flexionarse el torso se endereza, las caderas pueden salir del encuadre y la senal lateral cae) y se mantiene congelada `recuperacion_gesto` (0,25 s) al soltarlo, porque incorporarse pasa un instante por una postura intermedia.

## Calibracion (`CalibradorPersonas`)

- Promedia `calibracion.muestras_arranque` lecturas consecutivas estables para fijar la postura de referencia y **la congela**. Si posicion, escala o inclinacion se alejan mas de `tolerancia_movimiento` del inicio del tramo, o baja la confianza, reinicia la captura. Mientras calibra no emite senal y el panel muestra el porcentaje de progreso.
- **Referencia fija por diseno**: una referencia adaptativa se arrastra al permanecer agachado y al incorporarse se leeria como salto. `calibracion.modo: adaptativa` recupera el seguimiento continuo, limitado solo a `umbrales.zona_reposo` (30 % del umbral) para no absorber gestos lentos. `F9` recalibra en cualquier momento.

## Senales y normalizacion

Todas las magnitudes se dividen por la altura del torso para independizarlas de la estatura y la distancia a camara:

| Senal | Significado | Accion |
|---|---|---|
| `desplazamiento_x` | `max(\|componente_posicion\|, \|componente_inclinacion\|)` | `izquierda` / `derecha` |
| `desplazamiento_y` > 0 | Hombros por encima de la linea base | `saltar` |
| `desplazamiento_y` < 0 | Hombros por debajo de la linea base | `agacharse` |

- **`desplazamiento_x`**: combina desplazamiento del centro e inclinacion del torso (`inclinacion_de()`) tomando el mayor en valor absoluto (no la suma, porque dar un paso lateral inclina un poco el torso). Ambos componentes quedan en la senal para el panel de diagnostico.
- **Centro de hombros como referencia**: en ambos ejes recorre mas distancia al agacharse y permanece visible cuando el jugador se acerca y las caderas salen del encuadre. Si el detector inventa caderas con baja confianza:
  - la escala pasa de `altura_torso` a `ancho_hombros * FACTOR_ANCHO_HOMBROS` (`Pose.escala_referencia`),
  - inclinacion y compresion de torso se fijan en cero,
  - la confianza pasa a ser la de los hombros.
- **Escala fija**: `LineaBase.escala` se congela al calibrar para evitar saltos si cambia el criterio del detector a mitad de sesion.
- **`compresion_torso`**: solo dato de diagnostico; no decide gestos porque al flexionar rodillas el torso no se acorta.

## Estabilizacion y prioridades (`EstabilizadorAcciones`)

- **Prioridad y parpadeo**: los gestos verticales tienen prioridad sobre los laterales; la histeresis (`umbrales.histeresis`) exige cruzar el umbral completo para activar y bajar del reducido para soltar.
- **Enfriamiento desde la suelta**: `enfriamiento_entre_acciones` cuenta desde que el gesto **se suelta** (no desde que se emitio), evitando que estar agachado consuma la pausa o que caer de un salto dispare agacharse.
- **Opuestos**: saltar y agacharse estan en `opuestas`; no se pasa de uno a otro sin volver a `umbrales.zona_reposo` (incorporarse tras agacharse no dispara salto).
- **Repeticion**: el canal lateral usa `repetir_sostenida=True` (cruzar dos carriles emite dos pasos seguidos tras su enfriamiento); el vertical nunca repite en sostenido.
- **Retardo al agacharse**: `retardo_agacharse` (0,25 s) distingue agacharse de la flexion previa al impulso de salto; saltar no lleva retardo y `fotogramas_confirmacion` es 1 por defecto porque a bajos FPS un salto dura 2-3 fotogramas.
