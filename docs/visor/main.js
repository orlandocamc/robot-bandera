import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const RENDER_MODE = new URLSearchParams(location.search).has('render');
const contenedor = document.getElementById('vista');

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: RENDER_MODE });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
contenedor.appendChild(renderer.domElement);

const escena = new THREE.Scene();
escena.background = new THREE.Color(0xeef1f4);
const pmrem = new THREE.PMREMGenerator(renderer);
escena.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
escena.environmentIntensity = 0.85;

const camara = new THREE.PerspectiveCamera(30, 1, 5, 20000);
const controles = new OrbitControls(camara, renderer.domElement);
controles.enableDamping = true;
controles.dampingFactor = 0.08;
controles.minDistance = 120;
controles.maxDistance = 2500;
controles.maxPolarAngle = Math.PI * 0.495;

// luz principal con sombras
const sol = new THREE.DirectionalLight(0xffffff, 2.2);
sol.position.set(500, 900, 450);
sol.castShadow = true;
sol.shadow.mapSize.set(2048, 2048);
const sc = sol.shadow.camera;
sc.left = -450; sc.right = 450; sc.top = 450; sc.bottom = -450; sc.near = 100; sc.far = 2500;
sol.shadow.bias = -0.0004;
sol.shadow.radius = 4;
escena.add(sol);
escena.add(new THREE.HemisphereLight(0xffffff, 0xb8c0c8, 0.5));

// piso
const piso = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000), new THREE.ShadowMaterial({ opacity: 0.22 }));
piso.rotation.x = -Math.PI / 2;
piso.receiveShadow = true;
escena.add(piso);
const rejilla = new THREE.GridHelper(1600, 32, 0xc3c9d0, 0xd9dde2);
rejilla.position.y = 0.05;
escena.add(rejilla);

const centro = new THREE.Vector3(65, 62, 0);
controles.target.copy(centro);

const VISTAS = {
  tres_cuartos: [new THREE.Vector3(600, 330, 470), centro],
  frente: [new THREE.Vector3(900, 190, 0), centro],
  lateral: [new THREE.Vector3(65, 120, 900), centro],
  arriba: [new THREE.Vector3(66, 980, 200), centro],
  atras: [new THREE.Vector3(-560, 330, -480), centro],
  detalle: [new THREE.Vector3(560, 250, 380), new THREE.Vector3(180, 55, 0)],
};

let compuerta = [];
let tapa = null;
let anguloObjetivo = 0, anguloActual = 0;
let autoGiro = !RENDER_MODE;
const armado = { activo: false, paso: 0, t: 0, nodos: {}, cam: null };

function base64aBuffer(b64) {
  const bin = atob(b64);
  const u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  return u8.buffer;
}

function ponerVista(nombre) {
  const [pos, obj] = VISTAS[nombre];
  // en pantallas angostas (celular vertical) se aleja la cámara para que quepa a lo ancho
  const vf = THREE.MathUtils.degToRad(camara.fov) / 2;
  const hf = Math.atan(Math.tan(vf) * camara.aspect);
  const k = Math.max(1, Math.sin(vf) / Math.sin(hf));
  camara.position.copy(obj).add(pos.clone().sub(obj).multiplyScalar(k));
  controles.target.copy(obj);
  controles.update();
}

function ponerCompuerta(grados) {
  anguloObjetivo = grados;
  if (RENDER_MODE) { anguloActual = grados; aplicarCompuerta(); }
}

function aplicarCompuerta() {
  const r = THREE.MathUtils.degToRad(anguloActual);
  for (const n of compuerta) n.rotation.z = r;
}

function ponerTapaTransparente(si) {
  if (!tapa) return;
  tapa.material.transparent = si;
  tapa.material.opacity = si ? 0.18 : 1.0;
  tapa.material.depthWrite = !si;
  tapa.castShadow = !si;
  tapa.material.needsUpdate = true;
}

function ajustar() {
  const w = contenedor.clientWidth, h = contenedor.clientHeight;
  renderer.setSize(w, h, false);
  const z = zonaLibre();
  if (z.lado) {            // tarjeta a la izquierda: el centro de la imagen se corre a la derecha
    camara.aspect = (w + z.lado) / h;
    camara.setViewOffset(w + z.lado, h, 0, 0, w, h);
  } else if (z.abajo) {    // tarjeta abajo: el centro sube
    camara.aspect = w / (h + z.abajo);
    camara.setViewOffset(w, h + z.abajo, 0, z.abajo, w, h);
  } else {
    camara.aspect = w / h;
    camara.clearViewOffset();
  }
  camara.updateProjectionMatrix();
}

// parte de la pantalla que no tapa la tarjeta del armado
function zonaLibre() {
  const w = contenedor.clientWidth, h = contenedor.clientHeight;
  if (!armado.activo) return { w, h, lado: 0, abajo: 0, alto: h };
  const r = document.getElementById('armado').getBoundingClientRect();
  if (w >= 760) return { w: w - r.right, h, lado: r.right, abajo: 0, alto: h };
  const abajo = Math.max(0, h - r.top);
  return { w, h: h - abajo, lado: 0, abajo, alto: h + abajo };
}
window.addEventListener('resize', ajustar);

new GLTFLoader().parse(base64aBuffer(window.GLB_B64), '', (gltf) => {
  const robot = gltf.scene;
  robot.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true;
      o.receiveShadow = true;
      o.geometry.computeVertexNormals();
      if (o.name === 'tapa' || o.parent?.name === 'tapa') {
        o.material = o.material.clone();
        tapa = o;
      }
    }
  });
  for (const nom of ['compuerta', 'horn', 'tornillos_horn']) {
    const n = robot.getObjectByName(nom);
    if (n) compuerta.push(n);
  }
  escena.add(robot);
  prepararArmado(robot);
  ajustar();
  if (location.hash === '#armar') entrarArmado(0); else ponerVista('tres_cuartos');
  document.body.classList.add('listo');
  window.__listo = true;
  if (!RENDER_MODE) bucle();
}, (e) => { console.error(e); document.getElementById('estado').textContent = 'No se pudo cargar el modelo'; });

let t0 = performance.now();
function bucle() {
  requestAnimationFrame(bucle);
  const t = performance.now(), dt = Math.min(0.05, (t - t0) / 1000); t0 = t;
  if (armado.activo) avanzarArmado(dt);
  else if (anguloActual !== anguloObjetivo) {
    const paso = 120 * dt;  // grados por segundo
    const d = anguloObjetivo - anguloActual;
    anguloActual += Math.abs(d) < paso ? d : Math.sign(d) * paso;
    aplicarCompuerta();
  }
  moverCamara(dt);
  if (autoGiro && !armado.activo) {
    const v = camara.position.clone().sub(controles.target);
    v.applyAxisAngle(new THREE.Vector3(0, 1, 0), 0.12 * dt);
    camara.position.copy(controles.target).add(v);
  }
  controles.update();
  renderer.render(escena, camara);
}

// --- interfaz
const bComp = document.getElementById('b-compuerta');
const bTapa = document.getElementById('b-tapa');
const bGiro = document.getElementById('b-giro');
let abierta = false, transparente = false;
bComp?.addEventListener('click', () => {
  abierta = !abierta; ponerCompuerta(abierta ? 150 : 0);
  bComp.textContent = abierta ? 'Cerrar compuerta' : 'Abrir compuerta';
  bComp.setAttribute('aria-pressed', abierta);
});
bTapa?.addEventListener('click', () => {
  transparente = !transparente; ponerTapaTransparente(transparente);
  bTapa.setAttribute('aria-pressed', transparente);
});
bGiro?.addEventListener('click', () => { autoGiro = !autoGiro; bGiro.setAttribute('aria-pressed', autoGiro); });
controles.addEventListener('start', () => { if (autoGiro) { autoGiro = false; bGiro?.setAttribute('aria-pressed', false); } });
document.querySelectorAll('[data-vista]').forEach((b) => b.addEventListener('click', () => ponerVista(b.dataset.vista)));

// --- para generar imágenes sin interfaz (Playwright)
window.robot = {
  vista: ponerVista,
  compuerta: ponerCompuerta,
  tapa: ponerTapaTransparente,
  camara: (pos, obj) => { camara.position.set(...pos); controles.target.set(...obj); controles.update(); },
  tam: (w, h) => { contenedor.style.width = w + 'px'; contenedor.style.height = h + 'px'; ajustar(); },
  render: () => { controles.update(); renderer.render(escena, camara); },
};


// ===================================================================== armado paso a paso
// Coordenadas del marco del robot (mm): X adelante, Y izquierda, Z arriba. glTF: (x, z, -y).
const R = (x, y, z) => new THREE.Vector3(x, z, -y);
const mas = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const BANCO = [175, 0, -8];        // la compuerta "en la mesa", frente al robot
const GRUPO_COMP = ['compuerta', 'horn', 'tornillos_horn'];

const PASOS = [
  {
    titulo: 'Tuercas T al frente',
    texto: 'Quita brazo, torre y rampa. Mete 2 tuercas T en la ranura del frente del travesaño delantero, a ±22 mm del centro. Bajo la cubierta, en la ranura de arriba, deben quedar 3 en y = −31, −4 y +35.',
    necesitas: 'Tuercas T M3 ×2 (×5 si faltan las de arriba)',
    cam: { a: [118, 0, 70], d: 210, dir: [0.85, -0.4, 0.36] },
    anim: [{ n: ['tuercas_t_frente'], de: [70, 0, 0] }],
  },
  {
    titulo: 'Corral',
    texto: 'Apoya el respaldo del corral contra el frente del marco, centrado. Todavía sin tornillos.',
    cam: { a: [215, 0, 55], d: 640, dir: [0.72, -0.55, 0.42] },
    anim: [{ n: ['corral'], de: [190, 0, 0], dur: 1.4 }],
  },
  {
    titulo: 'Anclaje',
    texto: 'Baja el anclaje por dentro del corral: la pata vertical pegada al respaldo y la horizontal sobre la cubierta, con sus 3 barrenos sobre las tuercas T.',
    cam: { a: [118, 0, 72], d: 420, dir: [0.62, -0.5, 0.66] },
    anim: [{ n: ['anclaje'], de: [0, 0, 150], dur: 1.4 }],
  },
  {
    titulo: 'Atornilla corral y anclaje',
    texto: 'Al frente, 2 × M3×14 a las tuercas T. Abajo, 2 × M3×12 con tuerca por detrás del respaldo. Arriba, 3 × M3×12 a las tuercas T (M3×10 si la cubierta es de 2 mm).',
    necesitas: 'M3×14 ×2 · M3×12 ×5 · tuercas M3 ×2',
    cam: { a: [126, 0, 58], d: 360, dir: [0.82, -0.32, 0.48] },
    anim: [
      { n: ['tornillos_frente', 'tornillos_abajo'], de: [45, 0, 0] },
      { n: ['tuercas_abajo'], de: [-35, 0, 0], t0: 0.35 },
      { n: ['tornillos_arriba'], de: [0, 0, 45], t0: 0.7 },
    ],
  },
  {
    titulo: 'Horn en la compuerta',
    texto: 'En la mesa: mete el horn de aluminio en el bolsillo del brazo derecho, apuntando a lo largo del brazo, y atorníllalo desde adentro con 2 × M3×8 a sus barrenos de 20.69 y 24.37 mm. Las cabezas quedan metidas en la pieza.',
    necesitas: 'Horn 25T de aluminio · M3×8 ×2',
    cam: { a: [409, -50, 62], d: 330, dir: [0.68, -0.62, 0.4] },
    pos: { compuerta: BANCO, horn: BANCO, tornillos_horn: BANCO },
    anim: [
      { n: ['compuerta'], de: mas(BANCO, [0, 0, 60]), dur: 0.9 },
      { n: ['horn'], de: mas(BANCO, [0, -55, 0]), t0: 0.8 },
      { n: ['tornillos_horn'], de: mas(BANCO, [0, 45, 0]), t0: 1.8 },
    ],
  },
  {
    titulo: 'Compuerta al corral',
    texto: 'Cuélgala por fuera del corral. Lado izquierdo: M3×20 por el brazo y el poste, con tuerca de nylon por dentro; apriétala lo justo para que gire sin juego. El horn del lado derecho queda libre por ahora.',
    necesitas: 'M3×20 · tuerca de nylon M3',
    cam: { a: [250, 15, 70], d: 500, dir: [0.72, 0.55, 0.48] },
    anim: [
      { n: GRUPO_COMP, de: BANCO, dur: 1.3 },
      { n: ['tornillo_pivote'], de: [0, 40, 0], t0: 1.4 },
      { n: ['tuerca_pivote'], de: [0, -35, 0], t0: 1.8 },
    ],
  },
  {
    titulo: 'Servo',
    texto: 'Graba robot_torneo.c, conecta el DS3225, prende con el switch en CERRADA y apaga. Con la compuerta colgada, mete el servo por la ventana del soporte desde afuera, con el eje hacia el horn, hasta que entre en el estriado (mueve tantito la compuerta). Fíjalo con 4 × M3×10 autorroscantes.',
    necesitas: 'DS3225 · M3×10 autorroscante ×4',
    cam: { a: [228, -95, 82], d: 400, dir: [0.4, -0.84, 0.38] },
    anim: [
      { n: ['ds3225'], de: [0, -150, 0], dur: 1.5 },
      { n: ['tornillos_orejas'], de: [0, -35, 0], t0: 1.6 },
    ],
  },
  {
    titulo: 'Calibra',
    texto: 'Con el robot prendido, ajusta COMPUERTA_CERRADA_US hasta que las barras apenas toquen las puntas de las paredes (sin que el servo zumbe fuerte) y COMPUERTA_ABIERTA_US para unos 150°. Si abre hacia el corral, intercambia los dos valores.',
    cam: { a: [190, 0, 85], d: 640, dir: [0.4, -0.88, 0.28] },
    comp: [[0, 0], [0.5, 0], [1.8, 150], [3.0, 150], [4.2, 0]],
  },
  {
    titulo: 'Tapa',
    texto: 'Quita los tornillos de la cubierta que quedan bajo las 4 orejas de la tapa: (−110, ±30), (55, 60) y (0, −31). Pon la tapa y atorníllala desde arriba por los pozos, a esas mismas tuercas T, con tornillos 6 mm más largos que los que quitaste.',
    necesitas: 'M3×14 ×4 (cubierta de 3 mm)',
    cam: { a: [-15, 0, 100], d: 760, dir: [0.55, -0.6, 0.6] },
    anim: [
      { n: ['tapa'], de: [0, 0, 160], dur: 1.4 },
      { n: ['tornillos_tapa'], de: [0, 0, 55], t0: 1.4 },
    ],
  },
  {
    titulo: 'Listo',
    texto: 'Así queda. Con la compuerta arriba el robot empuja el cubo contra el anclaje, y al bajarla lo encierra.',
    necesitas: 'En total: M3×14 ×6 · M3×12 ×5 · M3×10 ×4 · M3×8 ×2 · M3×20 ×1 · tuercas M3 ×2 y 1 de nylon · tuercas T ×2',
    cam: { a: [80, 0, 60], d: 820, dir: [0.64, -0.56, 0.44] },
    comp: [[0, 0], [0.6, 150], [2.6, 150], [3.6, 0]],
    anim: [{ n: ['cubo_bandera'], de: [260, 0, 0], t0: 1.0, dur: 1.4 }],
  },
];

const aparece = {};      // primer paso en el que sale cada nodo
PASOS.forEach((p, i) => {
  for (const a of p.anim || []) for (const n of a.n) if (!(n in aparece)) aparece[n] = i;
  for (const n of Object.keys(p.pos || {})) if (!(n in aparece)) aparece[n] = i;
});
const NARANJA = new THREE.Color(0xff6a13);

function prepararArmado(robot) {
  for (const nom of Object.keys(aparece)) {
    const n = robot.getObjectByName(nom);
    if (!n) { console.warn('falta el nodo', nom); continue; }
    const mats = [];
    n.traverse((o) => {
      if (o.isMesh) {
        if (o !== tapa) o.material = o.material.clone();
        mats.push(o.material);
      }
    });
    armado.nodos[nom] = { n, p0: n.position.clone(), mats };
  }
}

function ease(u) { u = Math.min(1, Math.max(0, u)); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; }

function angulo(keys, t) {
  if (typeof keys === 'number') return keys;
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, a1] = keys[i], [t0, a0] = keys[i - 1];
    if (t <= t1) return a0 + (a1 - a0) * ease((t - t0) / (t1 - t0));
  }
  return keys[keys.length - 1][1];
}

function duracion(p) {
  let d = 0;
  for (const a of p.anim || []) d = Math.max(d, (a.t0 || 0) + (a.dur || 1.1));
  if (p.comp && typeof p.comp !== 'number') d = Math.max(d, p.comp[p.comp.length - 1][0]);
  return d;
}

function aplicarArmado() {
  const k = armado.paso, p = PASOS[k], t = armado.t;
  const animados = new Set();
  for (const [nom, o] of Object.entries(armado.nodos)) {
    const visible = aparece[nom] <= k;
    o.n.visible = visible;
    if (!visible) continue;
    let off = (p.pos && p.pos[nom]) || [0, 0, 0];
    for (const a of p.anim || []) {
      if (!a.n.includes(nom)) continue;
      animados.add(nom);
      const u = ease((t - (a.t0 || 0)) / (a.dur || 1.1));
      off = [a.de[0] + (off[0] - a.de[0]) * u, a.de[1] + (off[1] - a.de[1]) * u, a.de[2] + (off[2] - a.de[2]) * u];
    }
    o.n.position.copy(o.p0).add(R(off[0], off[1], off[2]));
    const brillo = animados.has(nom) ? 0.38 : 0;
    for (const m of o.mats) { m.emissive?.copy(NARANJA); m.emissiveIntensity = brillo; }
  }
  anguloActual = anguloObjetivo = angulo(p.comp ?? 0, t);
  aplicarCompuerta();
}

function avanzarArmado(dt) {
  const d = duracion(PASOS[armado.paso]);
  if (armado.t < d + 0.05) { armado.t = Math.min(d + 0.05, armado.t + dt); aplicarArmado(); }
}

// encuadre de cada paso: las distancias estan pensadas para una pantalla de 16:10 completa;
// se alejan si la parte libre (sin la tarjeta) es mas angosta o mas chata
function encuadre(pos, obj) {
  const z = zonaLibre();
  const tv = Math.tan(THREE.MathUtils.degToRad(camara.fov) / 2);
  const altoVis = z.abajo ? tv * z.h / z.alto : tv;                    // tan del medio angulo vertical libre
  const anchoVis = z.abajo ? tv * z.w / z.alto : tv * z.w / z.h;       // tan del medio angulo horizontal libre
  const k = Math.max(tv / altoVis, (tv * 1.6) / anchoVis, 1);
  return [obj.clone().add(pos.clone().sub(obj).multiplyScalar(k)), obj.clone()];
}

function moverCamara(dt) {
  const c = armado.cam;
  if (!c) return;
  c.u = Math.min(1, c.u + dt / 1.1);
  const e = ease(c.u);
  camara.position.lerpVectors(c.p0, c.p1, e);
  controles.target.lerpVectors(c.t0, c.t1, e);
  if (c.u >= 1) armado.cam = null;
}

function irPaso(k, instantaneo = false) {
  armado.paso = Math.max(0, Math.min(PASOS.length - 1, k));
  armado.t = 0;
  const p = PASOS[armado.paso];
  // primero el texto: la tarjeta cambia de alto y con eso la parte libre de la pantalla
  document.getElementById('a-num').textContent = `Paso ${armado.paso + 1} de ${PASOS.length}`;
  document.getElementById('a-titulo').textContent = p.titulo;
  document.getElementById('a-texto').textContent = p.texto;
  const nec = document.getElementById('a-necesitas');
  nec.textContent = p.necesitas || '';
  nec.hidden = !p.necesitas;
  document.getElementById('a-ant').disabled = armado.paso === 0;
  const sig = document.getElementById('a-sig');
  sig.textContent = armado.paso === PASOS.length - 1 ? 'Terminar' : 'Siguiente ›';
  document.querySelectorAll('#a-puntos span').forEach((s, i) => s.classList.toggle('hecho', i <= armado.paso));
  ajustar();
  const obj = R(...p.cam.a);
  const dir = R(...p.cam.dir).normalize();
  const [p1, t1] = encuadre(obj.clone().addScaledVector(dir, p.cam.d), obj);
  if (instantaneo || RENDER_MODE) {
    camara.position.copy(p1); controles.target.copy(t1); armado.cam = null;
  } else {
    armado.cam = { u: 0, p0: camara.position.clone(), p1, t0: controles.target.clone(), t1 };
  }
  aplicarArmado();
  controles.update();
}

function entrarArmado(k = 0) {
  armado.activo = true;
  autoGiro = false; bGiro?.setAttribute('aria-pressed', false);
  transparente = false; ponerTapaTransparente(false); bTapa?.setAttribute('aria-pressed', false);
  abierta = false; if (bComp) { bComp.textContent = 'Abrir compuerta'; bComp.setAttribute('aria-pressed', false); }
  document.body.classList.add('armando');
  document.getElementById('armado').hidden = false;
  ajustar();
  irPaso(k);
}

function salirArmado() {
  armado.activo = false;
  document.body.classList.remove('armando');
  document.getElementById('armado').hidden = true;
  for (const o of Object.values(armado.nodos)) {
    o.n.visible = true; o.n.position.copy(o.p0);
    for (const m of o.mats) m.emissiveIntensity = 0;
  }
  anguloActual = anguloObjetivo = 0; aplicarCompuerta();
  armado.cam = null;
  ajustar();
  ponerVista('tres_cuartos');
}

const puntos = document.getElementById('a-puntos');
if (puntos) puntos.innerHTML = PASOS.map(() => '<span></span>').join('');
document.getElementById('b-armar')?.addEventListener('click', () => entrarArmado(0));
document.getElementById('a-salir')?.addEventListener('click', salirArmado);
document.getElementById('a-ant')?.addEventListener('click', () => irPaso(armado.paso - 1));
document.getElementById('a-rep')?.addEventListener('click', () => irPaso(armado.paso));
document.getElementById('a-sig')?.addEventListener('click', () => {
  if (armado.paso === PASOS.length - 1) salirArmado(); else irPaso(armado.paso + 1);
});
window.addEventListener('keydown', (e) => {
  if (!armado.activo) return;
  if (e.key === 'ArrowRight') irPaso(armado.paso + 1);
  if (e.key === 'ArrowLeft') irPaso(armado.paso - 1);
  if (e.key === 'Escape') salirArmado();
});
controles.addEventListener('start', () => { armado.cam = null; });

// para revisar cada paso sin interfaz (Playwright)
window.robot.armar = (k, t) => {
  if (!armado.activo) entrarArmado(k);
  irPaso(k, true);
  armado.t = t ?? duracion(PASOS[k]) + 0.05;
  aplicarArmado();
  controles.update();
  renderer.render(escena, camara);
};
window.robot.pasos = PASOS.length;
