// Gemeinsam für 3D-Ansicht und Upload-Prüfung: Modell aus Bytes laden, ausmessen, mit Druckbereich vergleichen.
import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { ThreeMFLoader } from 'three/addons/loaders/3MFLoader.js';
import { unzipSync } from 'three/addons/libs/fflate.module.js';
import { readStep, volumeCm3 } from './step.js';

const MATERIAL = new THREE.MeshStandardMaterial({ color: 0xf07a2a, roughness: 0.55 }); // Filament-Orange

/** Dateiart aus dem Namen, wie beim Upload (der Server prüft danach den Inhalt). */
export function kindOf(name) {
  const n = name.toLowerCase();
  return n.endsWith('.3mf') ? '3mf' : n.endsWith('.step') || n.endsWith('.stp') ? 'step' : 'stl';
}

export async function parseModel(buffer, kind) {
  if (kind === 'step') {
    const meshes = await readStep(buffer);
    const group = new THREE.Group();
    for (const m of meshes) {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(m.attributes.position.array, 3));
      geo.setIndex(m.index.array);
      if (m.attributes.normal) geo.setAttribute('normal', new THREE.Float32BufferAttribute(m.attributes.normal.array, 3));
      else geo.computeVertexNormals();
      group.add(new THREE.Mesh(geo, MATERIAL));
    }
    group.userData.volume = volumeCm3(meshes);
    return group;
  }
  if (kind === 'stl') {
    const geo = new STLLoader().parse(buffer);
    geo.computeVertexNormals();
    return new THREE.Mesh(geo, MATERIAL);
  }
  // ponytail: 3MF-Einheit wird als mm angenommen (Standard); "inch"-Dateien zeigen falsche Maße
  const group = new ThreeMFLoader().parse(buffer);
  // Ohne Farbangabe liefert der Loader Weiß – auf hellem Grund unsichtbar
  group.traverse((o) => {
    if (o.isMesh && o.material.color?.getHex() === 0xffffff) o.material = MATERIAL;
  });
  return group;
}

/** Maße [x, y, z] in mm, in den Koordinaten der Datei (3D-Druck: Z ist oben).
 * precise: sonst wird nur die lokale Box gedreht. Ein schräg liegendes Teil wirkt dann größer, als es ist. */
export function measure(object) {
  const s = new THREE.Box3().setFromObject(object, true).getSize(new THREE.Vector3());
  return [s.x, s.y, s.z];
}

/** Wie models.fits() in Python: Drehen erlaubt (sortiert vergleichen); 0 = keine Grenze. */
export function fits(dims, bed) {
  if (!bed.every((b) => b > 0)) return dims.every((d, i) => !bed[i] || d <= bed[i]);
  const a = [...dims].sort((x, y) => x - y), b = [...bed].sort((x, y) => x - y);
  return a.every((d, i) => d <= b[i] + 0.01);
}

/** Konvexe Hülle (Andrew) der Grundriss-Punkte [x0, y0, x1, y1, …] als Liste [[x, y], …]. */
export function hull2d(xy) {
  const n = xy.length / 2, idx = Array.from({ length: n }, (_, i) => i);
  idx.sort((a, b) => xy[2 * a] - xy[2 * b] || xy[2 * a + 1] - xy[2 * b + 1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (order) => {
    const h = [];
    for (const i of order) {
      const p = [xy[2 * i], xy[2 * i + 1]];
      while (h.length > 1 && cross(h[h.length - 2], h[h.length - 1], p) <= 0) h.pop();
      h.push(p);
    }
    h.pop();
    return h;
  };
  return [...half(idx), ...half(idx.reverse())];
}

/** Passt der Grundriss (konvexe Hülle) um die Hochachse gedreht aufs Bett?
 * Liefert die Maße [x, y, z] in der passenden Lage (kleinste Fläche) oder null. Gradweise genügt:
 * 1° Drehung verschiebt bei 300 mm höchstens ~2,6 mm, dafür bleibt das Ergebnis vorsichtig. */
export function fitRotated(hull, height, bed) {
  const [bx, by, bz] = bed;
  if (bz > 0 && height > bz + 0.01) return null;
  let best = null;
  for (let deg = 0; deg < 180; deg++) {
    const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const [x, y] of hull) {
      const u = x * c - y * s, v = x * s + y * c;
      if (u < x0) x0 = u; if (u > x1) x1 = u; if (v < y0) y0 = v; if (v > y1) y1 = v;
    }
    const w = x1 - x0, d = y1 - y0;
    if ((!bx || w <= bx + 0.01) && (!by || d <= by + 0.01) && (!best || w * d < best[0] * best[1])) best = [w, d, height];
  }
  return best;
}

/** Weltkoordinaten aller Ecken: Grundriss-Punkte und Höhe. */
function points(objects) {
  const xy = [], v = new THREE.Vector3();
  let z0 = Infinity, z1 = -Infinity;
  for (const root of objects) {
    root.updateWorldMatrix(true, true);
    root.traverse((o) => {
      const pos = o.isMesh && o.geometry.attributes.position;
      if (!pos) return;
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
        xy.push(v.x, v.y);
        if (v.z < z0) z0 = v.z; if (v.z > z1) z1 = v.z;
      }
    });
  }
  return { xy, height: z1 - z0 };
}

/** Eine Platte (Liste von Objekten) bewerten → { dims, fit: Maße in Drucklage oder null, rotated }. */
function judge(objects, bed) {
  const box = new THREE.Box3();
  for (const o of objects) box.expandByObject(o, true);
  const s = box.getSize(new THREE.Vector3()), dims = [s.x, s.y, s.z];
  if (!bed.some((b) => b > 0) || fits(dims, bed)) return { dims, fit: dims, rotated: false };
  // erst wenn die Box nicht passt: Grundriss drehen (die Hülle kostet bei großen Netzen etwas Zeit)
  const { xy, height } = points(objects);
  const fit = xy.length ? fitRotated(hull2d(xy), height, bed) : null;
  return { dims, fit, rotated: !!fit };
}

/** Slicer-Projekt (Bambu/Orca/Creality): welche Build-Objekte auf welcher Platte liegen.
 * Liefert je Platte die Liste der Build-Positionen (Reihenfolge wie im <build>) oder null. */
export function platesOf(buffer) {
  try {
    const files = unzipSync(new Uint8Array(buffer), {
      filter: (f) => /^(3D\/3dmodel\.model|Metadata\/model_settings\.config)$/i.test(f.name),
    });
    const get = (re) => Object.entries(files).find(([n]) => re.test(n))?.[1];
    const model = get(/^3D\/3dmodel\.model$/i), config = get(/model_settings\.config$/i);
    if (!model || !config) return null;
    const xml = (b) => new DOMParser().parseFromString(new TextDecoder().decode(b), 'application/xml');
    const items = [...xml(model).getElementsByTagName('item')].map((i) => i.getAttribute('objectid'));
    const plates = [...xml(config).getElementsByTagName('plate')].map((p) =>
      [...p.getElementsByTagName('metadata')].filter((m) => m.getAttribute('key') === 'object_id')
        .map((m) => m.getAttribute('value')));
    if (plates.length < 2) return null;
    const result = plates.map((ids) => items.flatMap((id, i) => (ids.includes(id) ? [i] : []))).filter((p) => p.length);
    return result.length > 1 ? result : null;
  } catch (err) {
    console.error(err);
    return null;
  }
}

/** Modell bewerten: je Platte Maße und Lage; warn = mehrere Objekte ohne Plattenangabe,
 * die nur einzeln passen (vielleicht getrennte Drucke) – das entscheidet die Werkstatt.
 * → { plates: [{ dims, fit, rotated }], multi: aus Slicer-Platten, warn, ok } */
export function assess(object, buffer, kind, bed) {
  const parts = object.children;
  const plates = kind === '3mf' && buffer ? platesOf(buffer) : null;
  if (plates) {
    const res = plates.map((idx) => judge(idx.map((i) => parts[i]).filter(Boolean), bed));
    return { plates: res, multi: true, warn: false, ok: res.every((p) => p.fit) };
  }
  const whole = judge([object], bed);
  if (whole.fit || kind !== '3mf' || parts.length < 2) return { plates: [whole], multi: false, warn: false, ok: !!whole.fit };
  const warn = parts.every((p) => judge([p], bed).fit);
  return { plates: [whole], multi: false, warn, ok: false };
}

// Texte in der gewählten Sprache: base.html legt die nötigen Übersetzungen als JSON ab (#i18n)
const T = JSON.parse(document.getElementById('i18n')?.textContent || '{}');
export const t = (s, vars = {}) => (T[s] || s).replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
const LOCALE = { de: 'de-DE', en: 'en-GB', fr: 'fr-FR' }[document.documentElement.lang] || 'de-DE';
export const mm = (v) => v.toLocaleString(LOCALE, { maximumFractionDigits: 1 });
export const fmt = (d) => d.map(mm).join(' × ');
export const parseBed = (s) => (s || '0,0,0').split(',').map(Number);

const MAX = 100 * 1024 * 1024;   // gilt je Upload für alle Dateien zusammen

/** Alle gewählten Dateien ausmessen → { dims: [[x,y,z]|null], text, bad: passt etwas nicht oder ist unlesbar }. */
export async function checkFiles(files, bed) {
  const list = [...files];
  if (list.reduce((s, f) => s + f.size, 0) > MAX) return { dims: [], text: t('✗ Die Dateien sind zusammen größer als 100 MB.'), bad: true, tooBig: true };
  const dims = [], lines = [];
  let bad = false, warn = false;
  const limited = bed.some((b) => b > 0);
  const line = (p) => (!limited ? t('Maße: {d} mm', { d: fmt(p.dims) })
    : p.rotated ? t('✓ Maße: {d} mm – passt gedreht aufs Druckbett (Platzbedarf {f} mm)', { d: fmt(p.dims), f: fmt(p.fit.slice(0, 2)) })
      : p.fit ? t('✓ Maße: {d} mm – passt aufs Druckbett', { d: fmt(p.dims) })
        : t('✗ Maße: {d} mm – zu groß für den Druckbereich ({bed} mm)', { d: fmt(p.dims), bed: fmt(bed) }));
  for (const file of list) {
    const name = list.length > 1 ? file.name + ': ' : '';
    try {
      const kind = kindOf(file.name), buffer = await file.arrayBuffer();
      const r = assess(await parseModel(buffer, kind), buffer, kind, bed);
      if (!r.ok && !r.warn) bad = true;
      if (r.warn) {
        warn = true;
        dims.push(null);   // vielleicht getrennte Drucke: der Server prüft dann nicht, die Werkstatt entscheidet
        lines.push(name + t('⚠ Maße: {d} mm – größer als der Druckbereich, aber jedes Teil passt einzeln. Die Werkstatt prüft das.', { d: fmt(r.plates[0].dims) }));
      } else if (r.multi) {
        // Maße der größten Platte in Drucklage: passt die, passen alle (der Server prüft wie bisher)
        const big = r.plates.reduce((a, p) => ((p.fit || p.dims).reduce((x, y) => x * y) > (a.fit || a.dims).reduce((x, y) => x * y) ? p : a));
        dims.push(r.ok ? big.fit : (r.plates.find((p) => !p.fit) || big).dims);
        lines.push(name + t('Projekt mit {n} Platten:', { n: r.plates.length }),
          ...r.plates.map((p, i) => '  ' + t('Platte {n}', { n: i + 1 }) + ': ' + line(p)));
      } else {
        const p = r.plates[0];
        dims.push(p.fit || p.dims);   // in Drucklage, damit die Server-Prüfung dieselbe Antwort gibt
        lines.push(name + line(p));
      }
    } catch (err) {
      console.error(err);
      dims.push(null);
      lines.push(name + t('Die Datei konnte nicht gelesen werden. Ist es eine echte STL-, 3MF- oder STEP-Datei?'));
    }
  }
  return { dims, text: lines.join('\n'), bad, warn: warn && !bad };
}
