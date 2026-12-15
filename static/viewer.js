import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { assess, fmt, measure, parseBed, parseModel, t } from './model.js';

const csrf = { 'X-CSRF': document.querySelector('meta[name=csrf]')?.content || '' };
const box = document.getElementById('viewer');
const dims = document.getElementById('dims');
const { src, kind, thumb, measure: measureUrl } = box.dataset;
const bed = parseBed(box.dataset.bed);

// Transparenter Hintergrund: das Druckbett-Raster aus dem CSS scheint durch; Vorschaubilder passen zu Hell und Dunkel
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setClearColor(0x000000, 0);
renderer.setPixelRatio(window.devicePixelRatio);
box.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.add(new THREE.HemisphereLight(0xffffff, 0x888888, 2));
const camera = new THREE.PerspectiveCamera(40, 16 / 9, 0.1, 100000);
const sun = new THREE.DirectionalLight(0xffffff, 2);
sun.position.set(1, 2, 3);
camera.add(sun);
scene.add(camera);

const controls = new OrbitControls(camera, renderer.domElement);
const render = () => renderer.render(scene, camera);
controls.addEventListener('change', render);

new ResizeObserver(() => {
  renderer.setSize(box.clientWidth, box.clientHeight);
  camera.aspect = box.clientWidth / box.clientHeight;
  camera.updateProjectionMatrix();
  render();
}).observe(box);

function show(object, buf) {
  const size = measure(object);
  const limited = bed.some((b) => b > 0);
  const r = assess(object, buf, kind, bed);
  // Slicer-Projekt mit mehreren Platten: Maße je Platte statt einer Box über alles
  dims.textContent = r.multi
    ? r.plates.map((p, i) => t('Platte {n}', { n: i + 1 }) + ': ' + fmt(p.dims) + ' mm').join(' -- ')
    : t('Maße: {d} mm (B × T × H)', { d: fmt(size) });
  if (limited) {
    const tag = document.createElement('span');
    tag.className = r.ok ? 'fit ok' : r.warn ? 'fit warn' : 'fit bad';
    tag.textContent = r.warn ? t('⚠ passt nur in Teilen – die Werkstatt prüft das')
      : !r.ok ? t('✗ größer als Druckbereich ({bed} mm)', { bed: fmt(bed) })
        : r.plates.some((p) => p.rotated) ? t('✓ passt gedreht aufs Druckbett') : t('✓ passt aufs Druckbett');
    dims.append(' ', tag);
  }

  if (measureUrl && object.userData.volume) {   // STEP: Volumen für die Kostenschätzung einmalig nachreichen
    const fd = new FormData();
    fd.append('volume', object.userData.volume);
    ['x', 'y', 'z'].forEach((a, i) => fd.append('dims_' + a, size[i].toFixed(2)));
    fetch(measureUrl, { method: 'POST', body: fd, headers: csrf });
  }

  object.rotation.x = -Math.PI / 2; // Z-oben (Drucker) → Y-oben (three.js)
  const wrap = new THREE.Group();
  wrap.add(object);
  const center = new THREE.Box3().setFromObject(wrap).getCenter(new THREE.Vector3());
  object.position.sub(center);
  scene.add(wrap);

  const radius = Math.max(...size) || 1;
  camera.position.set(radius * 1.2, radius * 0.9, radius * 1.6);
  controls.target.set(0, 0, 0);
  controls.update();
  render();

  if (thumb) {
    renderer.domElement.toBlob((blob) => {
      const fd = new FormData();
      fd.append('image', blob, 'vorschau.png');
      fetch(thumb, { method: 'POST', body: fd, headers: csrf });
    }, 'image/png');
  }
}

fetch(src)
  .then((r) => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); })
  .then(async (buf) => show(await parseModel(buf, kind), buf))
  .catch((err) => { dims.textContent = t('Modell konnte nicht angezeigt werden.'); console.error(err); });
