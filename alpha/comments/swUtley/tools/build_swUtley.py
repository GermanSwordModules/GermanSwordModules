#!/usr/bin/env python3
"""Build swUtley.xml (OSIS commentary) from Dr. Bob Utley's Swahili commentaries.

Source: https://www.freebiblecommentary.org/swahili_bible_study.htm (PDFs under /pdf/swa/)
License: CC BY-NC-ND 3.0, Bible Lessons International
         (stated on https://www.ibiblio.org/freebiblecommentary/)

Because of the NoDerivatives clause the author's wording is never edited:
the script only removes page numbers, front matter (abbreviations, preface and
reading guide, which are the same in every volume), the appendices at the end
(grammar, textual criticism, doctrinal statement) and the paragraph-division
tables, which pdftotext turns into unreadable fragments.
Everything else is kept verbatim and only marked up (headings, paragraphs,
verse lemmas, Bible references). Repairs are limited to extraction artefacts
(line-end hyphens lost by pdftotext) and typography (spacing around
punctuation, inverted quotation marks, verse numbers glued to words,
misspelt "ANDIKO LA NASB (LILILOBORESHWA)" headers); see fix_text().

Usage:
    pdftotext VOLxx_swahili.pdf VOLxx_swahili.txt     (for every volume)
    pdftotext -layout VOLxx_swahili.pdf VOLxx_swahili.layout.txt   (hyphen repair)
    python3 -I build_swUtley.py TXT_DIR OUT.xml
"""
import re
import sys
from html import escape as _escape


def escape(s):
    return _escape(s, quote=False)
from pathlib import Path

# ---------------------------------------------------------------------------
# volumes: file, default first book, regex of the first content line
# ---------------------------------------------------------------------------
VOLUMES = [
    ("VOL01AOT", "Gen", r"^MAELEZO YA UFUNGUZI JUU YA USOMAJI WA MWANZO"),
    ("VOL01BOT", "Gen", r"^UTANGULIZI WA MWANZO 11:24"),
    ("VOL03OT", "Deut", r"^UTANGULIZI WA KITABU CHA KUMBUKUMBU"),
    ("VOL11AOT", "Isa", r"^UTANGULIZI WA ISAYA"),
    ("VOL11BOT", "Isa", r"^UTANGULIZI WA ISAYA"),
    ("VOL01", "Matt", r"^UTANGULIZI WA MATHAYO"),
    ("VOL02", "Mark", r"^MTU AITWAYE, PETRO"),
    ("VOL04", "John", r"^UTANGULIZI WA YOHANA"),
    ("VOL03B", "Acts", r"^UTANGULIZI WA MATENDO"),
    ("VOL05", "Rom", r"^UTANGULIZI WA WARUMI"),
    ("VOL06", "1Cor", r"^UTANGULIZI WA 1 WAKORINTHO"),
    ("VOL08", "Col", r"^UTANGULIZI WA WAKOLOSAI"),
    ("VOL09", "1Tim", r"^UTANGULIZI WA NYARAKA ZA KICHUNGAJI"),
    ("VOL10", "Heb", r"^UTANGULIZI WA WAEBRANIA"),
    ("VOL12", "Rev", r"^MADA MAALUMU: UTABIRI WA BAADAE"),
]

OSIS_ORDER = ("Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra "
              "Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad "
              "Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor "
              "Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet "
              "1John 2John 3John Jude Rev").split()
SINGLE_CHAPTER = {"Obad", "Phlm", "2John", "3John", "Jude"}
SW_NAMES = {"Gen": "Mwanzo", "Deut": "Kumbukumbu la Torati", "Isa": "Isaya",
            "Matt": "Mathayo", "Mark": "Marko", "John": "Yohana", "Acts": "Matendo",
            "Rom": "Warumi", "1Cor": "1 Wakorintho", "2Cor": "2 Wakorintho",
            "Eph": "Waefeso", "Phil": "Wafilipi", "Col": "Wakolosai",
            "1Tim": "1 Timotheo", "2Tim": "2 Timotheo", "Titus": "Tito",
            "Phlm": "Filemoni", "Heb": "Waebrania", "1Pet": "1 Petro",
            "2Pet": "2 Petro", "1John": "1 Yohana", "2John": "2 Yohana",
            "3John": "3 Yohana", "Rev": "Ufunuo"}

# Swahili book names and abbreviations (lower case, without trailing dot).
# Numbered books are listed without number; the number is matched separately.
ALIASES = {
    "Gen": "mwanzo mwa", "Exod": "kutoka kut", "Lev": "walawi law",
    "Num": "hesabu hes", "Deut": "kumbukumbu la torati kumbukumbu kumb torati",
    "Josh": "yoshua yosh yos", "Judg": "waamuzi amu", "Ruth": "ruthu ruth",
    "Sam": "samweli sam", "Kgs": "wafalme fal", "Chr": "nyakati nya",
    "Ezra": "ezra ezr", "Neh": "nehemia neh", "Esth": "esta est",
    "Job": "ayubu ayu", "Ps": "zaburi zab", "Prov": "mithali mith mit",
    "Eccl": "mhubiri mhu", "Song": "wimbo ulio bora wim", "Isa": "isaya isa",
    "Jer": "yeremia yer", "Lam": "maombolezo omb", "Ezek": "ezekieli ezek eze",
    "Dan": "danieli daniel dan", "Hos": "hosea hos", "Joel": "yoeli yoe",
    "Amos": "amosi amo", "Obad": "obadia oba", "Jonah": "yona yon",
    "Mic": "mika mik", "Nah": "nahumu nah", "Hab": "habakuki hab",
    "Zeph": "sefania sef", "Hag": "hagai hag", "Zech": "zekaria zek zak",
    "Mal": "malaki mal", "Matt": "mathayo mt mat", "Mark": "marko mk mar",
    "Luke": "luka lk luk", "John": "yohana yoh yn", "Acts": "matendo ya mitume matendo mdo",
    "Rom": "warumi rum", "Cor": "wakorintho korintho kor", "Gal": "wagalatia gal",
    "Eph": "waefeso efe ef", "Phil": "wafilipi flp fil", "Col": "wakolosai kol",
    "Thess": "wathesalonike thes the", "Tim": "timotheo tim", "Titus": "tito tit",
    "Phlm": "filemoni filemon flm", "Heb": "waebrania ebr", "Jas": "yakobo yak",
    "Pet": "petro petr pet", "Jude": "yuda yud", "Rev": "ufunuo ufu",
}
NUMBERED = {"Sam", "Kgs", "Chr", "Cor", "Thess", "Tim", "Pet"}  # need 1/2
JOHN_EPISTLE = "John"  # "1 Yohana" -> 1John


def _alias_table():
    tab = []
    for osis, names in ALIASES.items():
        # multi-word names first
        words = names.split()
        multi = [n for n in ("kumbukumbu la torati", "matendo ya mitume", "wimbo ulio bora")
                 if n in names]
        for m in multi:
            tab.append((m, osis))
        for w in words:
            if any(w in m.split() for m in multi) and w not in ("kumbukumbu", "matendo", "torati"):
                continue
            tab.append((w, osis))
    tab.sort(key=lambda t: -len(t[0]))
    return tab


ALIAS_TAB = _alias_table()
ALIAS_MAP = dict(ALIAS_TAB)
NUM_RE = r"(?:(?P<num>[123]|III|II|I)\s?)"
NAME_RE = "|".join(re.escape(a).replace(r"\ ", r"\s+") for a, _ in ALIAS_TAB)
BOOK_RE = re.compile(r"(?<![\w])" + NUM_RE + r"?(?P<name>" + NAME_RE + r")\b\.?", re.I)


def book_from(num, name):
    """Resolve number + Swahili name to an OSIS book id (or None)."""
    key = re.sub(r"\s+", " ", name.lower())
    osis = ALIAS_MAP.get(key)
    if osis is None:
        return None
    n = {"I": "1", "II": "2", "III": "3"}.get((num or "").upper(), num)
    if osis in NUMBERED:
        return (n + osis) if n in ("1", "2") or (n == "3" and False) else None
    if osis == "John" and n:
        return n + "John"
    if n:
        return None
    return osis


# ---------------------------------------------------------------------------
# line classification
# ---------------------------------------------------------------------------
PAGE_RE = re.compile(r"^\s*(\d{1,4}|[ivxlc]{1,7}|P)\s*$")
ANDIKO_RE = re.compile(r"^(?P<pre>.*?)ANDIKO LA [A-Z]{3,5}\b.*?(?:\)|LILILOBORESHWA|$)\s*:?\s*(?P<rest>.*)$")
REF_IN_HEADER = re.compile(
    r"(?:(?P<num>[123]|III|II|I)\s*)?(?P<name>[A-Z][A-Z ]*?)?\s*:?\s*"
    r"(?P<c1>\d+)\s*:\s*(?P<v1>\d+)[a-c]?(?:\s*[-–]\s*(?:(?P<c2>\d+)\s*:\s*)?(?P<v2>\d+)[a-c]?)?")
MISTARI_HEADER = re.compile(r"(?:MISTARI|MSTARI)\s*(?:YA|WA)?\s*(?P<v1>\d+)[a-c]?(?:\s*[-–]\s*(?P<v2>\d+))?")
VERSE_RE = re.compile(r"^(?P<c>\d{1,3})\s?:\s?(?P<v>\d{1,3})[a-d]?(?:\s?[-–]\s?(?P<v2>\d{1,3})[a-d]?)?(?=\s*[“\"‘'(]|\s+[A-ZÀ-Ý])\s*(?P<rest>.*)$")
MST_RE = re.compile(r"^Mst\.\s?(?P<v>\d{1,3})[a-d]?(?:\s?[-–]\s?(?P<v2>\d{1,3})[a-d]?)?(?=\s*[“\"‘']|\s+[A-Z]|\s*$)\s*(?P<rest>.*)$")
INTRO_RE = re.compile(r"^UTANGULIZI (?:WA|KWA) (?:KITABU CHA )?(?P<b>.+?)\s*$")
BOOK_HEAD_RE = re.compile(r"^(?P<num>[123])\s+(?P<name>YOHANA|PETRO|TIMOTHEO|WAKORINTHO)(?:\s+\d+)?\s*$")
TABLE_START = re.compile(r"^MIGAWANYO YA AYA")
TABLE_END = re.compile(r"^(MZUNGUKO WA|TAMBUZI|UTAMBUZI|UFAHAMU WA KIMUKTADHA|MAELEZO YA KIMUKTADHA|USOMAJI WA NENO|ANDIKO LA)")
CHAPTER_START = re.compile(r"^(MIGAWANYO YA AYA|MZUNGUKO WA KWANZA WA USOMAJI)")
VERSIONS = set("NASB NKJV NRSV TEV NJB JB REB KJV RSV NIV NEB LXX NET ASV NAB UBS4 UBS "
               "NSRV MT JPSOA PESHITTA AMPLIFIED WILLIAMS PHILLIPS TANAKH NASB95 YLT "
               "ABS RV MSS SUV".split())
MAX_LINE = 116  # typical text width of the PDFs in characters


def is_versions_line(s):
    toks = [t for t in re.split(r"[\s,&/()]+", s.strip()) if t]
    return bool(toks) and all(t.upper().rstrip(".:") in VERSIONS for t in toks)


def is_heading(s):
    s = s.strip()
    if len(s) < 6 or len(s) > 110 or is_versions_line(s):
        return False
    letters = [ch for ch in s if ch.isalpha()]
    if len(letters) < 5:
        return False
    upper = sum(ch.isupper() for ch in letters)
    return upper / len(letters) > 0.85


def starts_block(s):
    return bool(re.match(r"^(◙|\d{1,2}\.\s|\d{1,2}\)\s|[a-hA-H]\.\s|[IVX]{1,4}\.\s|\(\d+\)\s|•)", s))


# ---------------------------------------------------------------------------
# reference tagging
# ---------------------------------------------------------------------------
CV = r"(\d{1,3}):(\d{1,3})(?:[a-c])?(?:\s?[-–]\s?(\d{1,3})(?::(\d{1,3}))?[a-c]?)?"
CHAIN_ITEM = re.compile(r"\s*(?:[,;]\s*)" + CV)
CHAIN_VERSE = re.compile(r",\s?(\d{1,3})(?:[a-c])?(?:\s?[-–]\s?(\d{1,3}))?(?![\d:])")
CV_RE = re.compile(CV)


def osis_ref(book, c, v, c2=None, v2=None):
    if book in SINGLE_CHAPTER and c is None:
        c = 1
    a = f"{book}.{c}.{v}"
    if v2 is None:
        return a
    if c2 is None:
        c2 = c
    return f"{a}-{book}.{c2}.{v2}"


def tag_refs(text, cur_book):
    """Escape text and wrap Bible references in <reference>. Text is unchanged."""
    out, pos = [], 0
    pattern = re.compile(
        r"(?P<book>(?<![\w])" + NUM_RE + r"?(?P<name>" + NAME_RE + r")\b\.?\s?)(?=\d{1,3}:\d)"
        r"|(?P<kv>\b(?:kama vile|k\.v\.?|linganisha|rejea|angalia)\s+)(?=\d{1,3}:\d)", re.I)
    while True:
        m = pattern.search(text, pos)
        if not m:
            break
        if m.group("book"):
            book = book_from(m.group("num"), m.group("name"))
        else:
            book = cur_book
        start_cv = m.end()
        out.append(escape(text[pos:start_cv]))
        if book is None:
            pos = start_cv
            continue
        # first C:V
        p = start_cv
        last_c = None
        first = True
        while True:
            mm = CV_RE.match(text, p) if first else CHAIN_ITEM.match(text, p)
            if not mm:
                # bare verse list after a C:V, e.g. "5:1,3"
                mv = CHAIN_VERSE.match(text, p) if last_c else None
                if not mv:
                    break
                v, v2 = mv.group(1), mv.group(2)
                sep_end = text.index(v, p)
                out.append(escape(text[p:sep_end]))
                seg = text[sep_end:mv.end()]
                out.append(f'<reference osisRef="{osis_ref(book, last_c, v, None, v2)}">{escape(seg)}</reference>')
                p = mv.end()
                continue
            c, v, x, y = mm.groups()
            if y:          # c:v-c2:v2
                c2, v2 = x, y
            else:
                c2, v2 = None, x
            seg_start = mm.start(1)
            out.append(escape(text[p:seg_start]))
            seg = text[seg_start:mm.end()]
            out.append(f'<reference osisRef="{osis_ref(book, c, v, c2, v2)}">{escape(seg)}</reference>')
            last_c = c2 or c
            p = mm.end()
            first = False
        pos = p
    out.append(escape(text[pos:]))
    return "".join(out)


# ---------------------------------------------------------------------------
# repairs (extraction artefacts and typography only; wording is never changed)
# ---------------------------------------------------------------------------
def restore_hyphens(text, layout):
    """pdftotext (default mode) drops every hyphen at a line end and joins the
    halves ("22:18-" + "19" -> "22:1819", "ki-" + "Yunani" -> "kiYunani").
    The -layout output keeps them: re-insert each one at the joined place."""
    lines = [l.rstrip() for l in layout.replace("\f", "\n").split("\n")]
    pairs = []
    for i, l in enumerate(lines):
        m = re.search(r"(\S*[0-9A-Za-zÀ-ÿ’])-$", l)
        if not m or l.endswith("--"):
            continue
        nxt = next((x for x in lines[i + 1:i + 4] if x.strip()), "")
        mn = re.match(r"\s*(\S+)", nxt)
        if mn:
            pairs.append((m.group(1), mn.group(1)))
    n, pos = 0, 0
    for left, right in pairs:
        joined = left + right
        k = text.find(joined, pos)
        if k < 0:
            k = text.find(joined)
            if k < 0:
                continue
        text = text[:k] + left + "-" + right + text[k + len(joined):]
        pos = k + len(joined) + 1
        n += 1
    return text, n


def fix_digit_one(text):
    """The PDFs' font emits a space after every digit "1" in numbers:
    "Tit. 2:1 1" = 2:11, "1 Kor. 1 5:6,1 8" = 15:6,18, "1 1 :20" = 11:20.
    Remove that space wherever a 1 is followed by another digit, ':' or ','.
    A book number ("1 Kor.") is followed by a letter and stays untouched."""
    pat = re.compile(r"(?<![^\s\d:,;.(\[\-–])1 (?=[\d:,])")
    prev = None
    while prev != text:          # "1 1 :1 9" needs several passes
        prev = text
        text = pat.sub("1", text)
    return text


# Obvious slips in references, verbatim from the PDFs -> corrected
SOURCE_TYPOS = [
    ("20:2121 [Yote", "20:21 [Yote"),
    ("13:1918:5-6", "13:19; 18:5-6"),
]

HEBREW = "\u0590-\u05FF\uFB1D-\uFB4F"


def fix_text(t, kind="p"):
    if kind == "title":
        t = re.sub(r"ANDIKO LA [A-Z]{3,5}\s*\(?\s*[A-Z]*BOR[A-Z]*\s*\)?(\s*:)?",
                   lambda m: "ANDIKO LA NASB (LILILOBORESHWA)" + (":" if m.group(1) else ""), t)
    # protect URLs and e-mail addresses from the punctuation rules
    urls = []
    def _keep(m):
        urls.append(m.group(0))
        return f"\x00{len(urls) - 1}\x00"
    t = re.sub(r"\S*(?:www\.|https?://|@|\.org|\.com)\S*", _keep, t)
    # split "1 1" whose halves landed on two lines and were joined with a space
    t = fix_digit_one(t)
    # doubled dot ("maana..", "Zab.. 139") - but keep ellipses ". . ." and "..."
    t = re.sub(r"(?<=[a-zà-ÿ])\.\.(?!\.)", ".", t)
    # verse numbers glued to the next word in the NASB text ("25Kwa")
    if kind == "nasb":
        t = re.sub(r"(?:(?<=^)|(?<=[\s.,;:!?”\"’)]))(\d{1,3})(?=[A-ZÀ-Ý“\"‘(])", r"\1 ", t)
    # same in Bible text quoted inside the commentary ("kisogo. 8Toa", "“8Afadhali")
    t = re.sub(r"(?:(?<=[.;:!?”\"] )|(?<=[“\"]))(\d{1,3})(?=[A-Z][a-z]{2})", r"\1 ", t)
    # ” used as opening quote: "◙”umaskini", " ”Yesu”"
    t = re.sub(r"(^|[\s◙▣(])”(?=[A-Za-zÀ-ÿ])", r"\1“", t)
    # missing space after closing quote
    t = re.sub(r"”(?=[A-Za-zÀ-ÿ])", "” ", t)
    # missing space after . , ; : between words ("Warumi.Wokovu", "chokaa,mchanga")
    t = re.sub(r"(?<=[a-zà-ÿ]{2})([.,;:])(?=[A-Za-zÀ-ÿ]{2})", r"\1 ", t)
    # book abbreviation glued to the reference ("Ebr.1:1", "Rum.11:1")
    t = re.sub(r"(?<=[A-Za-z]{2}\.)(?=\d{1,3}:\d)", " ", t)
    # missing space before "(" ("Kale(kama vile")
    t = re.sub(r"(?<=[a-zà-ÿ]{2})\((?![a-zA-Z]?\))", " (", t)
    # space inside parentheses (not before Hebrew, which is a bidi artefact)
    t = re.sub(r"\(\s+(?=[A-Za-z0-9“\"])", "(", t)
    t = re.sub(r"(?<=[A-Za-z0-9.”\"])\s+\)", ")", t)
    # space before , ; : ! ? and before a sentence-final dot (not ". . .")
    t = re.sub(r"(?<=[A-Za-zÀ-ÿ0-9”\")’])\s+([,;:!?])(?=\s|$)", r"\1", t)
    t = re.sub(r"(?<=[a-zà-ÿ])\s+\.(?=\s+[A-ZÀ-Ý“]|$)", ".", t)
    # reference glued to the next word ("2:10-12Mistari", "2:5-11Flp.")
    t = re.sub(r"(?<=\d:\d)(\d*(?:[-–]\d+)?)(?=[A-Z][a-z])", r"\1 ", t)
    # ".," followed by a word ("yaani.,Yakobo")
    t = re.sub(r"(?<=\.)([,;])(?=[A-Za-z]{2})", r"\1 ", t)
    t = re.sub(r"  +", " ", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: urls[int(m.group(1))], t)
    return t.strip()


# ---------------------------------------------------------------------------
# parsing
# ---------------------------------------------------------------------------
class Entry:
    def __init__(self, book, c, v, v2=None, c2=None):
        self.book, self.c, self.v, self.v2, self.c2 = book, c, v, v2, c2
        self.blocks = []   # (kind, text) kind in p, title, nasb, lemma, versions


def content_range(lines, start_re):
    start = next(i for i, l in enumerate(lines) if re.match(start_re, l.strip()))
    last_andiko = max(i for i, l in enumerate(lines) if "ANDIKO LA" in l)
    maswali = [i for i, l in enumerate(lines) if i > last_andiko and l.startswith("MASWALI YA M")]
    end = len(lines)
    scan_from = maswali[-1] + 1 if maswali else last_andiko + 1
    for i in range(scan_from, len(lines)):
        s = lines[i].strip()
        if (is_heading(s) and len(s) >= 15 and not s.startswith("MADA MAALUM")) \
                or s.startswith("KIAMBATISHO") or s.startswith("KAULI YA KIMAFUNDISHO"):
            end = i
            break
    return start, end


def parse_volume(path, default_book, start_re, entries, log):
    text = path.read_text(encoding="utf-8")
    layout = path.with_name(path.name.replace(".txt", ".layout.txt"))
    if layout.exists():
        text, n_hy = restore_hyphens(text, layout.read_text(encoding="utf-8"))
        log.append(f"{path.name}: {n_hy} line-end hyphens restored")
    text = fix_digit_one(text)
    for wrong, right in SOURCE_TYPOS:
        text = text.replace(wrong, right)
    lines = text.replace("\f", "\n").split("\n")
    start, end = content_range(lines, start_re)
    book = default_book
    cur = None              # current Entry
    pending = []            # text before the first passage of a book / chapter
    pending_title = None
    in_table = False
    para = []
    para_kind = "p"
    chapter = 0
    verse = 0

    def flush_para():
        nonlocal para, para_kind
        if para:
            text = " ".join(x.strip() for x in para).strip()
            text = re.sub(r"\s+", " ", text)
            if text:
                (cur.blocks if cur is not None and not pending_mode() else pending).append((para_kind, text))
        para, para_kind = [], "p"

    collecting_pending = [True]   # True until the first passage of the book

    def pending_mode():
        return collecting_pending[0]

    def new_entry(b, c, v, v2=None, c2=None):
        nonlocal cur, chapter, verse
        flush_para()
        e = Entry(b, c, v, v2, c2)
        if pending:
            e.blocks.extend(pending)
            pending.clear()
        collecting_pending[0] = False
        entries.append(e)
        cur = e
        chapter, verse = c, v
        return e

    def switch_book(b):
        nonlocal book, chapter, verse
        flush_para()
        if b != book:
            log.append(f"{path.name}: book {book} -> {b}")
        book = b
        chapter, verse = 0, 0
        collecting_pending[0] = True

    prev_len = 0
    for raw in lines[start:end]:
        s = raw.strip()
        if not s:
            continue
        if PAGE_RE.match(s):
            continue
        # paragraph-division tables: skip until the next study section
        if TABLE_START.match(s):
            flush_para()
            in_table = True
            collecting_pending[0] = True   # chapter preface goes to next passage
            continue
        if in_table:
            if TABLE_END.match(s):
                in_table = False
            else:
                continue
        if CHAPTER_START.match(s):
            flush_para()
            collecting_pending[0] = True

        m = INTRO_RE.match(s)
        if m:
            bm = BOOK_RE.match(m.group("b"))
            if bm:
                b = book_from(bm.group("num"), bm.group("name"))
                if b and b in SW_NAMES:
                    switch_book(b)
        m = BOOK_HEAD_RE.match(s)
        if m:
            b = book_from(m.group("num"), m.group("name"))
            if b and b in SW_NAMES:
                switch_book(b)

        # passage header
        if re.search(r"ANDIKO LA (N[A-Z]{2,4}|BASB)\b", s):
            pre, _, after = s.partition("ANDIKO LA")
            if pre.strip():
                para.append(pre)
            after = re.sub(r"^[A-Z]{3,5}\s*(\(\s*[A-Z ]+\)?|[A-Z]+\))?\s*:?\s*", "", after.strip())
            after = after.lstrip(": ")
            hb = book
            bm = BOOK_RE.match(after)
            if bm and not after[:1].isdigit():
                b2 = book_from(bm.group("num"), bm.group("name"))
                if b2 in SW_NAMES:
                    hb = b2
                    after = after[bm.end():]
            if hb != book:
                switch_book(hb)
            after = re.sub(r"(\d)\s*;\s*(\d)", r"\1:\2", after).replace(": I", ":1")
            mr = re.search(r"(\d+)\s*:\s*(\d+)[a-c]?(?:\s*[-–]\s*(?:(\d+)\s*:\s*)?(\d+))?", after)
            mm = MISTARI_HEADER.search(after) if not mr else None
            if mr:
                c, v = int(mr.group(1)), int(mr.group(2))
                c2 = int(mr.group(3)) if mr.group(3) else None
                v2 = int(mr.group(4)) if mr.group(4) else None
            elif mm and book in SINGLE_CHAPTER:
                c, v = 1, int(mm.group("v1"))
                c2, v2 = None, int(mm.group("v2")) if mm.group("v2") else None
            elif re.fullmatch(r"\s*:?\s*(\d+)\s*([-–]\s*(\d+))?\s*", after) and chapter:
                # verses only, chapter missing in the header: stay in the current chapter
                mo = re.fullmatch(r"\s*:?\s*(\d+)\s*([-–]\s*(\d+))?\s*", after)
                c, v, c2 = chapter, int(mo.group(1)), None
                v2 = int(mo.group(3)) if mo.group(3) else None
            else:
                log.append(f"{path.name}: unparsed header {s!r}")
                para.append(s)
                continue
            if book in SINGLE_CHAPTER:
                c = 1
            e = new_entry(book, c, v, v2, c2)
            label = s[len(pre):].strip()
            e.blocks.append(("title", label))
            para_kind = "nasb"
            continue

        # verse lemma
        mv = VERSE_RE.match(s) if cur is not None else None
        ms = MST_RE.match(s) if (cur is not None and book in SINGLE_CHAPTER) else None
        if mv or ms:
            if mv:
                c, v = int(mv.group("c")), int(mv.group("v"))
                v2 = int(mv.group("v2")) if mv.group("v2") else None
            else:
                c, v = 1, int(ms.group("v"))
                v2 = int(ms.group("v2")) if ms.group("v2") else None
            ok = (c == chapter and v >= verse) or (c == chapter + 1 and v <= 3) \
                or (chapter == 0)
            if ok and not pending_mode():
                flush_para()
                if (c, v) != (cur.c, cur.v):   # lemma of a passage's first verse stays there
                    new_entry(book, c, v, v2)
                chapter, verse = c, v
                para = [s]
                para_kind = "lemma"
                prev_len = len(raw)
                continue

        # headings
        if is_heading(s):
            flush_para()
            (cur.blocks if cur is not None and not pending_mode() else pending).append(("title", s))
            prev_len = 0
            continue
        if is_versions_line(s):
            flush_para()
            (cur.blocks if cur is not None and not pending_mode() else pending).append(("versions", s))
            prev_len = 0
            continue
        if starts_block(s) and para:
            flush_para()
        elif para and para_kind != "nasb" and prev_len and prev_len < MAX_LINE * 0.8 \
                and re.search(r"[.!?:”\"]\s*$", para[-1]):
            flush_para()
        para.append(s)
        prev_len = len(raw)
    flush_para()
    if pending and entries:
        entries[-1].blocks.extend(pending)
        pending.clear()


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------
def render_block(kind, text, book):
    text = fix_text(text, kind)
    if kind == "title":
        return f'<title type="sub">{escape(text)}</title>'
    if kind == "versions":
        return f'<p><hi type="bold">{escape(text)}</hi></p>'
    if kind == "nasb":
        return f'<p><hi type="italic">{escape(text)}</hi></p>'
    if kind == "lemma":
        m = re.match(r"^(\S+(?:\s?[-–]\s?\d+[a-d]?)?(?:\s+\d+[a-d]?)?)\s*(“[^”]{1,200}”|\"[^\"]{1,200}\")?(.*)$", text)
        if m:
            ref, quote, rest = m.group(1), m.group(2) or "", m.group(3)
            return (f'<p><hi type="bold">{escape(ref)} {escape(quote)}</hi>'
                    f'{tag_refs(rest, book)}</p>')
    return f"<p>{tag_refs(text, book)}</p>"


def main(txt_dir, out_path):
    txt_dir = Path(txt_dir)
    entries, log = [], []
    for vol, book, start_re in VOLUMES:
        n0 = len(entries)
        parse_volume(txt_dir / f"{vol}_swahili.txt", book, start_re, entries, log)
        log.append(f"{vol}: {len(entries) - n0} entries")

    # merge entries with the same start verse (Genesis 11:24 etc.), sort canonically
    order = {b: i for i, b in enumerate(OSIS_ORDER)}
    merged = {}
    for e in entries:
        key = (e.book, e.c, e.v)
        if key in merged:
            merged[key].blocks.extend(e.blocks)
            if e.v2 and (merged[key].v2 or 0) < e.v2:
                merged[key].v2 = e.v2
        else:
            merged[key] = e
    keys = sorted(merged, key=lambda k: (order[k[0]], k[1], k[2]))

    # annotateRef: from start verse up to the verse before the next entry (same book)
    body = []
    for i, k in enumerate(keys):
        e = merged[k]
        nxt = keys[i + 1] if i + 1 < len(keys) else None
        end_c, end_v = e.c, e.v
        if e.c2 or e.v2:
            end_c, end_v = (e.c2 or e.c), e.v2 or e.v
        if nxt and nxt[0] == e.book and (end_c, end_v) >= (nxt[1], nxt[2]):
            # keep ranges disjoint
            end_c, end_v = nxt[1], nxt[2] - 1
            if end_v < 1:
                end_c, end_v = e.c, e.v
        if (end_c, end_v) < (e.c, e.v):
            end_c, end_v = e.c, e.v
        # cover verses without a lemma up to the next entry in the same chapter
        if nxt and nxt[0] == e.book and nxt[1] == end_c == e.c and nxt[2] - 1 > end_v:
            end_v = nxt[2] - 1
        ref = f"{e.book}.{e.c}.{e.v}"
        if (end_c, end_v) != (e.c, e.v):
            ref += f"-{e.book}.{end_c}.{end_v}"
        inner = "\n".join(render_block(kind, text, e.book) for kind, text in e.blocks)
        body.append(f'<div type="section" annotateType="commentary" annotateRef="{ref}">\n{inner}\n</div>')

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:schemaLocation="http://www.bibletechnologies.net/2003/OSIS/namespace osisCore.2.1.1.xsd">
<osisText osisIDWork="swUtley" osisRefWork="defaultReferenceScheme" xml:lang="sw">
<header>
  <work osisWork="swUtley">
    <title>Fasiri ya Biblia Isiyogharimiwa (Dkt. Bob Utley, Kiswahili)</title>
    <creator role="aut">Bob Utley</creator>
    <publisher>Bible Lessons International</publisher>
    <rights>CC BY-NC-ND 3.0 – Bible Lessons International, https://www.ibiblio.org/freebiblecommentary/</rights>
    <type type="OSIS">Commentary</type>
    <identifier type="OSIS">swUtley</identifier>
    <refSystem>Bible.KJV</refSystem>
  </work>
</header>
<div type="commentary">
{chr(10).join(body)}
</div>
</osisText>
</osis>
"""
    Path(out_path).write_text(xml, encoding="utf-8")
    for line in log:
        print(line, file=sys.stderr)
    print(f"{len(keys)} sections written to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:3])
