# Movement

Juega Subway Surfers moviendo el cuerpo en lugar de teclear. La camara detecta
de 1 a 3 personas con YOLO-pose y traduce sus movimientos en flechas del
teclado.

## Instalacion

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
