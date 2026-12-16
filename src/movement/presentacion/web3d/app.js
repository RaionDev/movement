/* Cliente WebGL2 de Carrera Movement 3D: conecta por SSE y POST /comando. */
(() => {
  "use strict";

  const TECLAS_JUGADOR = [
    { ArrowLeft: "izquierda", ArrowRight: "derecha", ArrowUp: "saltar", ArrowDown: "agacharse" },
    { a: "izquierda", d: "derecha", w: "saltar", s: "agacharse" },
    { j: "izquierda", l: "derecha", i: "saltar", k: "agacharse" },
  ];

  const ESTADO_CAMARA_TXT = {
    cargando: ["Cámara: preparando…", "#9fb0c6"],
    error: ["Cámara no disponible · usa el teclado", "#ff9b8a"],
    ausente: ["Cámara: no te veo", "#ff9b8a"],
    visto: ["Cámara: te veo", "#9fd0ff"],
    calibrando: ["Cámara: quieto, calibrando…", "#ffd36b"],
    lista: ["Cámara: lista", "#9dff9a"],
  };

  const SITIOS = {
    1: ["en el centro"],
    2: ["a la izquierda", "a la derecha"],
    3: ["a la izquierda", "en el centro", "a la derecha"],
  };

  const $ = (id) => document.getElementById(id);

  let motor;
  try {
    motor = new window.Motor3D($("lienzo3d"));
  } catch (err) {
    $("msg-menu").textContent = `${err.message}. Ejecuta python carrera.py --2d como alternativa.`;
    return;
  }

  const retratos = window.Modelos3D.generarRetratos3D();

  // Estado local del menú y de interpolación visual
  let estado = null;
  let ultimoFrameTs = null;
  let inscripciones = {};
  let cantidadInscritos = 3;
  let pagina = 0;
  let filaGaleria = 0;
  let camNumeroVisto = -1;
  const posXVisual = [0, 0, 0];
  const prevStats = [{}, {}, {}];
  const popups = ["", "", ""];
  const popupTimer = [0, 0, 0];
  const teclasAbajo = new Set();
  let cerrando = false;

  function comando(cuerpo) {
    return fetch("/comando", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cuerpo),
    })
      .then((r) => r.json())
      .catch(() => ({ ok: false }));
  }

  // --- Menú de inscripción y galería ---------------------------------------

  function avataresNombres() {
    return (estado && estado.avatares) || [
      "Perro", "Gato", "Ratón", "Persona", "León", "Elefante", "Oso", "Búho",
      "Guerrero", "Ninja", "Robot", "Pingüino", "Rana", "Zorro", "Panda",
      "Conejo", "Dinosaurio", "Dash",
    ];
  }

  function repartirPersonajes(cantidad) {
    const nombres = avataresNombres();
    const usados = new Set();
    for (let i = 0; i < cantidad; i++) {
      if (inscripciones[i]) usados.add(inscripciones[i].avatar);
    }
    for (let i = 0; i < cantidad; i++) {
      if (inscripciones[i]) continue;
      let libre = nombres.findIndex((_, idx) => !usados.has(idx));
      if (libre < 0) libre = i % nombres.length;
      usados.add(libre);
      inscripciones[i] = { nombre: `Jugador ${i + 1}`, avatar: libre };
    }
  }

  function buscarPerfil(nombre) {
    if (!estado || !estado.perfiles) return null;
    const clave = nombre.trim().toLowerCase();
    return (
      estado.perfiles.find((p) => p.nombre.trim().toLowerCase() === clave && p.modalidad === estado.modalidad) ||
      estado.perfiles.find((p) => p.nombre.trim().toLowerCase() === clave) ||
      null
    );
  }

  function textoMarca(nombre) {
    const m = buscarPerfil(nombre);
    const mod = (estado && estado.modalidad) || "teclado";
    if (!m || m.puntos == null) return `Sin carreras · ${mod}`;
    return `Récord ${m.puntos} · ${m.carreras} carreras · Racha ${m.racha} · Monedas ${m.monedas}`;
  }

  function ocupadosExcepto(indice) {
    if (cantidadInscritos > avataresNombres().length) return {};
    const map = {};
    for (let i = 0; i < cantidadInscritos; i++) {
      if (i === indice || !inscripciones[i]) continue;
      map[inscripciones[i].avatar] = inscripciones[i].nombre.trim() || `Jugador ${i + 1}`;
    }
    return map;
  }

  function perfilesUnicos() {
    if (!estado || !estado.perfiles) return [];
    const modActual = estado.modalidad || "teclado";
    const mapa = new Map();
    for (const p of estado.perfiles) {
      const clave = (p.nombre || "").trim().toLowerCase();
      if (!clave) continue;
      const previo = mapa.get(clave);
      if (!previo) {
        mapa.set(clave, p);
      } else if (p.modalidad === modActual && previo.modalidad !== modActual) {
        mapa.set(clave, p);
      } else if ((p.puntos || 0) > (previo.puntos || 0) && previo.modalidad !== modActual) {
        mapa.set(clave, p);
      }
    }
    return [...mapa.values()].sort((a, b) => a.nombre.localeCompare(b.nombre, "es", { sensitivity: "base" }));
  }

  function llenarSelectPerfil(sel, perfiles, nombreActual) {
    const claveActual = (nombreActual || "").trim().toLowerCase();
    sel.innerHTML = "";
    const def = document.createElement("option");
    def.value = "";
    def.textContent = perfiles.length ? "▾ Guardados" : "Sin guardados";
    sel.appendChild(def);
    let elegido = "";
    for (const p of perfiles) {
      const opt = document.createElement("option");
      opt.value = p.nombre;
      opt.textContent = p.puntos != null ? `${p.nombre} (${p.puntos})` : p.nombre;
      sel.appendChild(opt);
      if (p.nombre.trim().toLowerCase() === claveActual) {
        elegido = p.nombre;
      }
    }
    sel.value = elegido;
  }

  function actualizarDatalistPerfiles(perfiles) {
    const datalistId = "perfiles-datalist";
    let dl = $(datalistId);
    if (!dl) {
      dl = document.createElement("datalist");
      dl.id = datalistId;
      document.body.appendChild(dl);
    }
    dl.innerHTML = "";
    for (const p of perfiles) {
      const opt = document.createElement("option");
      opt.value = p.nombre;
      dl.appendChild(opt);
    }
    return datalistId;
  }

  function renderMenu() {
    repartirPersonajes(cantidadInscritos);
    const nombresAv = avataresNombres();
    const inicio = pagina * 4;
    const fin = Math.min(inicio + 4, cantidadInscritos);
    const cont = $("lista-participantes");
    cont.innerHTML = "";

    const perfiles = perfilesUnicos();
    const datalistId = actualizarDatalistPerfiles(perfiles);

    for (let idx = inicio; idx < fin; idx++) {
      const reg = inscripciones[idx];
      const fila = document.createElement("div");
      fila.className = "fila-part";
      fila.dataset.idx = String(idx);

      const num = document.createElement("span");
      num.textContent = `${idx + 1}.`;

      const img = document.createElement("img");
      img.className = "avatar-thumb";
      img.src = retratos[reg.avatar] || "";
      img.title = "Elegir personaje";
      img.onclick = () => abrirGaleria(idx);

      const bloque = document.createElement("div");
      bloque.className = "perfil-inputs";
      const linea = document.createElement("div");
      linea.className = "perfil-linea";

      const inp = document.createElement("input");
      inp.value = reg.nombre;
      inp.maxLength = 18;
      inp.setAttribute("list", datalistId);

      const sel = document.createElement("select");
      sel.className = "sel-perfil";
      sel.title = "Elegir jugador guardado";
      llenarSelectPerfil(sel, perfiles, reg.nombre);

      const marca = document.createElement("span");
      marca.className = "perfil-marca";
      marca.textContent = textoMarca(reg.nombre);

      function aplicarNombre(nombreElegido, actualizarSelect) {
        reg.nombre = nombreElegido;
        marca.textContent = textoMarca(nombreElegido);
        const perfil = buscarPerfil(nombreElegido);
        if (perfil && !(perfil.avatar in ocupadosExcepto(idx))) {
          reg.avatar = perfil.avatar;
          img.src = retratos[reg.avatar] || "";
          btnAv.textContent = `${nombresAv[reg.avatar]} ▾`;
        }
        if (actualizarSelect) {
          const coincide = perfiles.find((p) => p.nombre.trim().toLowerCase() === nombreElegido.trim().toLowerCase());
          sel.value = coincide ? coincide.nombre : "";
        }
      }

      inp.oninput = () => aplicarNombre(inp.value, true);
      sel.onchange = () => {
        if (!sel.value) return;
        inp.value = sel.value;
        aplicarNombre(sel.value, false);
      };

      linea.append(inp, sel);
      bloque.append(linea, marca);

      const btnAv = document.createElement("button");
      btnAv.className = "btn-sec";
      btnAv.textContent = `${nombresAv[reg.avatar]} ▾`;
      btnAv.onclick = () => abrirGaleria(idx);

      fila.append(num, img, bloque, btnAv);
      cont.appendChild(fila);
    }

    const totalPags = Math.max(1, Math.ceil(cantidadInscritos / 4));
    $("lbl-pagina").textContent = `Página ${pagina + 1} de ${totalPags}`;
  }

  function refrescarPerfilesEnMenu() {
    const perfiles = perfilesUnicos();
    actualizarDatalistPerfiles(perfiles);
    const filas = $("lista-participantes").children;
    for (const fila of filas) {
      const idx = Number(fila.dataset.idx);
      const reg = inscripciones[idx];
      if (!reg) continue;
      const sel = fila.querySelector(".sel-perfil");
      const marca = fila.querySelector(".perfil-marca");
      if (sel) llenarSelectPerfil(sel, perfiles, reg.nombre);
      if (marca) marca.textContent = textoMarca(reg.nombre);
    }
  }

  function abrirGaleria(indice) {
    filaGaleria = indice;
    const reg = inscripciones[indice];
    $("galeria-titulo").textContent = `Elige personaje para ${reg.nombre.trim() || `Jugador ${indice + 1}`}`;
    const ocupados = ocupadosExcepto(indice);
    const rej = $("galeria-rejilla");
    rej.innerHTML = "";
    const nombresAv = avataresNombres();
    nombresAv.forEach((nombre, avIdx) => {
      const celda = document.createElement("div");
      const dueno = ocupados[avIdx];
      celda.className = "celda-avatar" + (avIdx === reg.avatar ? " actual" : "") + (dueno ? " ocupado" : "");
      const im = document.createElement("img");
      im.src = retratos[avIdx] || "";
      const lbl = document.createElement("span");
      lbl.textContent = dueno ? `de ${dueno.slice(0, 9)}` : nombre;
      celda.append(im, lbl);
      celda.onclick = () => {
        if (dueno) {
          $("galeria-titulo").textContent = `${nombre} ya es de ${dueno}: elige otro`;
          return;
        }
        reg.avatar = avIdx;
        cerrarGaleria();
        renderMenu();
      };
      rej.appendChild(celda);
    });
    $("galeria-panel").classList.remove("oculto");
  }

  function cerrarGaleria() {
    $("galeria-panel").classList.add("oculto");
  }

  function galeriaAbierta() {
    return !$("galeria-panel").classList.contains("oculto");
  }

  function renderHistorico() {
    const lista = $("historico-lista");
    lista.innerHTML = "";
    const filtro = $("sel-hist-mod").value;
    const crudos = (estado && estado.perfiles) || [];
    const filtrados = crudos
      .filter((p) => filtro === "todas" || p.modalidad === filtro)
      .slice()
      .sort((a, b) => (b.puntos ?? -1) - (a.puntos ?? -1) || b.racha - a.racha || a.nombre.localeCompare(b.nombre, "es"));

    if (!filtrados.length) {
      const vacio = document.createElement("div");
      vacio.className = "mensaje";
      vacio.textContent = "Aún no hay partidas registradas para esta modalidad.";
      lista.appendChild(vacio);
      return;
    }

    for (const p of filtrados) {
      const fila = document.createElement("div");
      fila.className = "fila-historico";

      const im = document.createElement("img");
      im.src = retratos[p.avatar] || "";
      im.alt = p.nombre;

      const info = document.createElement("div");
      info.className = "hist-info";

      const cab = document.createElement("div");
      cab.className = "hist-cab";
      const nom = document.createElement("span");
      nom.textContent = p.nombre;
      const mod = document.createElement("span");
      mod.className = "hist-mod";
      mod.textContent = p.modalidad;
      cab.append(nom, mod);

      const datos = document.createElement("div");
      datos.className = "hist-datos";
      datos.textContent = `${p.carreras} carreras · Mejor racha ${p.racha} · Monedas ${p.monedas}`;

      info.append(cab, datos);

      const pts = document.createElement("div");
      pts.className = "hist-pts";
      pts.textContent = p.puntos != null ? `${p.puntos} pts` : "—";

      fila.append(im, info, pts);
      lista.appendChild(fila);
    }
  }

  function abrirHistorico() {
    renderHistorico();
    $("historico-panel").classList.remove("oculto");
  }

  function cerrarHistorico() {
    $("historico-panel").classList.add("oculto");
  }

  function historicoAbierto() {
    return !$("historico-panel").classList.contains("oculto");
  }

  $("btn-aplicar").onclick = () => {
    const val = parseInt($("inp-cantidad").value, 10);
    if (!Number.isFinite(val) || val < 1) {
      $("msg-menu").textContent = "Escribe una cantidad entera mayor que cero.";
      return;
    }
    cantidadInscritos = val;
    pagina = 0;
    $("msg-menu").textContent = "";
    renderMenu();
  };

  $("btn-pag-ant").onclick = () => {
    pagina = Math.max(0, pagina - 1);
    renderMenu();
  };

  $("btn-pag-sig").onclick = () => {
    const ultima = Math.max(0, Math.ceil(cantidadInscritos / 4) - 1);
    pagina = Math.min(ultima, pagina + 1);
    renderMenu();
  };

  $("btn-galeria-cerrar").onclick = cerrarGaleria;
  $("btn-historico").onclick = abrirHistorico;
  $("btn-historico-cerrar").onclick = cerrarHistorico;
  $("sel-hist-mod").onchange = renderHistorico;

  $("btn-comenzar").onclick = async () => {
    const lista = [];
    for (let i = 0; i < cantidadInscritos; i++) {
      lista.push(inscripciones[i]);
    }
    const res = await comando({
      tipo: "comenzar_torneo",
      por_tanda: parseInt($("sel-por-tanda").value, 10),
      participantes: lista,
    });
    if (!res.ok) {
      $("msg-menu").textContent = res.error || "No se pudo iniciar el torneo.";
    } else {
      $("msg-menu").textContent = "";
      cerrarGaleria();
    }
  };

  function salirAplicacion() {
    if (cerrando) return;
    cerrando = true;
    try {
      es.close();
    } catch {
      /* ignorar si ya estaba cerrado */
    }
    fetch("/salir", { method: "POST", keepalive: true })
      .catch(() => {})
      .finally(() => {
        window.close();
        if (!window.closed) {
          $("cerrado-overlay").classList.remove("oculto");
        }
      });
  }

  $("btn-empezar-tanda").onclick = () => comando({ tipo: "empezar_tanda" });
  $("btn-cartel-continuar").onclick = () => comando({ tipo: "continuar" });
  $("btn-cartel-repetir").onclick = () => comando({ tipo: "repetir" });
  $("btn-cartel-menu").onclick = () => comando({ tipo: "menu" });
  $("btn-menu").onclick = () => comando({ tipo: "menu" });
  $("btn-salir").onclick = salirAplicacion;

  // --- Actualización de HUD e interfaz -------------------------------------

  function actualizarUI(est) {
    const fase = est.fase;
    $("menu-panel").classList.toggle("oculto", fase !== "menu");
    $("espera-panel").classList.toggle("oculto", fase !== "espera");
    $("pistas-hud").classList.toggle(
      "oculto",
      fase === "menu" || fase === "espera" || fase === "podio"
    );

    // Cabecera y progreso
    const progreso = Math.max(0, Math.min(1, est.tiempo / est.duracion));
    const idxBioma = progreso < 0.4 ? 0 : progreso < 0.76 ? 1 : 2;
    const nombres = est.nombres_tramos || ["Bosque", "Campo", "Atardecer"];
    $("tramo-actual").textContent = nombres[idxBioma];
    $("tramo-sig").textContent = idxBioma < nombres.length - 1 ? `→ ${nombres[idxBioma + 1].toLowerCase()}` : "→ meta";
    $("progreso-relleno").style.width = `${(progreso * 100).toFixed(2)}%`;
    $("reloj-carrera").textContent = `${String(Math.max(0, Math.ceil(est.duracion - est.tiempo))).padStart(2, "0")} s`;
    const modo = est.camara && est.camara.activa ? "CÁMARA" : "TECLADO LOCAL";
    $("estado-tanda").textContent = est.titulo_tanda ? `${est.titulo_tanda.toUpperCase()} / ${modo}` : `INSCRIPCIÓN / ${modo}`;

    // Miniatura de cámara
    if (est.camara && est.camara.activa) {
      $("cam-caja").classList.remove("oculto");
      if (est.camara.numero !== camNumeroVisto && est.camara.numero >= 0) {
        camNumeroVisto = est.camara.numero;
        $("cam-img").src = `/camara.jpg?n=${camNumeroVisto}`;
      }
      if (est.camara.fase === "activa") {
        $("cam-texto").textContent = "0: tu centro · punto blanco: tú";
        $("cam-texto").style.color = "#b4c4d9";
      } else if (est.camara.fase === "error") {
        $("cam-texto").textContent = est.camara.error.slice(0, 60);
        $("cam-texto").style.color = "#ff9b8a";
      } else {
        $("cam-texto").textContent = "Abriendo cámara y modelo…";
      }
    } else {
      $("cam-caja").classList.add("oculto");
    }

    // Espera de tanda
    if (fase === "espera") {
      $("espera-titulo").textContent = est.titulo_tanda;
      $("espera-ind").textContent = est.camara.activa
        ? "Colocaos delante de la cámara de izquierda a derecha, como las pistas"
        : "Cada jugador con sus teclas; las pistas van de izquierda a derecha";
      const ej = $("espera-jugadores");
      ej.innerHTML = "";
      est.participantes.forEach((p, idx) => {
        const card = document.createElement("div");
        card.className = "tarjeta-espera";
        const det = est.camara.activa
          ? `Ponte ${(SITIOS[est.jugadores] || [""])[idx] || ""}`
          : est.controles[idx];
        card.innerHTML = `
          <div style="color:${est.colores[idx]};font-weight:800">J${idx + 1}</div>
          <img src="${retratos[p.avatar] || ""}" alt="">
          <div style="font-weight:800">${p.nombre}</div>
          <div style="font-size:12px;color:${est.camara.activa ? "#ffd36b" : "#a8b9ce"}">${det}</div>
        `;
        ej.appendChild(card);
      });
    }

    // Carteles de pausa, resultado y podio
    const mostrarCartel = (est.pausada && fase === "corriendo") || fase === "resultado" || fase === "podio";
    const cartel = $("cartel-panel");
    cartel.classList.toggle("oculto", !mostrarCartel);
    cartel.classList.toggle("podio-abierto", fase === "podio");
    if (mostrarCartel) {
      $("btn-cartel-continuar").classList.toggle("oculto", fase === "corriendo");
      $("btn-cartel-repetir").classList.toggle(
        "oculto",
        (fase === "resultado" || fase === "podio") && !est.puede_repetir
      );
      $("btn-cartel-menu").classList.toggle("oculto", fase === "corriendo");
      const filas = $("cartel-filas");
      filas.innerHTML = "";

      if (est.pausada && fase === "corriendo") {
        $("cartel-titulo").textContent = "Carrera en pausa";
        $("cartel-detalle").textContent = "Pulsa P para continuar";
        $("cartel-pie").textContent = "P continuar · V repetir carrera · R menú";
      } else if (fase === "resultado") {
        $("cartel-titulo").textContent = est.titulo_tanda;
        est.ultima_tanda.forEach((r, idx) => {
          const row = document.createElement("div");
          row.className = "fila-resultado";
          row.innerHTML = `<span>${idx + 1}. ${r.nombre}</span><span>${r.puntos} pts · ${r.marca || ""}</span>`;
          filas.appendChild(row);
        });
        $("cartel-detalle").textContent = est.ganador_tanda
          ? `¡${est.ganador_tanda} pasa de ronda! Siguiente: ${est.siguiente_etiqueta}`
          : `Siguiente: ${est.siguiente_contrarreloj}`;
        $("cartel-pie").textContent = "ENTER continuar · V repetir · R menú";
      } else if (fase === "podio") {
        $("cartel-titulo").textContent = est.podio.length && !est.siguiente_contrarreloj && est.jugadores > 1
          ? `¡${est.podio[0].nombre} gana el torneo!`
          : "Clasificación final";
        est.podio.forEach((r, idx) => {
          const row = document.createElement("div");
          row.className = "fila-resultado";
          const marca = est.marcas_tanda[r.nombre] || "";
          row.innerHTML = `<span>${idx + 1}. ${r.nombre}</span><span>${r.puntos} pts ${marca ? "· " + marca : ""}</span>`;
          filas.appendChild(row);
        });
        const resto = est.clasificacion.slice(3, 9).map((r, i) => `${i + 4}. ${r.nombre}`).join(" · ");
        $("cartel-detalle").textContent = resto ? `Resto: ${resto}` : "";
        $("cartel-pie").textContent = "ENTER o R: menú · V: repetir la final";
      }
    }

    // Cuenta atrás
    const cuenta = $("cuenta-overlay");
    let avisoCuenta = "";
    let numCuenta = "";
    if (fase === "presentacion") {
      const falta = est.duracion_presentacion - est.presentacion;
      if (est.camara.activa && falta > est.calibracion_ventana) avisoCuenta = "¡Cada uno en su sitio!";
      else if (est.camara.activa) avisoCuenta = "¡Quietos! Calibrando…";
      else avisoCuenta = est.presentacion < 1.6 ? "¡Hola!" : "¡Preparados!";
      if (falta <= 3) numCuenta = String(Math.ceil(falta));
    } else if (fase === "corriendo" && est.tiempo < 0.7 && !est.pausada) {
      numCuenta = "¡YA!";
    }
    cuenta.classList.toggle("oculto", !avisoCuenta && !numCuenta);
    $("cuenta-aviso").textContent = avisoCuenta;
    $("cuenta-numero").textContent = numCuenta;

    // Aviso flotante (líder / protección de fluidez)
    const avisoTxt = est.aviso || "";
    $("aviso-flotante").classList.toggle("oculto", !avisoTxt);
    $("aviso-flotante").textContent = avisoTxt;

    // HUD por pista
    const hud = $("pistas-hud");
    hud.style.gridTemplateColumns = `repeat(${est.jugadores}, 1fr)`;
    if (hud.children.length !== est.jugadores) {
      hud.innerHTML = "";
      for (let i = 0; i < est.jugadores; i++) {
        const div = document.createElement("div");
        div.className = "pista-hud";
        div.innerHTML = `
          <div class="pista-top">
            <div class="pista-cab">
              <span class="pista-nombre"></span>
              <span class="pista-puntos"></span>
            </div>
            <div class="pista-sub">
              <span class="pista-ctrl"></span>
            </div>
            <div class="pista-stats"></div>
            <div class="pista-badges"></div>
          </div>
          <div class="pista-popup-slot"></div>
          <div class="pista-aviso-obs oculto"></div>
        `;
        hud.appendChild(div);
      }
    }

    est.corredores.forEach((c, i) => {
      const card = hud.children[i];
      card.classList.toggle("golpe", Boolean(c.golpe));
      const col = est.colores[i];
      card.querySelector(".pista-nombre").textContent = `J${i + 1} · ${c.nombre.slice(0, 12)}`;
      card.querySelector(".pista-nombre").style.color = col;
      card.querySelector(".pista-puntos").textContent = `${c.puntos} pts`;

      let ctrlTxt = est.controles[i];
      let ctrlCol = "#a8b9ce";
      if (est.camara.activa) {
        const [txt, tone] = ESTADO_CAMARA_TXT[c.estado_camara] || ESTADO_CAMARA_TXT.cargando;
        ctrlTxt = txt;
        ctrlCol = tone;
        if (c.estado_camara === "lista" && c.carril_camara != null) {
          ctrlTxt = `Cámara: ${["izquierda", "centro", "derecha"][c.carril_camara]}`;
        }
      }
      const ctrlEl = card.querySelector(".pista-ctrl");
      ctrlEl.textContent = ctrlTxt;
      ctrlEl.style.color = ctrlCol;

      card.querySelector(".pista-stats").textContent = `Superados ${c.aciertos} / Choques ${c.choques} / Monedas ${c.monedas}`;

      const badges = card.querySelector(".pista-badges");
      badges.innerHTML = "";
      if (c.lider) {
        const b = document.createElement("span");
        b.className = "insignia-lider";
        b.textContent = c.lider_por_racha ? "★ 1º POR RACHA" : c.empate ? "★ 1º EMPATE" : "★ 1º";
        badges.appendChild(b);
      }
      if (c.racha >= 3) {
        const b = document.createElement("span");
        b.className = "insignia-racha";
        b.textContent = `RACHA ×${c.racha}`;
        badges.appendChild(b);
      }

      // Detección de popups (+10 / -20 / +5)
      const prev = prevStats[i];
      if (prev.aciertos != null) {
        if (c.choques > prev.choques) lanzarPopup(card, "−20", "#ff7b7b");
        else if (c.aciertos > prev.aciertos) {
          const msg = c.racha >= 10 && c.racha % 10 === 0 ? `¡RACHA ×${c.racha}!` : "+10";
          lanzarPopup(card, msg, c.racha % 10 === 0 && c.racha >= 10 ? "#ffd36b" : "#9dff9a");
        } else if (c.monedas > prev.monedas) {
          lanzarPopup(card, "+5", "#ffd95a");
        }
      }
      prevStats[i] = { aciertos: c.aciertos, choques: c.choques, monedas: c.monedas };

      // Rótulo del próximo obstáculo cercano
      const obsLista = est.obstaculos[i] || [];
      const prox = obsLista.find((o) => o.llegada >= est.tiempo && o.llegada - est.tiempo < 2.1);
      const avisoObs = card.querySelector(".pista-aviso-obs");
      if (prox && (fase === "corriendo")) {
        const mapa = {
          bloque: ["ESQUIVA", "#ffe6a7"],
          valla: ["SALTA", "#b7f7c9"],
          arco: ["AGÁCHATE", "#b8e4ff"],
        };
        const [txt, tcol] = mapa[prox.tipo];
        avisoObs.textContent = txt;
        avisoObs.style.color = tcol;
        avisoObs.classList.remove("oculto");
      } else {
        avisoObs.classList.add("oculto");
      }
    });
  }

  function lanzarPopup(card, texto, color) {
    const slot = card.querySelector(".pista-popup-slot");
    const el = document.createElement("div");
    el.className = "pista-popup";
    el.style.color = color;
    el.textContent = texto;
    slot.innerHTML = "";
    slot.appendChild(el);
  }

  // --- Bucle de renderizado 3D a 60 FPS -------------------------------------

  function dibujarFrame(ahora) {
    if (cerrando) return;
    requestAnimationFrame(dibujarFrame);
    if (!estado) return;

    const dt = ultimoFrameTs === null
      ? 1 / 60
      : Math.min(0.05, Math.max(0, (ahora - ultimoFrameTs) / 1000));
    ultimoFrameTs = ahora;

    if (estado.fase === "podio") {
      window.Modelos3D.dibujarPodio3D(motor, estado);
      return;
    }

    // Extrapolación local suave entre actualizaciones SSE para 60 FPS fluidos
    if (estado.fase === "corriendo" && !estado.pausada && !estado.fluidez_motivo) {
      estado.tiempo = Math.min(estado.duracion, estado.tiempo + dt);
      estado.tiempo_visual = estado.tiempo;
    }

    const { w, h } = motor.ajustarTamano();
    const n = estado.jugadores;
    const anchoVista = Math.floor(w / n);
    const progreso = estado.tiempo / estado.duracion;
    const amb = window.Modelos3D.ambientePara(progreso, estado.tema);
    const { ANCHO_CARRIL, dibujarEntorno3D, dibujarObstaculo3D, dibujarMoneda3D, dibujarAvatar3D, hex } =
      window.Modelos3D;

    for (let i = 0; i < n; i++) {
      const c = estado.corredores[i];
      const destinoX = (c.carril - 1) * ANCHO_CARRIL;
      if (Math.abs(destinoX - posXVisual[i]) < 0.015) {
        posXVisual[i] = destinoX;
      } else {
        posXVisual[i] += (destinoX - posXVisual[i]) * (1 - Math.exp(-34 * dt));
      }

      const temblor = c.golpe ? Math.sin(estado.tiempo_visual * 60) * 0.14 : 0;
      const vx = i * anchoVista;
      const vw = i === n - 1 ? w - vx : anchoVista;

      const camX = posXVisual[i] * 0.42 + temblor;
      const eye = [camX, 3.25, 6.2];
      const target = [posXVisual[i] * 0.25, 1.35, -14.0];
      motor.prepararVista(vx, 0, vw, h, eye, target, amb, 52);

      dibujarEntorno3D(motor, estado, amb);

      for (const mon of estado.monedas[i] || []) {
        dibujarMoneda3D(motor, mon, estado.tiempo_visual);
      }
      for (const obs of estado.obstaculos[i] || []) {
        dibujarObstaculo3D(motor, obs, estado.tiempo_visual);
      }

      const saltando = c.gesto === "saltar";
      const agachado = c.gesto === "agacharse";
      const faseSalto = Math.max(0, Math.min(1, 1 - (c.fin_gesto - estado.tiempo) / estado.duracion_gesto));
      let y = saltando ? Math.sin(faseSalto * Math.PI) * 1.95 : 0;

      const celebrar = Math.max(0, estado.llegada - estado.frenada);
      let deFrente = false;
      let saludar = false;
      let giroY = 0;
      let estilo = "";
      let fiesta = 0;
      let desplazamiento = 0;
      let enAire = saltando;

      if (celebrar > 0) {
        const durGiro = estado.giro_llegada || 1.0;
        const tVuelta = Math.max(0, Math.min(1, celebrar / durGiro));
        const vuelta = tVuelta * tVuelta * (3 - 2 * tVuelta);
        deFrente = false;
        giroY = vuelta * Math.PI;
        if (c.celebracion) {
          estilo = c.celebracion.estilo;
          saludar = estilo === "saludo" || estilo === "saltitos";
          fiesta = Math.max(0, celebrar - durGiro);
          if (estilo === "cola") {
            giroY = Math.PI + fiesta * 7.5;
          } else if (estilo === "giro") {
            const faseGiro = (fiesta % 1.2) / 1.2;
            giroY = Math.PI + faseGiro * Math.PI * 4;
          } else {
            giroY = Math.PI;
          }
          y = (c.celebracion.elevacion || 0) * 0.03;
          desplazamiento = (c.celebracion.desplazamiento || 0) * 0.04;
          enAire = Boolean(c.celebracion.en_el_aire);
        }
      } else if (estado.fase === "presentacion") {
        const durPres = estado.duracion_presentacion || 3.0;
        const durGiro = 1.1;
        const inicioGiro = Math.max(0.8, durPres - durGiro - 0.25);
        const tVuelta = Math.max(0, Math.min(1, (estado.presentacion - inicioGiro) / durGiro));
        const vuelta = tVuelta * tVuelta * (3 - 2 * tVuelta);
        deFrente = false;
        saludar = estado.presentacion < inicioGiro;
        giroY = (1 - vuelta) * Math.PI;
      }

      dibujarAvatar3D(motor, {
        indice: c.avatar,
        x: posXVisual[i] + desplazamiento,
        y,
        z: 0,
        tiempo: estado.fase === "presentacion" ? estado.presentacion : estado.tiempo_visual,
        agachado: celebrar > 0 ? false : agachado,
        saltando: enAire,
        colorPista: hex(estado.colores[i]),
        deFrente,
        saludar,
        giroY,
        escala: 1.0,
        celebracion: estilo,
        brazos: c.brazos,
        nivelRacha: estado.fase === "corriendo" ? c.nivel_racha : 0,
        golpe: c.golpe,
        fiesta,
        ganador: c.ganador,
      });
    }
  }

  // --- Teclado local -------------------------------------------------------

  window.addEventListener("keydown", (e) => {
    if (!estado) return;
    if (galeriaAbierta()) {
      if (e.key === "Escape") cerrarGaleria();
      return;
    }
    if (historicoAbierto()) {
      if (e.key === "Escape") cerrarHistorico();
      return;
    }
    const tag = (e.target && e.target.tagName) || "";
    if (estado.fase === "menu" && (tag === "INPUT" || tag === "SELECT") && e.key !== "Enter") {
      return;
    }
    const key = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    if (teclasAbajo.has(key)) return;
    teclasAbajo.add(key);

    if (key === "Enter") {
      if (estado.fase === "menu") $("btn-comenzar").click();
      else comando({ tipo: "continuar" });
      return;
    }
    if (key === "F9") {
      comando({ tipo: "recalibrar" });
      return;
    }
    if (key === "p") {
      comando({ tipo: "pausar" });
      return;
    }
    if (key === "v" && estado.fase !== "menu") {
      comando({ tipo: "repetir" });
      return;
    }
    if (key === "r" && estado.fase !== "menu") {
      comando({ tipo: "menu" });
      return;
    }

    for (let j = 0; j < estado.jugadores; j++) {
      const acc = TECLAS_JUGADOR[j][key];
      if (acc) {
        e.preventDefault();
        if (estado.fase === "corriendo" && !estado.pausada && estado.corredores && estado.corredores[j]) {
          if (acc === "izquierda") {
            estado.corredores[j].carril = Math.max(0, estado.corredores[j].carril - 1);
          } else if (acc === "derecha") {
            estado.corredores[j].carril = Math.min(2, estado.corredores[j].carril + 1);
          }
        }
        comando({ tipo: "accion", jugador: j, accion: acc });
        if (acc === "agacharse") comando({ tipo: "sostener", jugador: j, activo: true });
      }
    }
  });

  window.addEventListener("keyup", (e) => {
    const key = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    teclasAbajo.delete(key);
    if (!estado) return;
    for (let j = 0; j < estado.jugadores; j++) {
      if (TECLAS_JUGADOR[j][key] === "agacharse") {
        comando({ tipo: "sostener", jugador: j, activo: false });
      }
    }
  });

  window.addEventListener("blur", () => {
    teclasAbajo.clear();
    if (!estado) return;
    for (let j = 0; j < estado.jugadores; j++) {
      comando({ tipo: "sostener", jugador: j, activo: false });
    }
  });

  // --- Conexión SSE con respaldo inicial -----------------------------------

  let menuIniciado = false;
  let firmaPerfiles = "";
  function recibirEstado(nuevo) {
    estado = nuevo;
    const firmaNueva = JSON.stringify(nuevo.perfiles || []);
    if (!menuIniciado) {
      menuIniciado = true;
      firmaPerfiles = firmaNueva;
      renderMenu();
    } else if (firmaNueva !== firmaPerfiles) {
      firmaPerfiles = firmaNueva;
      refrescarPerfilesEnMenu();
      if (historicoAbierto()) renderHistorico();
    }
    actualizarUI(estado);
  }

  fetch("/estado")
    .then((r) => r.json())
    .then(recibirEstado)
    .catch(() => {});

  const es = new EventSource("/eventos");
  es.onmessage = (ev) => {
    try {
      recibirEstado(JSON.parse(ev.data));
    } catch {
      /* ignorar tramas incompletas */
    }
  };

  requestAnimationFrame(dibujarFrame);
})();
