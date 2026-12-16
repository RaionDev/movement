# Movement

Juega Subway Surfers moviendo el cuerpo en lugar de teclear. La camara detecta
de 1 a 3 personas con YOLO-pose y traduce sus movimientos en flechas del
teclado.

## Instalacion

### Menú inicial (elegir modo, cámara y opciones)

```bash
python iniciar.py                     # abre el selector gráfico (detecta cámaras)
python iniciar.py --consola           # selector interactivo en consola
```

### Videojuego propio: Carrera Movement

```bash
python carrera.py                     # modo 3D en navegador (WebGL2): flechas, WASD e IJKL
python carrera.py --2d                # ventana clásica 2D en Tkinter
python carrera.py --camara            # cada persona frente a la cámara es un corredor
python carrera.py --camara 1          # otra cámara
python carrera.py --jugadores 2 --camara
python carrera.py --camara --dispositivo cuda
python carrera.py --video muestras/tres.mp4   # un video en bucle en lugar de la cámara
```

Runner local de **1 a 3 corredores simultáneos**, cada uno en su pista y con
tres carriles. Supera obstáculos para sumar 10 puntos; cada choque resta 20. La
partida dura 60 segundos y nadie queda eliminado. Hay tres clases de obstáculo,
cada una con varios dibujos según el ambiente (barril, seta, cajas, fardo,
roca...; tronco, cerca, barrera, muro...; tubería, rama, banderines,
farolillos, arco de piedra...):

- **Bajos y en un solo carril**: se esquivan cambiando de carril.
- **Bajos y a lo ancho** de los tres carriles: hay que saltarlos.
- **Una viga en alto** a lo ancho: hay que agacharse.

Los dibujos de cada clase salen por turnos, así que no se repite el mismo dos
veces seguidas; el cartel ESQUIVA / SALTA / AGÁCHATE confirma qué pide cada uno.
Por los lados del camino asoman animales (conejos, ciervos, ovejas, vacas,
zorros) que nunca pisan el sendero: son paisaje, no obstáculos. Cada gesto vertical dura 0,8 s; agacharse se mantiene mientras sigas
abajo (o mantengas pulsada la tecla), y saltar interrumpe un agacharse en curso.

El recorrido pasa por tres ambientes: **bosque → campo → atardecer**. El cielo,
la luz y el suelo cambian gradualmente, y los árboles toman el aspecto del
ambiente en el que asoman por el horizonte: al entrar al campo, los abetos
cercanos siguen pasando mientras a lo lejos aparecen árboles redondos. Los
choques sacuden la pista y muestran estrellas; cada obstáculo superado o fallado
muestra +10 o −20.

Cada tramo tiene su lugar: un **puente sobre un arroyo** en el bosque, un
**molino** al llegar al campo y una **avenida de farolillos** al atardecer. En
los últimos segundos se acerca el **arco de meta** con banderines; los
corredores lo cruzan, frenan, se giran y celebran antes de que salga el podio.
Cada personaje celebra a su manera: el perro da vueltas persiguiéndose la cola,
el búho abre las alas y flota, el robot baila, el ninja salta girando, el oso y
el elefante se mecen con los brazos en alto, y el gato y el ratón saludan. El
ganador celebra con más energía y con confeti.

Los obstáculos tienen pequeñas animaciones: los banderines ondean, los
farolillos y los carteles se balancean, las hojas se mecen y la hierba se mueve
al pie de las rocas. Solo se mueven los adornos: postes, vigas y bultos se
quedan quietos, así que la forma que indica el gesto no cambia.

Durante la carrera, la pista de quien va primero muestra la insignia **★ 1º**, o
**★ 1º EMPATE** si comparte el primer puesto, y cuando cambia el líder aparece
«¡Ahora lidera Ana!». Las **rachas** se notan en el corredor: con 3 aciertos
seguidos le brillan las pisadas, con 5 deja una estela de su color y cada 10
hay una pequeña fiesta de confeti.

#### Con la cámara

Cada persona controla **su propio** corredor; no hay consenso entre jugadores
como en `jugar.py`. La miniatura de la cámara en la cabecera muestra a cada
jugador con el color de su pista y su número (J1, J2, J3); quien sobre sale en
gris y no juega.

1. Antes de cada tanda la pantalla dice quién es J1, J2 y J3 y dónde se pone
   cada uno: **colocaos de izquierda a derecha**, porque la persona de la
   izquierda corre en la pista de la izquierda. Cuando estéis en vuestro sitio,
   pulsad **Empezar** (o `Enter`). Después hay cinco segundos de presentación.
2. En los últimos 2,5 s, **quedaos quietos** en postura normal: se captura la
   postura de referencia de cada uno. Cada pista indica *te veo*, *calibrando*,
   *lista* o *no te veo*.
3. Inclínate o da un paso al lado para cambiar de carril, sube los hombros para
   saltar y agáchate para pasar bajo las vigas.

La pista se asigna al aparecer cada persona y se mantiene aunque se mueva, de
modo que dos jugadores que se acercan al esquivar no se intercambian el
personaje. `F9` recalibra a todos sin cambiar las pistas. El teclado sigue
funcionando junto a la cámara. Con cámara, perder el foco de la ventana no pausa
la partida (nadie está junto al teclado para reanudarla).

Hace falta que quepan tres personas de pie en el encuadre: con tres jugadores la
cámara debe estar lejos, y cuanto más lejos, peor detecta el modelo los gestos.
Si el detector va lento en CPU, `--dispositivo cuda` o un `modelo.tamano_entrada`
menor en `config/config.yaml` ayudan. El resto de ajustes de la cámara y de los
gestos se leen de ese mismo archivo.

#### Con el teclado

| Jugador | Izquierda / derecha | Saltar | Agacharse |
|---------|---------------------|--------|-----------|
| Puesto 1 de la tanda | Flechas izquierda / derecha | Arriba | Abajo |
| Puesto 2 de la tanda | A / D | W | S |
| Puesto 3 de la tanda | J / L | I | K |

Si el teclado físico no registra varias teclas simultáneas, prueba con menos
jugadores.

#### Torneo

En el menú, escribe cuántas personas participan (sin límite) y pulsa
**Aplicar**; elige cuántas corren por carrera (1 a 3). Escribe nombres
diferentes (hasta 18 caracteres), elige sus personajes y pulsa **Comenzar
torneo**. Hay 18: perro, gato, ratón, persona, león, elefante, oso, búho,
guerrero, ninja, robot, pingüino, rana, zorro, panda, conejo, dinosaurio y
Dash (que celebra suspendida en el aire, zumbando de un lado a otro). Cada
uno es de un solo jugador: en la galería, los que ya tiene otro salen apagados
con su nombre y no se pueden elegir hasta que los suelte. Solo si hay más
inscritos que personajes se permite repetir. El guerrero lleva un aura de energía que crece al
saltar.

Es un torneo **por eliminatorias**: los grupos se sortean, y **el mejor de cada
carrera pasa a la siguiente ronda** hasta que queda un campeón. Las tandas se
reparten lo más parejas posible: con siete inscritos y tres por carrera corren
grupos de 3, 2 y 2, y los tres ganadores disputan la final. Si empatan a puntos,
pasa quien lleve **la mejor racha** al terminar; es el mismo criterio que usa la
insignia de líder durante la carrera, que en ese caso dice **★ 1º POR RACHA**.

- Antes de cada tanda aparece quién es **J1, J2 y J3** con sus teclas (o, con
  cámara, dónde ponerse). La carrera no arranca hasta pulsar **Empezar** o
  `Enter`.
- Al terminar cada tanda se ve su resultado y quién pasa de ronda.
- Al final aparece el **podio** con el primero, el segundo y el tercero
  celebrando, y debajo el resto de la clasificación. Si la final es de dos, el
  tercer puesto es para el mejor de los eliminados en la ronda anterior.
- **Repetir carrera** (`V` o el botón): vuelve a correr la misma tanda, con los
  mismos jugadores, como si no se hubiera corrido. Sirve en la pausa, a mitad
  de carrera, al ver el resultado y en el podio (repite la final).
- Con **1 por carrera** no hay a quién ganar: cada uno corre solo y se clasifica
  por puntos (contrarreloj).

**Cada corredor tiene su propio recorrido.** Todos se encuentran obstáculos en
los mismos momentos y la misma cantidad de cada tipo (esquivar, saltar y
agacharse), pero cada uno en otro orden y en otros carriles, al azar: nadie lo
tiene más fácil y no sirve copiar al vecino.

**Monedas.** Entre obstáculo y obstáculo aparecen monedas doradas en un carril
al azar. Si estás en ese carril cuando pasa (aunque saltes o te agaches), la
recoges: **+5 puntos**. Llegan a la vez para todos, cada uno en su carril, y el
marcador de cada pista cuenta las monedas recogidas. No cuentan para la racha.

Los obstáculos de esquivar son altos (por encima de la cintura) para que no
parezca que se pueden saltar: solo se evitan cambiando de carril.

`P` pausa o continúa, `V` repite la carrera, `R` vuelve al menú, `F9` recalibra la cámara y `Esc`
cierra.

#### Detalles técnicos

Gráficos de Tkinter. El paisaje (cielo, montañas, hierba y sendero) se pinta
con Pillow en un hilo aparte y se muestra como una imagen por pista; los
árboles son sprites. Tk repinta todo el lienzo en cada fotograma, y así se
repinta un 38 % más rápido que con el paisaje dibujado figura a figura. Con
cámara, el modelo analiza en su propio hilo para que la carrera no vaya a
saltos al ritmo del detector.

Al cerrar se guarda `rendimiento_carrera.log` en la raíz del proyecto: registra
pausas de al menos 100 ms con el tiempo restante, el intervalo entre fotogramas
y el coste de dibujo (incluido el repintado), además de pérdidas de foco. Las
texturas de partículas son de Kenney (CC0); créditos y licencia en
`src/movement/presentacion/recursos/`. No necesita internet durante la partida.

`jugar.py` conserva el modo original de control colectivo para juegos externos:
allí los dos o tres participantes deciden juntos las flechas de un único
personaje.

### Entorno de Movement

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Los pesos `yolo11n-pose.pt` se descargan solos la primera vez que ejecutas el
programa.

## Probar primero sin controlar el juego

```bash
python herramientas/probar_camara.py
```

Abre una ventana con lo que ve la camara, el esqueleto de cada persona, barras
que indican cuanto falta para disparar cada gesto y, a la derecha, la accion que
se ejecutaria y como se decidio. No envia ninguna tecla. Cada vez que se emite
una accion tambien se imprime en la consola:

```
[  3.42s] 2 persona(s) -> DERECHA  <- promedio: derecha
```

Si sospechas de la camara, comprueba solo el video (sin cargar el modelo):

```bash
python herramientas/probar_camara.py --solo-camara
```

## Uso

```bash
python jugar.py
```

Ponte frente a la camara en postura relajada y **quedate quieto** hasta completar
la calibracion: se necesitan 12 lecturas consecutivas estables y fiables.
La ventana muestra "CALIBRANDO" y el porcentaje de progreso. Si te mueves,
el progreso vuelve al inicio para no mezclar posturas distintas. Todo se mide
contra esa referencia. Si cambias de sitio o
de silla, pulsa `F9` para volver a capturarla.

Despues:

| Gesto                         | Accion     | Tecla |
|-------------------------------|------------|-------|
| Inclinar el torso a un lado, o dar un paso lateral | cambiar de carril | flechas laterales |
| Saltar o estirarte hacia arriba         | saltar    | flecha arriba |
| Agacharte (flexionar rodillas, encorvarte)     | agacharse | flecha abajo |
| Juntar las manos frente al pecho durante 0.25 s | accion especial | espacio |
| Mantener ambas manos sobre la cabeza durante 1.2 s | recalibrar | sin tecla |

### Recalibrar sin acercarte al teclado

1. Colocate donde quieres jugar, con el personaje en el carril central.
2. Levanta **las dos manos por encima de la cabeza** y mantenlas 1.2 segundos.
   La ventana muestra el progreso de `RECALIBRAR`.
3. Cuando aparezca **Baja los brazos**, bajalos y separa las manos. Quedate en
   tu postura normal: espera un segundo y despues captura la referencia estable.

El gesto funciona aunque la referencia anterior ya no coincida con tu posicion.
Mientras haces el atajo se suspenden las flechas; no pausa el juego.
Igual que `F9`, da por centrado al personaje.

### Pulsar espacio con las manos

Junta las manos **frente al pecho, por debajo de los hombros**, durante 0.25 s.
No hace falta dar una palmada: mantenlas cerca y visibles para la camara.
Se envia una sola pulsacion. Para repetir, separa y baja las manos durante
0.3 segundos antes de volver a juntarlas. Espacio tambien funciona antes de
terminar la calibracion, pero respeta `F10`, `--sin-teclado` y la cuenta atras.

Ambos gestos necesitan ver los hombros y las dos munecas. En grupo, se elige
como operador a la persona con la caja de deteccion mas grande y se mantiene
su identidad durante el gesto; estos atajos no se deciden por votacion.
Los tiempos y la confianza se ajustan en `gestos_especiales` del YAML.
Pon `gestos_especiales.activo: false` para desactivarlos.

Durante la ejecucion los atajos son **globales**, asi que funcionan aunque el
foco lo tenga el juego: `F8` salir, `F9` recalibrar, `F10` activar o desactivar
el envio de teclas. (`q`, `r` y `t` solo responden si haces clic en la ventana,
cosa que le quita el foco al juego.)

## Probarlo con un juego

Subway Surfers en PC se juega desde el navegador (por ejemplo en Poki) o desde
un emulador Android como BlueStacks o LDPlayer. En ambos casos los controles
son las flechas del teclado, que es lo que Movement envia.

Ve en orden; cada paso descarta una causa de fallo:

1. **Verifica que las teclas llegan**, sin camara de por medio. Abre el juego,
   ejecuta el comando, y haz clic en la ventana del juego durante la cuenta
   atras:

   ```bash
   python herramientas/probar_teclado.py
   ```

   El personaje deberia moverse a izquierda, derecha, saltar y agacharse. Si no
   pasa nada, el problema es de foco o de permisos (ver mas abajo), no de pose.

2. **Verifica que la camara te detecta** y que los gestos se disparan:

   ```bash
   python herramientas/probar_camara.py
   ```

3. **Juega**. Ojo: los pasos 1 y 2 son diagnosticos y `probar_camara.py` nunca
   envia teclas. Para controlar el juego de verdad hay que lanzar el programa.
   Mientras corre la cuenta atras de 5 segundos, haz clic en la ventana del
   juego:

   ```bash
   python jugar.py          # o `python -m movement` si hiciste `pip install -e .`
   ```

   Durante esa cuenta atras el sistema ya te esta calibrando, pero todavia no
   envia teclas. Ajusta la espera con `--retraso-inicio 10` si la necesitas mas
   larga.

### Problemas habituales

- **`probar_teclado.py` funciona pero con la camara no.** Es el caso mas
  frecuente y casi siempre es el foco: la ventana de vista previa se lo quita al
  juego y las flechas acaban en ella. Confirmalo ejecutando sin ventana:

  ```bash
  python jugar.py --sin-ventana
  ```

  La ventana ya se marca como "no activable" en Windows para que no pueda robar
  el foco, y el panel muestra en verde que ventana lo tiene; si aparece en rojo
  "Foco: ESTA ventana", el juego no esta recibiendo nada: haz clic en el.

- **La ventana detecta el gesto pero el juego no se mueve.** Mira el panel: si
  la accion aparece pero nunca con `[ENVIADA]`, es el filtro temporal. Con pocos
  FPS hacen falta mas fotogramas de los que llegan: baja
  `estabilidad.fotogramas_confirmacion` a 1 y `enfriamiento_segundos` a 0.2.

- **Ni siquiera detecta el gesto.** Ejecuta `herramientas/probar_camara.py` y
  mira las barras: si no llegan al final, baja los `umbrales.*`. Asegurate de
  salir en cuadro de cabeza a cadera y de no estar a contraluz.

- **Saltar o agacharse no entran.** Ambos gestos son la misma medida con signo
  contrario: cuanto suben o bajan tus hombros respecto a tu postura neutra. Mira
  `altura=` en la tarjeta del jugador; tiene que pasar de +0.18 para saltar o de
  -0.22 para agacharse.

- **El gesto se mide pero la accion sale `ninguna`.** Mira `conf=` en la
  tarjeta: si aparece en rojo con "confianza baja", el detector no ve bien tus
  hombros y la lectura se descarta. Alejate un poco de la camara hasta salir de
  cintura para arriba, mejora la luz, o baja `umbrales.confianza_minima` a 0.3.

- **Parece que una flecha se queda pulsada.** El pulso se suelta siempre,
  incluso si algo falla a mitad, y al salir o al pulsar `F10` se liberan todas
  las teclas. Si el personaje aun se va de lado solo, sube
  `teclado.duracion_pulso` a 0.08: algunos emuladores ignoran pulsos muy cortos
  y el juego se queda con la tecla a medias.

- **Solo agacharse responde con retraso.** Es a proposito: agacharse
  solo cuenta si te mantienes abajo `estabilidad.retardo_agacharse` segundos
  (0.25 por defecto). Sin eso, la flexion que haces para tomar impulso antes de
  saltar se enviaria como un agacharse. Bajalo a 0.15 si lo notas lento, o
  subelo si aun se cuela algun agacharse antes de tus saltos.

- **Los gestos rapidos se pierden.** Con pocos FPS un salto dura dos o tres
  fotogramas. `estabilidad.fotogramas_confirmacion` ya viene en 1 por eso; si lo
  subes a 2 ganas precision pero pierdes saltos.

- **Tras moverte mucho, volver a tu sitio parece un salto.** Eso pasaba cuando
  la referencia seguia al jugador. Ahora es fija: se captura al arrancar y no se
  mueve. Si se te descoloca (cambiaste de silla, te alejaste), pulsa `F9`
  estando en tu postura normal.

- **Al caer de un salto se agacha solo, o al levantarte del agachado salta.**
  Son el mismo rebote. El sistema ya obliga a pasar por la postura neutra entre
  un gesto y el contrario; si aun se cuela alguno, sube
  `estabilidad.enfriamiento_entre_acciones` a 0.3. Incorporate con calma en
  lugar de darte impulso.

- **No detecta izquierda y derecha, pero si saltar y agacharse.** El lateral
  mide dos cosas: cuanto inclinas el torso y cuanto desplazas el cuerpo. La
  tarjeta del jugador muestra ambas por separado (`paso=` e `inclinacion=`).
  Inclinar el torso marcadamente hacia un lado, como si esquivaras, suele ser
  mas fiable que desplazarse. Si aun asi no llega, baja `umbrales.lateral` a
  0.15.
- **Funciona en el navegador pero no en el emulador.** BlueStacks y similares
  suelen correr como administrador; Windows no deja que un proceso normal envie
  teclas a uno elevado. Abre la terminal como administrador.
- **Reacciona de mas o se dispara solo.** Sube `umbrales.lateral`, `salto` y
  `agacharse` en `config/config.yaml`, o `estabilidad.fotogramas_confirmacion`
  a 3.
- **Va lento o responde con retraso.** Mira el panel: junto al FPS aparecen los
  milisegundos que cuesta cada fotograma, que es lo que de verdad marca la
  latencia. Por encima de ~100 ms se nota al jugar. Para bajarlo:

  ```bash
  python jugar.py --rapido
  ```

  Ese preset usa 640x480, `tamano_entrada: 416` y quita la ventana (dibujarla
  cuesta varios milisegundos por fotograma). Con GPU, `--dispositivo cuda` es la
  mejora mas grande con diferencia. Tambien puedes bajar `modelo.tamano_entrada`
  a mano: es el ajuste que mas influye, a costa de detectar peor de lejos.

  Dos fuentes de retraso ya estan resueltas en el codigo: la camara se lee en un
  hilo que descarta los fotogramas atrasados (si no, la latencia crece sin
  parar) y las teclas se sueltan sin bloquear el bucle.
- **Otras teclas.** Si el juego no usa flechas, cambia `teclado.teclas` en el
  YAML (por ejemplo `a`, `d`, `w`, `s`).
- **Salir rapido.** `q` en la ventana, o `Ctrl+C` en la consola: al terminar se
  sueltan todas las teclas.

### Ajustar la calibracion

En `config/config.yaml`, `calibracion.tolerancia_movimiento: 0.08` permite una
variacion de hasta el 8% de la escala corporal respecto al inicio de la captura
de referencia. Si el porcentaje se reinicia aun estando quieto, comprueba la
luz y que los hombros se vean bien; puedes subirlo a 0.10 para tolerar mas ruido.
Bajarlo exige mayor estabilidad. `muestras_arranque` controla cuantas lecturas
se necesitan; su duracion depende de los FPS de analisis.

La calibracion captura tu postura neutra; la sensibilidad de los gestos se
ajusta por separado en `umbrales.lateral`, `salto` y `agacharse`, usando las
barras de `herramientas/probar_camara.py`. Haz cada gesto desde reposo y ajusta
un umbral a la vez. `F9` vuelve a capturar la postura.

Los pulsos de teclado ahora se liberan mediante un temporizador independiente:
una inferencia lenta ya no prolonga la tecla hasta el siguiente fotograma.
El tiempo exacto depende de la planificacion de hilos de Windows.

## Carriles

Saltar o agacharte mientras estas en un carril funciona: son canales
independientes, asi que un cambio de carril no se come el salto que viene
detras. Mientras estas en el aire el carril no cambia; si te habias apartado, el
personaje se coloca en cuanto aterrizas.


Subway Surfers tiene tres carriles y el sistema lo sabe: no envia "un gesto a la
derecha", sino que mantiene al personaje **en el mismo carril que tu**. Si te
apartas a la derecha, el personaje se va a la derecha; cuando vuelves al centro,
el sistema envia la flecha izquierda para traerlo de vuelta. Cruzar de un
extremo al otro son dos pulsaciones, igual que jugando a mano.

El panel muestra `tu carril` y `personaje`. Si se desincronizan (un choque, una
tecla que el juego se comio), pulsa `F9`: recalibra y da por centrado al
personaje. Ponte en el carril central antes de hacerlo.

Para un juego sin carriles, pon `modo_lateral: gestos` en `config/config.yaml` y
cada movimiento lateral enviara una pulsacion suelta.

## Varias personas

- **1 jugador**: su movimiento controla el juego.
- **2 jugadores**: se promedian los movimientos. Si uno va a la izquierda y el
  otro a la derecha, se anulan; si ambos se inclinan un poco al mismo lado, la
  suma activa la accion.
- **3 jugadores**: decide la mayoria. Sin mayoria clara, no se envia nada.

## Opciones utiles

```bash
python jugar.py --sin-teclado              # analiza sin controlar el juego
python jugar.py --camara 1                 # otra camara
python jugar.py --video demo.mp4           # usar un video grabado
python jugar.py --dispositivo cuda --pesos yolo11s-pose.pt   # con GPU
python jugar.py --max-personas 2
python jugar.py --retraso-inicio 10        # mas tiempo para enfocar el juego
```

Ajusta la sensibilidad en `config/config.yaml`. Los detalles de arquitectura
estan en [CLAUDE.md](CLAUDE.md).

## Requisitos

- Windows con Python 3.10 o superior (pydirectinput es especifico de Windows).
- Camara web y espacio suficiente para que quepan los jugadores en cuadro.
- El juego debe tener el foco de la ventana para recibir las teclas.


### Jugadores guardados y récords personales

En el menú de `carrera.py`, escribe un nombre nuevo o selecciónalo en la lista de
jugadores guardados. Se recuerda su avatar (si está ocupado, elige otro), su mejor
puntuación, su mayor racha, su máximo de monedas en una carrera y el número de
carreras terminadas. Los nombres identifican a cada persona sin distinguir
mayúsculas ni espacios al principio y al final: usa nombres distintos para personas distintas.

Al terminar se muestra la primera marca, el récord superado o igualado, o cuántos
puntos faltaron para alcanzarlo. Cada intento terminado cuenta, incluso si después
se repite la tanda; repetir solo deshace el resultado del torneo. Abandonar una
carrera a medias no registra un resultado. Teclado, cámara y vídeo tienen marcas
separadas. Las marcas comparan puntuaciones, no garantizan recorridos idénticos
entre torneos.

Los perfiles se guardan automáticamente en `datos/jugadores.json`, relativo a la
raíz del proyecto, independientemente de la carpeta desde la que se ejecute.
Copia este archivo para conservarlos al trasladar el juego. No se sube a Git.
Si no puede leerse, se avisa y no se sobrescribe; si falla el guardado, se avisa y
las marcas permanecen en memoria hasta poder guardar otra vez.


Con cámara, la miniatura muestra una línea del color de cada jugador y `J1:0`,
`J2:0` o `J3:0`: es su centro de hombros al calibrar. El punto blanco muestra
su posición horizontal actual; acercarlo a la línea ayuda a recuperar el centro.
La marca aparece al completar la calibración, permanece si se pierde brevemente
la detección y se vuelve a capturar al recalibrar o iniciar otra tanda.
El panel de cada corredor indica el carril reconocido. El movimiento también
responde a la inclinación del torso, por lo que la guía no representa un umbral
exacto de cambio de carril. En un carril extremo, alejarse más no desplaza más
al avatar: hay que volver hacia el centro para cambiar de carril.


### Protección frente a tirones

La carrera se detiene automáticamente si un fotograma tarda 150 ms o más, o si
la última lectura de cámara activa tiene más de 750 ms desde que comenzó su
análisis. Tras recuperar lecturas recientes y 350 ms de dibujo estable, continúa
sin recuperar el tiempo perdido. El aviso indica «Recuperando fluidez» o
«Esperando cámara»; durante esa espera se descartan gestos pendientes.
El diagnóstico `rendimiento_carrera.log` registra la activación de la protección
al cerrar el juego normalmente. En CPU el detector utiliza como máximo cuatro
hilos y la mitad de los procesadores lógicos disponibles (mínimo uno), dejando
más margen al dibujo. Esto puede reducir los FPS del detector: hay que comprobar
la respuesta con la cámara en el equipo donde se juega.


### Escenarios del torneo

Las primeras rondas y la contrarreloj mantienen el recorrido Bosque → Campo →
Atardecer. Las semifinales recorren Cumbres → Valle alpino → Cima dorada, con
montañas nevadas. La final cambia a Luna → Festival → Gran final, con cielo
nocturno, estrellas y guirnaldas. Si un torneo empieza directamente en semifinal
o final, recibe ese escenario desde la primera tanda. Todas las tandas de una
misma fase comparten ambiente; repetir conserva el escenario. Son cambios
visuales: no alteran puntos, colisiones ni dificultad. Los fondos se generan
por adelantado en el hilo auxiliar y reutilizan los sprites existentes.


Los avatares imitan visualmente los brazos durante las carreras con cámara:
usan hombros, codos y muñecas del detector existente, sin otro modelo. Cada brazo
se mueve por separado y con suavizado. Si la lectura pierde confianza, vuelve
hacia la animación habitual; una imagen atrasada deja de aportar posturas.
El saludo inicial y las celebraciones conservan sus animaciones. Este efecto
no modifica las decisiones de salto, agacharse o cambio de carril.
