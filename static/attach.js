// Werkstatt hinterlegt Dateien: Größe prüfen und nur hinweisen, nie sperren.
import { checkFiles, parseBed, t } from './model.js';

const input = document.getElementById('mdl');
const out = document.getElementById('mdl-check');
let run = 0;
input?.addEventListener('change', async () => {
  const mine = ++run;
  out.textContent = input.files.length ? t('{name} wird ausgemessen …', { name: [...input.files].map((f) => f.name).join(', ') }) : '';
  if (!input.files.length) return;
  const r = await checkFiles(input.files, parseBed(input.dataset.bed));
  if (mine !== run) return;
  out.textContent = r.text;
  out.className = 'check ' + (r.bad ? 'bad' : r.warn ? 'warn' : 'ok');
});
