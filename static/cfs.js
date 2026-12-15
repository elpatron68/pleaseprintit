/* CFS-Fächer je Werkzeug im G-code. Die Texte stehen als data-Attribute im Formular. */
(function () {
  var map = document.getElementById("cfs-map");
  var file = document.querySelector("#drucker input[type=file]");
  var proto = document.getElementById("cfs-proto");
  if (!map || !file || !proto || !file.files) return;

  function fill(target, parts) {
    target.length = 0;
    parts.forEach(function (part) { if (part) target.push(part); });
  }

  function lineOf(text, colours, types, used) {
    var found;
    if ((found = text.match(/^;\s*filament_colour\s*=\s*(.+)$/i)))
      fill(colours, found[1].split(";").map(function (part) { return part.trim(); }));
    else if ((found = text.match(/^;\s*filament_type\s*=\s*(.+)$/i)))
      fill(types, found[1].split(";").map(function (part) { return part.trim(); }));
    else if ((found = text.match(/^T(\d+)\b/)) && +found[1] < 16) used[+found[1]] = 1;
  }

  function paint(sel) {
    var dot = sel.parentNode.querySelector(".swatch");
    var opt = sel.options[sel.selectedIndex];
    var tint = opt ? opt.getAttribute("data-color") || "" : "";
    if (!dot) return;
    dot.style.background = tint;
    dot.classList.toggle("random", !tint);
  }

  /* Eine eigene Wahl bleibt. Das Einlesen legt die Zeilen neu an, die Farbzeile
     steht oft erst am Dateiende, und ein stilles Zurücksetzen würde z. B. 1D wieder zu 1A.
     data-slots ist die zuletzt gesendete Zuordnung, damit sie nach dem Neuladen noch da ist. */
  var picked = {};
  (map.getAttribute("data-slots") || "").split(",").forEach(function (part) {
    var bits = part.split("=");
    if (bits.length === 2 && bits[0] && bits[1]) picked["slot-" + bits[0]] = bits[1];
  });
  document.getElementById("cfs-rows").addEventListener("change", function (ev) {
    var sel = ev.target;
    if (!sel || sel.tagName !== "SELECT" || !sel.name) return;
    picked[sel.name] = sel.value;
    paint(sel);
  });

  function pick(sel, want) {
    if (!want) return;
    Array.prototype.forEach.call(sel.options, function (opt) {
      if ((opt.getAttribute("data-color") || "").toUpperCase() === want) sel.value = opt.value;
    });
    paint(sel);
  }

  function wantOf(colours, index) {
    var raw = colours[index] || map.getAttribute("data-want") || "";
    var hex = raw.replace("#", "").slice(-6).toUpperCase();
    return hex ? "#" + hex : "";
  }

  function rows(indexes, colours, types) {
    var box = document.getElementById("cfs-rows");
    var one = indexes.length === 1;
    box.textContent = "";
    indexes.forEach(function (index) {
      var label = document.createElement("label");
      label.className = "cfs-line";
      var dot = document.createElement("span");
      dot.className = "swatch";
      var title = document.createElement("span");
      title.className = "cfs-label";
      var name = one ? map.getAttribute("data-one") : map.getAttribute("data-tool").replace("__N__", String(index + 1));
      if (!one && types[index]) name += " -- " + map.getAttribute("data-type").replace("__T__", types[index]);
      title.textContent = name;
      var sel = proto.cloneNode(true);
      sel.removeAttribute("id");   // #cfs-proto ist absichtlich unsichtbar, die Kopie soll das Fach zeigen
      sel.hidden = false;
      sel.required = true;
      sel.name = "slot-" + (index + 1);
      label.append(dot, title, sel);
      box.appendChild(label);
      var keep = picked[sel.name];
      if (keep) sel.value = keep;
      if (keep && sel.value === keep) paint(sel);
      else pick(sel, wantOf(colours, index));
    });
  }

  file.addEventListener("change", function () {
    var chosen = file.files && file.files[0];
    if (!chosen || !chosen.stream) return;
    var reader = chosen.stream().getReader();
    var dec = new TextDecoder("utf-8");
    var carry = "", colours = [], types = [], used = {};
    function finish() {
      if (carry) lineOf(carry, colours, types, used);
      var indexes = Object.keys(used).map(Number).sort(function (a, b) { return a - b; });
      if (!indexes.length) {
        var count = Math.min(16, Math.max(colours.length, types.length, 1));
        indexes = [];
        for (var i = 0; i < count; i++) indexes.push(i);
      }
      rows(indexes, colours, types);
    }
    (function pump() {
      reader.read().then(function (part) {
        if (part.done) { finish(); return; }
        carry += dec.decode(part.value, {stream: true});
        var cut;
        while ((cut = carry.indexOf("\n")) >= 0) {
          lineOf(carry.slice(0, cut), colours, types, used);
          carry = carry.slice(cut + 1);
        }
        pump();
      }, finish);
    })();
  });

  /* Hinterlegte G-code-Dateien: je Datei ein eigenes Formular mit eigener Zuordnung. */
  document.getElementById("drucker").addEventListener("change", function (ev) {
    var sel = ev.target;
    if (sel && sel.tagName === "SELECT" && sel.closest(".gcode-send")) paint(sel);
  });
  Array.prototype.forEach.call(document.querySelectorAll("#drucker .cfs-line select"), paint);
})();
