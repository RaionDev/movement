# CLAUDE.md

Guia para trabajar en este repositorio. Todo el codigo, los nombres y la
documentacion estan en espanol; mantenlo asi.

## Que hace el proyecto

Movement convierte los movimientos corporales captados por la camara en
pulsaciones de teclado para jugar Subway Surfers (o cualquier juego con
controles de flecha) sin tocar el teclado.

- Detecta de 1 a 3 personas con **YOLO-pose** (Ultralytics) y las rastrea con
  ByteTrack para que cada jugador conserve su identidad entre fotogramas.
- Traduce la postura de cada persona a una accion: `izquierda`, `derecha`,
  `saltar`, `agacharse` o `ninguna`.
- Combina las acciones de todos los jugadores en una sola decision:
  - **1 persona** -> su accion es la del sistema.
  - **2 personas** -> se promedian las *senales continuas* antes de decidir, de
    modo que gestos opuestos se cancelan y dos inclinaciones parciales al mismo
    lado se suman hasta activar la accion.
  - **3 o mas** -> vota la mayoria, ponderada por la confianza de la deteccion.
    Si ninguna accion alcanza el umbral, no se envia nada.

## Comandos

```bash
# Entorno (lo gestiona el usuario, no lo crees tu)
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt

# Diagnostico (no envia teclas): ver la camara y que accion se decidiria
python herramientas/probar_camara.py
python herramientas/probar_camara.py --solo-camara   # solo video, sin modelo
python herramientas/probar_teclado.py                # solo teclas, sin camara

# Ejecutar (jugar.py no requiere instalar el paquete; -m movement si)
python jugar.py                             # camara 0 y config/config.yaml
python jugar.py --sin-teclado               # analiza y muestra sin enviar teclas
python jugar.py --video muestras/demo.mp4
python jugar.py --dispositivo cuda --pesos yolo11s-pose.pt

# Calidad
python -m pytest -q
python -m ruff check src tests
```

Las dos herramientas de `herramientas/` son solo diagnostico: `probar_camara.py`
fuerza `teclado.activo = False` y nunca envia teclas al sistema. Para controlar
un juego hay que usar `jugar.py` o `python -m movement`.

Las pruebas no requieren camara, GPU ni pesos del modelo: el dominio y los
casos de uso se ejercitan con poses sinteticas (`tests/conftest.py`).

Atajos durante la ejecucion: `F8` salir, `F9` recalibrar, `F10` activar o
desactivar el teclado. Son atajos globales leidos con `GetAsyncKeyState`
(`presentacion/windows_api.py`) porque la ventana no puede tener el foco y
`cv2.waitKey` solo entrega teclas a la ventana activa.

Al arrancar hay una cuenta atras (`teclado.retraso_inicio`, 5 s) durante la cual
se calibra pero no se teclea: es el tiempo para poner el foco en el juego. La
ventana de vista previa usa `WND_PROP_TOPMOST` para quedarse visible sobre el
juego sin robarle el foco; hacer clic en ella si lo roba.

## Arquitectura

Arquitectura limpia con la regla de dependencias apuntando siempre hacia
adentro: **dominio <- aplicacion <- infraestructura / presentacion**.

```
src/movement/
  dominio/            # reglas puras, sin imports de terceros
    entidades.py      # Punto, Pose, PersonaDetectada, FotogramaAnalizado
    valores.py        # Accion, SenalMovimiento, UmbralesGesto
    puertos.py        # FuenteVideo, DetectorPose, ControladorEntrada
    servicios/
      calibracion.py  # linea base de reposo por persona
      interprete.py   # senal continua -> zona lateral + gesto vertical
      carriles.py     # zona del jugador -> pasos que le faltan al personaje
      consenso.py     # estrategias individual / promedio / mayoria
      estabilizador.py# filtro temporal y enfriamiento entre disparos
  aplicacion/         # orquestacion; depende solo del dominio
    dto.py            # ConfiguracionApp, EstadoSesion
    puertos.py        # Presentador, RepositorioConfiguracion
    casos_uso/
      procesar_fotograma.py  # decision colectiva de un fotograma
      controlar_juego.py     # bucle de sesion
  infraestructura/    # adaptadores concretos
    camara_opencv.py  detector_yolo.py  teclado.py
    configuracion.py  contenedor.py
  presentacion/       # ventana_opencv.py, ventana_diagnostico.py,
                      # compuesto.py, consola.py, cli.py
                      # windows_api.py: evita que la vista previa robe el
                      # foco y lee los atajos globales F8/F9/F10
jugar.py              # entrada sin instalar el paquete (anade src/ al path)
herramientas/
  probar_camara.py    # vista previa con barras de senal y accion decidida
  probar_teclado.py   # envia la secuencia de teclas para validar el juego
```

Reglas que no se rompen:

1. `dominio/` no importa `cv2`, `ultralytics`, `numpy`, `yaml` ni nada de las
   capas externas. Si necesitas un recurso externo, define un puerto.
2. `aplicacion/` importa solo `dominio/`. Nunca al reves.
3. Las implementaciones concretas se eligen unicamente en
   `infraestructura/contenedor.py`. Ningun caso de uso instancia un adaptador.
4. Toda logica nueva de decision va en un servicio de dominio con su prueba.

## Dos canales: posicion lateral y gesto vertical

Los atajos de brazos se procesan antes de estos canales, en `ControlarJuego`,
mediante el servicio puro `GestosEspeciales`. No usan la linea base: comparan
munecas y hombros, normalizando por el ancho de hombros. Ambas manos arriba
solicitan recalibrar; se espera a brazos bajos y un tiempo de preparacion antes
de reiniciar el procesador. Manos juntas frente al pecho producen `Accion.ESPACIO`
una sola vez hasta volver a reposo visible. Mientras un atajo bloquea, no se
procesan gestos normales ni se captura la referencia. La configuracion vive en
`gestos_especiales`; espacio siempre usa un pulso, incluso en modo sostenido.

El lateral y el vertical no se tratan igual, porque los juegos de carriles no
responden a gestos sino a posiciones. `InterpreteGestos` produce dos cosas por
persona:

- `interpretar_zona()` -> `ZonaLateral` (IZQUIERDA / CENTRO / DERECHA): donde
  esta el jugador ahora, con histeresis para no oscilar en el borde.
- `interpretar_vertical()` -> `Accion` (SALTAR / AGACHARSE / NINGUNA): gestos
  puntuales.

El consenso decide ambos por separado, asi que saltar no borra el carril en el
que estas. Despues, `SeguidorCarriles` compara la zona del jugador con el carril
donde cree que esta el personaje y emite **un paso cada vez** hasta igualarlos:
sin ese estado, volver al centro no generaria ninguna tecla y el personaje se
quedaria en el carril al que lo mandaste.

Cada canal tiene **su propio estabilizador**. Compartiendo uno, la pausa entre
acciones distintas hacia que un cambio de carril se tragara el salto que venia
justo detras: un jugador que se aparta y salta perdia el salto. Como los canales
son independientes, un fotograma puede emitir dos acciones (gesto + paso), y
`ProcesarFotograma` devuelve una lista en `ResultadoFotograma.acciones`.

Mientras hay un gesto vertical en curso, el canal lateral se detiene: saltando o
agachado el torso cambia de forma y la lectura lateral no es fiable, y nadie
cambia de carril en mitad de un salto. El paso no se pierde, entra al terminar.

El carril solo avanza cuando la tecla se emite de verdad (`confirmar()`), de
modo que un paso filtrado por el estabilizador se reintenta en el fotograma
siguiente en vez de perderse. Si el personaje se desincroniza (un choque, una
tecla que el juego ignoro), `F9` recalibra y lo da por centrado.

`modo_lateral: gestos` en el YAML vuelve al comportamiento sin estado, para
juegos que no tengan carriles.

## Como se interpreta el movimiento

`CalibradorPersonas` promedia `calibracion.muestras_arranque` lecturas consecutivas
estables para fijar la postura de referencia de cada jugador y **la congela**.
Si la posicion, escala o inclinacion se aleja mas de `tolerancia_movimiento`
del inicio del tramo, vuelve a empezar; tambien reinicia si pierde confianza
antes de completar la captura. El panel muestra el porcentaje de progreso:
todo se mide contra esa postura inicial. Mientras se fija no se emite senal, de
modo que colocarse delante de la camara no dispara nada.

Que la referencia sea fija es deliberado. Una referencia adaptativa parece mas
comoda, pero al quedarse agachado un rato la arrastra hacia abajo, y entonces
volver a la postura normal se lee como un salto. `calibracion.modo: adaptativa`
recupera el comportamiento anterior (la referencia sigue al jugador solo dentro
de `umbrales.zona_reposo`); `F9` vuelve a capturarla en cualquier momento.

Todas las magnitudes se dividen por la altura del torso, asi que los umbrales
son independientes de la distancia a la camara y de la estatura:

| Senal                | Significado                          | Accion      |
|----------------------|--------------------------------------|-------------|
| `desplazamiento_x`   | el mayor entre inclinar el torso y desplazar el cuerpo | izquierda / derecha |
| `desplazamiento_y`   | hombros por encima de su linea base  | saltar      |
| `desplazamiento_y` negativo | hombros por debajo de su linea base | agacharse |

`desplazamiento_x` combina dos medidas porque el desplazamiento del centro del
cuerpo, por si solo, casi nunca alcanza el umbral: al inclinarse las caderas
apenas se mueven y el centro recorre la mitad que los hombros. Por eso
`inclinacion_de()` mide la desviacion del torso respecto a la vertical y se toma
el mayor de los dos en valor absoluto (no la suma: dar un paso lateral tambien
inclina un poco el torso). Ambos componentes quedan en la senal
(`componente_posicion`, `componente_inclinacion`) y se muestran en el panel de
diagnostico.

Los dos gestos verticales son la misma medida con signos opuestos: cuanto sube
o baja la referencia.

La referencia es el **centro de los hombros**, en ambos ejes. Recorre mas
distancia al agacharse que el centro del cuerpo y, sobre todo, sigue visible
cuando el jugador se acerca a la camara y las caderas salen del encuadre. En ese
caso el detector inventa las caderas con confianza minima, asi que:

- la escala pasa de `altura_torso` a `ancho_hombros * FACTOR_ANCHO_HOMBROS`
  (`Pose.escala_referencia`), que sigue siendo estable;
- la inclinacion y la compresion de torso se dan por cero, porque no hay nada
  fiable que medir;
- la confianza de la lectura es la de los hombros y no la del torso completo.

La escala se fija al calibrar (`LineaBase.escala`) para que la senal no de
saltos si el detector cambia de criterio a mitad de sesion.

`compresion_torso` se sigue calculando pero no interviene en ninguna decision:
queda como dato en el panel de diagnostico. Medir la compresion era poco fiable
porque al agacharse flexionando las rodillas el torso no se acorta.

El `EstabilizadorAcciones` aplica ademas una pausa entre acciones **distintas**
(`enfriamiento_entre_acciones`): al caer de un salto el cuerpo queda por debajo
de su linea base y se leeria como agacharse.

Saltar y agacharse estan declarados como **opuestos** (`opuestas` en el
estabilizador vertical), asi que no se puede pasar de uno al otro sin volver a
la postura neutra: incorporarse tras estar agachado sube el cuerpo y se leeria
como un salto. Ademas el enfriamiento entre acciones cuenta desde que el gesto
**se suelta**, no desde que se emitio, para que estar agachado un rato no
consuma esa pausa de seguridad.

El canal lateral, en cambio, usa `repetir_sostenida=True`: cruzar dos carriles
son dos pulsaciones iguales seguidas sin que la zona del jugador cambie, asi que
un paso que sigue pendiente se vuelve a emitir pasado su enfriamiento. Un gesto
vertical sostenido no se repite nunca, o mantenerse agachado seria una rafaga.

Y agacharse lleva un **retardo de confirmacion** (`retardo_agacharse`, 0.25 s):
antes de saltar uno flexiona las piernas para tomar impulso, y ese descenso es
indistinguible de agacharse mirando solo la posicion. Lo que los separa es la
duracion, asi que agacharse solo se emite si el descenso se sostiene. Saltar no
lleva retardo: dura poco y esperar seria perderlo. Y `fotogramas_confirmacion` es 1
por defecto porque con pocos FPS un salto dura dos o tres fotogramas.

`umbrales.zona_reposo` (30% del umbral) delimita que se considera postura
neutra; en modo adaptativo es ademas la unica franja en la que la referencia se
mueve, para que un gesto lento no sea absorbido por ella.

Los gestos verticales tienen prioridad sobre los laterales. La histeresis
(`umbrales.histeresis`) exige cruzar el umbral completo para activar una accion
y bajar del umbral reducido para soltarla, lo que elimina el parpadeo.

## Latencia

Es el criterio que manda en las decisiones de infraestructura. De mayor a menor
impacto:

1. **Fotogramas encolados.** `CamaraOpenCV` lee en un hilo y descarta lo que no
   se consume. Leyendo en el bucle principal, cuando el detector va mas lento
   que la camara los fotogramas se acumulan y cada analisis es mas viejo que el
   anterior: la latencia crece sin techo. Es el fallo mas facil de introducir
   aqui y el mas dificil de diagnosticar.
2. **Tiempo del modelo.** `modelo.tamano_entrada` es el parametro que mas pesa;
   `--rapido` lo baja a 416 junto con la resolucion de captura, y quita la
   ventana.
3. **Bloqueos en el bucle.** El pulso de teclado programa la subida de la tecla
   en vez de dormir; ese `sleep` se sumaba integro a cada accion.
4. **Filtros del dominio.** Solo `retardo_agacharse` anade latencia deliberada,
   y unicamente a ese gesto. Los enfriamientos no retrasan el primer disparo.

`EstadoSesion.ms_proceso` mide el ciclo completo (detector + decision) y se
muestra en el panel junto al FPS.

## Configuracion

`config/config.yaml` mapea uno a uno las dataclasses de
`aplicacion/dto.py` y `dominio/valores.py`. Claves desconocidas provocan un
error explicito en lugar de ignorarse en silencio. Los argumentos de consola
tienen prioridad sobre el archivo.

Para calibrar los umbrales, ejecuta `herramientas/probar_camara.py`: las
barras de cada jugador muestran cuanto falta para que el gesto se dispare, y el
panel derecho indica la estrategia de consenso y la accion que se enviaria.

Ajustes frecuentes: sube `umbrales.*` si el sistema reacciona de mas, baja
`estabilidad.enfriamiento_segundos` si los gestos se sienten lentos, y usa
`teclado.modo: sostenido` solo para juegos que requieran mantener la tecla.

## Convenciones

- Python >= 3.10, `from __future__ import annotations` en todos los modulos.
- Nombres de clases, funciones y variables en espanol, sin tildes en los
  identificadores (si en los comentarios y docstrings).
- Dataclasses inmutables (`frozen=True`) para valores; mutables solo donde hay
  estado real, como el calibrador o el estabilizador.
- Los comentarios explican el *porque*, no el *que*.
- `ruff` con linea de 100 caracteres.

## Al modificar

- Cambios en la logica de gestos o consenso: agrega o ajusta pruebas en
  `tests/test_interprete.py`, `test_consenso.py` o `test_procesar_fotograma.py`.
- Nuevo tipo de entrada (mando, raton, otro juego): implementa
  `ControladorEntrada` en `infraestructura/` y registralo en el contenedor.
- Otro modelo de pose: implementa `DetectorPose` devolviendo el esqueleto
  COCO-17; nada mas cambia.
