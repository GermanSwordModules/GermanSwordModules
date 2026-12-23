#!/usr/bin/env python3
"""Generate swObsTn.xml (OSIS commentary) from the Swahili OBS translation notes.

Sources (both CC BY-SA 4.0, Door43 World Missions Community):
  https://git.door43.org/Door43-Catalog/sw_obs-tn  (tag v4.1)  -> notes
  https://git.door43.org/Door43-Catalog/sw_obs                  -> frame text

Usage:
  build_swObsTn.py <sw_obs-tn dir> <sw_obs dir> <verses.txt> <out.xml>

verses.txt is the list of all verses of the Luther versification, one per line
("Genesis 1:1"), as printed by diatheke over a commentary module that links
Gen.1.1-Rev.22.21. It is needed to expand chapter references into verse ranges
and to split overlapping stories into disjoint annotateRef ranges (overlapping
ranges make osis2mod hang, see buildAll.sh).
"""
import re
import sys
from html import escape
from pathlib import Path

# diatheke book name -> OSIS id (only canonical books are used here)
DIATHEKE = {
    "Genesis": "Gen", "Exodus": "Exod", "Leviticus": "Lev", "Numbers": "Num",
    "Deuteronomy": "Deut", "Joshua": "Josh", "Judges": "Judg", "Ruth": "Ruth",
    "I Samuel": "1Sam", "II Samuel": "2Sam", "I Kings": "1Kgs", "II Kings": "2Kgs",
    "I Chronicles": "1Chr", "II Chronicles": "2Chr", "Ezra": "Ezra",
    "Nehemiah": "Neh", "Esther": "Esth", "Job": "Job", "Psalms": "Ps",
    "Proverbs": "Prov", "Ecclesiastes": "Eccl", "Song of Solomon": "Song",
    "Isaiah": "Isa", "Jeremiah": "Jer", "Lamentations": "Lam", "Ezekiel": "Ezek",
    "Daniel": "Dan", "Hosea": "Hos", "Joel": "Joel", "Amos": "Amos",
    "Obadiah": "Obad", "Jonah": "Jonah", "Micah": "Mic", "Nahum": "Nah",
    "Habakkuk": "Hab", "Zephaniah": "Zeph", "Haggai": "Hag", "Zechariah": "Zech",
    "Malachi": "Mal", "Matthew": "Matt", "Mark": "Mark", "Luke": "Luke",
    "John": "John", "Acts": "Acts", "Romans": "Rom", "I Corinthians": "1Cor",
    "II Corinthians": "2Cor", "Galatians": "Gal", "Ephesians": "Eph",
    "Philippians": "Phil", "Colossians": "Col", "I Thessalonians": "1Thess",
    "II Thessalonians": "2Thess", "I Timothy": "1Tim", "II Timothy": "2Tim",
    "Titus": "Titus", "Philemon": "Phlm", "I Peter": "1Pet", "II Peter": "2Pet",
    "I John": "1John", "II John": "2John", "III John": "3John", "Hebrews": "Heb",
    "James": "Jas", "Jude": "Jude", "Revelation of John": "Rev",
}

SWAHILI = {
    "Gen": "Mwanzo", "Exod": "Kutoka", "Num": "Hesabu",
    "Deut": "Kumbukumbu la Torati", "Josh": "Yoshua", "Judg": "Waamuzi",
    "1Sam": "1 Samweli", "2Sam": "2 Samweli", "1Kgs": "1 Wafalme",
    "2Kgs": "2 Wafalme", "2Chr": "2 Mambo ya Nyakati", "Ezra": "Ezra",
    "Neh": "Nehemia", "Ps": "Zaburi", "Isa": "Isaya", "Jer": "Yeremia",
    "Dan": "Danieli", "Mic": "Mika", "Zech": "Zekaria", "Mal": "Malaki",
    "Matt": "Mathayo", "Mark": "Marko", "Luke": "Luka", "John": "Yohana",
    "Acts": "Matendo ya Mitume", "Rom": "Warumi", "2Cor": "2 Wakorintho",
    "Col": "Wakolosai", "1Thess": "1 Wathesalonike", "Heb": "Waebrania",
    "Jas": "Yakobo", "1John": "1 Yohana", "Rev": "Ufunuo",
}

# Bible references of the 50 stories, following the English OBS v4 references,
# converted to the Luther versification (Psalms with superscription verses,
# Mal 4:5 -> Mal 3:23, Isa 9:1-7 -> Isa 8:23-9:6, Mic 5:2 -> Mic 5:1).
# The Swahili OBS reference lines contain errors (e.g. story 14 "Waamuzi
# 16-17" for Exodus 16-17), so they are not used.
STORY_REFS = {
    1: "Gen.1-Gen.2",
    2: "Gen.3",
    3: "Gen.6-Gen.8",
    4: "Gen.11-Gen.15",
    5: "Gen.16-Gen.22",
    6: "Gen.24.1-Gen.25.26",
    7: "Gen.25.27-Gen.33.20",
    8: "Gen.37-Gen.50",
    9: "Exod.1-Exod.4",
    10: "Exod.5-Exod.10",
    11: "Exod.11.1-Exod.12.32",
    12: "Exod.12.33-Exod.15.21",
    13: "Exod.19-Exod.34",
    14: "Exod.16-Exod.17 Num.10-Num.14 Num.20 Num.27 Deut.34",
    15: "Josh.1-Josh.24",
    16: "Judg.1-Judg.3 Judg.6-Judg.8",
    17: "1Sam.10 1Sam.15-1Sam.19 1Sam.24 1Sam.31 2Sam.5 2Sam.7 2Sam.11-2Sam.12",
    18: "1Kgs.1-1Kgs.6 1Kgs.11-1Kgs.12",
    19: "1Kgs.16-1Kgs.18 2Kgs.5 Jer.38",
    20: "2Kgs.17 2Kgs.24-2Kgs.25 2Chr.36 Ezra.1-Ezra.10 Neh.1-Neh.13",
    21: "Gen.3.15 Gen.12.1-Gen.12.3 Deut.18.15 2Sam.7 Jer.31 Isa.59.16 Dan.7 "
        "Mal.3.23 Isa.7.14 Mic.5.1 Isa.8.23-Isa.9.6 Isa.35.3-Isa.35.5 Isa.61 "
        "Isa.53 Ps.22.19 Ps.35.19 Ps.69.5 Ps.41.10 Zech.11.12-Zech.11.13 "
        "Isa.50.6 Ps.16.10-Ps.16.11",
    22: "Luke.1",
    23: "Matt.1 Luke.2",
    24: "Matt.3 Mark.1.9-Mark.1.11 Luke.3.1-Luke.3.23",
    25: "Matt.4.1-Matt.4.11 Mark.1.12-Mark.1.13 Luke.4.1-Luke.4.13",
    26: "Matt.4.12-Matt.4.25 Mark.1.14-Mark.1.15 Mark.1.35-Mark.1.39 "
        "Mark.3.13-Mark.3.21 Luke.4.14-Luke.4.30 Luke.4.38-Luke.4.44",
    27: "Luke.10.25-Luke.10.37",
    28: "Matt.19.16-Matt.19.30 Mark.10.17-Mark.10.31 Luke.18.18-Luke.18.30",
    29: "Matt.18.21-Matt.18.35",
    30: "Matt.14.13-Matt.14.21 Mark.6.31-Mark.6.44 Luke.9.10-Luke.9.17 John.6.5-John.6.15",
    31: "Matt.14.22-Matt.14.33 Mark.6.45-Mark.6.52 John.6.16-John.6.21",
    32: "Matt.8.28-Matt.8.34 Matt.9.20-Matt.9.22 Mark.5.1-Mark.5.20 "
        "Mark.5.24-Mark.5.34 Luke.8.26-Luke.8.39 Luke.8.42-Luke.8.48",
    33: "Matt.13.1-Matt.13.8 Matt.13.18-Matt.13.23 Mark.4.1-Mark.4.8 "
        "Mark.4.13-Mark.4.20 Luke.8.4-Luke.8.15",
    34: "Matt.13.31-Matt.13.33 Matt.13.44-Matt.13.46 Mark.4.30-Mark.4.32 "
        "Luke.13.18-Luke.13.21 Luke.18.9-Luke.18.14",
    35: "Luke.15.11-Luke.15.32",
    36: "Matt.17.1-Matt.17.9 Mark.9.2-Mark.9.8 Luke.9.28-Luke.9.36",
    37: "John.11.1-John.11.46",
    38: "Matt.26.14-Matt.26.56 Mark.14.10-Mark.14.50 Luke.22.1-Luke.22.53 "
        "John.12.6 John.18.1-John.18.11",
    39: "Matt.26.57-Matt.27.26 Mark.14.53-Mark.15.15 Luke.22.54-Luke.23.25 "
        "John.18.12-John.19.16",
    40: "Matt.27.27-Matt.27.61 Mark.15.16-Mark.15.47 Luke.23.26-Luke.23.56 "
        "John.19.17-John.19.42",
    41: "Matt.27.62-Matt.28.15 Mark.16.1-Mark.16.11 Luke.24.1-Luke.24.12 "
        "John.20.1-John.20.18",
    42: "Matt.28.16-Matt.28.20 Mark.16.12-Mark.16.20 Luke.24.13-Luke.24.53 "
        "John.20.19-John.20.23 Acts.1.1-Acts.1.11",
    43: "Acts.2",
    44: "Acts.3.1-Acts.4.22",
    45: "Acts.6.8-Acts.8.5 Acts.8.26-Acts.8.40",
    46: "Acts.8.3 Acts.9.1-Acts.9.31 Acts.11.19-Acts.11.26 Acts.13.1-Acts.13.3",
    47: "Acts.16.11-Acts.16.40",
    48: "Gen.1-Gen.3 Gen.6 Gen.14 Gen.22 Exod.12 Exod.20 2Sam.7 "
        "Heb.3.1-Heb.3.6 Heb.4.14-Heb.5.10 Heb.7.1-Heb.8.13 Heb.9.11-Heb.10.18 Rev.21",
    49: "Rom.3.21-Rom.3.26 Rom.5.1-Rom.5.11 John.3.16 Mark.16.16 "
        "Col.1.13-Col.1.14 2Cor.5.17-2Cor.5.21 1John.1.5-1John.1.10",
    50: "Matt.24.14 Matt.28.18 John.15.20 John.16.33 Rev.2.10 "
        "Matt.13.24-Matt.13.30 Matt.13.36-Matt.13.42 1Thess.4.13-1Thess.5.11 "
        "Jas.1.12 Matt.22.13 Rev.20.10 Rev.21.1-Rev.22.21",
}


def load_verses(path):
    order = []  # list of (book, ch, vs)
    for line in Path(path).read_text().splitlines():
        m = re.match(r"^(.+) (\d+):(\d+)$", line.strip())
        if not m or m.group(1) not in DIATHEKE:
            continue
        order.append((DIATHEKE[m.group(1)], int(m.group(2)), int(m.group(3))))
    index = {v: i for i, v in enumerate(order)}
    lastvs = {}
    for b, c, v in order:
        lastvs[(b, c)] = max(lastvs.get((b, c), 0), v)
    return order, index, lastvs


def endpoint(s, lastvs, start):
    parts = s.split(".")
    b, c = parts[0], int(parts[1])
    if len(parts) == 3:
        return (b, c, int(parts[2]))
    if (b, c) not in lastvs:
        raise ValueError(f"unknown chapter {s}")
    return (b, c, 1 if start else lastvs[(b, c)])


def parse_ref(ref, lastvs):
    """'Gen.24.1-Gen.25.26 Num.20' -> list of ((b,c,v),(b,c,v))."""
    out = []
    for item in ref.split():
        a, _, z = item.partition("-")
        z = z or a
        out.append((endpoint(a, lastvs, True), endpoint(z, lastvs, False)))
    return out


def osis(v):
    return f"{v[0]}.{v[1]}.{v[2]}"


def display(a, z, lastvs):
    """Swahili display text for a range."""
    name = SWAHILI[a[0]]
    whole_a = a[2] == 1
    whole_z = z[2] == lastvs[(z[0], z[1])]
    if whole_a and whole_z:
        return f"{name} {a[1]}" if a[1] == z[1] else f"{name} {a[1]}–{z[1]}"
    if a == z:
        return f"{name} {a[1]}:{a[2]}"
    if a[1] == z[1]:
        return f"{name} {a[1]}:{a[2]}–{z[2]}"
    return f"{name} {a[1]}:{a[2]}–{z[1]}:{z[2]}"


def inline(md):
    """Escape text and convert the little markdown the notes use."""
    t = escape(md, quote=False)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)          # links -> text
    t = re.sub(r"\*\*(.+?)\*\*", r'<hi type="bold">\1</hi>', t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r'<hi type="italic">\1</hi>', t)
    t = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r'<hi type="italic">\1</hi>', t)
    return re.sub(r"\s+", " ", t).strip()


def read_story(obs_dir, n):
    """-> (title, {frame_no: text})"""
    text = (Path(obs_dir) / "content" / f"{n:02d}.md").read_text()
    lines = text.splitlines()
    title = next(l for l in lines if l.startswith("# "))[2:].strip()
    frames, cur, no = {}, [], 0
    for l in lines:
        if l.startswith("!["):
            if no:
                frames[no] = " ".join(cur).strip()
            no, cur = no + 1, []
        elif no and l.strip() and not re.match(r"^_.*_$", l.strip()):
            cur.append(l.strip())
    if no:
        frames[no] = " ".join(cur).strip()
    return title, frames


def read_notes(path):
    """-> list of (heading, [paragraphs])"""
    notes, head, paras = [], None, []
    for l in path.read_text().splitlines():
        if l.startswith("#"):
            if head is not None:
                notes.append((head, paras))
            head, paras = l.lstrip("#").strip(), []
        elif l.strip():
            if head is None:
                head = ""
            paras.append(l.strip())
    if head is not None:
        notes.append((head, paras))
    return notes


def story_xml(n, tn_dir, obs_dir, lastvs):
    title, frames = read_story(obs_dir, n)
    refs = parse_ref(STORY_REFS[n], lastvs)
    reflinks = "; ".join(
        f'<reference osisRef="{osis(a)}-{osis(z)}">{display(a, z, lastvs)}</reference>'
        if a != z else f'<reference osisRef="{osis(a)}">{display(a, z, lastvs)}</reference>'
        for a, z in refs)
    out = [f'<div type="subSection">',
           f'<title type="sub">{escape(title, quote=False)}</title>',
           f'<p><hi type="italic">Simulizi ya Biblia kutoka: {reflinks}</hi></p>']
    notedir = Path(tn_dir) / "content" / f"{n:02d}"
    framenos = sorted(set(frames) | {int(p.stem) for p in notedir.glob("[0-9][0-9].md")})
    for f in framenos:
        out.append(f'<div type="paragraph">')
        out.append(f'<title type="sub">{n}:{f:02d}</title>')
        if frames.get(f):
            out.append(f'<p><hi type="italic">{inline(frames[f])}</hi></p>')
        np = notedir / f"{f:02d}.md"
        if np.exists():
            for head, paras in read_notes(np):
                body = " ".join(inline(p) for p in paras)
                if head:
                    out.append(f'<p><hi type="bold">{inline(head)}</hi>: {body}</p>'
                               if body else f'<p><hi type="bold">{inline(head)}</hi></p>')
                elif body:
                    out.append(f"<p>{body}</p>")
        out.append("</div>")
    out.append("</div>")
    return "\n".join(out)


def main(tn_dir, obs_dir, verses, out):
    order, index, lastvs = load_verses(verses)
    # verse index -> set of stories
    owners = {}
    for n in STORY_REFS:
        for a, z in parse_ref(STORY_REFS[n], lastvs):
            for i in range(index[a], index[z] + 1):
                owners.setdefault(i, set()).add(n)
    # group contiguous verses (same book) with identical story sets
    groups = []
    for i in sorted(owners):
        key = frozenset(owners[i])
        if groups and groups[-1][2] == key and groups[-1][1] == i - 1 \
                and order[i][0] == order[i - 1][0]:
            groups[-1][1] = i
        else:
            groups.append([i, i, key])
    cache = {n: story_xml(n, tn_dir, obs_dir, lastvs) for n in STORY_REFS}

    body = []
    for s, e, key in groups:
        ref = osis(order[s]) if s == e else f"{osis(order[s])}-{osis(order[e])}"
        body.append(f'<div type="section" annotateType="commentary" annotateRef="{ref}">')
        for n in sorted(key):
            body.append(cache[n])
        body.append("</div>")

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:schemaLocation="http://www.bibletechnologies.net/2003/OSIS/namespace osisCore.2.1.1.xsd">
<osisText osisIDWork="swObsTn" osisRefWork="defaultReferenceScheme" xml:lang="sw">
<header>
  <work osisWork="swObsTn">
    <title>Maelezo ya Tafsiri ya Simulizi Wazi za Biblia (OBS Translation Notes, Kiswahili)</title>
    <creator role="aut">Door43 World Missions Community</creator>
    <description>Swahili Open Bible Stories Translation Notes v4.1, with the Swahili OBS frame text</description>
    <rights>CC BY-SA 4.0 – Door43 World Missions Community, https://door43.org/u/Door43-Catalog/sw_obs-tn/v4.1/</rights>
    <type type="OSIS">Bible</type>
    <identifier type="OSIS">swObsTn</identifier>
    <refSystem>Bible.Luther</refSystem>
  </work>
</header>
<div type="commentary">
{chr(10).join(body)}
</div>
</osisText>
</osis>
"""
    Path(out).write_text(xml)
    print(f"{len(STORY_REFS)} stories, {len(groups)} sections -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
