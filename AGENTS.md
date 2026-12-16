# AGENTS.md

Guia para trabajar en este repositorio. Todo el codigo, los nombres y la documentacion estan en espanol; mantenlo asi.

Movement detecta de 1 a 3 personas con **YOLO-pose** (Ultralytics + ByteTrack) y traduce su postura a acciones (`izquierda`, `derecha`, `saltar`, `agacharse`, `ninguna`):
- **`jugar.py`**: combina la postura de todos los jugadores (1 persona directa, 2 promedio de senales, 3+ mayoria ponderada) en pulsaciones de teclado para Subway Surfers u otros juegos de flechas.
- **`carrera.py`**: videojuego runner propio (3D WebGL2 por defecto o `--2d` Tkinter) donde cada persona controla su propia pista sin consenso.
- **`iniciar.py`**: menu inicial grafico (o `--consola`) para elegir modo, camara y opciones.

## Comandos

```bash
# Entorno (lo gestiona el usuario, no lo crees tu)
.venv\Scripts\activate
pip install -r requirements-dev.txt

# Diagnostico (no envia teclas)
python herramientas/probar_camara.py
python herramientas/probar_camara.py --solo-camara
python herramientas/probar_teclado.py

# Ejecutar
python jugar.py                             # camara 0 y config/config.yaml
python jugar.py --sin-teclado
python jugar.py --video muestras/demo.mp4
python jugar.py --dispositivo cuda --pesos yolo11s-pose.pt
python iniciar.py                           # menu grafico (--consola para terminal)
python carrera.py                           # modo 3D (--2d, --camara, --video)

# Calidad (no requieren camara, GPU ni pesos; usan poses sinteticas)
python -m pytest -q
python -m ruff check src tests
```

## Arquitectura y reglas inviolables

Arquitectura limpia con dependencias hacia adentro: **`dominio <- aplicacion <- infraestructura / presentacion`**.

```
src/movement/
  dominio/          # reglas puras sin imports de terceros (entidades, valores, puertos, servicios/)
  aplicacion/       # orquestacion; solo importa dominio (dto, puertos, casos_uso/)
  infraestructura/  # camara_opencv, detector_yolo, teclado, configuracion, contenedor, vista_previa, jugadores_json
  presentacion/     # ventanas OpenCV/diagnostico, cli, lanzador, windows_api, atajos, carrera 2D y web3d/
herramientas/       # utilidades solo de diagnostico (probar_camara fuerza teclado.activo=False)
```

Reglas que no se rompen:
1. `dominio/` no importa `cv2`, `ultralytics`, `numpy`, `yaml` ni capas externas; usa puertos.
2. `aplicacion/` importa solo `dominio/` (nunca al reves).
3. Las implementaciones concretas se eligen unicamente en `infraestructura/contenedor.py`; ningun caso de uso instancia adaptadores.
4. Toda logica nueva de decision va en un servicio de `dominio/` con su prueba en `tests/`.

## Convenciones y al modificar

- Python >= 3.10 y `from __future__ import annotations` en todos los modulos.
- Identificadores en espanol sin tildes (si en comentarios y docstrings).
- Dataclasses inmutables (`frozen=True`) para valores; mutables solo donde hay estado real (calibrador, estabilizador).
- Comentarios explican el *porque*, no el *que*. Formato `ruff` con linea de 100 caracteres.
- Cambios en gestos o consenso -> actualiza pruebas en `tests/test_interprete.py`, `test_consenso.py` o `test_procesar_fotograma.py`.
- Nueva entrada o detector -> implementa `ControladorEntrada` o `DetectorPose` en `infraestructura/` y registralo en `contenedor.py`.

## Documentacion detallada (leer solo segun la tarea)

| Tema | Archivo | Cuando leerlo |
|---|---|---|
| Gestos, calibracion y consenso | [docs/gestos-y-calibracion.md](docs/gestos-y-calibracion.md) | Al tocar `InterpreteGestos`, `CalibradorPersonas`, `SeguidorCarriles`, `EstabilizadorAcciones`, `Consenso` o `GestosEspeciales`. |
| Infraestructura, latencia y config | [docs/infraestructura-y-latencia.md](docs/infraestructura-y-latencia.md) | Al tocar camara, YOLO, teclado, atajos globales (`F8`/`F9`/`F10`), cuentas atras, `config/config.yaml` o `herramientas/`. |
| Videojuego propio (`carrera.py`) | [docs/carrera.md](docs/carrera.md) | Al tocar `carrera.py`, `AsignadorPlazas`, `SeguirJugadores`, `Torneo`, recorridos/monedas, render 2D o visor 3D. |
