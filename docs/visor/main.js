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
controles.minDistance = 250;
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
  camara.aspect = w / h;
  camara.updateProjectionMatrix();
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
  for (const nom of ['compuerta', 'horn', 'tornillo_horn']) {
    const n = robot.getObjectByName(nom);
    if (n) compuerta.push(n);
  }
  escena.add(robot);
  ajustar();
  ponerVista('tres_cuartos');
  document.body.classList.add('listo');
  window.__listo = true;
  if (!RENDER_MODE) bucle();
}, (e) => { console.error(e); document.getElementById('estado').textContent = 'No se pudo cargar el modelo'; });

let t0 = performance.now();
function bucle() {
  requestAnimationFrame(bucle);
  const t = performance.now(), dt = Math.min(0.05, (t - t0) / 1000); t0 = t;
  if (anguloActual !== anguloObjetivo) {
    const paso = 120 * dt;  // grados por segundo
    const d = anguloObjetivo - anguloActual;
    anguloActual += Math.abs(d) < paso ? d : Math.sign(d) * paso;
    aplicarCompuerta();
  }
  if (autoGiro) {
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
