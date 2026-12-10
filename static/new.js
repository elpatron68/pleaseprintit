// Neuer Auftrag: 3D-Datei schon im Browser ausmessen und gegen den Druckbereich prüfen; Ablagefeld.
import { checkFiles, parseBed, t } from './model.js';

const form = document.getElementById('order');
const fileIn = form.elements.model;
const urlIn = form.elements.url;
const check = document.getElementById('check');
const submit = form.querySelector('button[type=submit]');
const bed = parseBed(form.dataset.bed);
const admin = form.dataset.admin === '1';

function say(text, cls) { check.textContent = text; check.className = 'check ' + (cls || ''); }
// je Datei ein Satz dims_x/y/z in Auswahl-Reihenfolge (leer, wenn nicht messbar)
function setDims(list) {
  document.getElementById('dims-fields').replaceChildren(...(list || []).flatMap((d) => ['x', 'y', 'z'].map((a, i) => {
    const input = document.createElement('input');
    input.type = 'hidden';
    input.name = 'dims_' + a;
    input.value = d ? d[i].toFixed(2) : '';
    return input;
  })));
}

let run = 0;   // neue Auswahl während des Messens: altes Ergebnis verwerfen
fileIn.addEventListener('change', async () => {
  const mine = ++run;
  setDims(null);
  submit.disabled = false;
  say('');
  const files = fileIn.files;
  if (!files.length) return;
  urlIn.value = '';                       // entweder Link oder Datei
  say(t('{name} wird ausgemessen …', { name: [...files].map((f) => f.name).join(', ') }));
  const r = await checkFiles(files, bed);
  if (mine !== run) return;
  setDims(r.dims);
  const tooBig = r.bad && !r.tooBig;
  say(r.text + (tooBig ? '\n' + (admin ? t('Als Werkstatt kannst du trotzdem anlegen.') : t('Bitte verkleinern oder teilen.')) : ''),
      r.bad ? 'bad' : r.warn ? 'warn' : 'ok');
  if (r.tooBig || (r.bad && !admin)) submit.disabled = true;
});

urlIn.addEventListener('input', () => {
  if (urlIn.value && fileIn.value) { fileIn.value = ''; run++; setDims(null); say(''); submit.disabled = false; }
});

// Ablagefeld hervorheben, solange eine Datei darübergezogen wird (das Ablegen selbst übernimmt das Datei-Feld)
const drop = fileIn.closest('.drop');
for (const [ev, on] of [['dragenter', true], ['dragleave', false], ['drop', false]]) {
  fileIn.addEventListener(ev, () => drop.classList.toggle('over', on));
}
