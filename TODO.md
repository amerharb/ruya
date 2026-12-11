# TODO — Ruya

What is still to be added, the first the most wanted.

1. **Feedback** — a way, from inside Ruya, to tell the developer of an
   error or leave a comment: a wrong name, a wrong harakat or furigana, a
   region on the wrong thing, a recording that says it badly, a thing or a
   scene wished for. As the sawt apps do with 💬, whose sheet is their only
   contact, so no address is printed. It would post to sada's
   `POST /v1/feedback`, `{ app, kind, info }`, `kind` being `bug`, `add` or
   `other`; `info`, a JSON object of Ruya's own, carries the words typed
   and where the user was: the scene, the style, the language and the thing
   pointed at, so a report of a wrong name says which. sada takes feedback
   only from the apps and sites it lists: ruya.info is listed for its opens
   but not yet for feedback, so sada learns it first, in a version of its
   own. Sent only from ruya.info, or where `sada-url` points, as the opens
   are (`src/sada.rs`).
2. **The four new rooms said aloud** — 91 things, each said in its forms
   in all eight languages, 1,456 recordings with `tools/voice.py`, each
   heard before it is kept. 235 are made: the bathroom and the bedroom in
   Arabic and Spanish, `"voiced": ["ar", "es"]`; the kids' room and the
   classroom say `[]`.
   Each language's code goes in a scene's list once it is recorded, and
   the list goes once all are.
3. **The kids' room and the classroom painted** — realistic and Ghibli,
   from the prompts in `art/<scene>/realistic.prompt.md`, with
   `tools/paint.py`, their regions drawn over each; then `"beta": true`
   goes and they reach ruya.info.
