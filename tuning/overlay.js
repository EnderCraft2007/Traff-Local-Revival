// Tuning műhely jelenet a játék fölött.
// A módosított map.swf a térképen a Trafftuning behajtónál szól a helyi szervernek
// (/tuning/jel/open). Ez az oldal figyeli a szervert, és ilyenkor megnyitja a
// műhelyt. A "Kész" (pipa) után jelez a szervernek (/tuning/jel/done), mire a
// térkép a garázsba viszi a Traffot, ahol már az új kozmetikumokkal jelenik meg.
// (Nem kell hozzá a Flash<->JavaScript híd, ami nem minden böngészőben működik.)
(function () {
  var css = document.createElement("style");
  css.textContent =
    "#tuningOverlay{position:fixed;left:0;top:0;width:100%;height:100%;background:#3b2a12;display:none;z-index:9999}" +
    "#tuningOverlay iframe{position:absolute;inset:0;width:100%;height:100%;border:0;background:#3b2a12}";
  document.head.appendChild(css);

  var overlay = null, nyitva = false, utolso = null, modulNyitaskor = null, bootId = null, unnepUtolso = null;

  // Ruffle-lel (ruffle.html) a műhely a játék ALATT van, pontosan ott, ahol az Átalakító műhely:
  // a játék átlátszó, a térkép eltűnik, így a fejléc, a fémkeret, a hangerő-panel és az
  // üzenetablakok a műhely fölött látszanak. Az egér a jelenet területén a műhelyé, máshol
  // (és ha a játék felül valamit mutat) a játéké.
  var flashFelul = false, utolsoPont = null;
  function jatekElem() { return window.traffGameElement ? window.traffGameElement() : null; }
  function alattMod() { var el = jatekElem(); return !!(el && el.getBoundingClientRect); }
  function jatekTer() {  // a 980x680-as játékvászon helye az oldalon
    var el = jatekElem(); if (!el) return null;
    var r = el.getBoundingClientRect(); if (r.width < 10 || r.height < 10) return null;
    var k = Math.min(r.width / 980, r.height / 680);
    return { k: k, ox: r.left + (r.width - 980 * k) / 2, oy: r.top };  // a játék felülre igazít
  }
  function utvonal(x, y) {
    var el = jatekElem();
    if (!el) return;
    if (!nyitva) { el.style.pointerEvents = ""; return; }
    utolsoPont = [x, y];
    var t = jatekTer(); if (!t) return;
    var gx = (x - t.ox) / t.k, gy = (y - t.oy) / t.k;
    var jelenetben = gx >= 9 && gx <= 971 && gy >= 72 && gy <= 630;
    el.style.pointerEvents = (flashFelul || !jelenetben) ? "auto" : "none";
  }
  document.addEventListener("pointermove", function (e) { utvonal(e.clientX, e.clientY); }, true);
  document.addEventListener("pointerdown", function (e) { utvonal(e.clientX, e.clientY); }, true);
  // a játék szól (main.swf), ha felül megjelenik/eltűnik valami (hangerő, üzenetablak, töltés)
  window.traffFlashFelul = function (b) {
    flashFelul = !!b;
    var el = jatekElem();
    if (utolsoPont) utvonal(utolsoPont[0], utolsoPont[1]);
    else if (el && nyitva) el.style.pointerEvents = flashFelul ? "auto" : "none";
  };
  function flashnakSzol(b, proba) {  // a játékban a térkép elrejtése / visszahozása
    var el = jatekElem();
    try { el.traffTuningNyitva(b); }
    catch (e) { if ((proba || 0) < 20) setTimeout(function () { flashnakSzol(b, (proba || 0) + 1); }, 250); }
  }
  function alattNyit() {
    var el = jatekElem();
    el.style.position = "relative"; el.style.zIndex = "2";
    overlay.style.zIndex = "1";
    flashFelul = false;
    flashnakSzol(true);
    var fr = overlay.querySelector("iframe");
    fr.addEventListener("load", function () {
      try {
        fr.contentDocument.addEventListener("pointermove", function (e) {
          var b = fr.getBoundingClientRect(); utvonal(b.left + e.clientX, b.top + e.clientY);
        }, true);
      } catch (e) {}
    });
  }
  function alattZar() {
    var el = jatekElem(); if (!el) return;
    el.style.pointerEvents = "";
    flashFelul = false; utolsoPont = null;
    flashnakSzol(false);
  }

  // Tűzijáték, amikor a Traff most lett Traffkövet (a szerver "unnep" számlálója nő).
  // Hang: tuning/tuzijatek.wav; a rajz a játék fölött van, de a kattintásokat átengedi.
  var DURRANASOK = [0.7, 1.45, 2.2, 3.1, 3.5, 4.4, 4.9];   // a hang durranásaihoz igazítva (mp)
  function tuzijatek() {
    try { var hang = new Audio("tuning/tuzijatek.wav"); hang.volume = 0.8; hang.play(); } catch (e) {}
    var el = window.traffGameElement ? window.traffGameElement() : null;
    var r = el && el.getBoundingClientRect ? el.getBoundingClientRect()
                                           : { left: 0, top: 0, width: innerWidth, height: innerHeight };
    var cv = document.createElement("canvas");
    cv.width = Math.max(10, Math.round(r.width)); cv.height = Math.max(10, Math.round(r.height));
    cv.style.cssText = "position:fixed;pointer-events:none;z-index:10000;left:" + r.left + "px;top:" +
                       r.top + "px;width:" + r.width + "px;height:" + r.height + "px";
    document.body.appendChild(cv);
    var g = cv.getContext("2d"), W = cv.width, H = cv.height, k = Math.min(W / 980, H / 680);
    var szinek = ["#ffd23f", "#ff5e5b", "#3ec1ff", "#7cff6b", "#ff9cf2", "#ffffff", "#ffa52e"];
    var reszek = [], raketak = [], kezd = performance.now(), kov = 0;
    function ujRaketa(t) {
      var x = W * (0.15 + Math.random() * 0.7);
      raketak.push({ x: x, y: H, cx: x + (Math.random() - 0.5) * 120 * k, cy: H * (0.15 + Math.random() * 0.3),
                     t0: t, d: 0.7, szin: szinek[Math.floor(Math.random() * szinek.length)] });
    }
    function robban(x, y, szin) {
      var db = 70 + Math.floor(Math.random() * 40), masik = szinek[Math.floor(Math.random() * szinek.length)];
      for (var i = 0; i < db; i++) {
        var a = Math.random() * Math.PI * 2, v = (1.5 + Math.random() * 3.5) * k * 60;
        reszek.push({ x: x, y: y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, el: 0,
                      max: 1.2 + Math.random() * 0.9, szin: i % 3 ? szin : masik });
      }
    }
    var elozo = kezd;
    function rajzol(most) {
      var t = (most - kezd) / 1000, dt = Math.min(0.05, (most - elozo) / 1000); elozo = most;
      while (kov < DURRANASOK.length && t >= DURRANASOK[kov] - 0.7) { ujRaketa(DURRANASOK[kov] - 0.7); kov++; }
      g.clearRect(0, 0, W, H);
      g.globalCompositeOperation = "lighter";
      for (var i = raketak.length - 1; i >= 0; i--) {
        var q = raketak[i], u = (t - q.t0) / q.d;
        if (u >= 1) { robban(q.cx, q.cy, q.szin); raketak.splice(i, 1); continue; }
        var e = 1 - Math.pow(1 - u, 2), x = q.x + (q.cx - q.x) * e, y = q.y + (q.cy - q.y) * e;
        g.fillStyle = "rgba(255,230,160,0.9)"; g.beginPath(); g.arc(x, y, 3 * k + 1, 0, 7); g.fill();
        g.fillStyle = "rgba(255,180,80,0.35)"; g.beginPath(); g.arc(x, y + 10 * k, 2 * k + 1, 0, 7); g.fill();
      }
      for (var j = reszek.length - 1; j >= 0; j--) {
        var p = reszek[j]; p.el += dt;
        if (p.el > p.max) { reszek.splice(j, 1); continue; }
        p.vx *= 0.985; p.vy = p.vy * 0.985 + 90 * k * dt; p.x += p.vx * dt; p.y += p.vy * dt;
        var al = 1 - p.el / p.max;
        g.globalAlpha = al * (0.75 + 0.25 * Math.random());
        g.fillStyle = p.szin; g.beginPath(); g.arc(p.x, p.y, (2.2 * k + 0.8) * (0.5 + al / 2), 0, 7); g.fill();
      }
      g.globalAlpha = 1; g.globalCompositeOperation = "source-over";
      if (t < 7.5 || reszek.length || raketak.length) requestAnimationFrame(rajzol);
      else cv.parentNode && cv.parentNode.removeChild(cv);
    }
    requestAnimationFrame(rajzol);
  }
  window.traffTuzijatek = tuzijatek;   // kézi próbához a böngésző konzoljából

  function jel(muvelet, kesz, dest) {
    var x = new XMLHttpRequest();
    x.open("GET", "/tuning/jel/" + muvelet + "?t=" + Date.now() + (dest ? "&dest=" + dest : ""), true);
    x.onload = function () { try { kesz && kesz(JSON.parse(x.responseText)); } catch (e) {} };
    x.send();
  }

  // A jelenet ugyanoda kerül, ahol a játék a többi helyszínt mutatja (pl. a szervízt):
  // a 980x680-as játékvásznon a felső sáv alatt, a 70. ponttól, 980x560 méretben.
  function igazit() {
    if (!overlay) return;
    var t = jatekTer();
    if (!t) return;
    var k = t.k, ox = t.ox, oy = t.oy;
    if (alattMod()) {
      // pontosan a helyszínek helyére (980x560 a 70. ponttól); a keret és a fejléc rajta van
      overlay.style.left = Math.round(ox) + "px";
      overlay.style.top = Math.round(oy + 70 * k) + "px";
      overlay.style.width = Math.round(980 * k) + "px";
      overlay.style.height = Math.round(560 * k) + "px";
      return;
    }
    // a fémkereten belüli nyílás (játék-koordinátában): x 9..971, y 75..630;
    // ebbe illesztjük a 980x560-as jelenetet, arányosan, középre
    var bx = 9, by = 75, bw = 962, bh = 555;
    var f = Math.min(bw / 980, bh / 560), w = 980 * f, h = 560 * f;
    overlay.style.left = Math.round(ox + (bx + (bw - w) / 2) * k) + "px";
    overlay.style.top = Math.round(oy + (by + (bh - h) / 2) * k) + "px";
    overlay.style.width = Math.round(w * k) + "px";
    overlay.style.height = Math.round(h * k) + "px";
  }
  window.addEventListener("resize", igazit);

  function open() {
    if (!overlay) {
      overlay = document.createElement("div");
      overlay.id = "tuningOverlay";
      overlay.innerHTML = '<iframe src="tuning/index.html"></iframe>';
      document.body.appendChild(overlay);
      if (alattMod()) alattNyit();
    }
    overlay.style.display = "block";
    igazit();
    nyitva = true;
  }

  // Régi útvonal (Flash -> JavaScript), ha valaha mégis meghívná valami.
  window.traffOpenTuning = function () { setTimeout(open, 0); return true; };

  window.traffTuningClose = function (dest) {
    if (overlay) {
      // az iframe eltávolítása a szaki hangját is leállítja
      overlay.parentNode.removeChild(overlay);
      overlay = null;
    }
    nyitva = false;
    modulNyitaskor = null;
    alattZar();
    jel("done", null, dest === "map" ? "map" : "garage");
  };

  // A szerver figyelése: ha a térképen behajtottál a Trafftuningba, megnyílik a műhely.
  // Ha nyitott műhelynél a játék új képernyőt tölt be (pl. a fejlécen a garázs gombbal),
  // a műhely bezárul, ahogy az Átalakító műhely is eltűnik ilyenkor.
  function bezarFejlecMiatt() {
    if (overlay) { overlay.parentNode.removeChild(overlay); overlay = null; }
    nyitva = false;
    modulNyitaskor = null;
    alattZar();
    jel("cancel");  // nem "done": a térkép ne vigye sehová a Traffot, a játék már máshová megy
  }

  function figyel() {
    jel("poll", function (j) {
      // a szerver újraindult (pl. a konzolon "vip" / "novip"): a játék is induljon újra
      if (j.boot) { if (bootId === null) bootId = j.boot; else if (j.boot !== bootId) { location.reload(); return; } }
      // most lett Traffkövet: tűzijáték (az oldal betöltése előttiek nem számítanak)
      if (typeof j.unnep === "number") {
        if (unnepUtolso === null) unnepUtolso = j.unnep;
        else if (j.unnep > unnepUtolso) { unnepUtolso = j.unnep; tuzijatek(); }
      }
      if (utolso === null) utolso = j.open;          // az oldal betöltése előtti behajtások nem számítanak
      else if (j.open > utolso) { utolso = j.open; if (!nyitva) { open(); modulNyitaskor = j.modul; } }
      else if (nyitva && modulNyitaskor !== null && j.modul > modulNyitaskor) bezarFejlecMiatt();
    });
  }
  figyel();
  setInterval(figyel, 600);
})();
