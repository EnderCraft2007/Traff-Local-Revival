// "uj" mód: a traff.hu 2013-2020-as keretezése a játék körül.
// A szerver csak akkor küldi ezt a fájlt, ha a konzolon az "uj" parancs van érvényben.
// Rajzolt háttér (1560x1024: karácsonykor havas, máskor a normál), rajta a 980x680-as játék 115 ponttal lejjebb, középen,
// mellette a tévé. Minden arányosan kicsinyítve az ablakhoz.
(function () {
  var MAPPA = "ujabb_verzio/keret/";

  function hatterNev() {
    // karácsonyi időszakban (vagy "xmas" paranccsal) a havas háttér, máskor a normál (2016-os, tavaszi);
    // a szerver a fájl elejére írja: window.traffXmas = true / false
    return window.traffXmas ? "advent4" : "spring";
  }

  var css = document.createElement("style");
  css.textContent =
    "html,body{background:#669ACC url('" + MAPPA + "background_" + hatterNev() + ".jpg') no-repeat center top !important;}" +
    "#game{position:absolute !important;box-shadow:0 0 18px rgba(0,0,0,.45);border-radius:6px;overflow:hidden;}" +
    "#ujTv{position:absolute;background:url('" + MAPPA + "tv.png') no-repeat;background-size:100% 100%;z-index:3;" +
    "transition:transform 1s ease;cursor:default;}" +
    "#ujTv:hover{transform:rotate(-10deg);}";
  document.head.appendChild(css);

  function igazit() {
    var g = document.getElementById("game");
    if (!g) return;
    var W = window.innerWidth, H = window.innerHeight;
    // a játék (980x680) a háttér 1560 széles képén 115 ponttal lejjebb kezdődik
    var s = Math.min(W / 1180, (H - 8) / (115 + 680));
    var w = 980 * s, h = 680 * s, left = (W - w) / 2, top = 115 * s;
    g.style.width = w + "px"; g.style.height = h + "px";
    g.style.left = left + "px"; g.style.top = top + "px";
    document.body.style.backgroundSize = (1560 * s) + "px auto";
    var tv = document.getElementById("ujTv");
    if (!tv) {
      tv = document.createElement("div"); tv.id = "ujTv";
      tv.title = "Traff Park bemutató";
      document.body.appendChild(tv);
    }
    var t = 150 * s;
    tv.style.width = t + "px"; tv.style.height = t + "px";
    tv.style.left = (left + w + 8 * s) + "px"; tv.style.top = (top - 20 * s) + "px";
    // a 2013-as karácsonyi oldalon még nem volt tévé, csak a 2016-os normálon
    tv.style.display = (!window.traffXmas && left + w + t < W) ? "block" : "none";
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", igazit);
  else igazit();
  window.addEventListener("resize", igazit);
  window.traffUjKeret = true;
})();
