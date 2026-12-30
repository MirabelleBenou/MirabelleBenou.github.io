(function () {
  "use strict";

  var TOOLS = [
    ["dcs-squadron-ready-room", "Ready Room"],
    ["dcs-mission-plan", "Mission Plan"],
    ["dcs-mission-map", "Mission Map"],
    ["dcs-mission-generator", "Mission Generator"],
    ["dcs-mission-tools", "Mission Tools"],
    ["dcs-airfield-charts", "Airfield Charts"],
    ["dcs-squadron-ready-room-agent", "Ready Room Agent"]
  ];
  var TITLES = {
    fr: "Squadron Ready Room — la suite d'outils DCS World",
    en: "Squadron Ready Room — the DCS World toolkit"
  };
  var DESCS = {
    fr: "Sept outils gratuits et open source pour DCS World : préparer la mission, la voler, la débriefer.",
    en: "Seven free, open-source tools for DCS World: plan the mission, fly it, debrief it."
  };
  var LABELS = {
    fr: { notes: "Notes de version", watch: "Regarder sur YouTube", th: "Théâtre", see: "Voir",
          tuto: "Tutoriel", soon: "à venir", none: "Les tutoriels de ce rôle arrivent.",
          pics: "Voir les images", pic: "image", picsMany: "images", enlarge: "Agrandir : ", close: "Fermer",
          prev: "Image précédente", next: "Image suivante" },
    en: { notes: "Release notes", watch: "Watch on YouTube", th: "Theatre", see: "See",
          tuto: "Tutorial", soon: "coming", none: "Tutorials for this role are on their way.",
          pics: "See the pictures", pic: "picture", picsMany: "pictures", enlarge: "Enlarge: ", close: "Close",
          prev: "Previous picture", next: "Next picture" }
  };
  // tampon d'etat global d'un theatre (champ "global" de data/theatres.json)
  var STAMPS = {
    "complet": { fr: "COMPLET", en: "COMPLETE" },
    "en-cours": { fr: "EN COURS", en: "IN PROGRESS" },
    "a-venir": { fr: "À VENIR", en: "COMING" },
    "bloque": { fr: "BLOQUÉ", en: "BLOCKED" },
    "non-prevu": { fr: "NON PRÉVU", en: "NOT PLANNED" }
  };
  var LEGEND_STAMPS = ["complet", "en-cours", "a-venir"];
  // liens permis dans une annonce : ancre de la page, site du hub, GitHub
  // onglets des tutoriels, par role (champ "role" de data/tutoriels.json) ; "presentation" reste au-dessus des onglets
  var ROLES = [
    ["mission-commander", { fr: "Mission Commander", en: "Mission Commander" }],
    ["flight-leader", { fr: "Flight Leader", en: "Flight Leader" }],
    ["pilote", { fr: "Pilote", en: "Pilot" }],
    ["escadrille", { fr: "Escadrille", en: "Squadron" }]
  ];
  var NEWS_HOSTS = ["mirabellebenou.github.io", "github.com"];
  var STORE_KEY = "hub-lang";
  // the only folder a picture of data/captures.json may come from
  var PICTURES = "assets/captures/";
  var root = document.documentElement;
  var state = { lang: "fr", versions: null, annonces: null, theatres: null, tutos: null, tab: null,
                captures: null, tools: [], gtab: null };
  // the full-screen view: the tool being browsed, the picture shown, the thumbnail to give the focus back to
  var viewer = { tool: null, pos: 0, from: null };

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

  function byId(id) {
    return document.getElementById(id);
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

  // le jour (UTC) d'un element : la date telle quelle pour une annonce, le jour de publication pour une release
  function dayOf(x) {
    return x.kind === "release" ? new Date(x.time).toISOString().slice(0, 10) : x.date;
  }

  // annonces ecrites a la main (data/annonces.json) : une date (jour sans heure) et au moins un texte
  function announcements() {
    var out = [];
    var a = state.annonces && state.annonces.annonces;
    if (!Array.isArray(a)) return out;
    a.forEach(function (x, i) {
      if (!x || typeof x !== "object") return;
      if (typeof x.date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(x.date) || !parseDate(x.date)) return;
      var nom = pick(x.nom, state.lang), texte = pick(x.texte, state.lang), suite = pick(x.suite, state.lang);
      if (!nom && !texte) return;
      out.push({ kind: "annonce", idx: i, date: x.date, name: nom, text: texte, more: suite, link: newsLink(x.lien) });
    });
    return out;
  }

  // renvoie { href, external } ou null : ancre de la page, ou https:// du site ou de GitHub
  function newsLink(u) {
    if (typeof u !== "string") return null;
    if (/^#[A-Za-z0-9_-]+$/.test(u)) return { href: u, external: false };
    if (u.indexOf("https://") !== 0) return null;
    try {
      var p = new URL(u);
      if (p.protocol === "https:" && NEWS_HOSTS.indexOf(p.hostname) !== -1 && !p.username && !p.password) {
        return { href: p.href, external: true };
      }
    } catch (e) { /* adresse invalide */ }
    return null;
  }

  // les tags des releases qu'une annonce valide regroupe (champ "remplace") : elles ne font plus de ligne a part
  function replacedTags() {
    var out = {};
    var a = state.annonces && state.annonces.annonces;
    if (!Array.isArray(a)) return out;
    var ok = {};
    announcements().forEach(function (x) { ok[x.idx] = true; });
    a.forEach(function (x, i) {
      if (!ok[i] || !Array.isArray(x.remplace)) return;
      x.remplace.forEach(function (t) { if (typeof t === "string" && t) out[t] = true; });
    });
    return out;
  }

  function newsItems() {
    var items = [];
    var replaced = replacedTags();
    entries().forEach(function (x) {
      if (!parseDate(x.e.date)) return;
      if (replaced[x.e.tag]) return;
      items.push({ kind: "release", idx: x.idx, date: x.e.date, time: parseDate(x.e.date).getTime(),
                   name: x.name, text: x.e.tag, url: safeUrl(x.e.url, "https://github.com/") });
    });
    items = items.concat(announcements());
    items.sort(function (a, b) {
      // d'abord le jour (UTC), le plus recent en tete ; a egalite de jour, la release avant l'annonce
      var da = dayOf(a), db = dayOf(b);
      if (da !== db) return da < db ? 1 : -1;
      if (a.kind !== b.kind) return a.kind === "release" ? -1 : 1;
      if (a.kind === "release" && a.time !== b.time) return b.time - a.time;
      return a.idx - b.idx;
    });
    return items.slice(0, 3);
  }

  function renderNews() {
    var box = document.getElementById("news");
    var empty = document.getElementById("news-empty");
    box.textContent = "";
    var list = newsItems();
    empty.hidden = list.length > 0;
    var flash = document.getElementById("newsflash");
    if (flash) {
      flash.hidden = list.length === 0;
      if (list.length) {
        var f = list[0], fd = fmtDate(f.date, state.lang, false);
        var ft = f.kind === "release" ? f.name + " " + f.text : [f.name, f.text].filter(Boolean).join(" \u2014 ");
        document.getElementById("nf-text").textContent = ft + (fd ? " \u00b7 " + fd : "");
      }
    }
    list.forEach(function (x) {
      var row = el("div", "row");
      row.appendChild(el("span", "d", fmtDate(x.date, state.lang, true)));
      var w = el("span", "w");
      if (x.name) w.appendChild(el("strong", null, x.name));
      if (x.text) w.appendChild(document.createTextNode((x.name ? " " : "") + x.text));
      // une annonce peut porter une seconde ligne (suite), en bas seulement : le bandeau du haut reste sur une ligne
      if (x.more) w.appendChild(el("span", "l2", x.more));
      row.appendChild(w);
      if (x.kind === "release") {
        if (x.url) {
          var a = el("a", null, LABELS[state.lang].notes);
          a.href = x.url; a.target = "_blank"; a.rel = "noopener";
          row.appendChild(a);
        }
      } else if (x.link) {
        var b = el("a", null, LABELS[state.lang].see);
        b.href = x.link.href;
        if (x.link.external) { b.target = "_blank"; b.rel = "noopener"; }
        row.appendChild(b);
      }
      box.appendChild(row);
    });
  }

  function renderTheatres() {
    var body = document.getElementById("theatres-body");
    body.textContent = "";
    var rows = state.theatres && (Array.isArray(state.theatres) ? state.theatres : state.theatres.theatres);
    if (!Array.isArray(rows)) return;
    var stamped = 0;
    rows.forEach(function (r) {
      var tr = document.createElement("tr");
      var th = document.createElement("th");
      th.scope = "row";
      th.appendChild(el("span", "tn", pick(r.nom, state.lang)));
      var stamp = makeStamp(r.global);
      if (stamp) { th.appendChild(document.createTextNode(" ")); th.appendChild(stamp); stamped++; }
      tr.appendChild(th);
      ["mpmm", "tuiles", "balises", "fond", "mg", "ac"].forEach(function (k) {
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
    renderLegend(stamped > 0);
  }

  // tampon d'etat global ; valeur absente ou inconnue : pas de tampon
  function makeStamp(g) {
    if (typeof g !== "string" || !Object.prototype.hasOwnProperty.call(STAMPS, g)) return null;
    return el("span", "stamp stamp-" + g, STAMPS[g][state.lang]);
  }

  function renderLegend(show) {
    var box = document.getElementById("stamp-legend");
    if (!box) return;
    var items = document.getElementById("stamp-legend-items");
    items.textContent = "";
    box.hidden = !show;
    if (!show) return;
    LEGEND_STAMPS.forEach(function (g, i) {
      if (i) items.appendChild(document.createTextNode(" "));
      items.appendChild(makeStamp(g));
    });
  }

  function countText(n) {
    if (!n) return LABELS[state.lang].soon;
    if (state.lang === "fr") return n + (n === 1 ? " vidéo" : " vidéos");
    return n + (n === 1 ? " video" : " videos");
  }

  function tutoCard(v, id) {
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
    var num = typeof v.num === "string" ? v.num.trim() : "";
    if (num && num.length <= 16) card.appendChild(el("p", "vnum", LABELS[state.lang].tuto + " " + num));
    card.appendChild(el("h3", null, pick(v.titre, state.lang)));
    card.appendChild(el("p", "tool", pick(v.outil, state.lang)));
    var a = el("a", null, LABELS[state.lang].watch);
    a.href = href; a.target = "_blank"; a.rel = "noopener";
    card.appendChild(a);
    return card;
  }

  // tab sets (tutorials by role, pictures by tool): one button and one panel per key, one panel shown at a time
  function addTab(list, panels, ids, key, name, count, choose) {
    var tab = el("button", "tab");
    tab.type = "button"; tab.id = ids.tab + key;
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-controls", ids.panel + key);
    tab.setAttribute("data-key", key);
    tab.appendChild(el("span", "tab-name", name));
    tab.appendChild(el("span", "tab-count", count));
    tab.addEventListener("click", function () { choose(key, false); });
    list.appendChild(tab);
    var panel = el("div", ids.cls);
    panel.id = ids.panel + key;
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", tab.id);
    panels.appendChild(panel);
    return { tab: tab, panel: panel };
  }

  function showTab(list, key, focus) {
    var tabs = list.querySelectorAll("[role=tab]");
    for (var i = 0; i < tabs.length; i++) {
      var on = tabs[i].getAttribute("data-key") === key;
      tabs[i].setAttribute("aria-selected", on ? "true" : "false");
      tabs[i].tabIndex = on ? 0 : -1;
      byId(tabs[i].getAttribute("aria-controls")).hidden = !on;
      if (on && focus) tabs[i].focus();
    }
  }

  // arrows, Home and End move from the selected tab
  function tabKeys(list, choose) {
    list.addEventListener("keydown", function (e) {
      var tabs = list.querySelectorAll("[role=tab]"), n = tabs.length, i = 0, j;
      for (var k = 0; k < n; k++) if (tabs[k].getAttribute("aria-selected") === "true") i = k;
      if (e.key === "ArrowRight") j = (i + 1) % n;
      else if (e.key === "ArrowLeft") j = (i + n - 1) % n;
      else if (e.key === "Home") j = 0;
      else if (e.key === "End") j = n - 1;
      else return;
      e.preventDefault();
      choose(tabs[j].getAttribute("data-key"), true);
    });
  }

  // un seul role affiche a la fois : l'onglet choisi reste choisi quand la langue change
  function selectTab(key, focus) {
    showTab(byId("tabs"), key, focus);
    state.tab = key;
  }

  function renderTutos() {
    var intro = document.getElementById("video-intro");
    var wrap = document.getElementById("tutotabs");
    var tabs = document.getElementById("tabs");
    var panels = document.getElementById("videos");
    var empty = document.getElementById("videos-empty");
    var pl = document.getElementById("playlist");
    intro.textContent = ""; tabs.textContent = ""; panels.textContent = "";
    var vids = state.tutos && Array.isArray(state.tutos.videos) ? state.tutos.videos : [];
    var keys = ROLES.map(function (r) { return r[0]; });
    var groups = keys.map(function () { return []; });
    var introCards = 0;
    vids.forEach(function (v) {
      if (!v || typeof v !== "object") return;
      var id = pick(v.youtube || {}, state.lang);
      if (!/^[A-Za-z0-9_-]{3,32}$/.test(id)) return;
      if (v.role === "presentation") {
        intro.appendChild(tutoCard(v, id));
        introCards++;
        return;
      }
      // role absent ou inconnu : la video ne s'affiche dans aucun onglet
      var k = typeof v.role === "string" ? keys.indexOf(v.role) : -1;
      if (k >= 0) groups[k].push(tutoCard(v, id));
    });
    var total = introCards + groups.reduce(function (n, g) { return n + g.length; }, 0);
    intro.hidden = introCards === 0;
    wrap.hidden = total === 0;
    empty.hidden = total > 0;
    if (total > 0) {
      if (keys.indexOf(state.tab) < 0) {
        state.tab = keys[0];
        for (var f = 0; f < groups.length; f++) if (groups[f].length) { state.tab = keys[f]; break; }
      }
      ROLES.forEach(function (r, i) {
        var t = addTab(tabs, panels, { tab: "tab-", panel: "panel-", cls: "tabpanel" },
                       r[0], r[1][state.lang], countText(groups[i].length), selectTab);
        t.tab.setAttribute("data-role", r[0]);
        if (groups[i].length) {
          var grid = el("div", "videos");
          groups[i].forEach(function (c) { grid.appendChild(c); });
          t.panel.appendChild(grid);
        } else {
          t.panel.tabIndex = 0;
          t.panel.appendChild(el("p", "intro", LABELS[state.lang].none));
        }
      });
      selectTab(state.tab, false);
    }
    var pu = state.tutos && typeof state.tutos.playlist === "string" ? state.tutos.playlist.trim() : "";
    pu = safeUrl(pu, "https://");
    pl.hidden = !pu;
    if (pu) pl.firstChild.href = pu;
  }

  /* pictures of the tools (data/captures.json) */
  function isPicture(p) {
    return typeof p === "string" && p.indexOf(PICTURES) === 0 && /^[\w./-]+$/.test(p) && p.indexOf("..") < 0;
  }
  function isSize(n) {
    return typeof n === "number" && n > 0 && Math.floor(n) === n;
  }
  function inBoth(o) {
    return !!o && typeof o.fr === "string" && !!o.fr && typeof o.en === "string" && !!o.en;
  }

  // the tools that have at least one complete picture; anything else is left out without an error
  function pictureTools() {
    var list = state.captures && state.captures.outils, out = [], seen = [];
    if (!Array.isArray(list)) return out;
    list.forEach(function (t) {
      if (!t || typeof t.id !== "string" || !/^[a-z0-9-]+$/.test(t.id) || seen.indexOf(t.id) !== -1) return;
      if (typeof t.nom !== "string" || !t.nom || !Array.isArray(t.images)) return;
      var images = t.images.filter(function (s) {
        return !!s && !!s.src && isPicture(s.src.fr) && (s.src.en == null || isPicture(s.src.en)) &&
               isSize(s.w) && isSize(s.h) && inBoth(s.titre) && inBoth(s.texte);
      });
      if (!images.length) return;
      seen.push(t.id);
      out.push({ id: t.id, name: t.nom, tall: !!t.tall, images: images });
    });
    return out;
  }

  // calls fn once, when the node comes near the screen: the browser's own lazy margin is a few thousand
  // pixels, enough to load the first tab's pictures as soon as the page opens
  function whenNear(node, fn) {
    if (typeof IntersectionObserver !== "function") { fn(); return; }
    var io = new IntersectionObserver(function (seen) {
      if (seen.some(function (e) { return e.isIntersecting; })) { io.disconnect(); fn(); }
    }, { rootMargin: "200px 0px" });
    io.observe(node);
  }

  function pictureGrid(tool) {
    var grid = el("div", "ggrid " + (tool.tall ? "tall" : "avant")), waiting = [];
    tool.images.forEach(function (s, k) {
      var fig = el("figure", "shotfig"), btn = el("button"), img = el("img", [s.fit ? "fit" : "", s.droite ? "right" : ""].join(" ").trim()), cap = el("figcaption");
      btn.type = "button";
      btn.setAttribute("aria-label", LABELS[state.lang].enlarge + tool.name + ", " + pick(s.titre, state.lang));
      // lazy before src, or the request leaves at once
      img.loading = "lazy"; img.decoding = "async"; img.alt = "";
      img.width = s.w; img.height = s.h;
      waiting.push([img, pick(s.src, state.lang)]);
      btn.appendChild(img);
      btn.addEventListener("click", function () { openPicture(tool, k, btn); });
      cap.appendChild(el("strong", null, pick(s.titre, state.lang)));
      cap.appendChild(document.createTextNode(". " + pick(s.texte, state.lang)));
      fig.appendChild(btn); fig.appendChild(cap);
      grid.appendChild(fig);
    });
    whenNear(grid, function () {
      waiting.forEach(function (w) { w[0].src = w[1]; });
    });
    return grid;
  }

  // a panel gets its pictures when it first opens: a closed tab asks nothing from the network
  function selectPictures(key, focus) {
    state.gtab = key;
    showTab(byId("gtabs"), key, focus);
    var panel = byId("gpanel-" + key);
    state.tools.forEach(function (t) {
      if (t.id === key && !panel.firstChild) panel.appendChild(pictureGrid(t));
    });
  }

  function cardLink(tool) {
    var card = byId("outil-" + tool.id);
    var links = card && card.querySelector(".links");
    if (!links) return;
    var a = el("a", "see-images", LABELS[state.lang].pics);
    a.href = "#images";
    a.addEventListener("click", function () { selectPictures(tool.id, false); });
    links.appendChild(a);
  }

  function renderImages() {
    var tabs = byId("gtabs"), panels = byId("gpanels");
    var old = document.querySelectorAll(".see-images");
    for (var i = 0; i < old.length; i++) old[i].parentNode.removeChild(old[i]);
    tabs.textContent = ""; panels.textContent = "";
    var tools = state.tools = pictureTools();
    byId("images").hidden = byId("nav-images").hidden = tools.length === 0;
    if (!tools.length) return;
    var kept = tools.some(function (t) { return t.id === state.gtab; });
    tools.forEach(function (t) {
      var n = t.images.length;
      addTab(tabs, panels, { tab: "gtab-", panel: "gpanel-", cls: "gpanel" }, t.id, t.name,
             n + " " + LABELS[state.lang][n === 1 ? "pic" : "picsMany"], selectPictures);
      cardLink(t);
    });
    selectPictures(kept ? state.gtab : tools[0].id, false);
  }

  function showPicture() {
    var tool = viewer.tool, s = tool.images[viewer.pos], l = state.lang, img = byId("lb-img");
    var title = pick(s.titre, l);
    byId("lb-view").classList.remove("zoom");
    img.width = s.w; img.height = s.h;
    img.src = pick(s.src, l);
    img.alt = tool.name + ", " + title;
    byId("lb-t").textContent = tool.name + " \u00b7 " + title;
    byId("lb-n").textContent = (viewer.pos + 1) + " / " + tool.images.length;
    byId("lb-p").textContent = pick(s.texte, l);
    byId("lb-prev").setAttribute("aria-label", LABELS[l].prev);
    byId("lb-next").setAttribute("aria-label", LABELS[l].next);
    byId("lb-x").textContent = LABELS[l].close;
  }
  function openPicture(tool, pos, from) {
    viewer.tool = tool; viewer.pos = pos; viewer.from = from;
    showPicture();
    byId("lb").showModal();
  }
  function step(d) {
    var n = viewer.tool.images.length;
    viewer.pos = (viewer.pos + d + n) % n;
    showPicture();
  }

  function initViewer() {
    var lb = byId("lb"), view = byId("lb-view"), img = byId("lb-img"), x0 = null;
    byId("lb-prev").addEventListener("click", function () { step(-1); });
    byId("lb-next").addEventListener("click", function () { step(1); });
    byId("lb-x").addEventListener("click", function () { lb.close(); });
    lb.addEventListener("close", function () {
      if (viewer.from && viewer.from.isConnected) viewer.from.focus({ preventScroll: true });
    });
    lb.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") step(1);
      else if (e.key === "ArrowLeft") step(-1);
    });
    // a tap on the picture zooms it, a tap beside it closes the view
    view.addEventListener("click", function (e) {
      if (e.target === img) view.classList.toggle("zoom");
      else lb.close();
    });
    // swipe, except while zoomed (the finger then moves the picture)
    view.addEventListener("touchstart", function (e) {
      x0 = e.touches.length === 1 && !view.classList.contains("zoom") ? e.touches[0].clientX : null;
    }, { passive: true });
    view.addEventListener("touchend", function (e) {
      if (x0 == null) return;
      var d = e.changedTouches[0].clientX - x0;
      x0 = null;
      if (Math.abs(d) > 50) step(d < 0 ? 1 : -1);
    });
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
    renderMeta(); renderNews(); renderTheatres(); renderTutos(); renderImages();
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

    tabKeys(byId("tabs"), selectTab);
    tabKeys(byId("gtabs"), selectPictures);
    initViewer();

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
    getJson("data/annonces.json").then(function (d) { state.annonces = d; renderNews(); });
    getJson("data/theatres.json").then(function (d) { state.theatres = d; renderTheatres(); });
    getJson("data/tutoriels.json").then(function (d) { state.tutos = d; renderTutos(); });
    getJson("data/captures.json").then(function (d) { state.captures = d; renderImages(); });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
