/*
 * Marva Kitoblar — 3D sayr (panorama ko'ruvchi).
 * Tashqi kutubxonasiz, WebGL. Telefon panoramalari silindr proyeksiyasida chiziladi:
 *  - gorizontal panorama: atrofga aylanib ko'rish (coverage = necha gradus qamrab olingan);
 *  - vertikal panorama: oldingi javon -> shift -> orqadagi javon.
 * Ma'lumotlar <script id="tour-data" type="application/json"> dan olinadi.
 */
(function () {
  "use strict";

  var root = document.querySelector("[data-tour]");
  var dataEl = document.getElementById("tour-data");
  if (!root || !dataEl) return;

  var cfg = JSON.parse(dataEl.textContent);
  var L = cfg.labels || {};
  var DEG = Math.PI / 180;
  var scenesById = {};
  cfg.scenes.forEach(function (s) { scenesById[s.id] = s; });

  /* ---------- DOM ---------- */
  var canvas = document.createElement("canvas");
  canvas.className = "tour-canvas";
  canvas.setAttribute("aria-label", L.canvas || "360");
  canvas.tabIndex = 0;
  var layer = el("div", "tour-hotspots");
  var title = el("div", "tour-title");
  var loading = el("div", "tour-loading", L.loading || "...");
  var fade = el("div", "tour-fade");
  var coords = el("div", "tour-coords");
  var controls = el("div", "tour-controls");
  root.appendChild(canvas);
  root.appendChild(layer);
  root.appendChild(fade);
  root.appendChild(title);
  root.appendChild(loading);
  root.appendChild(coords);
  root.appendChild(controls);

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function button(label, svgPath, onClick, extraClass) {
    var b = el("button", "tour-btn" + (extraClass ? " " + extraClass : ""));
    b.type = "button";
    b.setAttribute("aria-label", label);
    b.title = label;
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + svgPath + "</svg>";
    b.addEventListener("click", onClick);
    controls.appendChild(b);
    return b;
  }

  /* ---------- WebGL ---------- */
  var gl = canvas.getContext("webgl", { antialias: false, preserveDrawingBuffer: false }) ||
           canvas.getContext("experimental-webgl");
  if (!gl) {
    root.classList.add("tour-nogl");
    loading.textContent = L.noWebgl || "WebGL is not supported";
    return;
  }

  var VS = "attribute vec2 p; varying vec2 v; void main(){ v=p; gl_Position=vec4(p,0.0,1.0); }";
  var FS = [
    "precision highp float;",
    "varying vec2 v;",
    "uniform sampler2D tex;",
    "uniform float yaw, pitch, tanH, aspect, cov, imgAspect, vertical, full;",
    "const float PI = 3.141592653589793;",
    "void main(){",
    "  vec3 d = vec3(v.x * tanH, v.y * tanH / aspect, 1.0);",
    "  float cp = cos(pitch), sp = sin(pitch);",
    "  d = vec3(d.x, d.y * cp + d.z * sp, -d.y * sp + d.z * cp);",
    "  float cy = cos(yaw), sy = sin(yaw);",
    "  d = vec3(d.x * cy + d.z * sy, d.y, -d.x * sy + d.z * cy);",
    "  float u; float w;",
    "  if (vertical < 0.5) {",
    "    float th = atan(d.x, d.z);",
    "    float h = d.y / length(d.xz);",
    "    u = 0.5 + th / cov;",
    "    if (full > 0.5) u = fract(u);",
    "    w = 0.5 - h * imgAspect / cov;",
    "  } else {",
    "    float th = atan(d.y, d.z);",
    "    if (th < -0.5 * PI) th += 2.0 * PI;",
    "    float h = d.x / length(d.yz);",
    "    w = 0.5 - (th - 0.5 * PI) / cov;",
    "    u = 0.5 + h * imgAspect / cov;",
    "  }",
    "  if (u < 0.0 || u > 1.0 || w < 0.0 || w > 1.0) { gl_FragColor = vec4(0.106, 0.075, 0.047, 1.0); return; }",
    "  gl_FragColor = texture2D(tex, vec2(u, w));",
    "}"
  ].join("\n");

  function shader(type, src) {
    var s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  }
  var prog = gl.createProgram();
  gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS));
  gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog);
  gl.useProgram(prog);
  var buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(prog, "p");
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var U = {};
  ["yaw", "pitch", "tanH", "aspect", "cov", "imgAspect", "vertical", "full"].forEach(function (n) {
    U[n] = gl.getUniformLocation(prog, n);
  });
  var texture = gl.createTexture();
  var maxTex = gl.getParameter(gl.MAX_TEXTURE_SIZE) || 4096;

  /* ---------- Holat ---------- */
  var state = { yaw: 0, pitch: 0, hfov: 90 * DEG, scene: null, imgAspect: 2, ready: false };
  var texCache = {};

  function vfov() {
    var a = canvas.width / canvas.height;
    return 2 * Math.atan(Math.tan(state.hfov / 2) / a);
  }

  function limits() {
    var s = state.scene; if (!s) return;
    var cov = s.coverage * DEG;
    var a = canvas.width / canvas.height;
    if (s.orientation === "vertical") {
      var side = 2 * Math.atan(cov / (2 * state.imgAspect)); // yon tomonga qamrov
      state.hfov = Math.min(Math.max(state.hfov, 25 * DEG), Math.min(100 * DEG, side));
      state.pitch = Math.max(Math.min(state.pitch, 89 * DEG), -60 * DEG);
      return;
    }
    // gorizontal: vertikal qamrov silindr balandligidan kelib chiqadi
    var vlim = Math.atan(cov / (2 * state.imgAspect));
    var maxV = 2 * vlim * 0.98;
    var maxH = 2 * Math.atan(Math.tan(maxV / 2) * a);
    state.hfov = Math.min(Math.max(state.hfov, 25 * DEG), Math.min(110 * DEG, maxH));
    var room = vlim - vfov() / 2;
    room = Math.max(room, 0);
    state.pitch = Math.max(Math.min(state.pitch, room), -room);
    if (s.coverage < 360) {
      var yroom = Math.max(cov / 2 - state.hfov / 2, 0);
      state.yaw = Math.max(Math.min(state.yaw, yroom), -yroom);
    } else {
      state.yaw = ((state.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    }
  }

  function resize() {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var w = Math.round(root.clientWidth * dpr), h = Math.round(root.clientHeight * dpr);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, canvas.width, canvas.height);
    needs = true;
  }

  var needs = true;
  function draw() {
    if (!state.ready) return;
    limits();
    var s = state.scene;
    gl.uniform1f(U.yaw, state.yaw);
    gl.uniform1f(U.pitch, state.pitch);
    gl.uniform1f(U.tanH, Math.tan(state.hfov / 2));
    gl.uniform1f(U.aspect, canvas.width / canvas.height);
    gl.uniform1f(U.cov, s.coverage * DEG);
    gl.uniform1f(U.imgAspect, state.imgAspect);
    gl.uniform1f(U.vertical, s.orientation === "vertical" ? 1 : 0);
    gl.uniform1f(U.full, s.orientation !== "vertical" && s.coverage >= 360 ? 1 : 0);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    placeHotspots();
  }
  function loop() {
    if (gyro.on) applyGyro();
    if (needs || inertia()) { needs = false; draw(); }
    requestAnimationFrame(loop);
  }

  /* ---------- Yo'nalish <-> ekran ---------- */
  function project(yawH, pitchH) {
    var d = [Math.cos(pitchH) * Math.sin(yawH), Math.sin(pitchH), Math.cos(pitchH) * Math.cos(yawH)];
    var cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
    var x1 = d[0] * cy - d[2] * sy, z1 = d[0] * sy + d[2] * cy, y1 = d[1];
    var cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
    var y2 = y1 * cp - z1 * sp, z2 = y1 * sp + z1 * cp;
    if (z2 <= 0.05) return null;
    var tanH = Math.tan(state.hfov / 2), a = canvas.width / canvas.height;
    var nx = (x1 / z2) / tanH, ny = (y2 / z2) / (tanH / a);
    if (Math.abs(nx) > 1.2 || Math.abs(ny) > 1.2) return null;
    return { x: (nx + 1) / 2 * root.clientWidth, y: (1 - ny) / 2 * root.clientHeight };
  }
  function unproject(px, py) {
    var nx = px / root.clientWidth * 2 - 1, ny = 1 - py / root.clientHeight * 2;
    var tanH = Math.tan(state.hfov / 2), a = canvas.width / canvas.height;
    var d = [nx * tanH, ny * tanH / a, 1];
    var cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
    d = [d[0], d[1] * cp + d[2] * sp, -d[1] * sp + d[2] * cp];
    var cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
    d = [d[0] * cy + d[2] * sy, d[1], -d[0] * sy + d[2] * cy];
    var len = Math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
    return { yaw: Math.atan2(d[0], d[2]) / DEG, pitch: Math.asin(d[1] / len) / DEG };
  }

  /* ---------- Belgilar (hotspot) ---------- */
  var spotEls = [];
  function buildHotspots(s) {
    layer.innerHTML = "";
    spotEls = (s.hotspots || []).map(function (h) {
      var isScene = h.kind === "scene";
      var a = el(isScene ? "button" : "a", "tour-spot " + (isScene ? "tour-spot-scene" : "tour-spot-link"));
      if (isScene) {
        a.type = "button";
        a.addEventListener("click", function (e) { e.stopPropagation(); go(h.target); });
      } else {
        a.href = h.url;
      }
      a.innerHTML = '<span class="tour-spot-icon" aria-hidden="true">' +
        (isScene
          ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>'
          : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h6a2 2 0 0 1 2 2v13a2 2 0 0 0-2-2H4zM20 5h-6a2 2 0 0 0-2 2v13a2 2 0 0 1 2-2h6z"/></svg>') +
        "</span>";
      if (h.label) {
        var lab = el("span", "tour-spot-label", h.label);
        a.appendChild(lab);
        a.setAttribute("aria-label", h.label);
      }
      a.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
      layer.appendChild(a);
      return { el: a, yaw: h.yaw * DEG, pitch: h.pitch * DEG };
    });
  }
  function placeHotspots() {
    spotEls.forEach(function (sp) {
      var p = project(sp.yaw, sp.pitch);
      if (!p) { sp.el.style.display = "none"; return; }
      sp.el.style.display = "";
      sp.el.style.transform = "translate(" + p.x.toFixed(1) + "px," + p.y.toFixed(1) + "px)";
    });
  }

  /* ---------- Sahna yuklash ---------- */
  function loadImage(src) {
    if (texCache[src]) return texCache[src];
    texCache[src] = new Promise(function (resolve, reject) {
      var img = new Image();
      img.decoding = "async";
      img.onload = function () { resolve(img); };
      img.onerror = reject;
      img.src = src;
    });
    return texCache[src];
  }
  function upload(img) {
    var src = img, w = img.naturalWidth, h = img.naturalHeight;
    var scale = Math.min(1, maxTex / Math.max(w, h));
    if (scale < 1) { // GPU sig'dira olmaydigan juda katta rasm: kichraytiramiz
      var c = document.createElement("canvas");
      c.width = Math.floor(w * scale); c.height = Math.floor(h * scale);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      src = c;
    }
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  }

  var token = 0;
  function go(id, first, fromHistory) {
    var s = scenesById[id];
    if (!s) return;
    var my = ++token;
    root.classList.add("is-loading");
    if (!first) fade.classList.add("on");
    var started = Date.now();
    loadImage(s.image).then(function (img) {
      if (my !== token) return;
      var wait = first ? 0 : Math.max(0, 250 - (Date.now() - started));
      setTimeout(function () {
        if (my !== token) return;
        upload(img);
        state.imgAspect = img.naturalWidth / img.naturalHeight;
        if (s.orientation === "vertical") state.imgAspect = img.naturalHeight / img.naturalWidth;
        state.scene = s;
        state.yaw = (s.yaw || 0) * DEG;
        state.pitch = (s.pitch || 0) * DEG;
        state.hfov = (s.orientation === "vertical" ? 60 : 90) * DEG;
        state.ready = true;
        title.textContent = s.title;
        turnBtn.hidden = s.orientation !== "vertical";
        buildHotspots(s);
        markChips(s.id);
        root.classList.remove("is-loading");
        fade.classList.remove("on");
        needs = true;
        // Telefonning "orqaga" tugmasi oldingi nuqtaga qaytarsin
        try {
          var url = "?scene=" + s.id;
          if (first) history.replaceState({ tourScene: s.id, tourDepth: 0 }, "", url);
          else if (!fromHistory) { depth += 1; history.pushState({ tourScene: s.id, tourDepth: depth }, "", url); }
        } catch (e) { /* e'tiborsiz */ }
        (s.hotspots || []).forEach(function (h) { // keyingi sahnalarni oldindan yuklab qo'yish
          if (h.kind === "scene" && scenesById[h.target]) loadImage(scenesById[h.target].image);
        });
      }, wait);
    }).catch(function () {
      loading.textContent = L.error || "Error";
    });
  }

  function markChips(id) {
    document.querySelectorAll("[data-scene-id]").forEach(function (b) {
      var on = String(b.getAttribute("data-scene-id")) === String(id);
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }
  document.querySelectorAll("[data-scene-id]").forEach(function (b) {
    b.addEventListener("click", function () { go(Number(b.getAttribute("data-scene-id"))); });
  });

  /* ---------- Boshqaruv: sichqoncha, barmoq, klaviatura ---------- */
  var pointers = {}, drag = null, vel = { yaw: 0, pitch: 0 }, moved = 0, pinch = null;
  canvas.addEventListener("pointerdown", function (e) {
    canvas.setPointerCapture(e.pointerId);
    pointers[e.pointerId] = { x: e.clientX, y: e.clientY };
    var ids = Object.keys(pointers);
    if (ids.length === 1) { drag = { x: e.clientX, y: e.clientY, t: Date.now() }; moved = 0; vel = { yaw: 0, pitch: 0 }; }
    if (ids.length === 2) {
      var a = pointers[ids[0]], b = pointers[ids[1]];
      pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), hfov: state.hfov };
      drag = null;
    }
    root.classList.add("is-dragging");
  });
  canvas.addEventListener("pointermove", function (e) {
    if (!pointers[e.pointerId]) return;
    pointers[e.pointerId] = { x: e.clientX, y: e.clientY };
    var ids = Object.keys(pointers);
    if (pinch && ids.length === 2) {
      var a = pointers[ids[0]], b = pointers[ids[1]];
      var d = Math.hypot(a.x - b.x, a.y - b.y);
      state.hfov = pinch.hfov * pinch.d / Math.max(d, 1);
      needs = true;
      return;
    }
    if (!drag) return;
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    moved += Math.abs(dx) + Math.abs(dy);
    var k = state.hfov / root.clientWidth;
    var dyaw = -dx * k, dpitch = dy * k;
    state.yaw += dyaw; state.pitch += dpitch;
    var now = Date.now(), dt = Math.max(now - drag.t, 1);
    vel = { yaw: dyaw / dt * 16, pitch: dpitch / dt * 16 };
    drag = { x: e.clientX, y: e.clientY, t: now };
    needs = true;
  });
  function release(e) {
    delete pointers[e.pointerId];
    if (Object.keys(pointers).length < 2) pinch = null;
    if (Object.keys(pointers).length === 0) {
      root.classList.remove("is-dragging");
      if (drag && Date.now() - drag.t > 80) vel = { yaw: 0, pitch: 0 };
      if (moved < 6 && cfg.staff && e.type === "pointerup") showCoords(e);
      drag = null;
    }
  }
  canvas.addEventListener("pointerup", release);
  canvas.addEventListener("pointercancel", release);
  function inertia() {
    if (drag || (Math.abs(vel.yaw) < 1e-4 && Math.abs(vel.pitch) < 1e-4)) return false;
    state.yaw += vel.yaw; state.pitch += vel.pitch;
    vel.yaw *= 0.9; vel.pitch *= 0.9;
    return true;
  }
  canvas.addEventListener("wheel", function (e) {
    e.preventDefault();
    state.hfov *= Math.exp(e.deltaY * 0.0015);
    needs = true;
  }, { passive: false });
  canvas.addEventListener("keydown", function (e) {
    var step = 5 * DEG, used = true;
    if (e.key === "ArrowLeft") state.yaw -= step;
    else if (e.key === "ArrowRight") state.yaw += step;
    else if (e.key === "ArrowUp") state.pitch += step;
    else if (e.key === "ArrowDown") state.pitch -= step;
    else if (e.key === "+" || e.key === "=") state.hfov *= 0.9;
    else if (e.key === "-") state.hfov /= 0.9;
    else used = false;
    if (used) { e.preventDefault(); needs = true; }
  });

  /* ---------- Admin uchun: nuqta koordinatalari ---------- */
  function showCoords(e) {
    var r = root.getBoundingClientRect();
    var c = unproject(e.clientX - r.left, e.clientY - r.top);
    var text = "yaw " + c.yaw.toFixed(1) + " · pitch " + c.pitch.toFixed(1);
    coords.textContent = (L.coords || "") + " " + text;
    coords.classList.add("on");
    clearTimeout(showCoords.t);
    showCoords.t = setTimeout(function () { coords.classList.remove("on"); }, 6000);
    if (navigator.clipboard) navigator.clipboard.writeText(c.yaw.toFixed(1) + " " + c.pitch.toFixed(1)).catch(function () {});
  }

  /* ---------- Giroskop (telefon) ---------- */
  var gyro = { on: false, base: null, last: null };
  function onOrient(e) { if (e.alpha !== null) gyro.last = e; }
  function applyGyro() {
    var e = gyro.last; if (!e) return;
    var portrait = (window.innerHeight >= window.innerWidth);
    var yawDev = -e.alpha * DEG;
    var pitchDev = portrait ? (e.beta - 90) * DEG : 0; // yotiq holatda faqat chapga-o'ngga
    if (!gyro.base) gyro.base = { yaw: state.yaw - yawDev, pitch: state.pitch - pitchDev };
    state.yaw = gyro.base.yaw + yawDev;
    state.pitch = gyro.base.pitch + pitchDev;
    needs = true;
  }
  function toggleGyro() {
    if (gyro.on) {
      gyro.on = false; gyro.base = null;
      window.removeEventListener("deviceorientation", onOrient);
      gyroBtn.classList.remove("is-on");
      return;
    }
    var start = function () {
      gyro.on = true; gyro.base = null;
      window.addEventListener("deviceorientation", onOrient);
      gyroBtn.classList.add("is-on");
    };
    if (typeof DeviceOrientationEvent !== "undefined" && typeof DeviceOrientationEvent.requestPermission === "function") {
      DeviceOrientationEvent.requestPermission().then(function (p) { if (p === "granted") start(); }).catch(function () {});
    } else { start(); }
  }

  /* ---------- Tugmalar ---------- */
  button(L.zoomIn || "+", '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4M11 8v6M8 11h6"/>', function () { state.hfov *= 0.8; needs = true; });
  button(L.zoomOut || "-", '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4M8 11h6"/>', function () { state.hfov /= 0.8; needs = true; });
  var turnBtn = button(L.turn || "180°", '<path d="M4 12a8 8 0 0 1 14-5.3M20 12a8 8 0 0 1-14 5.3M18 3v4h-4M6 21v-4h4"/>', function () {
    var target = state.yaw + Math.PI, startYaw = state.yaw, t0 = performance.now();
    (function anim(t) {
      var k = Math.min((t - t0) / 600, 1); k = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      state.yaw = startYaw + (target - startYaw) * k; needs = true;
      if (k < 1) requestAnimationFrame(anim);
    })(t0);
  });
  turnBtn.hidden = true;
  var gyroBtn = button(L.gyro || "Gyro", '<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M11 18h2"/>', toggleGyro, "tour-btn-gyro");
  if (!("DeviceOrientationEvent" in window) || !("ontouchstart" in window)) gyroBtn.hidden = true;
  if (root.requestFullscreen) {
    button(L.fullscreen || "Fullscreen", '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', function () {
      if (document.fullscreenElement) document.exitFullscreen(); else root.requestFullscreen().catch(function () {});
    });
  }

  var depth = 0; // sayr ichida nechta nuqtaga o'tildi (brauzer tarixida)
  window.addEventListener("popstate", function (e) {
    depth = (e.state && e.state.tourDepth) || 0;
    var id = e.state && e.state.tourScene;
    if (!id) {
      var m = /[?&]scene=(\d+)/.exec(location.search);
      id = m ? Number(m[1]) : (cfg.start || cfg.scenes[0].id);
    }
    if (scenesById[id] && (!state.scene || state.scene.id !== id)) go(id, false, true);
  });

  // "← Orqaga" tugmasi sayrdan butunlay chiqadi (nuqtalar bo'yicha emas)
  document.querySelectorAll("[data-back]").forEach(function (link) {
    link.setAttribute("data-back-tour", "");
    link.addEventListener("click", function (e) {
      try {
        var ref = document.referrer && new URL(document.referrer);
        if (ref && ref.origin === location.origin && ref.pathname !== location.pathname) {
          e.preventDefault();
          history.go(-(depth + 1));
        }
      } catch (err) { /* oddiy havola */ }
    });
  });

  window.addEventListener("resize", resize);
  document.addEventListener("fullscreenchange", function () { setTimeout(resize, 50); });
  resize();
  go(cfg.start || cfg.scenes[0].id, true);
  requestAnimationFrame(loop);
})();
