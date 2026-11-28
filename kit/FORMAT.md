# Tour format (`offlined-tour/1`)

A tour is one UTF-8 JSON file (up to 256 KB). Offlined creates it for you without internet («Guided Tours → My tours → Export to share»: it is saved in your `Exports\Community` folder), and you upload it yourself from your computer with the «New guided tour» form. You can also write it by hand or with an AI assistant ([PROMPT.md](PROMPT.md)).

```json
{
  "format": "offlined-tour/1",
  "slug": "loire_castles",
  "game": "flight",
  "author": "Your name",
  "license": "CC-BY-4.0",
  "themes": ["history", "art"],
  "era": "early_modern",
  "i18n": {
    "en": { "title": "Castles of the Loire Valley", "summary": "Seven Renaissance châteaux…" },
    "es": { "title": "Castillos del Loira", "summary": "Siete castillos renacentistas…" }
  },
  "start": { "lat": 47.65, "lon": 1.58, "alt": 500, "heading": 230 },
  "stops": [
    { "qid": "Q205367", "lat": 47.61611, "lon": 1.51722, "type": "landmark",
      "note": { "en": "Look for the double-helix staircase…", "es": "Busca la escalera de doble hélice…" } }
  ]
}
```

| Key | Required | What it is |
|---|---|---|
| `format` | yes | Always `"offlined-tour/1"`. |
| `slug` | yes | 2–40 characters: `a–z`, `0–9`, `_`. The id of the tour is `t.<github-user>.<slug>`. |
| `game` | yes | `"flight"` (Wiki Flight) or `"sub"` (Wiki Submarine). |
| `author` | yes | The name we credit (up to 60 characters). |
| `license` | no | `CC-BY-4.0` or `CC0-1.0`. Chosen in the form; the form wins. |
| `themes` | yes | 1 or 2 of: `history`, `art` (art and architecture), `nature` (nature and landscape), `science` (science and engineering), `religion` (religion and pilgrimage), `coast` (coast and sea), `cities`, `culture` (literature, film and legends). Used to filter tours in Offlined and on the website ([names in the 10 languages](themes.json)). |
| `era` | no | The period the tour is about: `prehistory`, `ancient`, `medieval`, `early_modern` (1500–1800), `c19`, `c20` (20th–21st centuries). |
| `i18n` | yes | `title` (3–80) and `summary` (10–300) in **all 10 languages**: `en es fr pt it de ru zh hi ar`. |
| `start` | no | Flight only: where the plane appears (`lat`, `lon`, optional `alt` 50–6000 m and `heading` 0–359). Up to 30 km from the first stop. Without it, the plane starts 6 km before the first stop. |
| `stops` | yes | 3–25 stops, in the order they are visited. |

Texts are plain text: no links, no `< > { } [ ] |`.

## Stops in Wiki Flight (`"game": "flight"`)

| Key | Required | What it is |
|---|---|---|
| `qid` | yes, or `title` + `lang` | The Wikidata id of the place (`Q…`). It must have an article in at least one of the 10 Wikipedias. The bot finds the article titles in every language by itself. |
| `title`, `lang` | instead of `qid` | The exact title of the place's Wikipedia article and the language of that Wikipedia (`es`, `en`…). This is how Offlined exports it (it never goes online); the bot finds the Wikidata id when you send the tour and writes it in. |
| `lat`, `lon` | yes | Where the ring goes (decimal degrees). Less than 25 km from the coordinates in Wikidata (a note above 2 km). |
| `type` | no | The colour of the ring: `landmark` (default), `city`, `mountain`, `river`, `waterbody`, `isle`, `edu`, `railwaystation`, `forest`, `glacier`, `event`. |
| `note` | no | One sentence from the guide (up to 220 characters), shown when the ring is crossed. If there is a note, it goes in the 10 languages. |

- Up to **80 km between two stops in a row** (a note above 40 km) and up to 600 km in total.
- A stop without an article in a language is skipped in that language. With fewer than 3 stops in a language, the tour is not offered in it.

## Stops in Wiki Submarine (`"game": "sub"`)

| Key | Required | What it is |
|---|---|---|
| `model` | yes | The id of a wreck or site **with its own 3D model published** in [Offlined Sea 3D Models](https://github.com/Aruvaro-Chulvi/OfflinedSea3DModels) (`Q…` or `L…`). The position and depth come from there. |
| `note` | no | As in flight: one sentence in the 10 languages. |

Each stop is a dive; between two stops the player surfaces and dives again at the next wreck. Up to 400 km between two stops in a row.

## The 10 languages

Every text goes in the 10 languages. Write it in yours and let an AI assistant translate the rest (Offlined does it for you with its local model when you export the tour). Review the translations you can read.

The bot also adds the countries of the tour (from Wikidata), for the filters.

## Checking

```
python kit/tours_check.py check my_tour.json --online
```

or the [web checker](https://aruvaro-chulvi.github.io/OfflinedTours/kit/check.html). **Passing the checks does not mean the tour is approved**: the maintainer reviews every tour by hand.
