# deuLange — Johann Peter Lange (Hrsg.), *Theologisch-homiletisches Bibelwerk*

Velhagen und Klasing, Bielefeld, 19th century. Built by OCR from nine
archive.org scans (Google/University of Wisconsin and Bayerische
Staatsbibliothek). Source project and full method documentation in
`~/tmp/Projekte/Lange` (`METHOD.md`, `METRICS.md`, `CHECKLIST.md`) — this is
the **first Fraktur (blackletter) corpus** in this collection, so layout,
recognition-model choice and text repair all differ from the other OCR-based
modules here.

## Contents

**Complete New Testament, all 27 books**, 728 sections, verified via 52 probe
verses (each book's first and last verse) — every one returns text.

Several archive.org items bundle more than their catalogued title suggests
(Romans+1‑2 Corinthians+Galatians in one scan; Hebrews through Revelation in
another) and were identified and split by hand; see `METHOD.md` for the full
per-item breakdown.

## Known gaps

- **2 Corinthians 12:19–13:13**: the printed pericope heading spans a chapter
  boundary, which this pipeline's reference parser cannot represent. The
  commentary text is present but filed under the prior section; `2Cor 13:5`
  and neighbouring verses return empty via direct verse lookup.
- **2 John and 3 John** each start their single section a few verses late
  (2 John at v.13 of 13, 3 John at v.3 of 15) for a related reason (a
  one-chapter book's head prints no chapter digit). Content is present.
- Held-out chapter-anchoring accuracy is 74–91% depending on volume (scan
  quality varies up to 2x in DPI across the nine source items); a handful of
  sections may be misfiled by one chapter.

## Greek apparatus and how to help proofread it

Every Greek-script word the pipeline detected is marked `<foreign
xml:lang="grc">`. Two confidence levels, same convention as `deuKeilDelitzsch`
and `deuZahnKNT`:

- **No `type` attribute** — confirmed either by a second, independently
  fine-tuned OCR engine (kraken) agreeing with the primary Fraktur-model
  reading, or against the scripture text the passage itself quotes. 14–35%
  of Greek candidates, band-dependent (Matthew lowest, Ephesians–Colossians–
  Philippians highest).
- **`type="x-ocr-unverified"`** — genuinely Greek script, but neither engine
  could confirm the specific reading. **This is where proofreading help is
  useful**: search the XML for `x-ocr-unverified` to find every word that
  needs a human check, rather than reading the whole commentary looking for
  Greek-shaped noise. An independent hand-transcribed sample measured this
  tier at roughly 25% precision — most of these readings are wrong, but the
  text itself (not an image) is what's there to correct, since this module
  ships no page images.

No image assets — a deliberate scope decision for this module (unlike
`deuZahnKNT`, whose unconfirmed Greek falls back to page-crop `<figure>`
images instead).

## Licence

Public Domain (Lange 1802–1884 and collaborators).
