// Gemeinsam für 3D-Ansicht und Upload-Prüfung: Modell aus Bytes laden, ausmessen, mit Druckbereich vergleichen.
import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { ThreeMFLoader } from 'three/addons/loaders/3MFLoader.js';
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
  let bad = false;
  for (const file of list) {
    const name = list.length > 1 ? file.name + ': ' : '';
    try {
      const d = measure(await parseModel(await file.arrayBuffer(), kindOf(file.name)));
      dims.push(d);
      if (!bed.some((b) => b > 0)) lines.push(name + t('Maße: {d} mm', { d: fmt(d) }));
      else if (fits(d, bed)) lines.push(name + t('✓ Maße: {d} mm – passt aufs Druckbett', { d: fmt(d) }));
      else { bad = true; lines.push(name + t('✗ Maße: {d} mm – zu groß für den Druckbereich ({bed} mm)', { d: fmt(d), bed: fmt(bed) })); }
    } catch (err) {
      console.error(err);
      dims.push(null);
      lines.push(name + t('Die Datei konnte nicht gelesen werden. Ist es eine echte STL-, 3MF- oder STEP-Datei?'));
    }
  }
  return { dims, text: lines.join('\n'), bad };
}
