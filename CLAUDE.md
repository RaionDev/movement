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

# Videojuego propio: hasta 3 corredores, cada uno con su pista
python carrera.py                           # teclado
python carrera.py --camara                  # una persona por corredor, por camara
python carrera.py --video muestras/tres.mp4 # video en bucle en lugar de la camara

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
`cv2.waitKey` solo entrega teclas a la ventana activa. `AtajosGlobales`
(`presentacion/atajos.py`) es un Presentador, asi que tambien se engancha
cuando no hay ventana (`--rapido`, `--sin-ventana`): ahi es el unico control
que queda.

`F9` no recalibra al instante: abre una cuenta atras
(`teclado.retraso_recalibracion`, 5 s) durante la cual se reinicia la
calibracion en cada fotograma y no se envian teclas. La referencia se captura
con la gente ya colocada y quieta, no con el gesto de pulsar la tecla.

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
      carrera.py      # reglas del runner propio: obstaculos, gestos, puntos
      torneo.py       # eliminatorias: el mejor de cada tanda pasa de ronda
      plazas.py       # que persona de la camara corre en cada pista
  aplicacion/         # orquestacion; depende solo del dominio
    dto.py            # ConfiguracionApp, EstadoSesion
    puertos.py        # Presentador, RepositorioConfiguracion
    casos_uso/
      procesar_fotograma.py  # decision colectiva de un fotograma
      controlar_juego.py     # bucle de sesion y cuentas atras
      procesar_jugadores.py  # un ProcesarFotograma independiente por pista
      seguir_jugadores.py    # camara + modelo en su hilo, buzon para el juego
  infraestructura/    # adaptadores concretos
    camara_opencv.py  detector_yolo.py  teclado.py
    configuracion.py  contenedor.py
    vista_previa.py   # miniatura de la camara con un color por pista
  presentacion/       # ventana_opencv.py, ventana_diagnostico.py,
                      # compuesto.py, consola.py, cli.py
                      # windows_api.py: evita que la vista previa robe el
                      # foco y lee los atajos globales F8/F9/F10
                      # carrera: ventana_carrera.py, escenario_carrera.py,
                      # entorno_natural.py (capa animada), pintor_entorno.py
                      # (paisaje con Pillow), perspectiva.py, personajes_carrera.py,
                      # lienzo_reciclado.py, cli_carrera.py,
                      # obstaculos_carrera.py (dibujos por ambiente)
                      # lugares_carrera.py (puente, molino, farolillos, meta)
jugar.py              # entrada sin instalar el paquete (anade src/ al path)
carrera.py            # entrada del videojuego propio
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

Esa pausa mira el gesto **crudo** del consenso, no solo el ya confirmado por el
estabilizador. Agacharse tarda `retardo_agacharse` en confirmarse, y durante esa
flexion la lectura lateral ya esta degradada: congelando solo con el gesto
confirmado, un jugador que se apartaba a un lado y se agachaba recibia un paso
de vuelta al centro antes incluso de que saliera la tecla de agacharse.

Por el mismo motivo la **zona de cada persona se congela** mientras su gesto
vertical esta activo, en vez de recalcularse: al flexionarse el torso se
endereza y las caderas pueden salir del encuadre, asi que la senal lateral se
derrumba y el jugador perderia su carril a mitad del gesto. Y al soltar el
gesto hay una ventana de `recuperacion_gesto` (0.25 s) en la que el lateral
sigue congelado, porque incorporarse no es instantaneo y el torso pasa un
momento a medio camino.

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

## Videojuego propio (carrera.py)

Son dos modos distintos. En `jugar.py` todos deciden juntos las flechas de un
unico personaje de un juego externo. En `carrera.py` cada persona controla su
propio corredor y no hay consenso: `ProcesarJugadores` tiene un
`ProcesarFotograma` entero por pista, asi que cada jugador conserva todo lo
afinado arriba (calibracion congelada, histeresis, retardo del agacharse,
carril que no se pierde al agacharse).

**Quien es quien.** `AsignadorPlazas` reparte la pista una sola vez, cuando la
persona aparece, por su posicion horizontal (izquierda de la imagen en espejo =
pista izquierda), y despues la sigue por identidad de seguimiento, no por
posicion: esquivar obliga a moverse de lado y dos jugadores que se acercan se
intercambiarian el personaje. Si ByteTrack pierde a alguien y lo recupera con
otro identificador, una persona nueva que aparece donde estaba el dueno ausente
se toma por el mismo y conserva la calibracion. Los identificadores negativos
son anonimos (el detector los usa mientras el rastreador no confirma la pista):
no se recuerdan, solo se reconocen por cercania.

Cada procesador ve a su persona con identificador fijo 0, para que una
renumeracion del rastreador no invalide la calibracion. Si alguien no aparece en
un fotograma, su procesador **no se llama**: con un fotograma vacio olvidaria la
calibracion, y con tres personas en imagen el detector pierde a alguien a menudo.

**Carril absoluto.** La camara no manda pasos sueltos al juego sino el carril
donde esta la persona (`EstadoJugador.carril`), y la ventana mueve al corredor
hasta alli. Asi nunca se desincronizan aunque el juego ignore una orden durante
la presentacion o una pausa. Mientras no hay calibracion el carril es `None`: el
seguidor arranca en el centro y arrastraria al corredor sin motivo.

**Gestos que se sostienen.** `Carrera.sostener()` prolonga el agacharse mientras
el jugador siga abajo (la camara informa del gesto vigente, no solo del
disparo): quien se agacha ante la camara se queda abajo hasta que pasa la
tuberia, y cortarlo a los 0,8 s le haria chocar estando agachado. Repetir el
mismo gesto no lo prolonga (la autorrepeticion del teclado lo alargaria sin
fin), pero cambiar de gesto si: el salto llega justo al incorporarse, cuando el
agacharse aun no ha expirado.

**Hilo de analisis.** `SeguirJugadores` corre camara, modelo y procesadores en
su propio hilo y deja el resultado en un buzon; el juego lo lee en cada
fotograma sin bloquearse. Los gestos se acumulan hasta que el juego los lee.
Camara y modelo se crean dentro del hilo, porque abrirlos tarda segundos, y un
fallo al abrirlos llega a la ventana como `fase="error"` en vez de colgarla. Las
ordenes del juego (`configurar`, `recalibrar`) se aplican en el hilo de
analisis al empezar el siguiente fotograma.

**Torneo por eliminatorias.** `Torneo` reparte cada ronda en tandas lo mas
parejas posible (`repartir`: 7 de 3 en 3 son 3, 2 y 2; una tanda de uno no
enfrenta a nadie) y solo el ganador de cada tanda pasa a la siguiente. La ronda
con una sola tanda es la final. El desempate es por la racha al terminar, igual
que `Carrera.lideres` durante la carrera (a igualdad de puntos todos chocaron
igual, asi que los choques no desempatan), y despues por el orden de la tanda,
nunca al azar. `repetir_ultima` deshace la ultima tanda registrada (guarda una
copia del estado antes de registrarla) para volver a correrla con `V`. Cada
participante necesita un personaje distinto mientras haya personajes para
todos (`validar_personajes`); la galeria apaga los ocupados. `clasificacion` pone a los finalistas por
su puesto y despues a los eliminados de cada ronda, de la mas avanzada a la
primera: asi una final de dos tiene tercer puesto. Con un corredor por tanda es
una contrarreloj de una sola ronda.

**Espera antes de cada tanda.** La ventana muestra quien es J1, J2 y J3 y no
arranca hasta pulsar Empezar o `Enter`. Con camara, `configurar` (que reparte
las pistas) se llama al pulsar Empezar y no al preparar la tanda: mientras la
gente se mueve buscando su sitio, el asignador los repartiria mal.

**Paso maximo por fotograma.** `PASO_MAXIMO` (0,05 s) limita cuanto avanza la
carrera en un fotograma lento: con camara, el modelo acaparaba la CPU y la
ventana daba tirones de 100 ms o mas; con el limite anterior (0,1 s) los
obstaculos aparecian mucho mas cerca de lo que se habia visto y los jugadores
chocaban sin poder reaccionar. Ahora la carrera va un momento mas despacio. En
CPU, `DetectorYoloPose` deja ademas un nucleo libre para la ventana.

**Presentacion.** Con camara dura 5 s: en los primeros 2,5 la calibracion se
reinicia en cada fotograma mientras la gente se coloca, y la referencia se
captura en los ultimos 2,5, con todos quietos. Con camara, perder el foco no
pausa: nadie esta junto al teclado para reanudar.

### Rendimiento del dibujo

Tk repinta el lienzo **entero** en cada fotograma y su coste crece con el numero
de figuras y con el alfa parcial. Las mediciones que guiaron el diseno se
hicieron con A/B en el mismo proceso: entre ejecuciones distintas el ruido es
de unos 5 ms.

- El paisaje se pinta con Pillow (`pintor_entorno.py`) en un hilo aparte y se
  muestra como una imagen opaca por pista: 13 ms de repintado frente a 21 ms del
  paisaje vectorial. Los 25 pasos de mezcla entre ambientes se generan por
  adelantado; durante un redimensionado se muestra un instante el del tamano
  anterior en vez de pintar en el hilo de Tk (unos 130 ms por fondo).
- Los sprites usan transparencia binaria: Tk mezcla el alfa parcial por
  software y 30 arboles con bordes suaves costaban unos 2,5 ms mas por fotograma.
- `LienzoReciclado` identifica cada figura por (grupo, tipo, indice): dibujar
  los arboles ordenados por profundidad hace que el indice i sea siempre el
  i-esimo mas lejano, y el orden sale correcto sin reordenar. Los grupos dibujan
  siempre el mismo numero de figuras (textos vacios si no tocan): si cambia, el
  lienzo reordena todas.
- `_actualizar` llama a `update_idletasks()` tras dibujar para que el repintado
  cuente en la espera hasta el siguiente fotograma. Sin eso cada fotograma
  duraba 16,7 ms mas el repintado y el juego no pasaba de unos 35 fps.

Los arboles toman el aspecto del ambiente en el que **asoman** por el horizonte,
no el del momento, y tardan 10 s en cruzar: al final de la carrera solo pasan
cipreses del atardecer.

**Obstaculos y animales.** El dominio solo distingue `bloque`, `valla` y
`arco`; `obstaculos_carrera.asignar_aspectos` elige el dibujo de cada uno
segun el ambiente en que llega, por turnos para que no salga el mismo dos
veces seguidas. Cada dibujo conserva la silueta de su tipo (bajo y estrecho,
bajo y ancho, viga alta) para que se lea el gesto sin el rotulo. Lo que se
esquiva se dibuja a `ALTURA_BLOQUE` (1,5): con la altura de una valla parecia
saltable. Las vigas
se dibujan a `ALTURA_VIGA` (1,6 veces la altura de un obstaculo bajo), a la
altura de la cabeza: a la del pecho parecian algo que se podia saltar.
`dibujar_obstaculo` recibe el tiempo solo para los adornos: banderines que
ondean, farolillos que se balancean, hojas, el cartel colgante y la hierba al pie
de las rocas. Postes, vigas y bultos no se mueven, porque son lo que el jugador
lee para decidir el gesto; `test_obstaculos_carrera` comprueba que la silueta y
el numero de figuras no cambian con el tiempo. Los animales
del paisaje se colocan siempre con todo el cuerpo fuera del borde del camino
(`_BORDE_SENDERO`) y se ocultan cuando de cerca no caben: uno que pisa el
sendero parece un obstaculo.

**Lugares, meta y llegada.** `lugares_carrera.py` dibuja un puente sobre un
arroyo en el bosque, un molino al entrar al campo, una avenida de farolillos al
atardecer y el arco de meta, cada uno en una fraccion fija de la carrera. Lo que
esta en el camino (puente, meta) se acerca al ritmo de los obstaculos; lo que
esta en la hierba, al de los arboles. Son decorado: no intervienen en las
colisiones. La meta es alta a proposito, para que no se lea como una viga que
esquivar. Al acabar el tiempo el reloj de la carrera se para, pero el paisaje
sigue pasando un momento (`recorrido_frenado`): los corredores cruzan, frenan,
se giran hacia la camara y celebran cada uno a su manera
(`personajes_carrera.CELEBRACIONES` y `pose_celebracion`: el perro da
vueltas tras su cola, el buho flota con las alas abiertas, el robot baila,
el ninja salta girando...), y el podio no sale hasta
`DURACION_LLEGADA`. Los avisos (+10, −20) usan un reloj que no frena; con el del
paisaje el ultimo se quedaba congelado durante la celebracion.

**Lider y rachas.** `Carrera.lideres` dice quien va primero, varios si empatan,
a igualdad de puntos la mejor racha, y nadie hasta resolver el primer obstaculo ni
cuando empatan todos. Cada pista muestra la insignia
«1º», «1º EMPATE» o «1º POR RACHA» (`lider_por_racha`: empata a puntos y va
delante por la racha). `AnunciadorLider` decide cuando avisar «¡Ahora lidera…!»:
solo cuando pasa a ir primero en solitario alguien distinto del ultimo
anunciado. Con un obstaculo cada segundo y medio los empates van y vienen, y
repetir el aviso cada vez que se deshace uno cansaria. La racha vive en
`Corredor.racha` y `nivel_racha` la traduce a recompensas visuales: pisadas que
brillan desde 3, estela desde 5 y confeti cada 10. Los efectos dibujan siempre
las mismas figuras, sin relleno si no tocan, porque la racha cambia a menudo.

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
