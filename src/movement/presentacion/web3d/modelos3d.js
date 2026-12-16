/* Escenarios, 22 obstáculos, monedas y 18 avatares (incluido Dash) en 3D low-poly. */
(() => {
  "use strict";

  const ANCHO_CARRIL = 2.0;
  const VELOCIDAD = 18.0; // 3.0s de anticipación = 54 unidades de pista visible

  function hex(h) {
    const n = parseInt(h.slice(1), 16);
    return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
  }

  function mezclar(a, b, t) {
    return [
      a[0] + (b[0] - a[0]) * t,
      a[1] + (b[1] - a[1]) * t,
      a[2] + (b[2] - a[2]) * t,
    ];
  }

  // Paletas por bioma: Bosque -> Campo -> Atardecer
  const BIOMAS = [
    {
      cielo: hex("#6aa3a0"),
      niebla: hex("#9dc4b5"),
      sueloAmb: hex("#264532"),
      hierba: hex("#2b6844"),
      camino: hex("#a8784a"),
      borde: hex("#634935"),
      rodada: hex("#8c613b"),
      luz: [0.55, 0.85, 0.35],
    },
    {
      cielo: hex("#72b9ec"),
      niebla: hex("#c5e6f4"),
      sueloAmb: hex("#547b35"),
      hierba: hex("#639c3c"),
      camino: hex("#cc985e"),
      borde: hex("#8a663e"),
      rodada: hex("#b07f4c"),
      luz: [0.45, 0.92, 0.30],
    },
    {
      cielo: hex("#c95a7c"),
      niebla: hex("#f5aa74"),
      sueloAmb: hex("#403148"),
      hierba: hex("#453d56"),
      camino: hex("#ca895e"),
      borde: hex("#5d3b42"),
      rodada: hex("#a86d49"),
      luz: [0.65, 0.45, -0.55],
    },
  ];

  function ambientePara(progreso, tema) {
    const p = Math.max(0, Math.min(1, progreso));
    let base;
    if (p < 0.36) {
      base = BIOMAS[0];
    } else if (p < 0.46) {
      const t = (p - 0.36) / 0.1;
      base = interpolarBioma(BIOMAS[0], BIOMAS[1], t);
    } else if (p < 0.72) {
      base = BIOMAS[1];
    } else if (p < 0.82) {
      const t = (p - 0.72) / 0.1;
      base = interpolarBioma(BIOMAS[1], BIOMAS[2], t);
    } else {
      base = BIOMAS[2];
    }
    if (tema === "cumbres") {
      return {
        ...base,
        cielo: mezclar(base.cielo, hex("#7ab4d8"), 0.5),
        niebla: mezclar(base.niebla, hex("#cce3ea"), 0.45),
        nieblaDensidad: 0.012,
      };
    }
    if (tema === "festival") {
      return {
        ...base,
        cielo: mezclar(base.cielo, hex("#192252"), 0.72),
        niebla: mezclar(base.niebla, hex("#434b85"), 0.65),
        hierba: mezclar(base.hierba, hex("#1d404c"), 0.55),
        sueloAmb: hex("#1a2d3a"),
        nieblaDensidad: 0.013,
      };
    }
    return { ...base, nieblaDensidad: 0.013 };
  }

  function interpolarBioma(a, b, t) {
    return {
      cielo: mezclar(a.cielo, b.cielo, t),
      niebla: mezclar(a.niebla, b.niebla, t),
      sueloAmb: mezclar(a.sueloAmb, b.sueloAmb, t),
      hierba: mezclar(a.hierba, b.hierba, t),
      camino: mezclar(a.camino, b.camino, t),
      borde: mezclar(a.borde, b.borde, t),
      rodada: mezclar(a.rodada, b.rodada, t),
      luz: [
        a.luz[0] + (b.luz[0] - a.luz[0]) * t,
        a.luz[1] + (b.luz[1] - a.luz[1]) * t,
        a.luz[2] + (b.luz[2] - a.luz[2]) * t,
      ],
    };
  }

  // Paletas de los 18 avatares (coinciden con personajes_carrera.py)
  const AVATARES = [
    { pelaje: hex("#d4955a"), sombra: hex("#8d5632"), claro: hex("#fae2b8"), osc: hex("#3e2316") }, // 0 Perro
    { pelaje: hex("#e7a158"), sombra: hex("#9c5933"), claro: hex("#ffebd0"), osc: hex("#432418") }, // 1 Gato
    { pelaje: hex("#aeb8c6"), sombra: hex("#6a7890"), claro: hex("#eef3f8"), osc: hex("#303a4b") }, // 2 Ratón
    { pelaje: hex("#5c9dc0"), sombra: hex("#315374"), claro: hex("#f5d4b3"), osc: hex("#26283a") }, // 3 Persona
    { pelaje: hex("#dfa54b"), sombra: hex("#964f2a"), claro: hex("#fce4aa"), osc: hex("#422115") }, // 4 León
    { pelaje: hex("#a9b4c2"), sombra: hex("#687789"), claro: hex("#dce3ec"), osc: hex("#313c4b") }, // 5 Elefante
    { pelaje: hex("#a37655"), sombra: hex("#5c3e30"), claro: hex("#e3c49d"), osc: hex("#332018") }, // 6 Oso
    { pelaje: hex("#ae8862"), sombra: hex("#624733"), claro: hex("#f4e6cc"), osc: hex("#35241b") }, // 7 Búho
    { pelaje: hex("#6c52d4"), sombra: hex("#37277d"), claro: hex("#f5cfb0"), osc: hex("#241b4a") }, // 8 Guerrero
    { pelaje: hex("#313c58"), sombra: hex("#181e2e"), claro: hex("#f0caa4"), osc: hex("#101420") }, // 9 Ninja
    { pelaje: hex("#a4b2c4"), sombra: hex("#59667a"), claro: hex("#e4ebf4"), osc: hex("#242c3a") }, // 10 Robot
    { pelaje: hex("#2d3548"), sombra: hex("#171c28"), claro: hex("#faf7ef"), osc: hex("#111520") }, // 11 Pingüino
    { pelaje: hex("#63be4c"), sombra: hex("#32752c"), claro: hex("#e1f6b5"), osc: hex("#1c431b") }, // 12 Rana
    { pelaje: hex("#ea762e"), sombra: hex("#9e4219"), claro: hex("#fdf0de"), osc: hex("#471f11") }, // 13 Zorro
    { pelaje: hex("#f5f5f0"), sombra: hex("#272932"), claro: hex("#ffffff"), osc: hex("#1e2028") }, // 14 Panda
    { pelaje: hex("#eee9e1"), sombra: hex("#aba196"), claro: hex("#ffffff"), osc: hex("#4a423b") }, // 15 Conejo
    { pelaje: hex("#6dc55c"), sombra: hex("#3a8334"), claro: hex("#e6f6bf"), osc: hex("#1f491e") }, // 16 Dinosaurio
    { pelaje: hex("#42b4f5"), sombra: hex("#1375c8"), claro: hex("#eef9ff"), osc: hex("#0e2c52") }, // 17 Dash
  ];

  // Atuendo único por personaje (colores, silueta, mangas, pantalón y zapatillas)
  const ATAVIOS = [
    { estilo: "varsity", base: hex("#1f355c"), detalle: hex("#f3ead8"), acento: hex("#e6b33c"), manga: hex("#f3ead8"), pantalon: hex("#456b96"), teni: hex("#c47d44") }, // 0 Perro
    { estilo: "hoodie", base: hex("#542d61"), detalle: hex("#3d1f48"), acento: hex("#f5f5f7"), manga: hex("#542d61"), pantalon: hex("#222632"), teni: hex("#e78c45") }, // 1 Gato
    { estilo: "denim", base: hex("#38628f"), detalle: hex("#d9464f"), acento: hex("#c9d2e0"), manga: hex("#38628f"), pantalon: hex("#535d6e"), teni: hex("#d9464f") }, // 2 Ratón
    { estilo: "techwear", base: hex("#1c222e"), detalle: hex("#36d8ef"), acento: hex("#36d8ef"), manga: hex("#1c222e"), pantalon: hex("#181e29"), teni: hex("#36d8ef") }, // 3 Persona
    { estilo: "royal", base: hex("#701d2e"), detalle: hex("#181a22"), acento: hex("#e6b33c"), manga: hex("#701d2e"), pantalon: hex("#9e845c"), teni: hex("#d99a26") }, // 4 León
    { estilo: "cargo", base: hex("#4b6645"), detalle: hex("#d5dce6"), acento: hex("#2e3e2b"), manga: hex("#a9b4c2"), pantalon: hex("#9c8c68"), teni: hex("#4b6645") }, // 5 Elefante
    { estilo: "hypebeast", base: hex("#d99a26"), detalle: hex("#181b22"), acento: hex("#f6c133"), manga: hex("#d99a26"), pantalon: hex("#181b22"), teni: hex("#d99a26") }, // 6 Oso
    { estilo: "gabardina", base: hex("#1b3d46"), detalle: hex("#6b4530"), acento: hex("#d8b064"), manga: hex("#1b3d46"), pantalon: hex("#1b242c"), teni: hex("#7a4d32") }, // 7 Búho
    { estilo: "shonen", base: hex("#4834b8"), detalle: hex("#2ec4b6"), acento: hex("#2ec4b6"), manga: hex("#4834b8"), pantalon: hex("#26224b"), teni: hex("#2ec4b6") }, // 8 Guerrero
    { estilo: "shinobi", base: hex("#161b26"), detalle: hex("#3b465c"), acento: hex("#e24a46"), manga: hex("#161b26"), pantalon: hex("#131720"), teni: hex("#c83e46") }, // 9 Ninja
    { estilo: "mecha", base: hex("#e4ecf5"), detalle: hex("#59667a"), acento: hex("#4fefff"), manga: hex("#d2dbe6"), pantalon: hex("#3a4559"), teni: hex("#6f7f96") }, // 10 Robot
    { estilo: "puffer", base: hex("#e85f2e"), detalle: hex("#ffffff"), acento: hex("#b83d18"), manga: hex("#e85f2e"), pantalon: hex("#233c63"), teni: hex("#f49c36") }, // 11 Pingüino
    { estilo: "rayas", base: hex("#f2f5f7"), detalle: hex("#2ab564"), acento: hex("#1b222c"), manga: hex("#63be4c"), pantalon: hex("#2c3f5c"), teni: hex("#54c74c") }, // 12 Rana
    { estilo: "haori", base: hex("#222632"), detalle: hex("#f4f4f6"), acento: hex("#c83642"), manga: hex("#222632"), pantalon: hex("#191c24"), teni: hex("#c83642") }, // 13 Zorro
    { estilo: "track", base: hex("#b82534"), detalle: hex("#f5f5f7"), acento: hex("#1b1f29"), manga: hex("#b82534"), pantalon: hex("#1a1d26"), teni: hex("#b82534") }, // 14 Panda
    { estilo: "biker", base: hex("#5c4a8a"), detalle: hex("#171922"), acento: hex("#ced6e2"), manga: hex("#5c4a8a"), pantalon: hex("#2b303d"), teni: hex("#7c68b2") }, // 15 Conejo
    { estilo: "arnes", base: hex("#214a3e"), detalle: hex("#171c20"), acento: hex("#e89c31"), manga: hex("#6dc55c"), pantalon: hex("#262b30"), teni: hex("#e89c31") }, // 16 Dinosaurio
    { estilo: "flutter", base: hex("#42b4f5"), detalle: hex("#eef9ff"), acento: hex("#1375c8"), manga: hex("#2fa0ea"), pantalon: hex("#1375c8"), teni: hex("#b5763a") }, // 17 Dash
  ];

  const COLOR_SOL = hex("#fff0b8");
  const COLOR_BLANCO = [0.98, 0.98, 0.98];
  const COLOR_NEGRO = [0.10, 0.11, 0.15];
  const COLOR_ROSA = hex("#f49aa8");
  const COLOR_ORO = hex("#f6c133");
  const COLOR_ORO_CLARO = hex("#ffe87d");
  const COLOR_MADERA = hex("#8a5a36");
  const COLOR_MADERA_CLARA = hex("#c48e50");
  const COLOR_MADERA_OSC = hex("#543521");
  const COLOR_PIEDRA = hex("#7a6578");
  const COLOR_PIEDRA_OSC = hex("#524254");
  const COLOR_ROJO = hex("#e24a46");
  const COLOR_VERDE_HOJA = hex("#4c9646");
  const COLOR_BANDERINES = [hex("#ff6b6b"), hex("#ffd36b"), hex("#50edbe"), hex("#8ba6ff"), hex("#ff9bd2")];

  function box(m3, geo, x, y, z, sx, sy, sz, color, rx = 0, ry = 0, rz = 0, gloss = 0.1, em = 0.0) {
    m3.dibujar(geo, Mat4.trs(x, y, z, rx, ry, rz, sx, sy, sz), color, gloss, em);
  }

  // --- Entorno 3D -----------------------------------------------------------

  function dibujarEntorno3D(m3, estado, amb) {
    const tiempo = estado.tiempo_visual;
    const duracion = estado.duracion;
    const tema = estado.tema;

    // Suelo de pradera + sendero + rodadas
    box(m3, "cubo", 0, -0.25, -40, 120, 0.5, 130, amb.hierba, 0, 0, 0, 0.02);
    box(m3, "cubo", 0, -0.08, -40, 7.0, 0.18, 125, amb.borde, 0, 0, 0, 0.04);
    box(m3, "cubo", 0, -0.03, -40, 6.1, 0.12, 125, amb.camino, 0, 0, 0, 0.05);
    for (const carril of [-1, 0, 1]) {
      box(m3, "cubo", carril * ANCHO_CARRIL, 0.025, -40, 0.45, 0.02, 125, amb.rodada, 0, 0, 0, 0.04);
    }
    // Líneas discontinuas entre carriles que pasan con el suelo
    const pasoRayas = 4.0;
    const offsetRayas = (tiempo * VELOCIDAD) % pasoRayas;
    for (let i = -2; i < 18; i++) {
      const z = -i * pasoRayas + offsetRayas;
      for (const div of [-1.0, 1.0]) {
        box(m3, "cubo", div, 0.035, z, 0.09, 0.02, 1.6, mezclar(amb.camino, COLOR_BLANCO, 0.25));
      }
    }

    // Montañas lejanas en el horizonte
    const mColor = tema === "cumbres" ? hex("#637d9c") : tema === "festival" ? hex("#2b325c") : mezclar(amb.cielo, amb.hierba, 0.35);
    for (let i = -3; i <= 3; i++) {
      const mx = i * 16 + ((i % 2) * 3);
      const mh = tema === "cumbres" ? 18 + (Math.abs(i) % 2) * 7 : 10 + (Math.abs(i) % 2) * 4;
      const mw = 22;
      box(m3, "cono", mx, mh * 0.48 - 1, -88 - (Math.abs(i) % 2) * 8, mw, mh, mw, mColor, 0, i * 0.4, 0, 0.03);
      if (tema === "cumbres") {
        box(m3, "cono", mx, mh * 0.78 - 1, -88 - (Math.abs(i) % 2) * 8, mw * 0.42, mh * 0.42, mw * 0.42, COLOR_BLANCO, 0, i * 0.4, 0, 0.15);
      }
    }

    // Sol o luna
    const solColor = tema === "festival" ? hex("#f8f0c8") : COLOR_SOL;
    box(m3, "esfera", 18, 22, -96, 5.5, 5.5, 2.0, solColor, 0, 0, 0, 0.0, 0.9);

    // Estrellas en final (Festival)
    if (tema === "festival") {
      for (let i = 0; i < 18; i++) {
        const sx = ((i * 23 % 47) - 23) * 1.9;
        const sy = 11 + (i * 11 % 17);
        const sz = -82 - (i % 5) * 4;
        const sc = 0.25 + (i % 3) * 0.1;
        box(m3, "octaedro", sx, sy, sz, sc, sc, sc, COLOR_ORO_CLARO, 0, tiempo + i, 0, 0.0, 0.95);
      }
    }

    // Árboles a ambos lados (tardan 10s en recorrer)
    const arbolesPorLado = 7;
    for (let i = 0; i < arbolesPorLado; i++) {
      const fase = (i / arbolesPorLado + tiempo * 0.1) % 1;
      const aparicion = Math.max(0, tiempo - fase / 0.1);
      const progAp = aparicion / duracion;
      const biomaArb = progAp < 0.4 ? 0 : progAp < 0.76 ? 1 : 2;
      const z = -66 * (1 - fase) + 6 * fase;
      for (const lado of [-1, 1]) {
        const x = lado * (5.6 + ((i * 7 + (lado > 0 ? 3 : 0)) % 5) * 1.1);
        dibujarArbol3D(m3, x, z, biomaArb, (i + (lado > 0 ? 1 : 0)) % 2);
      }
    }

    // Lugares especiales: puente, molino, farolillos, meta
    dibujarLugares3D(m3, tiempo, duracion);
  }

  function dibujarArbol3D(m3, x, z, bioma, variante) {
    if (bioma === 0) {
      // Abeto
      box(m3, "cilindro", x, 0.9, z, 0.42, 1.8, 0.42, COLOR_MADERA_OSC);
      const pisos = variante === 0 ? 3 : 4;
      for (let p = 0; p < pisos; p++) {
        const w = (2.4 - p * 0.45) * (variante === 0 ? 1.0 : 0.88);
        const y = 1.6 + p * 0.95;
        box(m3, "cono", x, y, z, w, 1.5, w, p % 2 ? hex("#28643f") : hex("#1e5032"));
      }
    } else if (bioma === 1) {
      // Árbol redondo de campo
      box(m3, "cilindro", x, 1.0, z, 0.45, 2.0, 0.45, COLOR_MADERA);
      const copa = hex("#65a63e");
      const luz = hex("#9ad058");
      box(m3, "esfera", x, 2.7, z, 2.5, 2.1, 2.5, copa);
      box(m3, "esfera", x - 0.65, 2.4, z + 0.3, 1.5, 1.3, 1.5, luz);
      box(m3, "esfera", x + 0.65, 2.3, z - 0.2, 1.4, 1.2, 1.4, copa);
      if (variante === 1) {
        box(m3, "esfera", x - 0.4, 2.9, z + 0.9, 0.35, 0.35, 0.35, hex("#ffc4d0"));
        box(m3, "esfera", x + 0.5, 2.5, z + 0.8, 0.35, 0.35, 0.35, hex("#ffc4d0"));
      }
    } else {
      // Atardecer: ciprés o pino mediterráneo
      if (variante === 0) {
        box(m3, "cilindro", x, 0.6, z, 0.32, 1.2, 0.32, hex("#362428"));
        box(m3, "cono", x, 2.6, z, 1.35, 3.8, 1.35, hex("#332642"));
        box(m3, "esfera", x, 1.8, z, 1.25, 2.2, 1.25, hex("#433256"));
      } else {
        box(m3, "cilindro", x, 1.5, z, 0.34, 3.0, 0.34, hex("#3d282c"));
        box(m3, "esfera", x, 3.1, z, 2.9, 0.95, 2.9, hex("#3c2b4a"));
        box(m3, "esfera", x + 0.25, 3.25, z, 2.2, 0.65, 2.2, hex("#e98c5c"), 0, 0, 0, 0.15, 0.18);
      }
    }
  }

  function dibujarLugares3D(m3, tiempo, duracion) {
    // Puente (20% carrera)
    const puenteZ = (0.2 * duracion - tiempo) * VELOCIDAD;
    if (puenteZ > -58 && puenteZ < 10) {
      box(m3, "cubo", 0, -0.01, -puenteZ, 40, 0.06, 5.2, hex("#3b8ca6"), 0, 0, 0, 0.4);
      box(m3, "cubo", 0, 0.08, -puenteZ, 6.8, 0.14, 5.6, COLOR_MADERA);
      for (const lado of [-1, 1]) {
        box(m3, "cubo", lado * 3.3, 0.65, -puenteZ, 0.16, 0.14, 5.6, COLOR_MADERA_CLARA);
        for (const pz of [-2.4, 0, 2.4]) {
          box(m3, "cubo", lado * 3.3, 0.36, -puenteZ + pz, 0.2, 0.72, 0.2, COLOR_MADERA_OSC);
        }
      }
    }

    // Molino (62% carrera, en la hierba)
    const molinoFase = 1 - (0.62 * duracion - tiempo) * 0.1;
    if (molinoFase >= 0 && molinoFase < 1.08) {
      const mz = -66 * (1 - molinoFase) + 6 * molinoFase;
      const mx = -7.8;
      box(m3, "cilindro", mx, 2.6, mz, 2.4, 5.2, 2.4, hex("#efe6d2"));
      box(m3, "cono", mx, 5.9, mz, 2.8, 1.7, 2.8, hex("#a8483a"));
      box(m3, "cubo", mx, 0.7, mz + 1.15, 0.7, 1.4, 0.2, COLOR_MADERA_OSC);
      const ejeY = 4.6;
      const ejeZ = mz + 1.35;
      box(m3, "esfera", mx, ejeY, ejeZ, 0.45, 0.45, 0.45, COLOR_MADERA_OSC);
      const giro = tiempo * 1.5;
      for (let a = 0; a < 4; a++) {
        const ang = giro + (a * Math.PI) / 2;
        const cx = mx + Math.cos(ang) * 1.45;
        const cy = ejeY + Math.sin(ang) * 1.45;
        box(m3, "cubo", cx, cy, ejeZ + 0.05, 2.5, 0.12, 0.08, COLOR_MADERA_OSC, 0, 0, ang);
        box(m3, "cubo", cx - Math.sin(ang) * 0.28, cy + Math.cos(ang) * 0.28, ejeZ + 0.02, 1.9, 0.48, 0.04, hex("#faf2e4"), 0, 0, ang);
      }
    }

    // Avenida de farolillos (74% a 93%)
    for (let i = 0; i < 8; i++) {
      const llegada = (0.74 + (0.19 * i) / 7) * duracion;
      const fase = 1 - (llegada - tiempo) * 0.1;
      if (fase < 0 || fase >= 1.06) continue;
      const fz = -66 * (1 - fase) + 6 * fase;
      for (const lado of [-1, 1]) {
        const fx = lado * 4.1;
        box(m3, "cilindro", fx, 1.6, fz, 0.14, 3.2, 0.14, hex("#2b1e26"));
        box(m3, "cubo", fx - lado * 0.4, 3.15, fz, 0.9, 0.1, 0.1, hex("#2b1e26"));
        const tono = i % 2 ? hex("#ffb35c") : hex("#ff7466");
        box(m3, "esfera", fx - lado * 0.78, 2.82, fz, 0.45, 0.56, 0.45, tono, 0, 0, 0, 0.0, 0.85);
      }
    }

    // Arco de META
    const metaZ = -(duracion - tiempo) * VELOCIDAD;
    if (metaZ > -58 && metaZ < 4) {
      for (const lado of [-1, 1]) {
        box(m3, "cilindro", lado * 3.4, 2.5, metaZ, 0.35, 5.0, 0.35, hex("#e9edf5"));
      }
      box(m3, "cubo", 0, 4.7, metaZ, 7.2, 0.95, 0.42, hex("#fff6dc"));
      for (let c = 0; c < 12; c++) {
        const cx = -3.0 + (6.0 * (c + 0.5)) / 12;
        box(m3, "cubo", cx, 4.95, metaZ + 0.22, 0.48, 0.32, 0.05, c % 2 ? COLOR_NEGRO : COLOR_BLANCO);
        box(m3, "cubo", cx, 4.45, metaZ + 0.22, 0.48, 0.32, 0.05, c % 2 ? COLOR_BLANCO : COLOR_NEGRO);
      }
      for (let b = 0; b < 9; b++) {
        const bx = -2.8 + (5.6 * b) / 8;
        const osc = Math.sin(tiempo * 5 + b) * 0.1;
        box(m3, "cono", bx, 3.95, metaZ + osc, 0.45, 0.55, 0.12, COLOR_BANDERINES[b % COLOR_BANDERINES.length], Math.PI, 0, 0);
      }
    }
  }

  // --- Obstáculos 3D (los 22 aspectos) --------------------------------------

  function dibujarObstaculo3D(m3, obs, tiempo) {
    const z = -(obs.llegada - tiempo) * VELOCIDAD;
    if (z < -60 || z > 6) return;
    const x = obs.transversal ? 0 : (obs.carril - 1) * ANCHO_CARRIL;
    // Sombra base
    const sw = obs.transversal ? 6.0 : 1.5;
    box(m3, "disco", x, 0.04, z, sw, 1, 1.3, [0.15, 0.10, 0.13]);

    switch (obs.aspecto) {
      case "barril":
        box(m3, "cilindro", x, 0.82, z, 1.35, 1.64, 1.35, hex("#9a643c"));
        box(m3, "cilindro", x, 0.42, z, 1.42, 0.16, 1.42, hex("#60727a"), 0, 0, 0, 0.4);
        box(m3, "cilindro", x, 1.24, z, 1.42, 0.16, 1.42, hex("#60727a"), 0, 0, 0, 0.4);
        box(m3, "octaedro", x, 0.82, z + 0.68, 0.45, 0.45, 0.15, COLOR_ORO);
        break;
      case "seta":
        box(m3, "cilindro", x, 0.55, z, 0.72, 1.1, 0.72, hex("#f3e6c8"));
        box(m3, "esfera", x, 1.22, z, 1.75, 0.92, 1.75, hex("#dc443c"), 0, 0, 0, 0.25);
        for (const [lx, ly, lz] of [[-0.45, 1.42, 0.4], [0.42, 1.45, 0.35], [0, 1.56, -0.35], [-0.2, 1.35, -0.5]]) {
          box(m3, "esfera", x + lx, ly, z + lz, 0.28, 0.22, 0.28, COLOR_BLANCO);
        }
        break;
      case "tocon":
        box(m3, "cilindro", x, 0.62, z, 1.35, 1.24, 1.35, COLOR_MADERA);
        box(m3, "cilindro", x, 1.24, z, 1.24, 0.08, 1.24, hex("#e0b57a"));
        box(m3, "cilindro", x - 0.7, 0.2, z + 0.3, 0.2, 0.4, 0.2, hex("#f2e6cc"));
        box(m3, "esfera", x - 0.7, 0.42, z + 0.3, 0.42, 0.22, 0.42, COLOR_ROJO);
        break;
      case "cajas":
        box(m3, "cubo", x, 0.45, z, 1.45, 0.9, 1.25, COLOR_MADERA_CLARA);
        box(m3, "cubo", x + 0.06, 1.25, z, 1.05, 0.75, 0.98, hex("#b37d41"), 0, 0.22, 0);
        break;
      case "fardo":
        box(m3, "cilindro", x, 0.75, z, 1.45, 1.25, 1.45, hex("#e2bd5c"), Math.PI / 2, 0, 0);
        box(m3, "cilindro", x, 0.75, z, 1.48, 0.14, 1.48, hex("#a8393a"), Math.PI / 2, 0, 0);
        break;
      case "calabaza":
        for (const gx of [-0.36, 0.36, 0]) {
          box(m3, "esfera", x + gx, 0.62, z, 1.15, 1.18, 1.2, gx === 0 ? hex("#ef8e32") : hex("#c9661f"), 0, 0, 0, 0.2);
        }
        box(m3, "cilindro", x, 1.28, z, 0.18, 0.35, 0.18, COLOR_VERDE_HOJA, 0, 0, -0.2);
        break;
      case "roca":
        box(m3, "octaedro", x, 0.62, z, 1.75, 1.35, 1.55, COLOR_PIEDRA, 0.2, 0.4, 0.1);
        box(m3, "octaedro", x + 0.45, 0.45, z + 0.25, 0.9, 0.9, 0.9, COLOR_PIEDRA_OSC, 0, 0.9, 0);
        break;
      case "vasija":
        box(m3, "esfera", x, 0.68, z, 1.35, 1.28, 1.35, hex("#c4643a"), 0, 0, 0, 0.25);
        box(m3, "cilindro", x, 1.34, z, 0.65, 0.26, 0.65, hex("#9c4528"));
        box(m3, "cilindro", x, 0.72, z, 1.38, 0.16, 1.38, hex("#f0c27a"));
        break;
      case "piedras":
        box(m3, "esfera", x, 0.34, z, 1.6, 0.68, 1.3, COLOR_PIEDRA_OSC);
        box(m3, "esfera", x, 0.85, z, 1.2, 0.52, 1.0, COLOR_PIEDRA);
        box(m3, "esfera", x, 1.28, z, 0.8, 0.42, 0.72, hex("#947f91"));
        break;
      case "tronco":
        box(m3, "cilindro", x, 0.38, z, 0.75, 5.8, 0.75, COLOR_MADERA, 0, 0, Math.PI / 2);
        box(m3, "cilindro", x + 2.9, 0.38, z, 0.72, 0.08, 0.72, hex("#deb276"), 0, 0, Math.PI / 2);
        box(m3, "esfera", x - 0.8, 0.88, z, 0.45, 0.35, 0.4, COLOR_VERDE_HOJA);
        break;
      case "troncos":
        box(m3, "cilindro", x - 1.45, 0.32, z, 0.62, 2.7, 0.62, COLOR_MADERA, 0, 0, Math.PI / 2);
        box(m3, "cilindro", x + 1.45, 0.32, z, 0.62, 2.7, 0.62, COLOR_MADERA, 0, 0, Math.PI / 2);
        box(m3, "cilindro", x, 0.78, z, 0.62, 3.4, 0.62, COLOR_MADERA_CLARA, 0, 0, Math.PI / 2);
        break;
      case "cerca":
        box(m3, "cubo", x, 0.32, z, 5.8, 0.14, 0.12, hex("#efe6d2"));
        box(m3, "cubo", x, 0.72, z, 5.8, 0.14, 0.12, hex("#efe6d2"));
        for (let i = 0; i < 9; i++) {
          const ex = -2.7 + (5.4 * i) / 8;
          box(m3, "cubo", x + ex, 0.48, z, 0.22, 0.96, 0.14, COLOR_BLANCO);
        }
        break;
      case "fardos":
        for (let i = 0; i < 4; i++) {
          const fx = -2.1 + i * 1.4;
          box(m3, "cubo", x + fx, 0.44, z, 1.25, 0.88, 0.85, hex("#e0bb58"));
          box(m3, "cubo", x + fx, 0.44, z, 0.12, 0.9, 0.88, hex("#a3393a"));
        }
        break;
      case "barrera":
        for (const lx of [-2.3, 2.3]) {
          box(m3, "cubo", x + lx, 0.42, z, 0.18, 0.85, 0.55, COLOR_MADERA_OSC);
        }
        for (let i = 0; i < 7; i++) {
          const bx = -2.4 + i * 0.8;
          box(m3, "cubo", x + bx, 0.78, z, 0.8, 0.34, 0.18, i % 2 ? COLOR_ROJO : COLOR_BLANCO);
        }
        break;
      case "abrevadero":
        box(m3, "cubo", x, 0.45, z, 5.6, 0.68, 0.92, COLOR_MADERA);
        box(m3, "cubo", x, 0.78, z, 5.3, 0.08, 0.72, hex("#5fb0d8"), 0, 0, 0, 0.5);
        break;
      case "muro":
        box(m3, "cubo", x, 0.45, z, 5.8, 0.9, 0.85, COLOR_PIEDRA_OSC);
        box(m3, "cubo", x, 0.92, z, 5.9, 0.18, 0.95, hex("#9a8296"));
        break;
      case "rama":
        for (const lx of [-2.8, 2.8]) {
          box(m3, "cilindro", x + lx, 1.3, z, 0.32, 2.6, 0.32, COLOR_MADERA_OSC);
        }
        box(m3, "cilindro", x, 2.45, z, 0.34, 5.8, 0.34, COLOR_MADERA, 0, 0, Math.PI / 2);
        for (let i = 0; i < 7; i++) {
          const hx = -2.2 + i * 0.73;
          const osc = Math.sin(tiempo * 3 + i) * 0.08;
          box(m3, "esfera", x + hx + osc, 2.15 - (i % 2) * 0.16, z, 0.58, 0.52, 0.58, COLOR_VERDE_HOJA);
        }
        break;
      case "letrero":
        for (const lx of [-2.8, 2.8]) {
          box(m3, "cubo", x + lx, 1.3, z, 0.28, 2.6, 0.28, COLOR_MADERA_OSC);
        }
        box(m3, "cubo", x, 2.55, z, 5.9, 0.32, 0.28, COLOR_MADERA);
        box(m3, "cubo", x + Math.sin(tiempo * 2.2) * 0.12, 1.95, z, 2.3, 0.68, 0.14, COLOR_ORO_CLARO);
        break;
      case "tuberia":
        for (const lx of [-2.8, 2.8]) {
          box(m3, "cilindro", x + lx, 1.25, z, 0.36, 2.5, 0.36, hex("#668d92"), 0, 0, 0, 0.35);
        }
        box(m3, "cilindro", x, 2.48, z, 0.38, 5.8, 0.38, hex("#668d92"), 0, 0, Math.PI / 2, 0.35);
        box(m3, "esfera", x, 1.98, z, 0.65, 0.65, 0.2, hex("#e7b44e"));
        break;
      case "banderines":
        for (const lx of [-2.8, 2.8]) {
          box(m3, "cilindro", x + lx, 1.25, z, 0.24, 2.5, 0.24, hex("#e9e2d0"));
        }
        box(m3, "cilindro", x, 2.48, z, 0.16, 5.8, 0.16, hex("#6e6250"), 0, 0, Math.PI / 2);
        for (let i = 0; i < 8; i++) {
          const bx = -2.4 + (4.8 * i) / 7;
          const osc = Math.sin(tiempo * 7 + i) * 0.14;
          box(m3, "cono", x + bx, 2.15, z + osc, 0.45, 0.55, 0.14, COLOR_BANDERINES[i % COLOR_BANDERINES.length], Math.PI + osc, 0, 0);
        }
        break;
      case "farolillos":
        for (const lx of [-2.8, 2.8]) {
          box(m3, "cubo", x + lx, 1.25, z, 0.26, 2.5, 0.26, hex("#4a3236"));
        }
        box(m3, "cubo", x, 2.48, z, 5.9, 0.28, 0.28, hex("#5e3f40"));
        for (let i = 0; i < 5; i++) {
          const fx = -2.1 + i * 1.05;
          const osc = Math.sin(tiempo * 2.6 + i * 1.3) * 0.15;
          box(m3, "esfera", x + fx + osc, 2.02, z, 0.44, 0.58, 0.44, i % 2 ? hex("#ffcf5a") : hex("#ff8a5c"), 0, 0, 0, 0.0, 0.9);
        }
        break;
      case "arco_piedra":
      default:
        for (const lx of [-2.8, 2.8]) {
          box(m3, "cubo", x + lx, 1.25, z, 0.52, 2.5, 0.52, COLOR_PIEDRA);
          box(m3, "cubo", x + lx, 0.2, z, 0.72, 0.4, 0.72, COLOR_PIEDRA_OSC);
        }
        box(m3, "cubo", x, 2.45, z, 6.1, 0.55, 0.56, COLOR_PIEDRA);
        box(m3, "cubo", x, 2.5, z, 1.1, 0.65, 0.62, hex("#efa778"));
        break;
    }
  }

  function dibujarMoneda3D(m3, moneda, tiempo) {
    const z = -(moneda.llegada - tiempo) * VELOCIDAD;
    if (z < -60 || z > 6) return;
    const x = (moneda.carril - 1) * ANCHO_CARRIL;
    const y = 0.75 + Math.sin(tiempo * 4 + moneda.llegada) * 0.14;
    const giro = tiempo * 4.5 + moneda.llegada * 3;
    box(m3, "disco", x, 0.04, z, 0.7, 1, 0.7, [0.16, 0.11, 0.13]);
    box(m3, "cilindro", x, y, z, 0.78, 0.16, 0.78, COLOR_ORO, Math.PI / 2, giro, 0, 0.55, 0.15);
    box(m3, "cilindro", x, y, z, 0.52, 0.19, 0.52, COLOR_ORO_CLARO, Math.PI / 2, giro, 0, 0.7, 0.25);
  }

  // --- 18 Avatares 3D estilo Funko Pop / Anime Chibi (incluye Dash #17) ---

  function dibujarAvatar3D(m3, opts) {
    const {
      indice, x, y, z, tiempo, agachado, saltando,
      colorPista, deFrente = false, saludar = false,
      giroY = 0, escala = 1.0, celebracion = "", brazos = null,
      nivelRacha = 0, golpe = false, fiesta = 0, ganador = false,
    } = opts;
    const pal = AVATARES[indice] || AVATARES[0];
    const humano = indice === 3 || indice === 8 || indice === 9 || indice === 10;
    const paso = Math.sin(tiempo * 17);
    const vaiven = Math.sin(tiempo * (celebracion === "cola" ? 26 : 9)) * 0.25;
    const esDash = indice === 17;

    // Sombra en el suelo
    if (y >= -0.01) {
      const shScale = Math.max(0.45, 1 - y * 0.22) * escala;
      box(m3, "disco", x, 0.045, z, 1.15 * shScale, 1, 0.9 * shScale, [0.12, 0.09, 0.12]);
    }

    // Estela y pisadas de racha
    if (nivelRacha >= 1 && !saltando && y < 0.08) {
      for (const lado of [-1, 1]) {
        const apoyo = Math.max(0, paso * lado);
        if (apoyo > 0.2) {
          box(m3, "disco", x + lado * 0.24 * escala, 0.055, z + 0.12, 0.34 * apoyo, 1, 0.34 * apoyo, mezclar(colorPista, COLOR_BLANCO, 0.45), 0, 0, 0, 0, 0.7);
        }
      }
    }
    if (nivelRacha >= 2) {
      for (let i = 0; i < 6; i++) {
        const lado = i % 2 ? 1 : -1;
        const edad = (tiempo * 2.6 + i / 6) % 1;
        box(m3, "cubo", x + lado * (0.55 + Math.floor(i / 2) * 0.14), y + 0.85 - edad * 0.45, z + 0.3 + edad * 1.4, 0.07, 0.07, 0.42, mezclar(colorPista, COLOR_BLANCO, 0.4), 0, 0, 0, 0, 0.8);
      }
    }

    // Estrellas de choque
    if (golpe) {
      for (let i = 0; i < 5; i++) {
        const a = (i * Math.PI * 2) / 5 + tiempo * 8;
        box(m3, "octaedro", x + Math.cos(a) * 0.7, y + 1.9, z + Math.sin(a) * 0.55, 0.2, 0.2, 0.2, COLOR_ORO_CLARO, 0, tiempo * 6, 0, 0.4, 0.85);
      }
    }

    // Confeti 3D
    if ((fiesta > 0 && ganador) || (fiesta > 0 && fiesta < 1.3)) {
      const edad = fiesta % 1.35;
      for (let i = 0; i < 12; i++) {
        const a = (i * Math.PI * 2) / 12 + indice;
        const f = 1.4 + ((i * 37) % 10) * 0.1;
        const cx = x + Math.cos(a) * f * edad;
        const cy = y + 1.95 + Math.sin(a) * f * edad * 0.6 - 1.6 * edad * edad;
        const cz = z + Math.sin(a * 1.7) * 0.6 * edad;
        box(m3, "cubo", cx, cy, cz, 0.13, 0.13, 0.04, COLOR_BANDERINES[i % COLOR_BANDERINES.length], edad * 8, i, edad * 5, 0.1, 0.5);
      }
    }

    // Matriz base del avatar (frente hacia -Z; deFrente gira PI)
    const ry = deFrente ? Math.PI + giroY : giroY;
    const squ = agachado ? 0.68 : 1.0;
    const mBase = Mat4.trs(x, y, z, 0, ry, 0, escala, escala, escala);

    function part(geo, lx, ly, lz, sx, sy, sz, col, rx = 0, lry = 0, rz = 0, gloss = 0.20, em = 0.0) {
      const mLocal = Mat4.trs(lx, ly, lz, rx, lry, rz, sx, sy, sz);
      m3.dibujar(geo, Mat4.mul(mBase, mLocal), col, gloss, em);
    }

    function brazoConMano(bx, by, bz, rx, rz, armLen, colManga, colMano) {
      const mArm = Mat4.mul(mBase, Mat4.trs(bx, by, bz, rx, 0, rz, 1, 1, 1));
      m3.dibujar("capsula", Mat4.mul(mArm, Mat4.trs(0, -armLen * 0.35, 0, 0, 0, 0, 0.19, armLen, 0.19)), colManga, 0.18, 0);
      m3.dibujar("esfera", Mat4.mul(mArm, Mat4.trs(0, -armLen * 0.80, 0, 0, 0, 0, 0.17, 0.17, 0.17)), colMano, 0.22, 0);
    }

    function ojoFunko(ox, oy, oz, radio = 0.155) {
      part("esfera", ox, oy, oz, radio, radio * 1.12, radio * 0.56, hex("#0e1017"), 0, 0, 0, 0.90);
      part("esfera", ox - radio * 0.24, oy + radio * 0.26, oz - radio * 0.24, radio * 0.34, radio * 0.34, radio * 0.24, COLOR_BLANCO, 0, 0, 0, 0.2, 0.95);
    }

    function ceja(lado, cx, cy, cz, angulo = 0.20, col = pal.osc) {
      part("capsula", cx, cy, cz, 0.055, 0.19, 0.055, col, 0, 0, Math.PI / 2 + lado * angulo, 0.15);
    }

    // Aura de Guerrero (8): energía shonen nítida
    if (indice === 8) {
      const pulse = 1.0 + Math.sin(tiempo * 14) * 0.08 + (saltando ? 0.16 : 0);
      part("disco", 0, 0.07, 0, 1.38 * pulse, 1, 1.38 * pulse, hex("#59d4ff"), 0, 0, 0, 0.1, 0.72);
      for (let k = 0; k < 4; k++) {
        const a = (k * Math.PI) / 2 + tiempo * 4.5;
        part("octaedro", Math.cos(a) * 0.62, 0.34 + k * 0.24, Math.sin(a) * 0.52, 0.13, 0.22, 0.13, hex("#8ce8ff"), 0, a, 0, 0.2, 0.85);
      }
    }

    // Piernas + zapatillas deportivas personalizadas por personaje
    const at = ATAVIOS[indice] || ATAVIOS[0];
    const pantCol = at.pantalon;
    const teniCol = at.teni;
    for (const lado of [-1, 1]) {
      const swing = agachado ? 0 : (saltando ? -0.16 : paso * 0.22) * lado;
      const py = agachado ? 0.22 : 0.27 + Math.max(0, swing * 0.30);
      part("capsula", lado * 0.20, py, swing, 0.21, 0.42 * squ, 0.21, pantCol, swing * 1.3, 0, 0, 0.14);
      if (at.estilo === "track") {
        part("cubo", lado * 0.30, py, swing, 0.04, 0.30 * squ, 0.08, at.detalle, swing * 1.3, 0, 0, 0.14);
      }
      const footZ = swing * 1.15 - 0.05;
      part("squircle", lado * 0.20, 0.11, footZ, 0.27, 0.14, 0.34, teniCol, 0, 0, 0, 0.25);
      part("squircle", lado * 0.20, 0.055, footZ, 0.29, 0.07, 0.36, COLOR_BLANCO, 0, 0, 0, 0.30);
    }

    // Torso variado (18 atuendos distintos)
    const torsoY = 0.68 * squ;
    part("squircle", 0, torsoY, 0, 0.74, 0.64 * squ, 0.58, at.base, 0, 0, 0, 0.22);

    switch (at.estilo) {
      case "varsity":
        part("squircle", 0, torsoY - 0.01 * squ, -0.18, 0.24, 0.54 * squ, 0.28, at.detalle, 0, 0, 0, 0.18);
        for (const dy of [-0.14, 0.0, 0.14]) {
          part("esfera", 0, torsoY + dy * squ, -0.32, 0.06, 0.06, 0.05, at.acento, 0, 0, 0, 0.6);
        }
        break;
      case "hoodie":
        part("squircle", 0, torsoY - 0.15 * squ, -0.22, 0.44, 0.20 * squ, 0.18, at.detalle, 0, 0, 0, 0.18);
        for (const lado of [-1, 1]) {
          part("capsula", lado * 0.10, torsoY + 0.08 * squ, -0.29, 0.045, 0.24 * squ, 0.045, at.acento, 0, 0, 0, 0.2);
        }
        part("squircle", 0, torsoY + 0.20 * squ, 0.24, 0.48, 0.22 * squ, 0.22, at.detalle, 0, 0, 0, 0.18);
        break;
      case "denim":
        part("squircle", 0, torsoY - 0.01 * squ, -0.18, 0.34, 0.54 * squ, 0.28, at.detalle, 0, 0, 0, 0.18);
        for (const lado of [-1, 1]) {
          part("cubo", lado * 0.20, torsoY + 0.10 * squ, -0.27, 0.14, 0.14 * squ, 0.08, at.acento, 0, 0, 0, 0.25);
        }
        break;
      case "techwear":
        part("capsula", 0, torsoY + 0.02 * squ, -0.24, 0.085, 0.62 * squ, 0.14, at.detalle, 0, 0, 0.65, 0.35, 0.65);
        part("squircle", 0, torsoY + 0.06 * squ, 0.27, 0.44, 0.42 * squ, 0.22, pal.sombra, 0, 0, 0, 0.18);
        break;
      case "royal":
        part("squircle", 0, torsoY - 0.01 * squ, -0.18, 0.34, 0.54 * squ, 0.28, at.detalle, 0, 0, 0, 0.20);
        for (const lado of [-1, 1]) {
          part("capsula", lado * 0.16, torsoY + 0.04 * squ, -0.25, 0.055, 0.50 * squ, 0.10, at.acento, 0, 0, 0, 0.65);
        }
        break;
      case "cargo":
        part("squircle", 0, torsoY - 0.01 * squ, -0.17, 0.32, 0.54 * squ, 0.28, at.detalle, 0, 0, 0, 0.16);
        for (const lado of [-1, 1]) {
          part("squircle", lado * 0.22, torsoY - 0.08 * squ, -0.27, 0.17, 0.19 * squ, 0.10, at.acento, 0, 0, 0, 0.20);
        }
        break;
      case "hypebeast":
        part("capsula", 0, torsoY + 0.02 * squ, -0.24, 0.075, 0.64 * squ, 0.14, at.detalle, 0, 0, -0.68, 0.28);
        part("squircle", -0.18, torsoY - 0.10 * squ, -0.27, 0.22, 0.18 * squ, 0.12, at.detalle, 0, 0, -0.2, 0.30);
        part("cilindro", 0, torsoY + 0.18 * squ, -0.17, 0.36, 0.055, 0.28, at.acento, 0.35, 0, 0, 0.75);
        break;
      case "gabardina":
        part("cilindro", 0, torsoY + 0.24 * squ, 0, 0.58, 0.16 * squ, 0.52, at.detalle, 0, 0, 0, 0.20);
        for (const lado of [-1, 1]) {
          for (const dy of [-0.10, 0.06]) {
            part("esfera", lado * 0.10, torsoY + dy * squ, -0.30, 0.065, 0.065, 0.05, at.acento, 0, 0, 0, 0.65);
          }
        }
        break;
      case "shonen":
        part("squircle", 0, torsoY - 0.01 * squ, -0.18, 0.30, 0.52 * squ, 0.28, at.detalle, 0, 0, 0, 0.20);
        for (const lado of [-1, 1]) {
          part("capsula", lado * 0.12, torsoY + 0.04 * squ, -0.24, 0.07, 0.52 * squ, 0.12, hex("#261b69"), 0, 0, lado * 0.35, 0.22);
        }
        break;
      case "shinobi":
        for (const lado of [-1, 1]) {
          part("squircle", lado * 0.16, torsoY + 0.04 * squ, -0.24, 0.24, 0.42 * squ, 0.14, at.detalle, 0, 0, 0, 0.35);
        }
        for (const s of [-1, 1]) {
          part("cubo", s * 0.04, torsoY + 0.16 * squ, 0.29, 0.07, 0.90, 0.06, COLOR_NEGRO, 0, 0, s * 0.58, 0.3);
          part("capsula", s * 0.26, torsoY + 0.40 * squ, 0.29, 0.10, 0.22, 0.10, at.acento, 0, 0, s * 0.58, 0.2);
        }
        break;
      case "mecha":
        part("esfera", 0, torsoY + 0.06 * squ, -0.30, 0.20, 0.20, 0.08, at.acento, 0, 0, 0, 0.3, 0.95);
        for (const lado of [-1, 1]) {
          part("squircle", lado * 0.38, torsoY + 0.20 * squ, 0, 0.24, 0.18, 0.36, at.detalle, 0, 0, lado * -0.2, 0.35);
        }
        break;
      case "puffer":
        for (const dy of [-0.14, 0.02, 0.18]) {
          part("squircle", 0, torsoY + dy * squ, 0, 0.78, 0.16 * squ, 0.62, dy === 0.02 ? at.acento : at.base, 0, 0, 0, 0.32);
        }
        part("capsula", 0, torsoY, -0.27, 0.055, 0.52 * squ, 0.10, at.detalle, 0, 0, 0, 0.4);
        break;
      case "rayas":
        for (const dy of [-0.12, 0.10]) {
          part("squircle", 0, torsoY + dy * squ, 0, 0.76, 0.12 * squ, 0.60, at.detalle, 0, 0, 0, 0.18);
        }
        break;
      case "haori":
        part("squircle", 0, torsoY - 0.01 * squ, -0.18, 0.34, 0.54 * squ, 0.28, at.detalle, 0, 0, 0, 0.18);
        for (const lado of [-1, 1]) {
          part("capsula", lado * 0.15, torsoY + 0.02 * squ, -0.24, 0.08, 0.52 * squ, 0.12, at.acento, 0, 0, 0, 0.25);
        }
        break;
      case "track":
        part("capsula", 0, torsoY, -0.24, 0.05, 0.52 * squ, 0.12, at.detalle, 0, 0, 0, 0.35);
        for (const lado of [-1, 1]) {
          part("squircle", lado * 0.31, torsoY + 0.20 * squ, 0, 0.18, 0.14, 0.40, at.detalle, 0, 0, lado * -0.2, 0.22);
        }
        break;
      case "biker":
        part("squircle", 0, torsoY - 0.01 * squ, -0.18, 0.30, 0.52 * squ, 0.28, at.detalle, 0, 0, 0, 0.20);
        part("capsula", 0.06, torsoY + 0.02 * squ, -0.24, 0.05, 0.56 * squ, 0.12, at.acento, 0, 0, -0.45, 0.75);
        break;
      case "arnes":
        part("squircle", 0, torsoY - 0.01 * squ, -0.17, 0.34, 0.54 * squ, 0.28, at.detalle, 0, 0, 0, 0.20);
        for (const s of [-1, 1]) {
          part("capsula", 0, torsoY + 0.01 * squ, -0.24, 0.065, 0.58 * squ, 0.12, at.acento, 0, 0, s * 0.65, 0.30);
        }
        break;
      case "flutter":
      default:
        part("squircle", 0, torsoY - 0.01 * squ, -0.17, 0.42, 0.54 * squ, 0.30, at.detalle, 0, 0, 0, 0.20);
        part("octaedro", 0, torsoY + 0.13 * squ, -0.31, 0.12, 0.14, 0.06, hex("#7ad7ff"), 0, 0, 0, 0.4, 0.45);
        part("cono", 0, torsoY + 0.02 * squ, 0.22, 0.48, 0.50 * squ, 0.24, at.acento, 0.22, 0, 0, 0.2);
        break;
    }

    // Cinturón personalizado (faja roja en haori, turquesa en shonen, oscuro en el resto)
    const cintCol = at.estilo === "haori" ? at.acento : at.estilo === "shonen" ? at.acento : hex("#141923");
    part("squircle", 0, 0.44 * squ, 0, 0.75, 0.10, 0.59, cintCol, 0, 0, 0, 0.25);

    // Identificador de pista elegante en el cuello
    part("cilindro", 0, 0.96 * squ, 0, 0.46, 0.10, 0.44, colorPista, 0, 0, 0, 0.2, 0.10);
    part("capsula", 0.14, 0.88 * squ, 0.24, 0.11, 0.26, 0.08, colorPista, 0.35, 0, -0.35, 0.2, 0.10);

    // Brazos articulados desde el hombro + manos/alas
    if (celebracion === "alas" || esDash) {
      const batido = Math.sin(tiempo * (esDash ? 24 : 12)) * 0.42;
      const alaCol = esDash ? at.manga : pal.pelaje;
      const alaCla = esDash ? hex("#7ad7ff") : pal.claro;
      for (const lado of [-1, 1]) {
        const b = brazos ? brazos[lado === -1 ? 0 : 1] : null;
        const rotZ = b ? Math.max(-0.9, Math.min(0.9, (-b[3] - 28) * 0.035)) : batido * lado;
        part("capsula", lado * 0.48, torsoY + 0.12 * squ, 0.03, 0.22, 0.60, 0.28, alaCol, 0, 0, Math.PI / 2 + rotZ, 0.22);
        part("esfera", lado * 0.56, torsoY + 0.13 * squ, 0.01, 0.38, 0.13, 0.22, alaCla, 0, 0, rotZ, 0.25);
      }
    } else {
      const manoCol = humano ? pal.claro : pal.pelaje;
      const mangaCol = at.manga;
      for (const lado of [-1, 1]) {
        const b = brazos ? brazos[lado === -1 ? 0 : 1] : null;
        let rx = (saltando ? -0.55 : -paso * 0.45) * lado;
        let rz = lado * 0.32;
        if (saludar && lado === 1) {
          rz = 2.15 + Math.sin(tiempo * 11) * 0.22;
          rx = 0;
        } else if (celebracion === "brazos" || celebracion === "balanceo") {
          rz = lado * (2.35 + Math.sin(tiempo * 8 + lado) * 0.18);
          rx = 0;
        } else if (celebracion === "baile") {
          const arriba = (Math.floor(tiempo * 3) + (lado > 0 ? 1 : 0)) % 2 === 0;
          rz = lado * (arriba ? 2.1 : 0.6);
        } else if (b && !celebracion) {
          rz = lado * Math.max(0.2, Math.min(2.3, (-b[3] + 8) * 0.05));
          rx = 0;
        }
        const armLen = indice === 16 ? 0.34 : 0.44;
        brazoConMano(lado * 0.42, torsoY + 0.18 * squ, 0, rx, rz, armLen, mangaCol, indice === 10 ? pal.sombra : manoCol);
      }
    }

    // Colas estilizadas
    if (!humano) {
      if (indice === 0 || indice === 1 || indice === 4 || indice === 13) {
        const cCol = indice === 13 ? pal.pelaje : pal.sombra;
        part("capsula", vaiven, 0.48 * squ, 0.38, indice === 13 ? 0.28 : 0.16, 0.56, indice === 13 ? 0.28 : 0.16, cCol, 0.85, 0, vaiven);
        if (indice === 13 || indice === 4) {
          part("esfera", vaiven * 1.25, 0.65 * squ, 0.58, 0.26, 0.26, 0.26, indice === 13 ? pal.claro : hex("#6e3820"));
        }
      } else if (indice === 2) {
        part("capsula", vaiven, 0.42 * squ, 0.38, 0.09, 0.58, 0.09, hex("#eb99ad"), 1.0, 0, vaiven);
      } else if (indice === 6 || indice === 14 || indice === 15) {
        part("esfera", 0, 0.44 * squ, 0.34, 0.22, 0.22, 0.22, indice === 15 ? COLOR_BLANCO : pal.sombra);
      } else if (indice === 16) {
        part("cono", vaiven * 0.45, 0.44 * squ, 0.54, 0.40, 0.84, 0.40, pal.pelaje, 1.3, 0, vaiven);
        part("cono", vaiven * 0.4, 0.62 * squ, 0.48, 0.14, 0.24, 0.14, hex("#f3a83b"), 0.4, 0, 0);
      } else if (esDash) {
        part("cono", 0, 0.44 * squ, 0.34, 0.34, 0.36, 0.20, pal.sombra, 1.1, 0, 0);
      }
    }

    // Cabeza Funko Pop Squircle (ancha, estilizada, vinilo coleccionable)
    const cabY = agachado ? 1.05 : 1.44;
    const cabCol = (indice === 3 || indice === 8) ? pal.claro : pal.pelaje;
    if (indice === 10) {
      // Robot Mecha Pop
      part("squircle", 0, cabY, 0, 1.06, 0.84, 0.90, pal.pelaje, 0, 0, 0, 0.35);
      for (const lado of [-1, 1]) {
        part("cilindro", lado * 0.55, cabY, 0, 0.26, 0.10, 0.26, pal.sombra, 0, 0, Math.PI / 2, 0.3);
      }
      part("squircle", 0, cabY + 0.02, -0.43, 0.80, 0.40, 0.14, hex("#101724"), 0, 0, 0, 0.85);
      for (const lado of [-1, 1]) {
        part("cubo", lado * 0.19, cabY + 0.02, -0.50, 0.18, 0.10, 0.04, hex("#4fefff"), 0, 0, lado * 0.18, 0.3, 0.98);
      }
      part("capsula", 0, cabY + 0.52, 0, 0.06, 0.28, 0.06, pal.sombra, 0, 0, 0, 0.4);
      part("esfera", 0, cabY + 0.68, 0, 0.16, 0.16, 0.16, Math.sin(tiempo * 6) > 0 ? hex("#4fefff") : COLOR_ROJO, 0, 0, 0, 0.3, 0.95);
      return;
    }

    part("squircle", 0, cabY, 0, 1.12, 0.90, 0.96, cabCol, 0, 0, 0, 0.22);

    // Rasgos faciales y accesorios de cabeza
    if (indice === 0) {
      part("esfera", -0.22, cabY + 0.04, -0.42, 0.28, 0.28, 0.14, pal.sombra);
    }
    if (indice === 3) {
      // Peinado anime asimétrico + audífonos gamer con aro cian
      part("squircle", 0, cabY + 0.22, 0.06, 1.08, 0.52, 0.90, hex("#3c2a24"));
      part("squircle", 0, cabY + 0.03, 0.20, 1.04, 0.76, 0.72, hex("#3c2a24"));
      for (const [fx, fy, fz, fr, fs] of [
        [-0.36, 0.24, -0.36, 0.45, 0.24], [-0.14, 0.31, -0.40, 0.35, 0.28],
        [0.10, 0.33, -0.40, 0.25, 0.28], [0.32, 0.26, -0.36, -0.30, 0.24],
      ]) {
        part("cono", fx, cabY + fy, fz, fs, 0.34, fs * 0.75, hex("#3c2a24"), -0.35, 0, fr + Math.PI);
      }
      // Audífonos sobre las orejas y diadema superior
      for (const lado of [-1, 1]) {
        part("cilindro", lado * 0.58, cabY + 0.02, 0.02, 0.28, 0.12, 0.28, hex("#1a202c"), 0, 0, Math.PI / 2, 0.4);
        part("cilindro", lado * 0.62, cabY + 0.02, 0.02, 0.19, 0.08, 0.19, hex("#4fefff"), 0, 0, Math.PI / 2, 0.3, 0.7);
      }
      part("squircle", 0, cabY + 0.48, 0.02, 1.18, 0.10, 0.18, hex("#1a202c"), 0, 0, 0, 0.4);
    }
    if (indice === 8) {
      // Cabello shonen plateado con puntas dinámicas + flequillo + cinta roja
      part("squircle", 0, cabY + 0.22, 0.06, 1.08, 0.52, 0.88, hex("#e8f0ff"));
      part("squircle", 0, cabY + 0.03, 0.20, 1.02, 0.74, 0.70, hex("#e8f0ff"));
      for (let k = -2; k <= 2; k++) {
        part("cono", k * 0.17, cabY + 0.24 - Math.abs(k) * 0.02, -0.42, 0.20, 0.28, 0.18, hex("#e8f0ff"), -0.25, 0, Math.PI - k * 0.15);
        part("cono", k * 0.20, cabY + 0.52 - Math.abs(k) * 0.06, 0.04, 0.24, 0.46, 0.24, hex("#e8f0ff"), 0, 0, -k * 0.32);
      }
    }
    if (indice === 9) {
      // Abertura táctica estrecha en capucha del ninja
      part("squircle", 0, cabY + 0.02, -0.42, 0.72, 0.26, 0.18, pal.claro);
    }
    if (indice === 8 || indice === 9) {
      part("squircle", 0, cabY + 0.19, 0, 1.15, 0.12, 0.99, hex("#e44b54"), 0, 0, 0, 0.2);
      part("capsula", 0.28, cabY + 0.12, 0.58 + vaiven * 0.15, 0.11, 0.42, 0.09, hex("#e44b54"), -0.5, vaiven, 0);
    }
    if (indice === 7) {
      for (const lado of [-1, 1]) {
        part("esfera", lado * 0.20, cabY, -0.41, 0.42, 0.44, 0.16, pal.claro);
      }
    }
    if (indice === 11) {
      for (const lado of [-1, 1]) {
        part("esfera", lado * 0.18, cabY - 0.04, -0.42, 0.40, 0.48, 0.16, pal.claro);
      }
      // Gafas de esquí deportivas en la frente del pingüino
      part("squircle", 0, cabY + 0.26, 0, 1.15, 0.10, 0.99, hex("#1a202c"), 0, 0, 0, 0.3);
      part("squircle", 0, cabY + 0.27, -0.48, 0.74, 0.20, 0.14, hex("#ff8f3a"), 0, 0, 0, 0.85, 0.25);
    }
    if (indice === 13) {
      for (const lado of [-1, 1]) {
        part("cono", lado * 0.50, cabY - 0.06, -0.18, 0.24, 0.34, 0.24, pal.claro, 0, 0, lado * -1.15);
      }
    }
    if (indice === 14) {
      for (const lado of [-1, 1]) {
        part("squircle", lado * 0.23, cabY + 0.01, -0.43, 0.28, 0.32, 0.14, pal.sombra, 0, 0, lado * -0.22);
      }
    }

    // Ojos Funko brillantes + cejas con actitud
    if (indice === 12) {
      for (const lado of [-1, 1]) {
        part("squircle", lado * 0.28, cabY + 0.48, -0.26, 0.34, 0.32, 0.32, pal.pelaje);
        ojoFunko(lado * 0.28, cabY + 0.49, -0.41, 0.14);
        ceja(lado, lado * 0.28, cabY + 0.61, -0.41, -0.10, pal.osc);
      }
      for (const lado of [-1, 1]) {
        part("esfera", lado * 0.09, cabY - 0.05, -0.47, 0.055, 0.045, 0.045, pal.sombra);
      }
    } else if (indice === 9) {
      for (const lado of [-1, 1]) {
        ojoFunko(lado * 0.20, cabY + 0.02, -0.48, 0.13);
        ceja(lado, lado * 0.20, cabY + 0.12, -0.49, 0.28, COLOR_NEGRO);
      }
    } else if (indice === 16) {
      part("squircle", 0, cabY - 0.10, -0.46, 0.56, 0.32, 0.42, pal.claro);
      for (const lado of [-1, 1]) {
        ojoFunko(lado * 0.23, cabY + 0.10, -0.45, 0.15);
        ceja(lado, lado * 0.24, cabY + 0.22, -0.46, 0.24, pal.sombra);
        part("esfera", lado * 0.12, cabY - 0.04, -0.66, 0.06, 0.05, 0.05, pal.sombra);
      }
    } else {
      const oy = indice === 7 || indice === 14 || esDash ? cabY : cabY + 0.01;
      const oz = (indice === 7 || indice === 11 || indice === 14) ? -0.47 : -0.46;
      const angCeja = indice === 7 || indice === 8 || indice === 14 || indice === 4 ? 0.24 : indice === 1 || indice === 13 || indice === 15 ? 0.18 : 0.12;
      for (const lado of [-1, 1]) {
        ojoFunko(lado * 0.23, oy, oz, 0.16);
        ceja(lado, lado * 0.23, oy + 0.14, oz - 0.01, angCeja, indice === 8 ? hex("#637494") : indice === 14 ? COLOR_BLANCO : pal.osc);
      }
    }

    // Hocicos / picos estilizados (sin mejillas rosas infantiles)
    if (indice === 5) {
      part("capsula", 0, cabY - 0.16, -0.50, 0.19, 0.42, 0.19, pal.pelaje, 0.55, 0, 0);
      part("esfera", 0.04, cabY - 0.28, -0.64, 0.18, 0.16, 0.16, pal.claro);
      for (const lado of [-1, 1]) {
        part("cono", lado * 0.20, cabY - 0.16, -0.49, 0.09, 0.24, 0.09, hex("#fbf3d8"), 1.2, lado * 0.2, 0);
      }
    } else if (esDash) {
      part("squircle", 0, cabY - 0.09, -0.49, 0.24, 0.14, 0.22, hex("#b5793d"), 0, 0, 0, 0.28);
      for (const [fx, fy, fr] of [[-0.08, 0.49, -0.18], [0.02, 0.54, 0.08], [0.12, 0.48, 0.28]]) {
        part("capsula", fx, cabY + fy, 0.06, 0.10, 0.25, 0.10, hex("#64ccff"), -0.35, 0, fr);
      }
    } else if (indice === 7 || indice === 11) {
      part("cono", 0, cabY - 0.09, -0.50, 0.18, 0.24, 0.20, hex("#f59e38"), -Math.PI / 2, 0, 0, 0.35);
    } else if (!humano && indice !== 12 && indice !== 16) {
      part("squircle", 0, cabY - 0.12, -0.45, 0.44, 0.25, 0.24, pal.claro);
      const narizCol = (indice === 2 || indice === 15) ? hex("#e88a9e") : pal.osc;
      part("squircle", 0, cabY - 0.05, -0.56, 0.14, 0.09, 0.09, narizCol, 0, 0, 0, 0.65);
    }

    // Orejas / melena / púas estilizadas
    if (indice === 0) {
      for (const lado of [-1, 1]) {
        part("capsula", lado * 0.56, cabY - 0.04, 0, 0.22, 0.52, 0.24, pal.sombra, 0, 0, lado * -0.18);
      }
    } else if (indice === 1 || indice === 13 || indice === 7) {
      for (const lado of [-1, 1]) {
        part("cono", lado * 0.34, cabY + 0.52, 0, 0.28, 0.40, 0.24, pal.pelaje, 0, 0, lado * -0.22);
        if (indice !== 7) {
          part("cono", lado * 0.34, cabY + 0.50, -0.05, 0.15, 0.24, 0.14, indice === 1 ? hex("#e07c92") : pal.claro, 0, 0, lado * -0.22);
        }
      }
      if (indice === 1) {
        // Aro metálico dorado en la oreja del gato callejero
        part("cilindro", 0.43, cabY + 0.48, -0.08, 0.12, 0.03, 0.12, COLOR_ORO, Math.PI / 2, 0, 0, 0.7);
      }
    } else if (indice === 2 || indice === 6 || indice === 14) {
      const er = indice === 2 ? 0.38 : 0.26;
      const ec = indice === 14 ? pal.sombra : pal.pelaje;
      for (const lado of [-1, 1]) {
        part("squircle", lado * 0.44, cabY + 0.42, 0, er, er, 0.16, ec);
        if (indice !== 14) {
          part("squircle", lado * 0.44, cabY + 0.42, -0.05, er * 0.55, er * 0.55, 0.10, indice === 2 ? hex("#384358") : pal.claro);
        }
      }
    } else if (indice === 4) {
      // Melena de león en puntas angulares tipo anime
      for (let k = 0; k < 12; k++) {
        const a = (k * Math.PI * 2) / 12;
        part("cono", Math.cos(a) * 0.54, cabY + Math.sin(a) * 0.48, 0.08, 0.34, 0.44, 0.26, hex("#8f4729"), 0, 0, a - Math.PI / 2);
      }
      for (const lado of [-1, 1]) {
        part("squircle", lado * 0.38, cabY + 0.42, -0.02, 0.20, 0.20, 0.14, pal.pelaje);
      }
    } else if (indice === 5) {
      for (const lado of [-1, 1]) {
        part("squircle", lado * 0.65, cabY + 0.02, 0.04, 0.50, 0.60, 0.16, pal.pelaje, 0, lado * -0.25, 0);
        part("squircle", lado * 0.65, cabY + 0.02, -0.02, 0.32, 0.40, 0.10, hex("#7d8b9e"), 0, lado * -0.25, 0);
      }
    } else if (indice === 15) {
      for (const lado of [-1, 1]) {
        const tilt = lado === 1 ? -0.34 : 0.10;
        part("capsula", lado * 0.26, cabY + 0.66, 0, 0.20, 0.70, 0.16, pal.pelaje, 0, 0, tilt);
        part("capsula", lado * 0.26, cabY + 0.66, -0.04, 0.10, 0.50, 0.10, hex("#2b3344"), 0, 0, tilt);
      }
      part("cilindro", 0.34, cabY + 0.76, -0.08, 0.13, 0.03, 0.13, COLOR_ORO, Math.PI / 2, 0, 0, 0.7);
    } else if (indice === 16) {
      for (const [cy, cz] of [[cabY + 0.50, 0], [cabY + 0.28, 0.44], [cabY - 0.10, 0.50]]) {
        part("cono", 0, cy, cz, 0.20, 0.30, 0.22, hex("#f3a83b"), 0.45, 0, 0);
      }
    }
  }

  // --- Podio 3D final -------------------------------------------------------

  function dibujarPodio3D(m3, estado) {
    const { w, h } = m3.ajustarTamano();
    const amb = ambientePara(0.85, estado.tema);
    m3.prepararVista(0, 0, w, h, [0, 2.55, 8.8], [0, 0.85, 0], amb, 44);
    box(m3, "cubo", 0, -0.5, 0, 30, 1, 30, hex("#16253b"));

    const escalones = [
      { idx: 0, x: 0, h: 1.5, col: COLOR_ORO },
      { idx: 1, x: -2.2, h: 1.05, col: hex("#d6dde8") },
      { idx: 2, x: 2.2, h: 0.78, col: hex("#e0a46b") },
    ];
    const t = performance.now() * 0.001;
    for (const e of escalones) {
      if (e.idx >= estado.podio.length) continue;
      const p = estado.podio[e.idx];
      const cel = p.celebracion || { elevacion: 0, desplazamiento: 0, giro: 1, de_frente: true, estilo: "" };
      const tiempoCel = t + e.idx * 0.3;
      const estilo = cel.estilo || "";
      let giroPodio = 0;
      if (estilo === "cola") {
        giroPodio = tiempoCel * 7.5;
      } else if (estilo === "giro") {
        giroPodio = ((tiempoCel % 1.2) / 1.2) * Math.PI * 4;
      }
      box(m3, "cubo", e.x, e.h / 2, 0, 1.75, e.h, 1.75, e.col, 0, 0, 0, 0.25);
      dibujarAvatar3D(m3, {
        indice: p.avatar,
        x: e.x + (cel.desplazamiento || 0) * 0.04,
        y: e.h + (cel.elevacion || 0) * 0.025,
        z: 0,
        tiempo: tiempoCel,
        agachado: false,
        saltando: Boolean(cel.en_el_aire),
        colorPista: hex(estado.colores[e.idx % estado.colores.length]),
        deFrente: true,
        saludar: estilo === "saludo" || estilo === "saltitos",
        giroY: giroPodio,
        escala: 1.05,
        celebracion: estilo,
        fiesta: e.idx === 0 ? t : 0,
        ganador: e.idx === 0,
      });
    }
  }

  // --- Retratos 3D pre-renderizados (1 sola vez al cargar) ------------------

  function generarRetratos3D() {
    const c = document.createElement("canvas");
    c.width = 128;
    c.height = 128;
    let m3;
    try {
      m3 = new window.Motor3D(c);
    } catch {
      return {};
    }
    const amb = { cielo: hex("#1b2538"), sueloAmb: hex("#131b2a"), niebla: hex("#1b2538"), luz: [0.42, 0.78, 0.92], nieblaDensidad: 0.0 };
    const urls = {};
    for (let i = 0; i < AVATARES.length; i++) {
      const altoY = i === 15 ? 1.62 : i === 8 || i === 10 ? 1.48 : 1.44;
      const dist = i === 15 ? 2.65 : 2.30;
      const eye = [0.24, altoY + 0.05, dist];
      const target = [0, altoY - 0.08, 0];
      m3.prepararVista(0, 0, 128, 128, eye, target, amb, 38);
      dibujarAvatar3D(m3, {
        indice: i,
        x: 0,
        y: 0,
        z: 0,
        tiempo: 0,
        agachado: false,
        saltando: false,
        colorPista: hex("#9ed49a"),
        deFrente: true,
        escala: 1.0,
      });
      urls[i] = c.toDataURL("image/png");
    }
    return urls;
  }

  window.Modelos3D = {
    ANCHO_CARRIL,
    ambientePara,
    dibujarEntorno3D,
    dibujarObstaculo3D,
    dibujarMoneda3D,
    dibujarAvatar3D,
    dibujarPodio3D,
    generarRetratos3D,
    hex,
  };
})();
