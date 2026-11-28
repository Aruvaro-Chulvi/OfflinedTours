# Make a tour with an AI assistant · Haz un tour con un asistente de IA

The easiest way is inside Offlined (Wiki Flight → Guided Tours → My tours → Export to share). If you prefer an AI assistant (Claude, ChatGPT…), copy this prompt, fill in the first two lines and paste it.

La forma más fácil es dentro de Offlined (Wiki Flight → Tours Guiados → Mis tours → Exportar para compartir). Si prefieres un asistente de IA (Claude, ChatGPT…), copia este texto, rellena las dos primeras líneas y pégalo.

---

```
Topic of the tour: <e.g. "lighthouses of the Galician coast">
Game: <flight (Wiki Flight) | sub (Wiki Submarine)>

Make a guided tour for Offlined in the JSON format "offlined-tour/1" described at
https://github.com/Aruvaro-Chulvi/OfflinedTours/blob/main/kit/FORMAT.md

Rules:
- 3 to 25 stops, in a sensible visiting order. For flight: at most 80 km between two stops
  in a row and 600 km in total. For sub: only wrecks with their own 3D model, listed at
  https://aruvaro-chulvi.github.io/OfflinedSea3DModels/models/index.json
- For flight, each stop has the real Wikidata id ("qid") of the place and its coordinates
  (lat, lon) in decimal degrees. Use only Wikidata ids you are sure of; never invent one.
- "slug": a short id in lowercase a-z, 0-9 and _.
- "i18n": title (3-80 characters) and summary (10-300) in all 10 languages:
  en, es, fr, pt, it, de, ru, zh, hi, ar.
- Optional "note" on a few stops: one sentence (max 220 characters) with a true, interesting
  fact, in the 10 languages. Plain text, no links.
- "themes": 1 or 2 of history, art, nature, science, religion, coast, cities, culture;
  optional "era": prehistory, ancient, medieval, early_modern, c19 or c20.
- Everything suitable for children.
Give me only the JSON file.
```

---

Then check it with the [web checker](https://aruvaro-chulvi.github.io/OfflinedTours/kit/check.html) (AI assistants make mistakes with Wikidata ids: the checker finds them) and send it with the «New guided tour» form.

Después compruébalo con el [comprobador web](https://aruvaro-chulvi.github.io/OfflinedTours/kit/check.html) (los asistentes de IA se equivocan con los ids de Wikidata: el comprobador los encuentra) y envíalo con el formulario «Nuevo tour guiado».
