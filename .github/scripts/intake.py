"""Offlined Tours — tours sent with the «New guided tour» issue form.

Run by .github/workflows/intake.yml when such an issue is opened or edited. It reads the
issue (from environment variables, never from the command line), downloads the attached
tour (and cover), checks it with kit/tours_check.py (also every stop against Wikidata and
the published 3D models), writes a report and, if everything is right, puts the tour in
tours/<user>.<slug>/ so the workflow can open a pull request with it.

    python .github/scripts/intake.py --out=work

Environment: ISSUE_BODY, ISSUE_NUMBER, ISSUE_USER, ISSUE_CREATED.
Writes work/report.md (the comment for the issue) and work/result.json.
Nothing in the issue is ever executed: the tour is JSON and the cover is checked as PNG.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "kit"))
import tours_check as tc  # noqa: E402

MARK = "<!-- offlined-tours-bot -->"
FORM_LICENSES = {"cc by 4.0": "CC-BY-4.0", "cc0 1.0": "CC0-1.0"}
ATTACH_RX = re.compile(r"https://github\.com/(?:user-attachments/(?:files|assets)/[\w./%-]+|[\w.-]+/[\w.-]+/files/\d+/[\w.%-]+)")
UA = {"User-Agent": "OfflinedTours-intake"}
REVIEW_NOTE = ("**Passing the checks does not mean the tour is approved.** It now waits for the maintainer's review: "
               "it may take a while, you may be asked for changes here, and it may not be accepted. It only appears in "
               "Offlined if the pull request is merged.\n\n"
               "**Pasar las comprobaciones no significa que el tour esté aprobado.** Ahora queda pendiente de la revisión "
               "del responsable: puede tardar, te pueden pedir cambios aquí y puede no aceptarse. Solo aparece en Offlined "
               "si se acepta el pull request.\n")


def sections(body: str) -> dict:
    out, cur = {}, None
    for line in body.replace("\r\n", "\n").split("\n"):
        if line.startswith("### "):
            cur = line[4:].strip()
            out[cur] = ""
        elif cur is not None:
            out[cur] += line + "\n"
    return {k: v.strip() for k, v in out.items()}


def find(sec: dict, start: str) -> str:
    return next((v for k, v in sec.items() if k.lower().startswith(start)), "")


def fetch(url: str, limit: int) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("too_big")
    return data


def main() -> int:
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    out = Path(opts.get("out") or "work")
    out.mkdir(parents=True, exist_ok=True)
    body = os.environ.get("ISSUE_BODY", "")
    issue = int(os.environ.get("ISSUE_NUMBER") or 0)
    user = os.environ.get("ISSUE_USER", "")
    login = user.lower().replace("-", "_")
    created = (os.environ.get("ISSUE_CREATED") or "")[:10]
    sec = sections(body)
    rep = tc.Report()
    result = {"ok": False, "folder": "", "id": "", "title": "", "slug": ""}
    stats = None

    if not tc.LOGIN_RX.match(login):
        rep.err("Unexpected GitHub user name.")
    if len(re.findall(r"^- \[[xX]\] ", find(sec, "confirmation"), re.M)) < 3:
        rep.err("Tick the three boxes of «Confirmation». · Marca las tres casillas de «Confirmación».")
    lic_text = find(sec, "licence").lower()
    license_id = next((v for k, v in FORM_LICENSES.items() if lic_text.startswith(k)), "")
    if not license_id:
        rep.err("Choose a licence: CC BY 4.0 or CC0 1.0. · Elige una licencia: CC BY 4.0 o CC0 1.0.")
    files = [u for u in ATTACH_RX.findall(find(sec, "tour file")) if not u.lower().endswith((".png", ".jpg", ".jpeg", ".gif"))]
    data = None
    if len(files) != 1:
        rep.err("Attach exactly one .json file in «Tour file». · Adjunta exactamente un archivo .json en «Archivo del tour».")
    else:
        try:
            data = tc.load(fetch(files[0], tc.MAX_FILE_BYTES), rep)
        except ValueError:
            rep.err(f"The file is larger than {tc.MAX_FILE_BYTES // 1024} KB.")
        except Exception as e:
            rep.err(f"Could not download the attached file ({e}).")
    if data:
        stats = tc.check(data, rep)
        if rep.ok:
            print("Checking the stops…", flush=True)
            tc.resolve(data, rep)

    cover = None
    curls = ATTACH_RX.findall(find(sec, "cover image"))
    if len(curls) > 1:
        rep.err("Attach at most one cover image. · Adjunta como mucho una portada.")
    elif curls:
        try:
            cover = fetch(curls[0], 600 * 1024)
        except ValueError:
            rep.err("The cover is larger than 600 KB. · La portada pasa de 600 KB.")
        except Exception as e:
            rep.err(f"Could not download the cover ({e}).")
        if cover is not None:
            tmp = out / "cover.png"
            tmp.write_bytes(cover)
            if not tc.cover_ok(tmp):
                rep.err("The cover must be a PNG of 64–2048 px per side, up to 600 KB. · La portada debe ser un PNG de 64–2048 px por lado, hasta 600 KB.")
                cover = None

    if data and isinstance(data.get("slug"), str) and tc.SLUG_RX.match(data["slug"]):
        slug = data["slug"]
        result.update(slug=slug, folder=f"{login}.{slug}", id=f"t.{login}.{slug}")
        try:
            result["title"] = tc.clean_text(data["i18n"]["en"]["title"])
        except Exception:
            pass

    if rep.ok and data:
        data["license"] = license_id   # the one chosen in the form wins
        folder = ROOT / "tours" / result["folder"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "tour.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        if cover is not None:
            (folder / "cover.png").write_bytes(cover)
        elif (folder / "cover.png").exists() and not curls:
            (folder / "cover.png").unlink()
        sub = {"github": user, "issue": issue, "date": created, "license": license_id,
               "note": "Sent with the «New guided tour» form; the author chose the licence and ticked the confirmation boxes."}
        (folder / "submission.json").write_text(json.dumps(sub, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        result["ok"] = True

    L = [MARK]
    if result["ok"]:
        L.append("## ✅ Your tour passes the automatic checks · Tu tour pasa las comprobaciones automáticas\n")
        L.append(REVIEW_NOTE)
        L.append("A pull request with it has been opened for the review. Thank you!\n\nSe ha abierto un pull request con él para la revisión. ¡Gracias!\n")
    else:
        L.append("## ❌ Your tour needs some changes · Tu tour necesita algunos cambios\n")
        L.append("Fix the file, then **edit this issue** and replace the attachment: it is checked again.\n\n"
                 "Corrige el archivo y después **edita este issue** cambiando el adjunto: se vuelve a comprobar.\n")
    if result["id"]:
        L.append(f"- **Id:** `{result['id']}`" + (f" — {result['title']}" if result["title"] else ""))
    if stats and stats.get("game"):
        L.append(f"- **Game · Juego:** {tc.GAMES[stats['game']]} · **stops · paradas:** {stats['stops']}"
                 + (f" · {stats['km']} km" if stats["km"] else "") + f" · ~{stats['minutes']} min")
    if license_id:
        L.append(f"- **Licence · Licencia:** {tc.LICENSES[license_id][0]}")
    L.append(f"- **Cover · Portada:** {'yes · sí' if cover is not None else 'no'}\n")
    if rep.errors:
        L.append(f"### Errors · Errores ({len(rep.errors)})\n")
        L += [f"- {e}" for e in rep.errors[:150]]
        L.append("")
    if rep.warnings:
        L.append(f"<details><summary>Notes · Notas ({len(rep.warnings)})</summary>\n")
        L += [f"- {w}" for w in rep.warnings[:150]]
        L.append("\n</details>\n")
    L.append("<sub>[Format](https://github.com/Aruvaro-Chulvi/OfflinedTours/blob/main/kit/FORMAT.md) · "
             "[Web checker · Comprobador web](https://aruvaro-chulvi.github.io/OfflinedTours/kit/check.html)</sub>")
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (out / "result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"::error::{e}")
        raise
