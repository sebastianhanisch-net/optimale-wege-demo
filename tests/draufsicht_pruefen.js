/* Prüft die Draufsicht ohne Browser:  node draufsicht_pruefen.js seite.html
   1. Auswertung jeder Szene zu allen Takten gegen eine unabhängige Zählung aus den Rohfeldern; Zeichnen gegen einen Ersatz-Zeichenkontext
      (nur endliche Zahlen), drei Breiten, hell und dunkel, mit und ohne Auswahl, auch zwischen zwei Takten.
   2. Bedienung: das Skript der Seite läuft gegen ein nachgebautes document/window.
   Ausgabe am Ende: GESAMT: <n> Prüfungen, <m> Fehler (Rückgabewert 1 bei Fehlern). */
"use strict";
var fs = require("fs");
var vm = require("vm");

var html = fs.readFileSync(process.argv[2], "utf-8");
function block(id) {
  var m = html.match(new RegExp('<script id="' + id + '"[^>]*>([\\s\\S]*?)</script>'));
  if (!m) { throw new Error("Block " + id + " fehlt"); }
  return m[1];
}
var fehler = [], pruefungen = 0;
function fordere(ok, text) { pruefungen++; if (!ok && fehler.length < 12) { fehler.push(text); } }

var texte = [], gezeichnet = { kreise: 0, striche: 0, flaechen: 0 };
function kontext() {
  var z = {};
  ["save", "restore", "beginPath", "closePath", "rect", "clip", "moveTo", "lineTo", "arc", "stroke", "fill", "fillRect", "strokeRect", "setLineDash", "setTransform", "translate", "rotate"].forEach(function (n) {
    z[n] = function () {
      for (var i = 0; i < arguments.length; i++) {
        var a = arguments[i];
        if (typeof a === "number") { fordere(isFinite(a), n + " bekommt " + a); }
      }
      if (n === "arc") { gezeichnet.kreise++; }
      if (n === "stroke") { gezeichnet.striche++; }
      if (n === "fillRect") { gezeichnet.flaechen++; }
    };
  });
  z.fillText = function (t, x, y) { texte.push(String(t)); fordere(isFinite(x) && isFinite(y), "fillText " + t + " " + x + " " + y); };
  z.measureText = function (t) { return { width: 6 * String(t).length }; };
  return z;
}

var daten = JSON.parse(block("daten"));
var modul = { exports: {} };
vm.runInNewContext(block("kern"), { module: modul, Math: Math, String: String });
var Kern = modul.exports;

daten.felder.forEach(function (feld, nr) {
  var sz = feld.szene, frei = sz.karte.frei, dauer = sz.bis - sz.von, k, i;
  Kern.vorbereiten(sz);
  fordere(sz.format === 1, "Format");
  fordere(sz.pos.length === dauer + 1 && sz.steht.length === dauer + 1, "Länge von pos und steht");
  var schritte = [1, -1, 0];
  for (k = 0; k <= dauer; k++) {
    var t = sz.von + k, z = Kern.auswerten(sz, t), stehend = 0, wartend = 0, fahrend = 0, orte = {};
    fordere(z.tk === t && z.f === 0 && z.k === k, "Zeit " + k);
    for (i = 0; i < sz.n; i++) {
      var feldnr = sz.pos[k][i], steht = sz.steht[k][i], ziel = sz.ziel ? sz.ziel[k][i] : null, v = z.fahrzeuge[i];
      fordere(feldnr >= 0 && feldnr < frei.length, "Feld außerhalb");
      fordere(!orte[feldnr], "zwei Fahrzeuge auf einem Feld in Takt " + t);
      orte[feldnr] = true;
      if (k > 0) {
        var alt = sz.pos[k - 1][i], d = Math.abs(frei[alt][0] - frei[feldnr][0]) + Math.abs(frei[alt][1] - frei[feldnr][1]);
        fordere(d <= 1, "Sprung in Takt " + t);
        fordere(alt === feldnr ? steht === sz.steht[k - 1][i] + 1 : steht === 0, "Standzeit in Takt " + t);
      }
      if (steht >= 10) { stehend++; } else if (steht > 0 && ziel !== -1) { wartend++; } else if (steht === 0) { fahrend++; }
      var soll = ziel === -1 && steht > 0 ? "frei" : steht === 0 ? "faehrt" : steht >= 10 ? "steht" : "wartet";
      fordere(v.art === soll && v.x === frei[feldnr][0] && v.y === frei[feldnr][1], "Zustand/Ort Fahrzeug " + i + " in Takt " + t);
      var marken = sz.marken ? sz.marken[k].filter(function (m) { return m[0] === i; }).length : 0;
      fordere(v.marken.length === marken, "Marken Fahrzeug " + i);
      if (sz.plaene) {
        var res = Kern.reserviert(sz, t, i);
        if (res && res.length) { fordere(res[0].n === 1, "Reservierung beginnt im nächsten Takt"); }
        if (res && res.length && k < dauer) { fordere(res[0].c === sz.pos[k + 1][i], "Reservierung stimmt nicht mit der Fahrt überein, Takt " + t); }
      }
    }
    fordere(z.stehend === stehend && z.wartend === wartend && z.fahrend === fahrend, "Zähler in Takt " + t);
    fordere(z.fertig === (sz.fertig ? sz.fertig[k] : null), "erreichte Ziele in Takt " + t);
  }
  // zwischen zwei Takten: Ort liegt auf der Strecke
  for (k = 0; k < Math.min(dauer, 60); k++) {
    var zz = Kern.auswerten(sz, sz.von + k + 0.4);
    for (i = 0; i < sz.n; i++) {
      var a = frei[sz.pos[k][i]], b = frei[sz.pos[k + 1][i]];
      fordere(Math.abs(zz.fahrzeuge[i].x - (a[0] + 0.4 * (b[0] - a[0]))) < 1e-9 && Math.abs(zz.fahrzeuge[i].y - (a[1] + 0.4 * (b[1] - a[1]))) < 1e-9, "Gleiten");
    }
  }
  // Zeichnen
  var hatKreis = false;
  for (var j = 0; j <= 12; j++) {
    var tt = sz.von + dauer * j / 12 + (j < 12 ? (j % 3) * 0.3 : 0);
    var zs = Kern.auswerten(sz, tt);
    [320, 560, 780].forEach(function (w) {
      [false, true].forEach(function (dunkel) {
        [-1, 0].forEach(function (auswahl) {
          var g = Kern.geometrie(w, sz);
          texte = [];
          Kern.zeichneFeld(kontext(), w, g.h, sz, zs, Kern.palette(dunkel), { auswahl: auswahl });
          if (zs.fahrzeuge.some(function (v) { return v.marken.indexOf("kreis") >= 0; })) {
            hatKreis = true;
            fordere(texte.indexOf("Wartekreis") >= 0, "Wartekreis nicht beschriftet");
          } else {
            fordere(texte.indexOf("Wartekreis") < 0, "Wartekreis beschriftet, obwohl keiner da ist");
          }
          // Antippen: die Mitte jedes Fahrzeugs trifft ein Fahrzeug an genau diesem Ort
          var v0 = zs.fahrzeuge[0], m = Kern.mitte(g, v0.x, v0.y), tr = Kern.treffer(g, zs, m[0], m[1]);
          fordere(tr >= 0 && Math.abs(zs.fahrzeuge[tr].x - v0.x) < 1e-9 && Math.abs(zs.fahrzeuge[tr].y - v0.y) < 1e-9, "Antippen trifft nicht");
          fordere(Kern.treffer(g, zs, -100, -100) === -1, "Antippen ins Leere trifft");
        });
      });
    });
    fordere(Kern.beschreibung(sz, zs).indexOf("fahrend ") >= 0, "Text für Screenreader");
    fordere(Kern.fahrzeugText(sz, zs, 0).indexOf("Fahrzeug 1: ") === 0, "Text zum gewählten Fahrzeug");
  }
  if (sz.marken && sz.marken.some(function (l) { return l.some(function (m) { return m[1] === "kreis"; }); })) {
    var zk = Kern.auswerten(sz, sz.bis), g2 = Kern.geometrie(600, sz);
    texte = [];
    Kern.zeichneFeld(kontext(), 600, g2.h, sz, zk, Kern.palette(false), {});
    fordere(texte.indexOf("Wartekreis") >= 0, "Wartekreis am Ende nicht beschriftet (Feld " + nr + ")");
  }
  ["faehrt", "wartet", "steht", "frei", "kreis", "dahinter", "troedelt", "erbt", "hervor", "regal", "einbahn", "ziel", "weg", "reserviert"].forEach(function (art) {
    Kern.symbol(kontext(), art, 44, 30, Kern.palette(false));
  });
});
fordere(gezeichnet.kreise + gezeichnet.striche > 0 && gezeichnet.flaechen > 0, "es wurde gezeichnet");

// ---------------------------------------------------------------- Bedienung
function element(tag) {
  var e = { tagName: String(tag).toUpperCase(), children: [], attrs: {}, listeners: {}, style: {}, value: "", max: "", open: false, textContent: "", clientWidth: 560 };
  e.appendChild = function (c) { e.children.push(c); return c; };
  e.setAttribute = function (k, v) { e.attrs[k] = String(v); };
  e.getAttribute = function (k) { return e.attrs[k]; };
  e.addEventListener = function (n, f) { (e.listeners[n] = e.listeners[n] || []).push(f); };
  e.getBoundingClientRect = function () { return { left: 0, top: 0, width: 560, height: 800 }; };
  e.classList = { add: function () {} };
  e.getContext = kontext;
  e.querySelectorAll = function (name) {
    var aus = [];
    (function suche(k) { k.children.forEach(function (c) { if (c.tagName === name.toUpperCase()) { aus.push(c); } suche(c); }); })(e);
    return aus;
  };
  return e;
}
function bedienung(reduziert) {
  var ids = {};
  ["b-anfang", "b-zurueck", "b-spiel", "b-vor", "regler", "zeit-text", "felder", "legende", "legendenkasten", "sr-text", "daten"].forEach(function (id) {
    ids[id] = element(id === "daten" ? "script" : "div");
  });
  ids.tempo = element("select");
  ["2", "5", "14"].forEach(function (v) { var o = element("option"); o.value = v; ids.tempo.appendChild(o); });
  ids.auswahl = element("select");
  ids.daten.textContent = block("daten");
  var bilder = [], tasten = [], nachrichten = [];
  var doc = {
    documentElement: element("html"), body: element("body"),
    getElementById: function (id) { return ids[id]; },
    createElement: element,
    addEventListener: function (n, f) { if (n === "keydown") { tasten.push(f); } }
  };
  var win = {
    devicePixelRatio: 2,
    matchMedia: function () { return { matches: reduziert }; },
    addEventListener: function () {},
    requestAnimationFrame: function (f) { bilder.push(f); },
    setTimeout: function (f) { f(); }
  };
  win.parent = win;
  var umgebung = { document: doc, window: win, Math: Math, JSON: JSON, Date: Date, Number: Number, String: String, Object: Object };
  vm.createContext(umgebung);
  vm.runInContext(block("kern"), umgebung);
  vm.runInContext(block("ui"), umgebung);

  function klick(id) { ids[id].listeners.click.forEach(function (f) { f({}); }); }
  function taste(t, extra) {
    var verhindert = false;
    tasten.forEach(function (f) { f(Object.assign({ key: t, target: element("div"), preventDefault: function () { verhindert = true; } }, extra || {})); });
    return verhindert;
  }
  var zeit = 1000;
  function laufe(ms) { zeit += ms; var f = bilder.splice(0); f.forEach(function (g) { g(zeit); }); }
  function stand() { return Number(ids.regler.value); }

  var dauer = Math.max.apply(null, daten.felder.map(function (f) { return f.szene.bis - f.szene.von; }));
  var felder = ids.felder.children;
  fordere(felder.length === daten.felder.length, "je Szene ein Feld");
  fordere(String(ids.regler.max) === String(dauer), "Regler bis zum Ende");
  laufe(16);
  fordere(stand() === 0, "Anfang");
  klick("b-vor"); laufe(16); fordere(stand() === Math.min(1, dauer), "+1 Takt");
  klick("b-zurueck"); klick("b-zurueck"); laufe(16); fordere(stand() === 0, "nicht vor den Anfang");
  klick("b-spiel"); laufe(16);
  for (var i = 0; i < 4; i++) { laufe(250); }
  fordere(ids["b-spiel"].textContent === "Pause" || stand() === dauer, "spielt");
  var nach1s = stand();
  fordere(nach1s === Math.min(dauer, reduziert ? 2 : 5), "Tempo mittel bzw. reduziert: " + nach1s);
  if (ids["b-spiel"].textContent === "Pause") { klick("b-spiel"); laufe(16); }        // bei sehr kurzem Ausschnitt steht es schon am Ende
  fordere(ids["b-spiel"].textContent === "Abspielen", "angehalten");
  klick("b-anfang"); laufe(16); fordere(stand() === 0, "Neustart");
  ids.tempo.value = "14"; ids.tempo.listeners.change.forEach(function (f) { f({}); });
  klick("b-spiel"); laufe(16); for (i = 0; i < 4; i++) { laufe(250); }
  fordere(stand() === Math.min(dauer, 14), "Tempo schnell: " + stand());
  klick("b-anfang"); laufe(16);
  ids.regler.value = String(dauer); ids.regler.listeners.input.forEach(function (f) { f({}); }); laufe(16);
  fordere(stand() === dauer, "Schieber ans Ende");
  klick("b-vor"); laufe(16); fordere(stand() === dauer, "nicht über das Ende");
  fordere(taste("Home") === true, "Pos1"); laufe(16); fordere(stand() === 0, "Pos1 an den Anfang");
  taste("ArrowRight", { shiftKey: true }); laufe(16); fordere(stand() === Math.min(10, dauer), "zehn Takte vor");
  taste("End"); laufe(16); fordere(stand() === dauer, "Ende");
  taste("-"); fordere(String(ids.tempo.value) === "5", "Minus bremst");
  taste("+"); fordere(String(ids.tempo.value) === "14", "Plus beschleunigt");
  // Antippen wählt das Fahrzeug, noch einmal hebt die Wahl auf
  taste("Home"); laufe(16);
  var sz = daten.felder[0].szene, g = Kern.geometrie(560, Kern.vorbereiten(sz)), p = sz.karte.frei[sz.pos[0][0]], m = Kern.mitte(g, p[0], p[1]);
  var leinwand = felder[0].children.filter(function (c) { return c.tagName === "CANVAS"; })[0];
  var antippen = function () { leinwand.listeners.click.forEach(function (f) { f({ clientX: m[0], clientY: m[1] }); }); };
  // gibt die Szene Fahrzeug 1 vorab als gewählt an (hervor = 0), zuerst abwählen
  if (String(ids.auswahl.value) === "0") { antippen(); laufe(16); }
  antippen(); laufe(16);
  fordere(String(ids.auswahl.value) === "0", "Antippen wählt Fahrzeug 1");
  var info = felder[0].children[felder[0].children.length - 1];
  fordere(info.textContent.indexOf("Fahrzeug 1: ") === 0, "Angabe zum gewählten Fahrzeug");
  antippen(); laufe(16);
  fordere(String(ids.auswahl.value) === "-1" && info.textContent === "", "zweites Antippen hebt die Wahl auf");
  ids.legendenkasten.open = true; ids.legendenkasten.listeners.toggle.forEach(function (f) { f({}); });
  fordere(ids.legende.children.length >= 4, "Legende gefüllt");
  fordere(ids["sr-text"].textContent.indexOf("Takt ") === 0, "Text für Screenreader gesetzt");
}
bedienung(false);
bedienung(true);

fehler.forEach(function (f) { console.log("FEHLER: " + f); });
console.log("GESAMT: " + pruefungen + " Prüfungen, " + fehler.length + " Fehler");
process.exit(fehler.length ? 1 : 0);
