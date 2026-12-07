/* Livebild alle paar Sekunden neu holen. Die Adresse bleibt auf dieser App. */
(function () {
  var img = document.getElementById("live");
  if (!img) return;
  var base = img.getAttribute("src").split("?")[0];
  setInterval(function () {
    img.src = base + "?t=" + Date.now();
  }, 3000);
})();
