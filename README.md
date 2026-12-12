# Offlined Guided Tours

**English** · [Español](README.es.md)

Guided tours for **Wiki Flight** (a route of rings over real places, with the Wikipedia article of each one), made by the [Offlined](https://www.offlined.org) community.

- 🌍 **See the tours:** https://aruvaro-chulvi.github.io/OfflinedTours/
- ✈️ **Play them:** in Offlined, Wiki Flight → «Guided Tours» → «Community».
- 🧭 **Make one:** in Offlined (Guided Tours → My tours → Export to share, then you upload it here), or by hand / with an AI assistant: [CONTRIBUTING.md](CONTRIBUTING.md).

> **Sending a tour does not publish it.** Every tour is checked by a bot and then **reviewed by hand** by the maintainer. It may take a while, you may be asked for changes, and it may not be accepted. Only approved tours appear in Offlined.

## How it works

1. You make a tour file ([format](kit/FORMAT.md)) and check it with the [web checker](https://aruvaro-chulvi.github.io/OfflinedTours/kit/check.html).
2. You send it with the **«New guided tour»** issue form.
3. A bot checks it (also every stop against Wikidata), replies in the issue and, if it passes, opens a pull request.
4. The maintainer reviews it. **Merging the pull request = approving it.**
5. The website and Offlined's «Community» tab update by themselves.

## Repository

| Folder | What is in it |
|---|---|
| `tours/<user>.<slug>/` | One folder per approved or proposed tour: `tour.json`, optional `cover.png`, `submission.json` (written by the bot). |
| `tours/retired.json` | Tours withdrawn after publishing (Offlined stops offering them). |
| `kit/` | `tours_check.py` (checker, standard library only), web checker, [FORMAT.md](kit/FORMAT.md), [PROMPT.md](kit/PROMPT.md). |
| `site/` | The website (gallery + map). |
| `.github/` | Issue forms, the bot, the checks and the publishing workflow. |

## Licences

- **Each tour** has the licence its author chose: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) or [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Both allow any use, also commercial.
- **Code** (kit, site, scripts): [MIT](LICENSE).
- **The published index** (`data/index.json`): CC0 1.0.
- Article titles come from Wikidata (CC0). Map tiles on the website © OpenStreetMap contributors.

Part of [Offlined](https://www.offlined.org) by Álvaro C. Chulvi.

## Part of the Offlined ecosystem

Offlined is a desktop app fed by several open repositories; the [ecosystem page](https://www.offlined.org/en/ecosystem/) shows how they fit together.

- [Offlined](https://github.com/Aruvaro-Chulvi/OFFLINED) — the desktop app itself (README and issues).
- [Offlined Addons](https://github.com/Aruvaro-Chulvi/OfflinedAddons) — add-ons and their SDK, for the app's **Addons** menu.
- [Offlined Guided Tours](https://github.com/Aruvaro-Chulvi/OfflinedTours) (this repository) — guided tours for **Wiki Flight**.
- [Offlined Landmarks 3D](https://github.com/Aruvaro-Chulvi/OfflinedLandmarks3D) — 3D landmarks for **Wiki Flight**.
- [Offlined Sea 3D Models](https://github.com/Aruvaro-Chulvi/OfflinedSea3DModels) — 3D shipwrecks and reefs for **Wiki Submarine**.
- [Offlined Sea Charts](https://github.com/Aruvaro-Chulvi/OfflinedSeaCharts) — OpenStreetMap lighthouses, buoys and beacons for **Seas and Oceans**.
- [Offlined Seafloor](https://github.com/Aruvaro-Chulvi/OfflinedSeafloor) — GEBCO seafloor relief for **Seas and Oceans**.
- [WikiClassroom](https://github.com/Aruvaro-Chulvi/OfflinedWikiClassroom) — interactive school courses for **WikiClassroom** (*WikiAula* in the Spanish app).
- [WikiTrees](https://github.com/Aruvaro-Chulvi/OfflinedWikiTrees) — Wikipedia topic trees for **WikiTrees** (*WikiÁrboles* in the Spanish app).
- [offlined.org](https://www.offlined.org/) — the website: downloads, guides and news.
