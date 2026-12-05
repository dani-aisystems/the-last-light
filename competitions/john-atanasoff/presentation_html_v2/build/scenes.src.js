// The Last Light deck V2: real-time scenes built around the game's own models.
// Bundled by build.sh into js/scenes.js (IIFE, works from file://). Models arrive as base64 in js/models.js.
//   lighthouse(canvas, {mode: "storm" | "dawn"})  opening (storm, lightning) and finale (calm dawn, new angle)
//   radio(canvas)                                  the transceiver from the watch room: textured / wire states
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

const b64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0)).buffer;
function loadGLB(name) {
  return new Promise((res, rej) => new GLTFLoader().parse(b64(window.LL_MODELS[name]), "", res, rej));
}
const REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function makeRenderer(canvas, alpha) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha, powerPreference: "high-performance" });
  r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  r.outputColorSpace = THREE.SRGBColorSpace;
  r.toneMapping = THREE.ACESFilmicToneMapping;
  return r;
}
function fit(renderer, camera, canvas) {
  const w = canvas.clientWidth || 1920, h = canvas.clientHeight || 1080;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
function radialSprite(inner, outer, size = 128) {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  const g = c.getContext("2d"), gr = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  gr.addColorStop(0, inner); gr.addColorStop(1, outer);
  g.fillStyle = gr; g.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// shared GLSL noise
const NOISE = `
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), u.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), u.x), u.y); }
float fbm(vec2 p){ float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * noise(p); p = p * 2.03 + 17.1; a *= 0.5; } return v; }
`;

// ---------- the lighthouse: storm (opening) and dawn (finale) ----------
export async function lighthouse(canvas, opts = {}) {
  const DAWN = opts.mode === "dawn";
  const renderer = makeRenderer(canvas, false);
  renderer.toneMappingExposure = DAWN ? 1.05 : 1.3;
  const scene = new THREE.Scene();

  const [lh, isl] = await Promise.all([loadGLB("lighthouse"), loadGLB("island")]);
  scene.add(isl.scene, lh.scene);
  const box = new THREE.Box3().setFromObject(lh.scene);
  const top = box.max.y, base = box.min.y, H = top - base;
  const centre = box.getCenter(new THREE.Vector3());
  const lamp = lh.scene.getObjectByName("LIGHT_lamp");
  const lampPos = lamp ? lamp.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3(centre.x, top - 2.5, centre.z);
  const seaY = base - 0.6;

  // wet, weathered look on the game's flat materials; lantern glass and door lamp glow
  [lh.scene, isl.scene].forEach((root) => root.traverse((o) => {
    if (!o.isMesh) return;
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    ms.forEach((m) => {
      if (!m || !m.isMeshStandardMaterial) return;
      const n = m.name || "";
      if (/Glass|Lens/.test(n)) { m.emissive = new THREE.Color(0xffc477); m.emissiveIntensity = DAWN ? 0.25 : 1.6; m.transparent = true; m.opacity = 0.75; }
      else if (/DoorLamp/.test(n)) { m.emissive = new THREE.Color(0xffd28a); m.emissiveIntensity = DAWN ? 0.4 : 3.0; }
      else { m.roughness = Math.min(m.roughness, DAWN ? 0.7 : 0.55); m.envMapIntensity = 0.6; }
    });
  }));

  // sky dome: drifting fbm clouds; storm slate or dawn band; uFlash lights the cloud undersides
  const skyU = { uTime: { value: 0 }, uFlash: { value: 0 }, uDawn: { value: DAWN ? 1 : 0 } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1400, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: skyU,
    vertexShader: "varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }",
    fragmentShader: NOISE + `
      uniform float uTime, uFlash, uDawn; varying vec3 vP;
      void main(){
        float h = clamp(vP.y, -0.1, 1.0);
        vec3 stormLo = vec3(0.075, 0.095, 0.11), stormHi = vec3(0.03, 0.04, 0.05);
        vec3 dawnLo = vec3(0.98, 0.70, 0.50), dawnMid = vec3(0.55, 0.60, 0.70), dawnHi = vec3(0.22, 0.30, 0.45);
        vec3 storm = mix(stormLo, stormHi, smoothstep(0.0, 0.5, h));
        vec3 dawn = mix(mix(dawnLo, dawnMid, smoothstep(0.0, 0.16, h)), dawnHi, smoothstep(0.16, 0.7, h));
        vec3 col = mix(storm, dawn, uDawn);
        vec2 uv = vP.xz / max(0.12, vP.y + 0.18) * 1.4;
        float c = fbm(uv + vec2(uTime * 0.018, uTime * 0.006));
        float c2 = fbm(uv * 2.1 - vec2(uTime * 0.03, 0.0));
        float cloud = smoothstep(0.35, 0.85, c * 0.75 + c2 * 0.35);
        vec3 cStorm = vec3(0.12, 0.14, 0.16) + uFlash * vec3(0.75, 0.8, 0.95) * (0.4 + c2);
        vec3 cDawn = mix(vec3(1.0, 0.78, 0.62), vec3(0.45, 0.47, 0.55), smoothstep(0.05, 0.45, h)) * (0.85 + 0.3 * c2);
        col = mix(col, mix(cStorm, cDawn, uDawn), cloud * mix(0.85, 0.6, uDawn));
        col += uFlash * vec3(0.18, 0.2, 0.26) * (1.0 - h);
        float sun = uDawn * pow(max(0.0, dot(normalize(vP), normalize(vec3(0.55, 0.05, -0.83)))), 220.0);
        col += sun * vec3(1.0, 0.85, 0.6) * 2.0;
        gl_FragColor = vec4(col, 1.0);
      }`,
  }));
  sky.position.copy(centre);
  scene.add(sky);

  // ocean: Gerstner waves, fresnel to the sky colour, foam on crests and around the island, beam glint
  const amp = DAWN ? 0.22 : 1.0;
  const seaU = {
    uTime: { value: 0 }, uFlash: { value: 0 }, uDawn: { value: DAWN ? 1 : 0 }, uAmp: { value: amp },
    uBeam: { value: new THREE.Vector2(1, 0) }, uLamp: { value: new THREE.Vector3(lampPos.x, lampPos.y, lampPos.z) },
    uCentre: { value: new THREE.Vector2(centre.x, centre.z) }, uCam: { value: new THREE.Vector3() },
  };
  const seaGeo = new THREE.PlaneGeometry(2400, 2400, 300, 300);
  seaGeo.rotateX(-Math.PI / 2);
  const sea = new THREE.Mesh(seaGeo, new THREE.ShaderMaterial({
    uniforms: seaU,
    vertexShader: `
      uniform float uTime, uAmp; varying vec3 vW; varying vec3 vN; varying float vCrest;
      vec3 gerstner(vec2 p, vec2 d, float k, float a, float s, inout vec3 tx, inout vec3 bz){
        d = normalize(d); float f = k * (dot(d, p) - s * uTime);
        float q = a * k;
        tx += vec3(-d.x*d.x*q*sin(f), d.x*q*cos(f), -d.x*d.y*q*sin(f));
        bz += vec3(-d.x*d.y*q*sin(f), d.y*q*cos(f), -d.y*d.y*q*sin(f));
        return vec3(d.x * a * cos(f), a * sin(f), d.y * a * cos(f));
      }
      void main(){
        vec3 p = (modelMatrix * vec4(position, 1.0)).xyz;
        vec3 tx = vec3(1,0,0), bz = vec3(0,0,1), o = vec3(0);
        o += gerstner(p.xz, vec2(1.0, 0.35), 0.045, 1.6*uAmp, 9.0, tx, bz);
        o += gerstner(p.xz, vec2(0.6, 1.0), 0.09, 0.7*uAmp, 6.5, tx, bz);
        o += gerstner(p.xz, vec2(-0.4, 1.0), 0.19, 0.28*uAmp, 4.2, tx, bz);
        o += gerstner(p.xz, vec2(1.0, -0.7), 0.37, 0.12*uAmp, 3.0, tx, bz);
        p += o; vCrest = o.y; vW = p; vN = normalize(cross(bz, tx));
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: NOISE + `
      uniform float uTime, uFlash, uDawn, uAmp; uniform vec2 uBeam, uCentre; uniform vec3 uLamp, uCam;
      varying vec3 vW; varying vec3 vN; varying float vCrest;
      void main(){
        vec3 n = normalize(vN + 0.08 * vec3(noise(vW.xz*0.35 + uTime*0.6) - 0.5, 0.0, noise(vW.zx*0.35 - uTime*0.5) - 0.5));
        vec3 v = normalize(uCam - vW);
        float fres = pow(1.0 - max(dot(n, v), 0.0), 4.0);
        vec3 deep = mix(vec3(0.012, 0.025, 0.032), vec3(0.08, 0.13, 0.17), uDawn);
        vec3 skyc = mix(vec3(0.07, 0.09, 0.105), vec3(0.85, 0.66, 0.55), uDawn);
        vec3 col = mix(deep, skyc, fres * 0.9);
        // sun / moon glitter
        vec3 L = normalize(mix(vec3(-0.4, 0.5, 0.3), vec3(0.55, 0.12, -0.83), uDawn));
        float spec = pow(max(dot(reflect(-L, n), v), 0.0), mix(60.0, 180.0, uDawn));
        col += spec * mix(vec3(0.18, 0.22, 0.25), vec3(1.0, 0.8, 0.55) * 1.4, uDawn);
        // the beam sweeping the water: brightest along its bearing, falling off with distance
        vec2 toP = vW.xz - uLamp.xz; float dist = length(toP);
        float along = max(dot(normalize(toP), uBeam), 0.0);
        float beam = pow(along, 90.0) * exp(-dist * 0.006) * (1.0 - uDawn);
        col += beam * (0.25 + 0.75 * spec + 0.5 * fres) * vec3(1.0, 0.78, 0.45);
        // foam: crests in the storm and a ring of broken water around the island
        float foam = smoothstep(0.9, 1.9, vCrest / max(uAmp, 0.05)) * (1.0 - uDawn * 0.6);
        float ring = length(vW.xz - uCentre);
        foam += smoothstep(70.0, 28.0, ring) * smoothstep(0.35, 0.75, fbm(vW.xz * 0.12 + uTime * 0.25)) * mix(0.9, 0.35, uDawn);
        col = mix(col, mix(vec3(0.55, 0.6, 0.62), vec3(0.95, 0.88, 0.8), uDawn), clamp(foam, 0.0, 0.85));
        col += uFlash * vec3(0.25, 0.28, 0.35) * (0.4 + fres);
        // fog to the horizon colour
        float fd = length(uCam - vW);
        vec3 fogc = mix(vec3(0.06, 0.08, 0.095), vec3(0.82, 0.68, 0.6), uDawn) + uFlash * 0.15;
        col = mix(col, fogc, 1.0 - exp(-fd * mix(0.0042, 0.0022, uDawn)));
        gl_FragColor = vec4(col, 1.0);
      }`,
  }));
  sea.position.set(centre.x, seaY, centre.z);
  scene.add(sea);

  // lights
  const hemi = new THREE.HemisphereLight(DAWN ? 0xffd9bd : 0x6f8494, DAWN ? 0x40485a : 0x0a0f12, DAWN ? 1.4 : 0.9);
  scene.add(hemi);
  const key = new THREE.DirectionalLight(DAWN ? 0xffc89a : 0xaec0cf, DAWN ? 2.4 : 1.4);
  key.position.set(DAWN ? 160 : -60, DAWN ? 40 : 90, DAWN ? -240 : 40);
  scene.add(key);
  const glow = new THREE.PointLight(0xffc477, DAWN ? 8 : 70, 45, 1.6);
  glow.position.copy(lampPos);
  scene.add(glow);
  scene.fog = new THREE.FogExp2(DAWN ? 0xd2aa98 : 0x111a1f, DAWN ? 0.0028 : 0.0055);

  // the beam: two opposed soft cones with drifting dust; off at dawn (the light is put out at sunrise)
  const beamU = { uTime: { value: 0 }, uColor: { value: new THREE.Color(0xffcf86) }, uOn: { value: DAWN ? 0.0 : 1.0 } };
  const beamMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: beamU,
    vertexShader: "varying float vT; varying vec3 vN; varying vec3 vV; varying vec3 vL; void main(){ vT = uv.y; vL = position; vec4 mv = modelViewMatrix*vec4(position,1.); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }",
    fragmentShader: NOISE + "uniform vec3 uColor; uniform float uTime, uOn; varying float vT; varying vec3 vN; varying vec3 vV; varying vec3 vL; void main(){ float rim = pow(abs(dot(vN, vV)), 1.5); float fall = pow(vT, 2.0); float dust = 0.7 + 0.6 * fbm(vL.xy * 0.05 + vec2(uTime * 0.2, 0.0)); gl_FragColor = vec4(uColor, 0.36 * rim * fall * dust * uOn); }",
  });
  const beamLen = 300;
  const cone = new THREE.ConeGeometry(beamLen * 0.1, beamLen, 48, 1, true);
  cone.translate(0, -beamLen / 2, 0);
  cone.rotateZ(Math.PI / 2);
  const pivot = new THREE.Group();
  pivot.position.copy(lampPos);
  const b1 = new THREE.Mesh(cone, beamMat), b2 = new THREE.Mesh(cone, beamMat);
  b2.rotation.y = Math.PI;
  pivot.add(b1, b2);
  scene.add(pivot);
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: radialSprite("rgba(255,214,150,1)", "rgba(255,180,90,0)"), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: DAWN ? 0.12 : 0.9 }));
  halo.position.copy(lampPos);
  halo.scale.setScalar(DAWN ? 5 : 11);
  scene.add(halo);

  // low fog banks drifting along the horizon and around the rocks (depth layers)
  const fogTex = radialSprite("rgba(200,210,215,0.55)", "rgba(200,210,215,0)");
  const banks = [];
  for (let i = 0; i < 26; i++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: fogTex, depthWrite: false, transparent: true, opacity: DAWN ? 0.16 : 0.12, color: DAWN ? 0xffe2d0 : 0x8a99a3, fog: true }));
    const a = Math.random() * Math.PI * 2, r = 60 + Math.random() * 260;
    s.position.set(centre.x + Math.cos(a) * r, seaY + 3 + Math.random() * 10, centre.z + Math.sin(a) * r);
    s.scale.set(90 + Math.random() * 120, 14 + Math.random() * 14, 1);
    s.userData = { a, r, w: (Math.random() - 0.5) * 0.01 };
    banks.push(s); scene.add(s);
  }

  // rain: slanted streaks in a volume that follows the camera (storm only)
  let rain = null, rainGeo = null;
  const N = DAWN ? 0 : 5200, RX = 90, RY = H + 50;
  if (N) {
    const rp = new Float32Array(N * 6);
    for (let i = 0; i < N; i++) {
      const x = (Math.random() - 0.5) * RX * 2, y = Math.random() * RY, z = (Math.random() - 0.5) * RX * 2;
      rp.set([x, y, z, x + 0.55, y - 2.0, z + 0.2], i * 6);
    }
    rainGeo = new THREE.BufferGeometry();
    rainGeo.setAttribute("position", new THREE.BufferAttribute(rp, 3));
    rain = new THREE.LineSegments(rainGeo, new THREE.LineBasicMaterial({ color: 0x9fb2bf, transparent: true, opacity: 0.2 }));
    scene.add(rain);
  }

  // lightning: a soft double pulse (never a strobe) and, sometimes, a distant bolt
  const boltMat = new THREE.LineBasicMaterial({ color: 0xe8efff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, fog: false });
  const bolt = new THREE.Line(new THREE.BufferGeometry(), boltMat);
  scene.add(bolt);
  let flashT = -10, nextStrike = 5 + Math.random() * 3, onStrike = null;
  function makeBolt(bearing) {
    const pts = [], R = 700;
    let x = centre.x + Math.cos(bearing) * R, z = centre.z + Math.sin(bearing) * R, y = seaY + 330;
    while (y > seaY) { pts.push(new THREE.Vector3(x, y, z)); y -= 14 + Math.random() * 22; x += (Math.random() - 0.5) * 30; z += (Math.random() - 0.5) * 30; }
    pts.push(new THREE.Vector3(x, seaY, z));
    bolt.geometry.dispose();
    bolt.geometry = new THREE.BufferGeometry().setFromPoints(pts);
  }
  function strike() {
    if (DAWN || REDUCED) return null;
    flashT = 0;
    const dist = 400 + Math.random() * 500;                 // the game's _weather_step: 400–900 m out
    const bearing = camAngle + (Math.random() - 0.5) * 1.2 + Math.PI;  // in front of the camera, behind the tower
    if (Math.random() < 0.6) makeBolt(bearing); else bolt.geometry.setDrawRange(0, 0);
    const ev = { distance: Math.round(dist), delay: dist / 343 };
    onStrike && onStrike(ev);
    return ev;
  }
  const pulse = (t) => {                                    // 0..~0.35 s, peaks 0.55 then 0.3
    if (t < 0 || t > 0.42) return 0;
    const p1 = Math.exp(-Math.pow((t - 0.04) / 0.035, 2)) * 0.55;
    const p2 = Math.exp(-Math.pow((t - 0.2) / 0.05, 2)) * 0.3;
    return p1 + p2;
  };

  // camera: storm orbits slowly from the rocks; dawn sits low on the water on the far side and drifts in
  const camera = new THREE.PerspectiveCamera(DAWN ? 30 : 34, 16 / 9, 0.5, 4000);
  const look = new THREE.Vector3(centre.x, base + H * (DAWN ? 0.55 : 0.5), centre.z);
  let comp = opts.comp || "A";
  let camAngle = 0, t0 = performance.now(), last = t0, running = true, raf = 0;
  const lampDir = new THREE.Vector3();
  function frame(now) {
    const t = (now - t0) / 1000, dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (DAWN) {
      camAngle = 2.2 + t * 0.012;
      const r = H * (2.6 - Math.min(t, 40) * 0.006);
      camera.position.set(look.x + Math.cos(camAngle) * r, seaY + 4.5 + Math.sin(t * 0.3) * 0.25, look.z + Math.sin(camAngle) * r);
    } else {
      camAngle = -0.9 + t * (REDUCED ? 0.0 : 0.025);
      const r = H * 3.1;                                    // wide enough to show the island, the sea and the horizon
      camera.position.set(look.x + Math.cos(camAngle) * r, base + H * 0.16 + Math.sin(t * 0.07) * 1.2, look.z + Math.sin(camAngle) * r);
    }
    camera.lookAt(look);
    pivot.rotation.y = t * 0.55;
    lampDir.set(Math.cos(-pivot.rotation.y), 0, Math.sin(-pivot.rotation.y));
    seaU.uBeam.value.set(lampDir.x, lampDir.z);
    seaU.uCam.value.copy(camera.position);
    skyU.uTime.value = seaU.uTime.value = beamU.uTime.value = t;
    // lightning
    if (!DAWN && !REDUCED && t >= nextStrike) { nextStrike = t + 18 + Math.random() * 17; strike(); }
    flashT += dt;
    const f = pulse(flashT);
    skyU.uFlash.value = seaU.uFlash.value = f;
    hemi.intensity = (DAWN ? 1.4 : 0.9) + f * 2.2;
    boltMat.opacity = Math.min(1, f * 2.4);
    // rain falls inside a box that follows the camera
    if (rain) {
      rain.position.set(camera.position.x * 0.5 + look.x * 0.5, base - 5, camera.position.z * 0.5 + look.z * 0.5);
      const pos = rainGeo.attributes.position.array, fall = 95 * dt;
      for (let i = 0; i < N; i++) {
        const k = i * 6;
        pos[k + 1] -= fall; pos[k + 4] -= fall; pos[k] += fall * 0.27; pos[k + 3] += fall * 0.27;
        if (pos[k + 4] < 0) { pos[k + 1] += RY; pos[k + 4] += RY; }
        if (pos[k] > RX) { pos[k] -= RX * 2; pos[k + 3] -= RX * 2; }
      }
      rainGeo.attributes.position.needsUpdate = true;
    }
    banks.forEach((s) => { s.userData.a += s.userData.w * dt; s.position.x = centre.x + Math.cos(s.userData.a) * s.userData.r; s.position.z = centre.z + Math.sin(s.userData.a) * s.userData.r; });
    renderer.render(scene, camera);
    if (running) raf = requestAnimationFrame(frame);
  }
  // composition: A puts the tower in the right third (title left); C keeps it right of centre and lower
  function frameComp() {
    const w = canvas.clientWidth || 1920, h = canvas.clientHeight || 1080;
    if (DAWN) camera.setViewOffset(w, h, -w * 0.21, h * 0.03, w, h);   // tower right of centre: the lantern stays clear of the text
    else if (comp === "C") camera.setViewOffset(w, h, -w * 0.14, -h * 0.1, w, h);
    else if (comp === "B") camera.setViewOffset(w, h, 0, -h * 0.06, w, h);
    else camera.setViewOffset(w, h, -w * 0.2, -h * 0.04, w, h);
  }
  fit(renderer, camera, canvas); frameComp();
  raf = requestAnimationFrame(frame);
  return {
    strike, set onStrike(fn) { onStrike = fn; },
    setComp(c) { comp = c; frameComp(); },
    pause() { running = false; cancelAnimationFrame(raf); },
    resume() { if (!running) { running = true; last = performance.now(); raf = requestAnimationFrame(frame); } },
    resize() { fit(renderer, camera, canvas); frameComp(); },
  };
}

// ---------- the radio: built by build.py, orbitable; textured or clay + wireframe ----------
export async function radio(canvas) {
  const renderer = makeRenderer(canvas, true);
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.1;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.9;
  const gltf = await loadGLB("radio");
  const model = gltf.scene;
  scene.add(model);
  const box = new THREE.Box3().setFromObject(model);
  const size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
  model.position.sub(new THREE.Vector3(c.x, box.min.y, c.z));
  const meshes = [];
  model.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; meshes.push(o); } });
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.ShadowMaterial({ opacity: 0.18 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -0.0005;
  ground.receiveShadow = true;
  scene.add(ground);

  scene.add(new THREE.HemisphereLight(0xfff7ea, 0x8a8170, 0.6));
  const key = new THREE.DirectionalLight(0xfff1dc, 1.8);
  key.position.set(-1.2, 2.2, 1.6);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.left = key.shadow.camera.bottom = -1;
  key.shadow.camera.right = key.shadow.camera.top = 1;
  key.shadow.radius = 6;
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xdfe8ff, 1.1);
  rim.position.set(1.4, 1.0, -1.6);
  scene.add(rim);

  const camera = new THREE.PerspectiveCamera(24, 16 / 9, 0.05, 50);
  const R = Math.max(size.x, size.y, size.z) * 2.7;
  camera.position.set(R * 0.45, size.y * 1.25, R * 0.9);
  const controls = new OrbitControls(camera, canvas);
  controls.target.set(0, size.y * 0.45, 0);
  controls.enableDamping = true;
  controls.enablePan = false;
  controls.minDistance = R * 0.55;
  controls.maxDistance = R * 1.6;
  controls.autoRotate = !REDUCED;
  controls.autoRotateSpeed = 0.9;
  controls.update();
  const home = camera.position.clone();

  // wire state: the same geometry drawn as white lines over pale clay
  const wireMat = new THREE.MeshBasicMaterial({ color: 0x2b302b, wireframe: true, transparent: true, opacity: 0.6 });
  const clayMat = new THREE.MeshStandardMaterial({ color: 0xeeeae0, roughness: 0.85 });
  const wires = meshes.map((o) => {
    const w = new THREE.Mesh(o.geometry, wireMat);
    w.visible = false;
    o.add(w);
    return { mesh: o, wire: w, mat: o.material };
  });
  let mode = "textured";
  function setMode(m) {
    mode = m;
    wires.forEach(({ mesh, wire, mat }) => { wire.visible = m === "wire"; mesh.material = m === "textured" ? mat : clayMat; });
  }
  const tris = meshes.reduce((n, mesh) => n + (mesh.geometry.index ? mesh.geometry.index.count : mesh.geometry.attributes.position.count) / 3, 0);

  let running = true, raf = 0;
  function frame() {
    controls.update();
    renderer.render(scene, camera);
    if (running) raf = requestAnimationFrame(frame);
  }
  fit(renderer, camera, canvas);
  raf = requestAnimationFrame(frame);
  return {
    tris: Math.round(tris), parts: meshes.length,
    setMode, get mode() { return mode; },
    view(name) {                                   // QA: fixed views (front 3/4, below)
      controls.autoRotate = false;
      if (name === "below") camera.position.set(R * 0.5, -size.y * 1.6, R * 0.75);
      else camera.position.copy(home);
      controls.update();
    },
    pause() { running = false; cancelAnimationFrame(raf); },
    resume() { if (!running) { running = true; raf = requestAnimationFrame(frame); } },
    resize() { fit(renderer, camera, canvas); },
  };
}

window.LL3D = { lighthouse, radio };
