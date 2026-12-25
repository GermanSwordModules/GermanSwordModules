# deuZahnKNT — Theodor Zahn (Hrsg.), *Kommentar zum Neuen Testament*

A. Deichertsche Verlagsbuchhandlung, Leipzig 1903–1926. Built by OCR from the
sermon-online.com scans; source project and full method documentation in
`~/tmp/Projekte/Zahn` (`METHOD.md`, `METRICS.md`, `PORTING.md`).

## Contents

16 of the series' 17 volumes, **22 of 27 New Testament books**:

- **Complete**: Matthew, Mark, Luke, Acts, Romans, 1–2 Corinthians, Galatians,
  Philemon, Philippians, 1 Thessalonians, 1 Timothy, Titus, Hebrews, 1 Peter,
  Jude, Revelation
- **Partial**: John 94.0%, Ephesians 86.5%, 2 Thessalonians 74.5% (from ch. 2),
  Colossians 45.3% (from ch. 3), 2 Peter 29.5% (from ch. 2)
- **Absent**: 2 Timothy (anchoring defect, not missing from the source)

Not in the source archive at all: **1–3 John**. Deliberately excluded:
**James** (Band XVI, ausgelegt von Fr. Hauck, †1966 — in copyright in Germany
until 2037). The remaining sixteen volumes are public domain.

## Structure

768 divs / 684 ranges, 5 252 footnotes. Verse anchors are validated against the
Luther versification and are **non-overlapping** — SWORD 1.9.0 makes the more
specific of two overlapping entries unreachable at every verse, so overlap is a
correctness requirement rather than tidiness.

Combined OSIS anomalies, all zero: `out_of_range`, `reversed`, `overlap`,
`duplicate`, `unparseable`.

## Greek and Hebrew

15 580 Greek spans are UTF-8 text. A span is written as text only when two
independent engines agree on it, or when the passage the page comments on
confirms it. Everything else keeps its original cropped image, so what is shown
as text is verified rather than plausible.

**The `<figure>` images are not in this repository.** There are 54 668 of them
(1.2 GB at full detail, 234 MB at the 50% scale the module ships). They live in
the source project at `~/tmp/Projekte/Zahn/combined/images/` and are copied in
by `kd_build_module.py`. Building from this repo alone produces a module whose
figure references resolve to nothing.

## Section granularity varies by volume

Acts, Luke, Matthew, John and Romans are finely divided; Colossians and
1–2 Peter/Jude are coarse — there a single section covers more text than the
printed commentary assigns it. This is a limitation of the module, not of Zahn.

## Licence

Public Domain (1903–1926). James excluded on copyright grounds; see above.
