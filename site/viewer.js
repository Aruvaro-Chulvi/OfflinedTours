// Offlined Tours — gallery of the approved tours (data/index.json) with a map of each route.
"use strict";
const LANGS = ["en", "es", "fr", "pt", "it", "de", "ru", "zh", "hi", "ar"];
const LANG_NAMES = { en: "English", es: "Español", fr: "Français", pt: "Português", it: "Italiano", de: "Deutsch", ru: "Русский", zh: "中文", hi: "हिन्दी", ar: "العربية" };
const UI = {
  en: { h1: "Guided Tours", intro: "Routes for Wiki Flight and dives for Wiki Submarine, made by the Offlined community and reviewed before publishing. Download them inside Offlined.",
        all: "All", add: "+ Send your tour", stops: "stops", min: "min", by: "by", none: "No tours yet.", pick: "Choose a tour to see its route.",
        nolang: "Not available in this language", allThemes: "All themes", allEras: "All eras", foot: "Each tour has its own licence (shown on it). Map © OpenStreetMap contributors.", check: "Tour checker" },
  es: { h1: "Tours Guiados", intro: "Rutas para Wiki Flight e inmersiones para Wiki Submarino, hechas por la comunidad de Offlined y revisadas antes de publicarse. Se descargan dentro de Offlined.",
        all: "Todos", add: "+ Envía tu tour", stops: "paradas", min: "min", by: "por", none: "Todavía no hay tours.", pick: "Elige un tour para ver su ruta.",
        nolang: "No disponible en este idioma", allThemes: "Todos los temas", allEras: "Todas las épocas", foot: "Cada tour tiene su propia licencia (aparece en él). Mapa © colaboradores de OpenStreetMap.", check: "Comprobador de tours" },
};
let lang = (navigator.language || "en").slice(0, 2); if (!LANGS.includes(lang)) lang = "en";
try { const s = localStorage.getItem("tours_lang"); if (LANGS.includes(s)) lang = s; } catch { }
const T = k => (UI[lang] || UI.en)[k] || UI.en[k];
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const $ = id => document.getElementById(id);
let index = { tours: [] }, game = "", sel = null, map, layer, names = { themes: {}, eras: {} }, theme = "", era = "";
const tn = (g, k) => ((names[g] || {})[k] || {})[lang] || ((names[g] || {})[k] || {}).en || k;
function fillFilters() {
  const used = (k) => new Set(index.tours.flatMap(t => k === "themes" ? (t.themes || []) : (t.era ? [t.era] : [])));
  const th = used("themes"), er = used("eras");
  $("theme").innerHTML = `<option value="">${esc(T("allThemes"))}</option>` + Object.keys(names.themes).filter(k => th.has(k))
    .map(k => `<option value="${k}"${k === theme ? " selected" : ""}>${esc(tn("themes", k))}</option>`).join("");
  $("era").innerHTML = `<option value="">${esc(T("allEras"))}</option>` + Object.keys(names.eras).filter(k => er.has(k))
    .map(k => `<option value="${k}"${k === era ? " selected" : ""}>${esc(tn("eras", k))}</option>`).join("");
}
const cache = {};

function initMap() {
  map = L.map("map", { worldCopyJump: true }).setView([30, 0], 2);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, attribution: "© OpenStreetMap" }).addTo(map);
  layer = L.layerGroup().addTo(map);
}

function render() {
  document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  $("h1").textContent = T("h1"); $("intro").textContent = T("intro"); $("add").textContent = T("add");
  document.querySelector('.chip[data-g=""]').textContent = T("all");
  $("foot").innerHTML = `${esc(T("foot"))} · <a href="kit/check.html">${esc(T("check"))}</a> · <a href="https://github.com/Aruvaro-Chulvi/OfflinedTours">GitHub</a>`;
  fillFilters();
  const list = index.tours.filter(t => (!game || t.game === game) && (!theme || (t.themes || []).includes(theme)) && (!era || t.era === era));
  if (!list.length) { $("list").innerHTML = `<p class="empty">${esc(T("none"))}</p>`; }
  else $("list").innerHTML = list.map(t => {
    const i = t.i18n[lang] || t.i18n.en, avail = (t.langs || {})[lang] >= 3 || t.game === "sub";
    const cv = t.cover ? `style="background-image:url('${esc(t.cover.path)}')"` : "";
    return `<article class="card${sel === t.id ? " on" : ""}" data-id="${esc(t.id)}">
      <div class="cv" ${cv}>${t.cover ? "" : (t.game === "flight" ? "✈️" : "🤿")}</div>
      <div class="tx"><span class="tag ${t.game}">${t.game === "flight" ? "Wiki Flight" : "Wiki Submarine"}</span>
      <h3>${esc(i.title)}</h3><div class="meta">${t.stops} ${esc(T("stops"))} · ~${t.minutes} ${esc(T("min"))}${t.km ? ` · ${t.km} km` : ""} · ${esc(T("by"))} ${esc(t.author)}</div>
      <div>${(t.themes || []).map(k => `<span class="th">${esc(tn("themes", k))}</span>`).join("")}${t.era ? `<span class="th">${esc(tn("eras", t.era))}</span>` : ""}</div>
      ${avail ? "" : `<div class="meta">⚠ ${esc(T("nolang"))}</div>`}</div></article>`;
  }).join("");
  document.querySelectorAll(".card").forEach(c => c.onclick = () => open(c.dataset.id));
  if (!sel) $("detail").innerHTML = `<p class="empty">${esc(T("pick"))}</p>`; else open(sel);
}

async function open(id) {
  sel = id;
  document.querySelectorAll(".card").forEach(c => c.classList.toggle("on", c.dataset.id === id));
  const e = index.tours.find(t => t.id === id); if (!e) return;
  const t = cache[id] || (cache[id] = await fetch(e.file.path).then(r => r.json()));
  const i = t.i18n[lang] || t.i18n.en, col = t.game === "flight" ? "#c46a00" : "#0a6c8f";
  layer.clearLayers();
  const pts = t.stops.map(s => [s.lat, s.lon]);
  if (t.game === "flight") L.polyline(pts, { color: col, weight: 3 }).addTo(layer);
  t.stops.forEach((s, k) => L.circleMarker([s.lat, s.lon], { radius: 7, color: col, fillOpacity: .9 })
    .bindTooltip(`${k + 1}. ${esc(s.titles[lang] || s.titles.en || s.name || s.qid || s.model)}`).addTo(layer));
  map.fitBounds(L.latLngBounds(pts).pad(0.25));
  const wiki = (s) => { const ti = s.titles[lang]; return ti ? `<a href="https://${lang}.wikipedia.org/wiki/${encodeURIComponent(ti.replace(/ /g, "_"))}" target="_blank" rel="noopener">${esc(ti)}</a>` : esc(s.titles.en || s.name || s.qid || s.model) + " —"; };
  $("detail").innerHTML = `<h3 style="margin:0">${esc(i.title)}</h3><p style="margin:4px 0">${esc(i.summary)}</p>
    <div class="meta" style="color:var(--muted);font-size:13px">${esc(T("by"))} ${t.github ? `<a href="https://github.com/${esc(t.github)}">${esc(t.author)}</a>` : esc(t.author)} · ${esc(t.license)}</div>
    <ol>${t.stops.map(s => `<li>${wiki(s)}${s.note && s.note[lang] ? `<span class="note">${esc(s.note[lang])}</span>` : ""}</li>`).join("")}</ol>`;
}

$("lang").innerHTML = LANGS.map(l => `<option value="${l}"${l === lang ? " selected" : ""}>${LANG_NAMES[l]}</option>`).join("");
$("lang").onchange = e => { lang = e.target.value; try { localStorage.setItem("tours_lang", lang); } catch { } render(); };
document.querySelectorAll(".chip").forEach(c => c.onclick = () => { game = c.dataset.g; document.querySelectorAll(".chip").forEach(x => x.classList.toggle("on", x === c)); render(); });
$("theme").onchange = e => { theme = e.target.value; render(); };
$("era").onchange = e => { era = e.target.value; render(); };
initMap();
Promise.all([fetch("data/index.json").then(r => r.json()).catch(() => ({ tours: [] })),
             fetch("kit/themes.json").then(r => r.json()).catch(() => names)])
  .then(([d, n]) => { index = d; names = n; render(); });
