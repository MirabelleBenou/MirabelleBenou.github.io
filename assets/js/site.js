(function () {
  "use strict";

  var TOOLS = [
    ["dcs-squadron-ready-room", "Ready Room"],
    ["dcs-mission-plan", "Mission Plan"],
    ["dcs-mission-map", "Mission Map"],
    ["dcs-mission-tools", "Mission Tools"],
    ["dcs-airfield-charts", "Airfield Charts"],
    ["dcs-squadron-ready-room-agent", "Ready Room Agent"]
  ];
  var TITLES = {
    fr: "Squadron Ready Room — la suite d'outils DCS World",
    en: "Squadron Ready Room — the DCS World toolkit"
  };
  var DESCS = {
    fr: "Six outils gratuits et open source pour DCS World : préparer la mission, la voler, la débriefer.",
    en: "Six free, open-source tools for DCS World: plan the mission, fly it, debrief it."
  };
  var LABELS = {
    fr: { notes: "Notes de version", watch: "Regarder sur YouTube", th: "Théâtre" },
    en: { notes: "Release notes", watch: "Watch on YouTube", th: "Theatre" }
  };
  var STORE_KEY = "hub-lang";
  var root = document.documentElement;
  var state = { lang: "fr", versions: null, theatres: null, tutos: null };

  root.className += " js";

  function pick(obj, lang) {
    if (obj == null) return "";
    if (typeof obj === "string") return obj;
    var v = obj[lang];
    if (v == null || v === "") v = obj[lang === "fr" ? "en" : "fr"];
    return v == null ? "" : String(v);
  }

  function readStored() {
    try { return window.localStorage.getItem(STORE_KEY); } catch (e) { return null; }
  }
  function writeStored(v) {
    try { window.localStorage.setItem(STORE_KEY, v); } catch (e) { /* ignore */ }
  }
  function normalize(v) {
    v = String(v || "").toLowerCase();
    return v === "fr" || v === "en" ? v : null;
  }
  function initialLang() {
    var q = null;
    try { q = normalize(new URLSearchParams(window.location.search).get("lang")); } catch (e) { q = null; }
    if (q) return q;
    var s = normalize(readStored());
    if (s) return s;
    var nav = (navigator.language || "").toLowerCase();
    return nav.indexOf("fr") === 0 ? "fr" : "en";
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function safeUrl(u, prefix) {
    return typeof u === "string" && u.indexOf(prefix) === 0 ? u : "";
  }

  function parseDate(s) {
    if (typeof s !== "string" || !s) return null;
    var d = new Date(/^\d{4}-\d{2}-\d{2}$/.test(s) ? s + "T00:00:00Z" : s);
    return isNaN(d.getTime()) ? null : d;
  }
  function fmtDate(s, lang, year) {
    var d = parseDate(s);
    if (!d) return "";
    try {
      var opt = { day: "numeric", month: "short", timeZone: "UTC" };
      if (year) opt.year = "numeric";
      return new Intl.DateTimeFormat(lang === "fr" ? "fr-FR" : "en-GB", opt).format(d);
    } catch (e) { return ""; }
  }

  function entries() {
    var out = [];
    var o = state.versions && state.versions.outils;
    if (!o || typeof o !== "object") return out;
    TOOLS.forEach(function (t, i) {
      var e = o[t[0]];
      if (e && typeof e.tag === "string" && e.tag) out.push({ repo: t[0], name: t[1], idx: i, e: e });
    });
    return out;
  }

  function renderMeta() {
    var o = state.versions && state.versions.outils;
    var nodes = document.querySelectorAll("[data-repo]");
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i], parts = [];
      var e = o && typeof o === "object" ? o[n.getAttribute("data-repo")] : null;
      if (e && typeof e.tag === "string" && e.tag) {
        parts.push(e.tag);
        var d = fmtDate(e.date, state.lang, false);
        if (d) parts.push(d);
      }
      var plat = n.getAttribute("data-plat");
      if (plat) parts.push(plat);
      n.textContent = parts.join(" · ");
    }
  }

  function renderNews() {
    var box = document.getElementById("news");
    var empty = document.getElementById("news-empty");
    box.textContent = "";
    var list = entries().filter(function (x) { return parseDate(x.e.date); });
    list.sort(function (a, b) {
      var diff = parseDate(b.e.date) - parseDate(a.e.date);
      return diff !== 0 ? diff : a.idx - b.idx;
    });
    list = list.slice(0, 3);
    empty.hidden = list.length > 0;
    var flash = document.getElementById("newsflash");
    if (flash) {
      flash.hidden = list.length === 0;
      if (list.length) {
        var f = list[0], fd = fmtDate(f.e.date, state.lang, false);
        document.getElementById("nf-text").textContent = f.name + " " + f.e.tag + (fd ? " · " + fd : "");
      }
    }
    list.forEach(function (x) {
      var row = el("div", "row");
      row.appendChild(el("span", "d", fmtDate(x.e.date, state.lang, true)));
      var w = el("span", "w");
      w.appendChild(el("strong", null, x.name));
      w.appendChild(document.createTextNode(" " + x.e.tag));
      row.appendChild(w);
      var url = safeUrl(x.e.url, "https://github.com/");
      if (url) {
        var a = el("a", null, LABELS[state.lang].notes);
        a.href = url; a.target = "_blank"; a.rel = "noopener";
        row.appendChild(a);
      }
      box.appendChild(row);
    });
  }

  function renderTheatres() {
    var body = document.getElementById("theatres-body");
    body.textContent = "";
    var rows = state.theatres && (Array.isArray(state.theatres) ? state.theatres : state.theatres.theatres);
    if (!Array.isArray(rows)) return;
    rows.forEach(function (r) {
      var tr = document.createElement("tr");
      var th = el("th", null, pick(r.nom, state.lang));
      th.scope = "row";
      tr.appendChild(th);
      ["mpmm", "tuiles", "balises", "fond", "ac"].forEach(function (k) {
        var c = r[k] || {};
        var td = document.createElement("td");
        var etat = /^[a-z-]+$/.test(c.etat || "") ? c.etat : "partiel";
        var s = el("span", "st st-" + etat);
        s.appendChild(el("span", null, pick(c, state.lang)));
        td.appendChild(s);
        tr.appendChild(td);
      });
      body.appendChild(tr);
    });
  }

  function renderTutos() {
    var box = document.getElementById("videos");
    var empty = document.getElementById("videos-empty");
    var pl = document.getElementById("playlist");
    box.textContent = "";
    var vids = state.tutos && Array.isArray(state.tutos.videos) ? state.tutos.videos : [];
    var shown = 0;
    vids.forEach(function (v) {
      var yt = v && v.youtube ? v.youtube : {};
      var id = pick(yt, state.lang);
      if (!/^[A-Za-z0-9_-]{3,32}$/.test(id)) return;
      shown++;
      var href = "https://www.youtube.com/watch?v=" + id;
      var card = el("div", "video");
      var th = el("a", "thumb");
      th.href = href; th.target = "_blank"; th.rel = "noopener"; th.tabIndex = -1;
      th.setAttribute("aria-hidden", "true");
      var img = document.createElement("img");
      img.src = "https://i.ytimg.com/vi/" + id + "/hqdefault.jpg";
      img.width = 480; img.height = 360; img.alt = ""; img.loading = "lazy";
      th.appendChild(img);
      card.appendChild(th);
      card.appendChild(el("h3", null, pick(v.titre, state.lang)));
      card.appendChild(el("p", "tool", pick(v.outil, state.lang)));
      var a = el("a", null, LABELS[state.lang].watch);
      a.href = href; a.target = "_blank"; a.rel = "noopener";
      card.appendChild(a);
      box.appendChild(card);
    });
    empty.hidden = shown > 0;
    var pu = state.tutos && typeof state.tutos.playlist === "string" ? state.tutos.playlist.trim() : "";
    pu = safeUrl(pu, "https://");
    pl.hidden = !pu;
    if (pu) pl.firstChild.href = pu;
  }

  function applyLang(lang) {
    state.lang = lang;
    root.lang = lang;
    document.title = TITLES[lang];
    var md = document.querySelector('meta[name="description"]');
    if (md) md.setAttribute("content", DESCS[lang]);
    var ot = document.querySelector('meta[property="og:title"]');
    if (ot) ot.setAttribute("content", TITLES[lang]);
    var od = document.querySelector('meta[property="og:description"]');
    if (od) od.setAttribute("content", DESCS[lang]);
    var i, n;
    var withAlt = document.querySelectorAll("[data-alt-fr]");
    for (i = 0; i < withAlt.length; i++) withAlt[i].alt = withAlt[i].getAttribute("data-alt-" + lang);
    var withHref = document.querySelectorAll("[data-href-fr]");
    for (i = 0; i < withHref.length; i++) withHref[i].href = withHref[i].getAttribute("data-href-" + lang);
    var withLabel = document.querySelectorAll("[data-label-fr]");
    for (i = 0; i < withLabel.length; i++) withLabel[i].setAttribute("aria-label", withLabel[i].getAttribute("data-label-" + lang));
    var btns = document.querySelectorAll("[data-set-lang]");
    for (i = 0; i < btns.length; i++) {
      n = btns[i];
      n.setAttribute("aria-pressed", n.getAttribute("data-set-lang") === lang ? "true" : "false");
    }
    renderMeta(); renderNews(); renderTheatres(); renderTutos();
  }

  function getJson(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error(String(r.status));
      return r.json();
    }).catch(function () { return null; });
  }

  function init() {
    applyLang(initialLang());

    var btns = document.querySelectorAll("[data-set-lang]");
    Array.prototype.forEach.call(btns, function (b) {
      b.addEventListener("click", function () {
        var l = b.getAttribute("data-set-lang");
        writeStored(l);
        applyLang(l);
      });
    });

    var toggle = document.querySelector(".navtoggle");
    var nav = document.getElementById("nav");
    function setNav(open) {
      nav.classList.toggle("open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    }
    toggle.addEventListener("click", function () { setNav(!nav.classList.contains("open")); });
    nav.addEventListener("click", function (e) { if (e.target.tagName === "A") setNav(false); });

    if (typeof fetch !== "function") return;
    getJson("data/versions.json").then(function (d) { state.versions = d; renderMeta(); renderNews(); });
    getJson("data/theatres.json").then(function (d) { state.theatres = d; renderTheatres(); });
    getJson("data/tutoriels.json").then(function (d) { state.tutos = d; renderTutos(); });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
