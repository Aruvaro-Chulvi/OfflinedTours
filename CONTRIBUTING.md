# Send a guided tour

**English** · [Español](CONTRIBUTING.es.md)

> **Important: sending a tour does not publish it.** A bot checks it and then the maintainer **reviews it by hand**. Reviews can take days, you may be asked for changes, and a tour may not be accepted (for example if it repeats one that exists, if the texts are not right, or if it does not fit Offlined). Only approved tours appear in Offlined and on the website.

## 1. Make the tour

**In Offlined (easiest):**
- *Wiki Flight:* «Guided Tours» → «My tours» → «New tour». Pick the stops on the map, write the title, the summary and, if you want, a note for some stops, in your language. Fly it to try it.
- *Wiki Submarine:* in Mares y Océanos, «Guided Tours» → «My tours» → «New tour», and add wrecks that have their own 3D model.
- Then «Export to share»: Offlined translates your texts to the other 9 languages with its local AI model, lets you review them and saves the `.json` file in your `Exports\Community` folder. All offline: Offlined never connects to GitHub nor sends anything. If you want to share it, you upload it yourself from your computer with the form (step 3).

**By hand or with an AI assistant:** follow [kit/FORMAT.md](kit/FORMAT.md) or use [kit/PROMPT.md](kit/PROMPT.md).

## 2. Check it

Open the [web checker](https://aruvaro-chulvi.github.io/OfflinedTours/kit/check.html) and load your file (it never leaves your browser), or run `python kit/tours_check.py check my_tour.json --online`.

## 3. Send it

Open a [**New guided tour**](https://github.com/Aruvaro-Chulvi/OfflinedTours/issues/new?template=new-tour.yml) issue, drag your `.json` file into it, add a cover if you have one, choose the licence and tick the boxes. You need a (free) GitHub account.

The bot replies in a minute or two:
- ❌ **Needs changes:** fix the file and **edit the issue** with the new attachment; it is checked again.
- ✅ **Passes the automatic checks:** a pull request is opened and the issue gets the label «pending review». **This is not an approval yet.**

## 4. The review

The maintainer looks at the route, the stops, the texts in the languages they can read and the notes, and may fly or dive the tour in Offlined. They may ask for changes in the issue. **When the pull request is merged, the tour is approved** and appears in Offlined within minutes.

## What makes a good tour

- A clear theme («Castles of the Loire», «Lighthouses of the Costa da Morte», «Wrecks of Truk Lagoon»).
- Stops that are worth it and close enough to keep the flight short and fun (5–12 stops is a good size).
- Notes that tell something true and surprising, in one sentence.
- Texts suitable for everyone, also children. No advertising, no links, no politics.

## Rules

- One tour per issue or pull request, only inside `tours/<your-github-user>.<slug>/`.
- Texts in the 10 languages (AI translation is fine; review what you can).
- You must be able to publish the texts and the cover under CC BY 4.0 or CC0 1.0.
- Tours cannot be changed by others: to improve a published tour, open a «Problem with a tour» issue, or send a new version of your own tour (same folder).

## Licence

You choose it in the form: **CC BY 4.0** (we credit you by name) or **CC0 1.0** (public domain). Both let Offlined and anyone else use, share and adapt the tour, also commercially.
