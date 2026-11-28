// Offlined Tours — web checker. The same rules as tours_check.py (keep them in sync).
// Everything runs in the browser: the file is never uploaded anywhere.
"use strict";

const FORMAT = "offlined-tour/1";
const LANGS = ["en", "es", "fr", "pt", "it", "de", "ru", "zh", "hi", "ar"];
const LANG_NAMES = { en: "English", es: "Español", fr: "Français", pt: "Português", it: "Italiano", de: "Deutsch", ru: "Русский", zh: "中文", hi: "हिन्दी", ar: "العربية" };
const TYPES = ["landmark", "city", "mountain", "river", "waterbody", "isle", "edu", "railwaystation", "forest", "glacier", "event"];
const LICENSES = ["CC-BY-4.0", "CC0-1.0"];
const THEMES = ["history", "art", "nature", "science", "religion", "coast", "cities", "culture"];
const ERAS = ["prehistory", "ancient", "medieval", "early_modern", "c19", "c20"];
const MAX_LEG = { flight: 80, sub: 400 }, WARN_LEG = { flight: 40, sub: 100 }, MAX_TOTAL = { flight: 600, sub: 3000 };
const MIN_STOPS = 3, MAX_STOPS = 25, MAX_START = 30, MIN_PER_LANG = 3;
const MAX_TITLE = 80, MAX_SUMMARY = 300, MAX_NOTE = 220, MAX_AUTHOR = 60;
const SLUG_RX = /^[a-z0-9_]{2,40}$/, QID_RX = /^Q[1-9][0-9]{0,11}$/, MODEL_RX = /^(Q[1-9][0-9]{0,11}|L[1-9][0-9]{0,5})$/;
const BAD = /[<>{}\[\]|\u0000-\u001f\u007f‎‏‪-‮⁦-⁩]/, URL_RX = /(https?:\/\/|www\.)/i;
const SEA3D_MODELS = "https://aruvaro-chulvi.github.io/OfflinedSea3DModels/models/index.json";
const SEA3D_CATALOG = "https://aruvaro-chulvi.github.io/OfflinedSea3DModels/catalog.json";

const num = v => typeof v === "number" && isFinite(v);
const txt = s => (typeof s === "string" ? s.normalize("NFC").trim() : "");
const textOk = (s, hi) => !!s && s.length <= hi && !BAD.test(s) && !URL_RX.test(s);
function km([la1, lo1], [la2, lo2]) {
  const r = Math.PI / 180, p1 = la1 * r, p2 = la2 * r;
  const d = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((lo2 - lo1) * r / 2) ** 2;
  return 6371 * 2 * Math.asin(Math.min(1, Math.sqrt(d)));
}

function check(d) {
  const E = [], W = [], st = { game: null, stops: 0, km: 0 };
  if (!d || typeof d !== "object" || Array.isArray(d)) { E.push("The file must contain one JSON object."); return { E, W, st }; }
  if (d.format !== FORMAT) E.push(`«format» must be "${FORMAT}".`);
  const allowed = ["format", "slug", "game", "author", "license", "themes", "era", "i18n", "start", "stops"];
  if (!Array.isArray(d.themes) || d.themes.length < 1 || d.themes.length > 2 || d.themes.some(t => !THEMES.includes(t)) || new Set(d.themes).size !== d.themes.length)
    E.push(`«themes» must be a list of 1 or 2 of: ${THEMES.join(", ")}.`);
  if ("era" in d && !ERAS.includes(d.era)) E.push(`«era» must be one of: ${ERAS.join(", ")} (or be left out).`);
  const extra = Object.keys(d).filter(k => !allowed.includes(k));
  if (extra.length) E.push(`Unknown keys at the top: ${extra.join(", ")}.`);
  if (typeof d.slug !== "string" || !SLUG_RX.test(d.slug)) E.push("«slug» must be 2–40 characters: a–z, 0–9 and «_».");
  if (!["flight", "sub"].includes(d.game)) { E.push("«game» must be \"flight\" or \"sub\"."); return { E, W, st }; }
  st.game = d.game;
  if (!textOk(txt(d.author), MAX_AUTHOR)) E.push(`«author» is required, up to ${MAX_AUTHOR} characters.`);
  if ("license" in d && !LICENSES.includes(d.license)) E.push("«license» must be CC-BY-4.0 or CC0-1.0 (or be left out).");
  const i18n = d.i18n;
  if (!i18n || typeof i18n !== "object") E.push("«i18n» is missing: title and summary in the 10 languages.");
  else for (const l of LANGS) {
    const x = i18n[l];
    if (!x || typeof x !== "object") { E.push(`i18n: «${l}» (${LANG_NAMES[l]}) is missing.`); continue; }
    const t = txt(x.title), s = txt(x.summary);
    if (!textOk(t, MAX_TITLE) || t.length < 3) E.push(`i18n.${l}.title: 3–${MAX_TITLE} characters of plain text.`);
    if (!textOk(s, MAX_SUMMARY) || s.length < 10) E.push(`i18n.${l}.summary: 10–${MAX_SUMMARY} characters of plain text.`);
  }
  const start = d.start;
  if (start != null) {
    if (d.game !== "flight") E.push("«start» is only for Wiki Flight tours.");
    else if (!num(start.lat) || !num(start.lon)) E.push("«start» must be {\"lat\", \"lon\"}.");
  }
  const stops = d.stops;
  if (!Array.isArray(stops) || stops.length < MIN_STOPS || stops.length > MAX_STOPS) { E.push(`«stops» must be a list of ${MIN_STOPS}–${MAX_STOPS} stops.`); return { E, W, st }; }
  st.stops = stops.length;
  const seen = new Set(), pts = [];
  stops.forEach((s, i) => {
    const w = `stop ${i + 1}`;
    if (!s || typeof s !== "object") { E.push(`${w}: must be an object.`); return; }
    let key;
    if (d.game === "flight") {
      if ("qid" in s) {
        key = s.qid;
        if (typeof key !== "string" || !QID_RX.test(key)) E.push(`${w}: «qid» must be a Wikidata id like "Q205367".`);
        if ("title" in s || "lang" in s) E.push(`${w}: use «qid» or «title» + «lang», not both.`);
      } else {
        key = `${s.lang}:${txt(s.title)}`;
        if (!txt(s.title) || txt(s.title).length > 250 || BAD.test(s.title) || s.title.includes("#") || !LANGS.includes(s.lang))
          E.push(`${w}: needs «qid» (a Wikidata id) or «title» (a Wikipedia article) + «lang».`);
      }
      if (!num(s.lat) || !num(s.lon)) E.push(`${w}: «lat» and «lon» are required.`); else pts.push([s.lat, s.lon]);
      if ("type" in s && !TYPES.includes(s.type)) E.push(`${w}: «type» must be one of: ${TYPES.join(", ")}.`);
      const ex = Object.keys(s).filter(k => !["qid", "title", "lang", "lat", "lon", "type", "note"].includes(k));
      if (ex.length) E.push(`${w}: unknown keys: ${ex.join(", ")}.`);
    } else {
      key = s.model;
      if (typeof key !== "string" || !MODEL_RX.test(key)) E.push(`${w}: «model» must be the id of a published 3D model ("Q481485" or "L1").`);
      const ex = Object.keys(s).filter(k => !["model", "note"].includes(k));
      if (ex.length) E.push(`${w}: unknown keys: ${ex.join(", ")}.`);
    }
    if (typeof key === "string") { if (seen.has(key)) E.push(`${w}: «${key}» is already in the tour.`); seen.add(key); }
    if (s.note != null) {
      if (typeof s.note !== "object") E.push(`${w}: «note» must be an object with the 10 languages.`);
      else for (const l of LANGS) if (!textOk(txt(s.note[l]), MAX_NOTE)) E.push(`${w}: «note.${l}» is missing or too long (a note goes in the 10 languages).`);
    }
  });
  if (d.game === "flight" && pts.length === stops.length) st.km = legs(pts, d.game, E, W, start && num(start.lat) ? [start.lat, start.lon] : null);
  return { E, W, st };
}

function legs(pts, game, E, W, start) {
  let total = 0;
  if (start) { const d0 = km(start, pts[0]); total += d0; if (d0 > MAX_START) E.push(`The start is ${d0.toFixed(0)} km from the first stop (at most ${MAX_START}).`); }
  for (let i = 1; i < pts.length; i++) {
    const d = km(pts[i - 1], pts[i]); total += d;
    if (d > MAX_LEG[game]) E.push(`From stop ${i} to stop ${i + 1} there are ${d.toFixed(0)} km (at most ${MAX_LEG[game]}).`);
    else if (d > WARN_LEG[game]) W.push(`From stop ${i} to stop ${i + 1} there are ${d.toFixed(0)} km: a long leg.`);
  }
  if (total > MAX_TOTAL[game]) E.push(`The tour is ${total.toFixed(0)} km long (at most ${MAX_TOTAL[game]}).`);
  return Math.round(total * 10) / 10;
}

async function online(d, E, W) {
  const rows = [];
  if (d.game === "flight") {
    // Stops given by their Wikipedia article: find their Wikidata id first (as the bot does)
    for (const lang of [...new Set(d.stops.filter(s => !s.qid).map(s => s.lang))]) {
      const part = d.stops.filter(s => !s.qid && s.lang === lang);
      for (let i = 0; i < part.length; i += 50) {
        const q = new URLSearchParams({ action: "wbgetentities", sites: lang + "wiki", titles: part.slice(i, i + 50).map(s => txt(s.title)).join("|"),
          props: "sitelinks", sitefilter: lang + "wiki", format: "json", origin: "*" });
        const found = {};
        Object.values((await (await fetch("https://www.wikidata.org/w/api.php?" + q)).json()).entities || {}).forEach(e => {
          const t = ((e.sitelinks || {})[lang + "wiki"] || {}).title; if (t && /^Q/.test(e.id || "")) found[t.toLowerCase()] = e.id;
        });
        part.slice(i, i + 50).forEach(s => { s.qid = found[txt(s.title).replace(/_/g, " ").toLowerCase()] || null; });
      }
    }
    d.stops.forEach((s, i) => { if (s.qid === null) E.push(`stop ${i + 1}: there is no article «${s.title}» in the ${LANG_NAMES[s.lang]} Wikipedia.`); });
    if (E.length) return rows;
    const ids = d.stops.map(s => s.qid), ents = {};
    for (let i = 0; i < ids.length; i += 50) {
      const q = new URLSearchParams({ action: "wbgetentities", ids: ids.slice(i, i + 50).join("|"), props: "sitelinks|claims",
        sitefilter: LANGS.map(l => l + "wiki").join("|"), format: "json", origin: "*" });
      Object.assign(ents, (await (await fetch("https://www.wikidata.org/w/api.php?" + q)).json()).entities || {});
    }
    d.stops.forEach((s, i) => {
      const e = ents[s.qid];
      if (!e || "missing" in e) { E.push(`stop ${i + 1}: ${s.qid} does not exist in Wikidata.`); return; }
      const titles = {}; LANGS.forEach(l => { const x = (e.sitelinks || {})[l + "wiki"]; if (x) titles[l] = x.title; });
      if (!Object.keys(titles).length) E.push(`stop ${i + 1}: ${s.qid} has no article in any of the 10 Wikipedias.`);
      const v = (((e.claims || {}).P625 || [])[0] || {}).mainsnak?.datavalue?.value;
      if (v && num(v.latitude)) {
        const dd = km([v.latitude, v.longitude], [s.lat, s.lon]);
        if (dd > 25) E.push(`stop ${i + 1}: the position is ${dd.toFixed(0)} km from the one in Wikidata.`);
        else if (dd > 2) W.push(`stop ${i + 1}: the position is ${dd.toFixed(1)} km from the one in Wikidata.`);
      }
      rows.push({ n: i + 1, id: s.qid, titles, lat: s.lat, lon: s.lon });
    });
    const per = Object.fromEntries(LANGS.map(l => [l, rows.filter(r => r.titles[l]).length]));
    LANGS.forEach(l => { if (per[l] < MIN_PER_LANG) W.push(`${LANG_NAMES[l]}: only ${per[l]} stop(s) with an article; not offered in this language.`); });
  } else {
    const [models, cat] = await Promise.all([fetch(SEA3D_MODELS).then(r => r.json()), fetch(SEA3D_CATALOG).then(r => r.json())]);
    const own = Object.assign({}, ...Object.values(models)), byQ = Object.fromEntries((cat.items || []).map(x => [x.q, x]));
    const pts = [];
    d.stops.forEach((s, i) => {
      const c = byQ[s.model];
      if (!own[s.model] || !c) { E.push(`stop ${i + 1}: «${s.model}» has no published 3D model (only wrecks with their own model).`); return; }
      pts.push([c.lat, c.lon]);
      rows.push({ n: i + 1, id: s.model, titles: c.titles || {}, lat: c.lat, lon: c.lon, name: own[s.model].name });
    });
    if (pts.length === d.stops.length) legs(pts, "sub", E, W, null);
  }
  return rows;
}

// ── page ──
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
async function run(text) {
  const out = $("out");
  let d;
  try { d = JSON.parse(text.replace(/^﻿/, "")); } catch (e) { out.innerHTML = `<p class="bad">❌ Not valid JSON · No es un JSON válido: ${esc(e.message)}</p>`; return; }
  const { E, W, st } = check(d);
  let rows = [];
  if (!E.length && $("online").checked) {
    out.innerHTML = "<p>Checking the stops… · Comprobando las paradas…</p>";
    try { rows = await online(d, E, W); } catch (e) { E.push(`Could not check online (${e.message}).`); }
  }
  let h = E.length ? `<p class="bad">❌ ${E.length} error(s) · error(es)</p>` : `<p class="good">✅ The tour passes the checks · El tour pasa las comprobaciones</p>`;
  if (st.game) h += `<p>${st.game === "flight" ? "Wiki Flight" : "Wiki Submarine"} · ${st.stops} stops · paradas${st.km ? ` · ${st.km} km` : ""}</p>`;
  if (E.length) h += "<ul>" + E.map(e => `<li>${esc(e)}</li>`).join("") + "</ul>";
  if (W.length) h += "<details open><summary>Notes · Notas</summary><ul>" + W.map(e => `<li>${esc(e)}</li>`).join("") + "</ul></details>";
  if (rows.length) {
    h += "<table><tr><th>#</th><th>Id</th>" + LANGS.map(l => `<th>${l}</th>`).join("") + "</tr>";
    rows.forEach(r => { h += `<tr><td>${r.n}</td><td>${esc(r.id)}</td>` + LANGS.map(l => `<td title="${esc(r.titles[l] || "")}">${r.titles[l] ? "✓" : "—"}</td>`).join("") + "</tr>"; });
    h += "</table>";
  }
  if (!E.length) h += `<p class="hint">Passing these checks does not mean the tour is approved: the maintainer reviews every tour by hand before it is published.<br>Pasar estas comprobaciones no significa que el tour esté aprobado: el responsable revisa a mano cada tour antes de publicarlo.</p>`;
  out.innerHTML = h;
}
$("file").addEventListener("change", async e => { const f = e.target.files[0]; if (f) run(await f.text()); });
$("go").addEventListener("click", () => run($("paste").value));
