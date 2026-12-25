# deuKeilDelitzsch

Keil & Delitzsch, *Biblischer Commentar über das Alte Testament*, all 15
volumes (Genesis–Maleachi), built by OCR from the sermon-online.com scans.

Source project: `~/tmp/Projekte/KeilDelitzsch/` — see its `METHOD.md` for how
the text was produced, `UNVERIFIED.md` for how to re-parse the Hebrew/Greek
with a better OCR model, and `METRICS.md` for per-stage numbers.

## Build notes

* **Versification is Luther**, and it matters: `annotateRef` values are
  validated against the Luther canon, and the German system differs from it in
  258 chapters. `buildAll.sh` now reads the system from this `.conf` rather
  than assuming.
* The OSIS is ~33 MB. The build script's former `timeout 10` on `osis2mod`
  truncated it silently; that timeout has been removed.
* No image assets. Hebrew and Greek words are text; the ones that could not be
  confirmed carry `type="x-ocr-unverified"` and the `About` field states the
  measured proportion.

## Quality

38 of 39 books reach ≥90% verse coverage (median 100%). No out-of-range,
reversed, overlapping or duplicate references. Reading quality for the foreign
words is declared in the `.conf`; treat anything marked `x-ocr-unverified` as
indicative of the printed word, not as a reading.
