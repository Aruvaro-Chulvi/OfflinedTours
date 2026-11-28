#!/usr/bin/env python3
"""Offlined Tours — guided tours for Wiki Flight and Wiki Submarine: check a tour file
and build what gets published.

Only the Python standard library is needed (Python 3.9 or newer).

    python tours_check.py check my_tour.json            checks the format and the rules
    python tours_check.py check my_tour.json --online   also checks every stop against Wikidata
                                                        (and, for dives, the published 3D models)
    python tours_check.py site --out=_site              (maintainers) builds the web site with the
                                                        approved tours

The same checks run on GitHub when you send your tour, and again when the maintainer
approves it. FORMAT.md explains the format; CONTRIBUTING.md, how to send a tour.

MIT License — Copyright (c) 2026 Álvaro C. Chulvi (Offlined, https://www.offlined.org).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

FORMAT = "offlined-tour/1"
LANGS = ["en", "es", "fr", "pt", "it", "de", "ru", "zh", "hi", "ar"]
LANG_NAMES = {"en": "English", "es": "Español", "fr": "Français", "pt": "Português", "it": "Italiano",
              "de": "Deutsch", "ru": "Русский", "zh": "中文", "hi": "हिन्दी", "ar": "العربية"}
GAMES = {"flight": "Wiki Flight", "sub": "Wiki Submarine"}
# Ring categories of Wiki Flight (the colour of the ring)
TYPES = ["landmark", "city", "mountain", "river", "waterbody", "isle", "edu", "railwaystation", "forest", "glacier", "event"]
LICENSES = {"CC-BY-4.0": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "CC0-1.0": ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/")}

MAX_FILE_BYTES = 256 * 1024
MIN_STOPS, MAX_STOPS = 3, 25
MAX_LEG_KM = {"flight": 80.0, "sub": 400.0}      # between two stops in a row
WARN_LEG_KM = {"flight": 40.0, "sub": 100.0}
MAX_START_KM = 30.0                               # flight: from the start to the first stop
MAX_TOTAL_KM = {"flight": 600.0, "sub": 3000.0}
MIN_STOPS_PER_LANG = 3                            # fewer stops with an article → hidden in that language
MAX_TITLE, MAX_SUMMARY, MAX_NOTE, MAX_AUTHOR = 80, 300, 220, 60
# Themes (1 or 2 per tour) and era (optional): fixed lists, translated in Offlined and on the website
THEMES = ["history", "art", "nature", "science", "religion", "coast", "cities", "culture"]
ERAS = ["prehistory", "ancient", "medieval", "early_modern", "c19", "c20"]
SLUG_RX = re.compile(r"^[a-z0-9_]{2,40}$")
LOGIN_RX = re.compile(r"^[a-z0-9_]{1,39}$")
QID_RX = re.compile(r"^Q[1-9][0-9]{0,11}$")
MODEL_RX = re.compile(r"^(Q[1-9][0-9]{0,11}|L[1-9][0-9]{0,5})$")
BAD_CHARS = re.compile(r"[<>{}\[\]|\u0000-\u001f\u007f‎‏‪-‮⁦-⁩]")
URL_RX = re.compile(r"(https?://|www\.)", re.I)
UA = "OfflinedTours-check/1.0 (https://github.com/Aruvaro-Chulvi/OfflinedTours)"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
SEA3D_MANIFEST = "https://github.com/Aruvaro-Chulvi/OfflinedSea3DModels/releases/latest/download/manifest.json"
SEA3D_CATALOG = "https://aruvaro-chulvi.github.io/OfflinedSea3DModels/catalog.json"
# Average speeds for the estimated duration (km/h) and minutes spent at each stop
SPEED_KMH = {"flight": 220.0}
STOP_MIN = {"flight": 1.0, "sub": 5.0}


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def err(self, msg: str):
        if len(self.errors) < 300:
            self.errors.append(msg)

    def warn(self, msg: str):
        if len(self.warnings) < 200:
            self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


def clean_text(s) -> str:
    return unicodedata.normalize("NFC", str(s)).strip() if isinstance(s, str) else ""


def km(a: tuple, b: tuple) -> float:
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    d = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lo2 - lo1) / 2) ** 2
    return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(d)))


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _text_ok(s: str, limit: int) -> bool:
    return bool(s) and len(s) <= limit and not BAD_CHARS.search(s) and not URL_RX.search(s)


def check_i18n_block(d, rep: Report, where: str, fields: dict) -> None:
    """d = {lang: {field: text}} with every field in the 10 languages."""
    if not isinstance(d, dict):
        rep.err(f"{where}: must be an object with the 10 languages ({', '.join(LANGS)}).")
        return
    extra = set(d) - set(LANGS)
    if extra:
        rep.err(f"{where}: unknown languages: {', '.join(sorted(extra))}.")
    for lang in LANGS:
        x = d.get(lang)
        if not isinstance(x, dict):
            rep.err(f"{where}: «{lang}» ({LANG_NAMES[lang]}) is missing.")
            continue
        unk = set(x) - set(fields)
        if unk:
            rep.err(f"{where}.{lang}: unknown keys: {', '.join(sorted(unk))}.")
        for f, (lo, hi) in fields.items():
            s = clean_text(x.get(f))
            if not _text_ok(s, hi) or len(s) < lo:
                rep.err(f"{where}.{lang}.{f}: {lo}–{hi} characters of plain text (no links, no < > {{ }} [ ] |).")


def check_note(note, rep: Report, where: str) -> None:
    if note is None:
        return
    if not isinstance(note, dict):
        rep.err(f"{where}: «note» must be an object with the 10 languages.")
        return
    for lang in LANGS:
        s = clean_text(note.get(lang))
        if not _text_ok(s, MAX_NOTE):
            rep.err(f"{where}: «note.{lang}» is missing or is not 1–{MAX_NOTE} characters of plain text."
                    " A note, if there is one, goes in the 10 languages.")
    extra = set(note) - set(LANGS)
    if extra:
        rep.err(f"{where}: «note» has unknown languages: {', '.join(sorted(extra))}.")


def load(path_or_bytes, rep: Report):
    raw = path_or_bytes if isinstance(path_or_bytes, bytes) else Path(path_or_bytes).read_bytes()
    if len(raw) > MAX_FILE_BYTES:
        rep.err(f"The file is larger than {MAX_FILE_BYTES // 1024} KB.")
        return None
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except UnicodeDecodeError:
        rep.err("The file is not UTF-8 text.")
        return None
    except json.JSONDecodeError as e:
        rep.err(f"It is not valid JSON: {e.msg} (line {e.lineno}, column {e.colno}).")
        return None
    if not isinstance(data, dict):
        rep.err("The file must contain one JSON object.")
        return None
    return data


def check(data, rep: Report) -> dict:
    """Format and rules, without internet. Returns stats {game, stops, km, minutes}."""
    stats = {"game": None, "stops": 0, "km": 0.0, "minutes": 0}
    if data.get("format") != FORMAT:
        rep.err(f"«format» must be \"{FORMAT}\".")
    allowed = {"format", "slug", "game", "author", "license", "themes", "era", "i18n", "start", "stops"}
    extra = set(data) - allowed
    if extra:
        rep.err(f"Unknown keys at the top: {', '.join(sorted(extra))} (allowed: {', '.join(sorted(allowed))}).")
    slug = data.get("slug")
    if not isinstance(slug, str) or not SLUG_RX.match(slug):
        rep.err("«slug» must be 2–40 characters: lowercase letters a–z, digits and «_» (e.g. «loire_castles»).")
    game = data.get("game")
    if game not in GAMES:
        rep.err("«game» must be \"flight\" (Wiki Flight) or \"sub\" (Wiki Submarine).")
        return stats
    stats["game"] = game
    author = clean_text(data.get("author"))
    if not _text_ok(author, MAX_AUTHOR):
        rep.err(f"«author» (the name we credit) is required, up to {MAX_AUTHOR} characters, plain text.")
    if "license" in data and data["license"] not in LICENSES:
        rep.err(f"«license» must be one of: {', '.join(LICENSES)} (or be left out: you choose it in the form).")
    check_i18n_block(data.get("i18n"), rep, "i18n", {"title": (3, MAX_TITLE), "summary": (10, MAX_SUMMARY)})
    th = data.get("themes")
    if not isinstance(th, list) or not 1 <= len(th) <= 2 or any(t not in THEMES for t in th) or len(set(th)) != len(th):
        rep.err(f"«themes» must be a list of 1 or 2 of: {', '.join(THEMES)}.")
    if "era" in data and data["era"] not in ERAS:
        rep.err(f"«era» must be one of: {', '.join(ERAS)} (or be left out).")

    start = data.get("start")
    if start is not None:
        if game != "flight":
            rep.err("«start» is only for Wiki Flight tours (dives start at the first wreck).")
        elif not isinstance(start, dict) or set(start) - {"lat", "lon", "alt", "heading"} \
                or not _num(start.get("lat")) or not _num(start.get("lon")) \
                or not -85 <= start["lat"] <= 85 or not -180 <= start["lon"] <= 180:
            rep.err("«start» must be {\"lat\", \"lon\"} (and optionally «alt» in metres, «heading» in degrees).")
        else:
            if "alt" in start and (not _num(start["alt"]) or not 50 <= start["alt"] <= 6000):
                rep.err("«start.alt» must be 50–6000 metres.")
            if "heading" in start and (not _num(start["heading"]) or not 0 <= start["heading"] < 360):
                rep.err("«start.heading» must be 0–359 degrees.")

    stops = data.get("stops")
    if not isinstance(stops, list) or not MIN_STOPS <= len(stops) <= MAX_STOPS:
        rep.err(f"«stops» must be a list of {MIN_STOPS}–{MAX_STOPS} stops.")
        return stats
    stats["stops"] = len(stops)
    seen, pts = set(), []
    for i, s in enumerate(stops, 1):
        where = f"stop {i}"
        if not isinstance(s, dict):
            rep.err(f"{where}: must be an object.")
            continue
        if game == "flight":
            extra = set(s) - {"qid", "title", "lang", "lat", "lon", "type", "note"}
            key = s.get("qid")
            if "qid" in s:
                if not isinstance(key, str) or not QID_RX.match(key):
                    rep.err(f"{where}: «qid» must be a Wikidata id like \"Q207281\".")
                if "title" in s or "lang" in s:
                    rep.err(f"{where}: use «qid» or «title» + «lang», not both.")
            else:
                # Offlined exports the stop by its Wikipedia article (no internet); the bot finds the qid
                t = clean_text(s.get("title"))
                key = f"{s.get('lang')}:{t}"
                if not t or len(t) > 250 or BAD_CHARS.search(t) or "#" in t or s.get("lang") not in LANGS:
                    rep.err(f"{where}: needs «qid» (a Wikidata id) or «title» (a Wikipedia article) + «lang» (one of the 10 languages).")
            if not _num(s.get("lat")) or not _num(s.get("lon")) or not -85 <= s["lat"] <= 85 or not -180 <= s["lon"] <= 180:
                rep.err(f"{where}: «lat» and «lon» (decimal degrees) are required.")
            else:
                pts.append((s["lat"], s["lon"]))
            if "type" in s and s["type"] not in TYPES:
                rep.err(f"{where}: «type» must be one of: {', '.join(TYPES)}.")
        else:
            extra = set(s) - {"model", "note"}
            key = s.get("model")
            if not isinstance(key, str) or not MODEL_RX.match(key):
                rep.err(f"{where}: «model» must be the id of a published 3D model (a Wikidata id like \"Q481485\", or \"L1\").")
        if extra:
            rep.err(f"{where}: unknown keys: {', '.join(sorted(extra))}.")
        if isinstance(key, str):
            if key in seen:
                rep.err(f"{where}: «{key}» is already in the tour.")
            seen.add(key)
        check_note(s.get("note"), rep, where)

    if game == "flight" and len(pts) == len(stops):
        stats["km"] = legs_check(pts, game, rep, start if isinstance(start, dict) and _num(start.get("lat")) else None)
        stats["minutes"] = minutes(game, stats["km"], len(stops))
    elif game == "sub":
        stats["minutes"] = minutes(game, 0, len(stops))
    return stats


def legs_check(pts: list, game: str, rep: Report, start=None) -> float:
    total = 0.0
    if start is not None:
        d = km((start["lat"], start["lon"]), pts[0])
        if d > MAX_START_KM:
            rep.err(f"The start is {d:.0f} km from the first stop (at most {MAX_START_KM:.0f} km).")
        total += d
    for i in range(1, len(pts)):
        d = km(pts[i - 1], pts[i])
        total += d
        if d > MAX_LEG_KM[game]:
            rep.err(f"From stop {i} to stop {i + 1} there are {d:.0f} km (at most {MAX_LEG_KM[game]:.0f} km between two stops).")
        elif d > WARN_LEG_KM[game]:
            rep.warn(f"From stop {i} to stop {i + 1} there are {d:.0f} km: a long leg.")
        elif d < 0.3 and game == "flight":
            rep.warn(f"Stops {i} and {i + 1} are only {d * 1000:.0f} m apart: the rings may overlap.")
    if total > MAX_TOTAL_KM[game]:
        rep.err(f"The tour is {total:.0f} km long (at most {MAX_TOTAL_KM[game]:.0f} km).")
    return round(total, 1)


def minutes(game: str, dist: float, n: int) -> int:
    t = n * STOP_MIN[game]
    if game in SPEED_KMH:
        t += dist / SPEED_KMH[game] * 60
    return max(1, int(round(t)))


# ── 2. Against Wikidata and the published 3D models (internet) ────────────

def _get_json(url: str, timeout: int = 60):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def wikidata(qids: list[str]) -> dict:
    """{qid: {"titles": {lang: title}, "coord": (lat, lon) | None, "redirect": qid|None, "missing": bool}}"""
    out = {}
    for i in range(0, len(qids), 50):
        part = qids[i:i + 50]
        q = urllib.parse.urlencode({"action": "wbgetentities", "ids": "|".join(part), "props": "sitelinks|claims",
                                    "sitefilter": "|".join(f"{l}wiki" for l in LANGS), "format": "json"})
        data = _get_json(f"{WIKIDATA_API}?{q}")
        ents = data.get("entities") or {}
        for asked in part:
            e = ents.get(asked)
            if e is None:   # a redirect comes back under its new id
                e = next((x for x in ents.values() if x.get("redirects", {}).get("from") == asked), None)
            if not e or "missing" in e:
                out[asked] = {"missing": True, "titles": {}, "coord": None, "redirect": None}
                continue
            sl = e.get("sitelinks") or {}
            titles = {l: sl[f"{l}wiki"]["title"] for l in LANGS if f"{l}wiki" in sl}
            coord = None
            for c in (e.get("claims") or {}).get("P625", []):
                v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                if isinstance(v, dict) and _num(v.get("latitude")):
                    coord = (v["latitude"], v["longitude"])
                    break
            country = None
            for c in (e.get("claims") or {}).get("P17", []):
                v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                if isinstance(v, dict) and str(v.get("id", "")).startswith("Q"):
                    country = v["id"]
                    break
            out[asked] = {"missing": False, "titles": titles, "coord": coord, "country": country,
                          "redirect": e["id"] if e.get("id") != asked else None}
    return out


def titles_to_qids(pairs: list[tuple[str, str]]) -> dict:
    """{(lang, title): qid | None} for Wikipedia articles (redirects followed by Wikidata)."""
    out = {}
    by_lang: dict = {}
    for lang, t in pairs:
        by_lang.setdefault(lang, []).append(t)
    for lang, titles in by_lang.items():
        for i in range(0, len(titles), 50):
            part = titles[i:i + 50]
            q = urllib.parse.urlencode({"action": "wbgetentities", "sites": f"{lang}wiki", "titles": "|".join(part),
                                        "props": "sitelinks", "sitefilter": f"{lang}wiki", "format": "json"})
            ents = (_get_json(f"{WIKIDATA_API}?{q}").get("entities") or {}).values()
            found = {}
            for e in ents:
                t = ((e.get("sitelinks") or {}).get(f"{lang}wiki") or {}).get("title")
                if t and str(e.get("id", "")).startswith("Q"):
                    found[t.replace("_", " ").casefold()] = e["id"]
            for t in part:
                out[(lang, t)] = found.get(t.replace("_", " ").casefold())
    return out


def country_codes(qids: set) -> dict:
    """{country qid: ISO 3166-1 alpha-2} (Wikidata P297)."""
    out = {}
    qids = sorted(q for q in qids if q)
    for i in range(0, len(qids), 50):
        q = urllib.parse.urlencode({"action": "wbgetentities", "ids": "|".join(qids[i:i + 50]), "props": "claims", "format": "json"})
        for e in (_get_json(f"{WIKIDATA_API}?{q}").get("entities") or {}).values():
            for c in (e.get("claims") or {}).get("P297", []):
                v = (c.get("mainsnak") or {}).get("datavalue", {}).get("value")
                if isinstance(v, str) and re.fullmatch(r"[A-Z]{2}", v):
                    out[e["id"]] = v.lower()
                    break
    return out


_SEA3D = {}


def sea3d() -> dict:
    """{model id: {"lat", "lon", "depth", "name", "titles"}} for the models with a published own 3D model."""
    if not _SEA3D:
        man = _get_json(SEA3D_MANIFEST)
        cat = {x["q"]: x for x in (_get_json(SEA3D_CATALOG).get("items") or []) if isinstance(x, dict) and x.get("q")}
        for m in man.get("models") or []:
            c = cat.get(m.get("id"))
            if c and _num(c.get("lat")) and _num(c.get("lon")):
                _SEA3D[m["id"]] = {"lat": c["lat"], "lon": c["lon"], "depth": m.get("depth") or c.get("depth"),
                                   "name": m.get("name") or c.get("name") or m["id"],
                                   "titles": {l: t for l, t in (c.get("titles") or {}).items() if l in LANGS}}
    return _SEA3D


def resolve(data: dict, rep: Report) -> list[dict] | None:
    """Every stop with its position and its Wikipedia titles in the 10 languages. Adds errors/notes to rep."""
    game, stops = data["game"], data["stops"]
    out = []
    try:
        if game == "flight":
            # Stops given by their Wikipedia article (as Offlined exports them): find the Wikidata id.
            # The stop in `data` is rewritten with its qid, so the bot commits it that way.
            by_title = [(s["lang"], clean_text(s["title"])) for s in stops if "qid" not in s]
            if by_title:
                found = titles_to_qids(by_title)
                for i, s in enumerate(stops, 1):
                    if "qid" in s:
                        continue
                    q = found.get((s["lang"], clean_text(s["title"])))
                    if not q:
                        rep.err(f"stop {i}: there is no article «{s['title']}» in the {LANG_NAMES[s['lang']]} Wikipedia "
                                "(or it has no Wikidata item).")
                        continue
                    s["qid"] = q
                    s.pop("title", None)
                    s.pop("lang", None)
                if not rep.ok:
                    return None
                dup = [q for q in {s["qid"] for s in stops} if sum(1 for s in stops if s["qid"] == q) > 1]
                if dup:
                    rep.err(f"Some stops are the same place: {', '.join(dup)}.")
                    return None
            wd = wikidata([s["qid"] for s in stops])
            for i, s in enumerate(stops, 1):
                w = wd.get(s["qid"]) or {"missing": True}
                if w["missing"]:
                    rep.err(f"stop {i}: {s['qid']} does not exist in Wikidata.")
                    continue
                if w["redirect"]:
                    rep.err(f"stop {i}: {s['qid']} was merged into {w['redirect']}: use {w['redirect']}.")
                if not w["titles"]:
                    rep.err(f"stop {i}: {s['qid']} has no article in any of the 10 Wikipedias of Offlined.")
                if w["coord"]:
                    d = km(w["coord"], (s["lat"], s["lon"]))
                    if d > 25:
                        rep.err(f"stop {i}: the position is {d:.0f} km from the one in Wikidata ({w['coord'][0]:.4f}, {w['coord'][1]:.4f}).")
                    elif d > 2:
                        rep.warn(f"stop {i}: the position is {d:.1f} km from the one in Wikidata (fine for big places).")
                else:
                    rep.warn(f"stop {i}: {s['qid']} has no coordinates in Wikidata; the reviewer will check the position by hand.")
                out.append({"qid": s["qid"], "lat": round(s["lat"], 6), "lon": round(s["lon"], 6),
                            "type": s.get("type") or "landmark", "titles": w["titles"], "_country": w.get("country")}
                           | ({"note": {l: clean_text(s["note"][l]) for l in LANGS}} if s.get("note") else {}))
        else:
            models = sea3d()
            pts = []
            for i, s in enumerate(stops, 1):
                m = models.get(s["model"])
                if not m:
                    rep.err(f"stop {i}: «{s['model']}» has no published 3D model in Offlined Sea 3D Models "
                            "(only wrecks with their own model can be in a dive tour).")
                    continue
                pts.append((m["lat"], m["lon"]))
                out.append({"model": s["model"], "lat": m["lat"], "lon": m["lon"], "depth": m["depth"],
                            "name": m["name"], "titles": m["titles"]}
                           | ({"note": {l: clean_text(s["note"][l]) for l in LANGS}} if s.get("note") else {}))
            if len(pts) == len(stops):
                legs_check(pts, "sub", rep)
    except Exception as e:
        rep.err(f"Could not check against Wikidata / the 3D models ({e}). Try again later.")
        return None
    if not rep.ok:
        return None
    per = {l: sum(1 for s in out if l in s["titles"]) for l in LANGS}
    if game == "flight" and max(per.values()) < MIN_STOPS_PER_LANG:
        rep.err(f"No language has {MIN_STOPS_PER_LANG} stops with an article.")
    for l in LANGS:
        if game == "flight" and per[l] < MIN_STOPS_PER_LANG:
            rep.warn(f"{LANG_NAMES[l]}: only {per[l]} stop(s) with an article; the tour will not be offered in this language.")
        elif game == "flight" and per[l] < len(out):
            rep.warn(f"{LANG_NAMES[l]}: {len(out) - per[l]} stop(s) without an article; they are skipped in this language.")
    return out


def countries_of(resolved: list[dict]) -> list[str]:
    """ISO codes of the countries the tour goes through (Wikidata P17 of its stops), most stops first.
    Removes the internal «_country» key from the stops."""
    qs = [s.pop("_country", None) for s in resolved]
    if not any(qs):
        return []
    try:
        codes = country_codes(set(qs))
    except Exception:
        return []
    count: dict = {}
    for q in qs:
        if q in codes:
            count[codes[q]] = count.get(codes[q], 0) + 1
    return sorted(count, key=lambda c: -count[c])


def langs_of(resolved: list[dict], game: str) -> dict:
    if game == "sub":
        return {l: len(resolved) for l in LANGS}
    return {l: sum(1 for s in resolved if l in s["titles"]) for l in LANGS}


# ── 3. The web site (maintainers) ──────────────────────────────────────────

def file_sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cover_ok(p: Path) -> bool:
    b = p.read_bytes()
    if len(b) > 600 * 1024 or not b.startswith(b"\x89PNG\r\n\x1a\n") or b[12:16] != b"IHDR":
        return False
    w, h = int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    return 64 <= w <= 2048 and 64 <= h <= 2048


def site(repo: Path, out: Path) -> int:
    """Copies the web site and adds data/: index.json, tours/<id>.json, images/<id>.png."""
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(repo / "site", out)
    shutil.copytree(repo / "kit", out / "kit", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    ddir = out / "data"
    for sub in ("tours", "images"):
        (ddir / sub).mkdir(parents=True, exist_ok=True)
    retired = []
    rf = repo / "tours" / "retired.json"
    if rf.exists():
        retired = [x for x in json.loads(rf.read_text(encoding="utf-8")) if isinstance(x, dict) and x.get("id")]
    gone = {x["id"] for x in retired}
    items, bad = [], 0
    for folder in sorted((repo / "tours").glob("*.*/")):
        m = re.match(r"^([a-z0-9_]{1,39})\.([a-z0-9_]{2,40})$", folder.name)
        f = folder / "tour.json"
        if not m or not f.is_file():
            continue
        tid = "t." + folder.name
        if tid in gone:
            continue
        rep = Report()
        data = load(f, rep)
        stats = check(data, rep) if data else None
        if rep.ok and data.get("license") not in LICENSES:
            rep.err("«license» is missing (CC-BY-4.0 or CC0-1.0).")
        if rep.ok and data["slug"] != m.group(2):
            rep.err("«slug» is not the folder name.")
        resolved = resolve(data, rep) if rep.ok else None
        if not rep.ok or resolved is None:
            print(f"::error::{folder.name}: does not pass the checks, not published: {rep.errors[:3]}")
            bad += 1
            continue
        sub = json.loads((folder / "submission.json").read_text(encoding="utf-8")) if (folder / "submission.json").exists() else {}
        game = data["game"]
        i18n = {l: {"title": clean_text(data["i18n"][l]["title"]), "summary": clean_text(data["i18n"][l]["summary"])} for l in LANGS}
        start = data.get("start")
        if game == "flight" and not start:
            start = default_start(resolved)
        countries = countries_of(resolved) if game == "flight" else []
        tour = {"format": FORMAT, "id": tid, "game": game, "author": clean_text(data["author"]),
                "github": sub.get("github") or m.group(1), "license": LICENSES[data["license"]][0],
                "themes": data["themes"], "era": data.get("era"), "countries": countries,
                "i18n": i18n, "start": start, "stops": resolved}
        dst = ddir / "tours" / f"{tid}.json"
        dst.write_text(json.dumps(tour, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        entry = {"id": tid, "game": game, "author": tour["author"], "github": tour["github"], "i18n": i18n,
                 "themes": tour["themes"], "era": tour["era"], "countries": countries,
                 "stops": len(resolved), "langs": langs_of(resolved, game), "km": stats["km"], "minutes": stats["minutes"],
                 "center": [round(sum(s["lat"] for s in resolved) / len(resolved), 4), round(sum(s["lon"] for s in resolved) / len(resolved), 4)],
                 "date": sub.get("date") or "", "issue": sub.get("issue"), "license": tour["license"],
                 "licenseUrl": LICENSES[data["license"]][1],
                 "file": {"path": f"data/tours/{tid}.json", "size": dst.stat().st_size, "sha256": file_sha(dst)}}
        if game == "sub":
            entry["models"] = [s["model"] for s in resolved]
        entry["version"] = entry["file"]["sha256"][:12]
        cov = folder / "cover.png"
        if cov.is_file() and cover_ok(cov):
            dc = ddir / "images" / f"{tid}.png"
            shutil.copy2(cov, dc)
            entry["cover"] = {"path": f"data/images/{tid}.png", "size": dc.stat().st_size, "sha256": file_sha(dc)}
        items.append(entry)
    items.sort(key=lambda x: (x["game"], x["i18n"]["en"]["title"].casefold()))
    index = {"format": 1, "about": {"name": "Offlined Tours — guided tours",
                                    "repository": "https://github.com/Aruvaro-Chulvi/OfflinedTours",
                                    "license": "Each tour has its own licence (CC BY 4.0 or CC0 1.0): see «license». This index: CC0 1.0.",
                                    "note": "Tours made by the community and reviewed by the maintainer before publishing."},
             "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tours": items,
             "retired": [{"id": x["id"], "reason": str(x.get("reason") or "")[:300]} for x in retired]}
    (ddir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Site built in {out}: {len(items)} tours, {len(retired)} retired, {bad} skipped.")
    return 1 if bad else 0


def default_start(stops: list[dict]) -> dict:
    """6 km before the first stop, coming from the opposite side of the second one, heading to the first."""
    (a, b), (c, d) = (stops[0]["lat"], stops[0]["lon"]), (stops[1]["lat"], stops[1]["lon"])
    k = math.cos(math.radians(a))
    vx, vy = (a - c), (b - d) * k
    n = math.hypot(vx, vy) or 1.0
    deg = 6.0 / 111.0
    lat, lon = a + vx / n * deg, b + (vy / n * deg) / max(0.2, k)
    heading = (math.degrees(math.atan2((b - lon) * k, a - lat)) + 360) % 360
    return {"lat": round(lat, 5), "lon": round(lon, 5), "alt": 500, "heading": round(heading)}


# ── Command line ───────────────────────────────────────────────────────────

def print_report(rep: Report, stats: dict | None) -> None:
    if stats and stats.get("game"):
        print(f"{GAMES[stats['game']]} · stops: {stats['stops']}" + (f" · {stats['km']} km" if stats["km"] else "")
              + f" · about {stats['minutes']} min")
    for w in rep.warnings:
        print("  note:", w)
    for e in rep.errors:
        print("  ERROR:", e)
    print("\nOK — the tour passes the checks." if rep.ok else f"\n{len(rep.errors)} error(s): fix them and check again.")


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in argv if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in argv if a.startswith("--"))
    if not args or args[0] not in ("check", "site"):
        print(__doc__)
        return 2
    if args[0] == "site":
        repo = Path(opts.get("repo") or Path(__file__).resolve().parents[1])
        return site(repo, Path(opts.get("out") or "_site").resolve())
    if len(args) < 2:
        print("Usage: python tours_check.py check FILE.json [--online]")
        return 2
    rep = Report()
    data = load(args[1], rep)
    stats = check(data, rep) if data else None
    if stats and rep.ok and "online" in opts:
        print("Checking the stops…")
        resolve(data, rep)
    print_report(rep, stats)
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
