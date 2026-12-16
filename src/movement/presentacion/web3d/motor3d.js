/* Motor WebGL2 low-poly liviano: sin dependencias externas, iluminación + niebla. */
(() => {
  "use strict";

  const VS = `#version 300 es
  precision highp float;
  layout(location = 0) in vec3 aPos;
  layout(location = 1) in vec3 aNorm;
  uniform mat4 uVP;
  uniform mat4 uModel;
  uniform mat3 uNormalMat;
  out vec3 vNorm;
  out vec3 vWorld;
  void main() {
    vec4 wp = uModel * vec4(aPos, 1.0);
    vWorld = wp.xyz;
    vNorm = normalize(uNormalMat * aNorm);
    gl_Position = uVP * wp;
  }`;

  const FS = `#version 300 es
  precision mediump float;
  in vec3 vNorm;
  in vec3 vWorld;
  uniform vec3 uColor;
  uniform float uGloss;
  uniform float uEmissive;
  uniform vec3 uLuzDir;
  uniform vec3 uCielo;
  uniform vec3 uSuelo;
  uniform vec3 uNiebla;
  uniform vec3 uCamPos;
  uniform float uNieblaDensidad;
  out vec4 outColor;
  void main() {
    vec3 n = normalize(vNorm);
    vec3 l = normalize(uLuzDir);
    float ndotl = dot(n, l);
    float wrap = ndotl * 0.5 + 0.5;
    float diff = mix(0.28, 1.0, wrap * wrap);
    float hemi = n.y * 0.5 + 0.5;
    vec3 amb = vec3(0.24) + mix(uSuelo, uCielo, hemi) * 0.42;
    vec3 viewDir = normalize(uCamPos - vWorld);
    float rim = pow(1.0 - max(dot(n, viewDir), 0.0), 3.0) * 0.24;
    vec3 halfDir = normalize(l + viewDir);
    float spec = pow(max(dot(n, halfDir), 0.0), 32.0) * uGloss * 1.15;
    vec3 lit = uColor * (amb + diff * 0.62 + uEmissive) + mix(uCielo, vec3(0.92, 0.96, 1.0), 0.65) * rim + vec3(spec);
    float dist = length(uCamPos - vWorld);
    float fog = 1.0 - exp(-pow(dist * uNieblaDensidad, 1.55));
    outColor = vec4(mix(lit, uNiebla, clamp(fog, 0.0, 1.0)), 1.0);
  }`;

  function crearShader(gl, tipo, src) {
    const sh = gl.createShader(tipo);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(sh) || "Error compilando shader");
    }
    return sh;
  }

  function crearPrograma(gl) {
    const prog = gl.createProgram();
    gl.attachShader(prog, crearShader(gl, gl.VERTEX_SHADER, VS));
    gl.attachShader(prog, crearShader(gl, gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      throw new Error(gl.getProgramInfoLog(prog) || "Error enlazando programa");
    }
    return prog;
  }

  function construirMalla(gl, pos, norm, idx) {
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);

    const bPos = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, bPos);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(pos), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

    const bNorm = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, bNorm);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(norm), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

    const bIdx = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bIdx);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    return { vao, count: idx.length };
  }

  function geoCubo(gl) {
    const p = [];
    const n = [];
    const idx = [];
    const caras = [
      [[0, 0, 1], [-0.5, -0.5, 0.5], [0.5, -0.5, 0.5], [0.5, 0.5, 0.5], [-0.5, 0.5, 0.5]],
      [[0, 0, -1], [0.5, -0.5, -0.5], [-0.5, -0.5, -0.5], [-0.5, 0.5, -0.5], [0.5, 0.5, -0.5]],
      [[1, 0, 0], [0.5, -0.5, 0.5], [0.5, -0.5, -0.5], [0.5, 0.5, -0.5], [0.5, 0.5, 0.5]],
      [[-1, 0, 0], [-0.5, -0.5, -0.5], [-0.5, -0.5, 0.5], [-0.5, 0.5, 0.5], [-0.5, 0.5, -0.5]],
      [[0, 1, 0], [-0.5, 0.5, 0.5], [0.5, 0.5, 0.5], [0.5, 0.5, -0.5], [-0.5, 0.5, -0.5]],
      [[0, -1, 0], [-0.5, -0.5, -0.5], [0.5, -0.5, -0.5], [0.5, -0.5, 0.5], [-0.5, -0.5, 0.5]],
    ];
    for (let c = 0; c < caras.length; c++) {
      const [nv, a, b, d, e] = caras[c];
      const base = c * 4;
      p.push(...a, ...b, ...d, ...e);
      n.push(...nv, ...nv, ...nv, ...nv);
      idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
    }
    return construirMalla(gl, p, n, idx);
  }

  function geoCilindro(gl, segs = 12, radioSup = 0.5) {
    const p = [];
    const n = [];
    const idx = [];
    const rInf = 0.5;
    for (let i = 0; i <= segs; i++) {
      const a = (i / segs) * Math.PI * 2;
      const ca = Math.cos(a);
      const sa = Math.sin(a);
      p.push(ca * rInf, -0.5, sa * rInf);
      p.push(ca * radioSup, 0.5, sa * radioSup);
      const ny = rInf - radioSup;
      const len = Math.hypot(ca, ny, sa) || 1;
      n.push(ca / len, ny / len, sa / len);
      n.push(ca / len, ny / len, sa / len);
    }
    for (let i = 0; i < segs; i++) {
      const b = i * 2;
      idx.push(b, b + 3, b + 2, b, b + 1, b + 3);
    }
    // Tapa superior
    if (radioSup > 0.001) {
      const cTop = p.length / 3;
      p.push(0, 0.5, 0);
      n.push(0, 1, 0);
      for (let i = 0; i <= segs; i++) {
        const a = (i / segs) * Math.PI * 2;
        p.push(Math.cos(a) * radioSup, 0.5, Math.sin(a) * radioSup);
        n.push(0, 1, 0);
      }
      for (let i = 0; i < segs; i++) {
        idx.push(cTop, cTop + i + 2, cTop + i + 1);
      }
    }
    // Tapa inferior
    const cBot = p.length / 3;
    p.push(0, -0.5, 0);
    n.push(0, -1, 0);
    for (let i = 0; i <= segs; i++) {
      const a = (i / segs) * Math.PI * 2;
      p.push(Math.cos(a) * rInf, -0.5, Math.sin(a) * rInf);
      n.push(0, -1, 0);
    }
    for (let i = 0; i < segs; i++) {
      idx.push(cBot, cBot + i + 1, cBot + i + 2);
    }
    return construirMalla(gl, p, n, idx);
  }

  function geoEsfera(gl, segs = 12, anillos = 8) {
    const p = [];
    const n = [];
    const idx = [];
    for (let y = 0; y <= anillos; y++) {
      const v = (y / anillos) * Math.PI;
      const sv = Math.sin(v);
      const cv = Math.cos(v);
      for (let x = 0; x <= segs; x++) {
        const u = (x / segs) * Math.PI * 2;
        const nx = Math.cos(u) * sv;
        const ny = cv;
        const nz = Math.sin(u) * sv;
        p.push(nx * 0.5, ny * 0.5, nz * 0.5);
        n.push(nx, ny, nz);
      }
    }
    const stride = segs + 1;
    for (let y = 0; y < anillos; y++) {
      for (let x = 0; x < segs; x++) {
        const a = y * stride + x;
        const b = a + stride;
        idx.push(a, a + 1, b, a + 1, b + 1, b);
      }
    }
    return construirMalla(gl, p, n, idx);
  }

  function geoCapsula(gl, segs = 14, anillos = 6) {
    const p = [];
    const n = [];
    const idx = [];
    const anillosLista = [];
    for (let y = 0; y <= anillos; y++) {
      anillosLista.push([(y / anillos) * (Math.PI / 2), 0.25]);
    }
    for (let y = 0; y <= anillos; y++) {
      anillosLista.push([(Math.PI / 2) + (y / anillos) * (Math.PI / 2), -0.25]);
    }
    for (const [v, offsetY] of anillosLista) {
      const sv = Math.sin(v);
      const cv = Math.cos(v);
      for (let x = 0; x <= segs; x++) {
        const u = (x / segs) * Math.PI * 2;
        const nx = Math.cos(u) * sv;
        const ny = cv;
        const nz = Math.sin(u) * sv;
        p.push(nx * 0.5, offsetY + ny * 0.25, nz * 0.5);
        n.push(nx, ny, nz);
      }
    }
    const stride = segs + 1;
    const totalAnillos = anillosLista.length - 1;
    for (let y = 0; y < totalAnillos; y++) {
      for (let x = 0; x < segs; x++) {
        const a = y * stride + x;
        const b = a + stride;
        idx.push(a, a + 1, b, a + 1, b + 1, b);
      }
    }
    return construirMalla(gl, p, n, idx);
  }

  function geoSquircle(gl, segs = 22, anillos = 14, expXZ = 0.56, expY = 0.62) {
    const p = [];
    const n = [];
    const idx = [];
    const powS = (val, e) => (val === 0 ? 0 : Math.sign(val) * Math.pow(Math.abs(val), e));
    for (let y = 0; y <= anillos; y++) {
      const v = (y / anillos) * Math.PI;
      const sv = Math.sin(v);
      const cv = Math.cos(v);
      const svP = powS(sv, expY);
      const svN = powS(sv, 2 - expY);
      const py = powS(cv, expY) * 0.5;
      const nyRaw = powS(cv, 2 - expY);
      for (let x = 0; x <= segs; x++) {
        const u = (x / segs) * Math.PI * 2;
        const cu = Math.cos(u);
        const su = Math.sin(u);
        p.push(powS(cu, expXZ) * svP * 0.5, py, powS(su, expXZ) * svP * 0.5);
        const nx = powS(cu, 2 - expXZ) * svN;
        const ny = nyRaw;
        const nz = powS(su, 2 - expXZ) * svN;
        const len = Math.hypot(nx, ny, nz) || 1;
        n.push(nx / len, ny / len, nz / len);
      }
    }
    const stride = segs + 1;
    for (let y = 0; y < anillos; y++) {
      for (let x = 0; x < segs; x++) {
        const a = y * stride + x;
        const b = a + stride;
        idx.push(a, a + 1, b, a + 1, b + 1, b);
      }
    }
    return construirMalla(gl, p, n, idx);
  }

  function geoDisco(gl, segs = 14) {
    const p = [0, 0, 0];
    const n = [0, 1, 0];
    const idx = [];
    for (let i = 0; i <= segs; i++) {
      const a = (i / segs) * Math.PI * 2;
      p.push(Math.cos(a) * 0.5, 0, Math.sin(a) * 0.5);
      n.push(0, 1, 0);
    }
    for (let i = 0; i < segs; i++) {
      idx.push(0, i + 2, i + 1);
    }
    return construirMalla(gl, p, n, idx);
  }

  const Mat4 = {
    ident() {
      return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
    },
    perspectiva(fovRad, aspect, near, far) {
      const f = 1.0 / Math.tan(fovRad / 2);
      const nf = 1 / (near - far);
      return new Float32Array([
        f / aspect, 0, 0, 0,
        0, f, 0, 0,
        0, 0, (far + near) * nf, -1,
        0, 0, 2 * far * near * nf, 0,
      ]);
    },
    mirar(eye, target, up) {
      let zx = eye[0] - target[0];
      let zy = eye[1] - target[1];
      let zz = eye[2] - target[2];
      let len = Math.hypot(zx, zy, zz) || 1;
      zx /= len; zy /= len; zz /= len;
      let xx = up[1] * zz - up[2] * zy;
      let xy = up[2] * zx - up[0] * zz;
      let xz = up[0] * zy - up[1] * zx;
      len = Math.hypot(xx, xy, xz) || 1;
      xx /= len; xy /= len; xz /= len;
      const yx = zy * xz - zz * xy;
      const yy = zz * xx - zx * xz;
      const yz = zx * xy - zy * xx;
      return new Float32Array([
        xx, yx, zx, 0,
        xy, yy, zy, 0,
        xz, yz, zz, 0,
        -(xx * eye[0] + xy * eye[1] + xz * eye[2]),
        -(yx * eye[0] + yy * eye[1] + yz * eye[2]),
        -(zx * eye[0] + zy * eye[1] + zz * eye[2]),
        1,
      ]);
    },
    mul(a, b) {
      const o = new Float32Array(16);
      for (let c = 0; c < 4; c++) {
        const b0 = b[c * 4];
        const b1 = b[c * 4 + 1];
        const b2 = b[c * 4 + 2];
        const b3 = b[c * 4 + 3];
        o[c * 4] = a[0] * b0 + a[4] * b1 + a[8] * b2 + a[12] * b3;
        o[c * 4 + 1] = a[1] * b0 + a[5] * b1 + a[9] * b2 + a[13] * b3;
        o[c * 4 + 2] = a[2] * b0 + a[6] * b1 + a[10] * b2 + a[14] * b3;
        o[c * 4 + 3] = a[3] * b0 + a[7] * b1 + a[11] * b2 + a[15] * b3;
      }
      return o;
    },
    trs(tx, ty, tz, rx, ry, rz, sx, sy, sz) {
      const cx = Math.cos(rx), sxr = Math.sin(rx);
      const cy = Math.cos(ry), syr = Math.sin(ry);
      const cz = Math.cos(rz), szr = Math.sin(rz);
      // R = Ry * Rx * Rz (orden natural para personajes y objetos)
      const r00 = cy * cz + syr * sxr * szr;
      const r10 = cx * szr;
      const r20 = -syr * cz + cy * sxr * szr;
      const r01 = -cy * szr + syr * sxr * cz;
      const r11 = cx * cz;
      const r21 = syr * szr + cy * sxr * cz;
      const r02 = syr * cx;
      const r12 = -sxr;
      const r22 = cy * cx;
      return new Float32Array([
        r00 * sx, r10 * sx, r20 * sx, 0,
        r01 * sy, r11 * sy, r21 * sy, 0,
        r02 * sz, r12 * sz, r22 * sz, 0,
        tx, ty, tz, 1,
      ]);
    },
  };

  function normalMat3(m) {
    // Inversa transpuesta de la parte 3x3 (maneja escalas no uniformes).
    const a00 = m[0], a01 = m[1], a02 = m[2];
    const a10 = m[4], a11 = m[5], a12 = m[6];
    const a20 = m[8], a21 = m[9], a22 = m[10];
    const b01 = a22 * a11 - a12 * a21;
    const b11 = -a22 * a10 + a12 * a20;
    const b21 = a21 * a10 - a11 * a20;
    let det = a00 * b01 + a01 * b11 + a02 * b21;
    if (Math.abs(det) < 1e-8) {
      return new Float32Array([1, 0, 0, 0, 1, 0, 0, 0, 1]);
    }
    det = 1.0 / det;
    return new Float32Array([
      b01 * det, (-a22 * a01 + a02 * a21) * det, (a12 * a01 - a02 * a11) * det,
      b11 * det, (a22 * a00 - a02 * a20) * det, (-a12 * a00 + a02 * a10) * det,
      b21 * det, (-a21 * a00 + a01 * a20) * det, (a11 * a00 - a01 * a10) * det,
    ]);
  }

  class Motor3D {
    constructor(canvas) {
      this.canvas = canvas;
      const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" });
      if (!gl) {
        throw new Error("WebGL2 no disponible en este navegador");
      }
      this.gl = gl;
      this.prog = crearPrograma(gl);
      this.loc = {
        uVP: gl.getUniformLocation(this.prog, "uVP"),
        uModel: gl.getUniformLocation(this.prog, "uModel"),
        uNormalMat: gl.getUniformLocation(this.prog, "uNormalMat"),
        uColor: gl.getUniformLocation(this.prog, "uColor"),
        uGloss: gl.getUniformLocation(this.prog, "uGloss"),
        uEmissive: gl.getUniformLocation(this.prog, "uEmissive"),
        uLuzDir: gl.getUniformLocation(this.prog, "uLuzDir"),
        uCielo: gl.getUniformLocation(this.prog, "uCielo"),
        uSuelo: gl.getUniformLocation(this.prog, "uSuelo"),
        uNiebla: gl.getUniformLocation(this.prog, "uNiebla"),
        uCamPos: gl.getUniformLocation(this.prog, "uCamPos"),
        uNieblaDensidad: gl.getUniformLocation(this.prog, "uNieblaDensidad"),
      };
      this.geos = {
        cubo: geoCubo(gl),
        cilindro: geoCilindro(gl, 16, 0.5),
        cono: geoCilindro(gl, 12, 0.0),
        esfera: geoEsfera(gl, 20, 14),
        capsula: geoCapsula(gl, 14, 6),
        squircle: geoSquircle(gl, 22, 14),
        octaedro: geoEsfera(gl, 4, 2),
        disco: geoDisco(gl, 14),
      };
      this.geoActual = null;
      this.dpr = 1;
      gl.enable(gl.DEPTH_TEST);
      gl.enable(gl.CULL_FACE);
      gl.enable(gl.SCISSOR_TEST);
    }

    ajustarTamano() {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      this.dpr = dpr;
      const w = Math.max(1, Math.floor(this.canvas.clientWidth * dpr));
      const h = Math.max(1, Math.floor(this.canvas.clientHeight * dpr));
      if (this.canvas.width !== w || this.canvas.height !== h) {
        this.canvas.width = w;
        this.canvas.height = h;
      }
      return { w, h, dpr };
    }

    limpiarTodo(color) {
      const gl = this.gl;
      gl.disable(gl.SCISSOR_TEST);
      gl.clearColor(color[0], color[1], color[2], 1);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.SCISSOR_TEST);
    }

    prepararVista(vx, vy, vw, vh, eye, target, ambiente, fovDeg = 52) {
      const gl = this.gl;
      gl.viewport(vx, vy, vw, vh);
      gl.scissor(vx, vy, vw, vh);
      const cielo = ambiente.cielo;
      gl.clearColor(cielo[0], cielo[1], cielo[2], 1);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

      gl.useProgram(this.prog);
      const aspect = Math.max(0.2, vw / Math.max(1, vh));
      const proj = Mat4.perspectiva((fovDeg * Math.PI) / 180, aspect, 0.2, 160);
      const view = Mat4.mirar(eye, target, [0, 1, 0]);
      const vp = Mat4.mul(proj, view);
      gl.uniformMatrix4fv(this.loc.uVP, false, vp);
      gl.uniform3fv(this.loc.uLuzDir, ambiente.luz);
      gl.uniform3fv(this.loc.uCielo, cielo);
      gl.uniform3fv(this.loc.uSuelo, ambiente.sueloAmb);
      gl.uniform3fv(this.loc.uNiebla, ambiente.niebla);
      gl.uniform3fv(this.loc.uCamPos, eye);
      gl.uniform1f(this.loc.uNieblaDensidad, ambiente.nieblaDensidad ?? 0.014);
      this.geoActual = null;
    }

    dibujar(nombreGeo, model, color, gloss = 0.12, emissive = 0.0) {
      const gl = this.gl;
      const geo = this.geos[nombreGeo];
      if (!geo) return;
      if (this.geoActual !== geo) {
        gl.bindVertexArray(geo.vao);
        this.geoActual = geo;
      }
      gl.uniformMatrix4fv(this.loc.uModel, false, model);
      gl.uniformMatrix3fv(this.loc.uNormalMat, false, normalMat3(model));
      gl.uniform3fv(this.loc.uColor, color);
      gl.uniform1f(this.loc.uGloss, gloss);
      gl.uniform1f(this.loc.uEmissive, emissive);
      gl.drawElements(gl.TRIANGLES, geo.count, gl.UNSIGNED_SHORT, 0);
    }
  }

  window.Motor3D = Motor3D;
  window.Mat4 = Mat4;
})();
