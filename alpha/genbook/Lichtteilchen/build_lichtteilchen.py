#!/usr/bin/env python3
"""Lichtteilchen Liturgie (lichtteilchen.com, CC BY-NC-SA 4.0) -> Phos liturgy genbook (OSIS).

    python3 build_lichtteilchen.py [--cache DIR] [--out deuLichtteilchen.xml]

Fetches the 7 days x 4 prayer times once (cached, 1 s apart) and writes the
OSIS genbook. Key layout (Phos liturgy, PhosLiturgy=1 in the .conf):

    /Woche/<Montag..Sonntag>/<Morgens|Mittags|Abends|Nachts>

Markup:
  plain line            -> <l type="x-leader">   (Vorbeter)
  <strong> line         -> <l type="x-all">      (Alle)
  <mark>Stille</mark>   -> <p type="x-rubric">
  <mark>Lesung aus dem Psalter</mark> / ... Zweiten/Ersten Testament
                        -> <p type="x-phos-reading" subType="x-psalm|x-nt|x-ot">label</p> (a <p>, not a <div>:
                           xml2gbs makes every <div> a tree node);
                           Phos fills the slot from the reading source the user picked, other
                           programs show the rubric.
Change against the source (noted in the .conf): a <p type="x-phos-intercession"> slot is
inserted before the Lord's Prayer (or before the closing blessing) for the user's own requests.
"""
import argparse
import html
import os
import re
import sys
import time
import urllib.request

BASE = "https://lichtteilchen.com/zeiten"
DAYS = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"]
TIMES = ["morgens", "mittags", "abends", "nachts"]


def fetch(url, cache):
    fn = os.path.join(cache, url.rsplit("/zeiten/", 1)[-1].replace("/", "_") + ".html")
    if os.path.exists(fn):
        return open(fn, encoding="utf-8").read()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) liturgy-module-builder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode("utf-8")
    with open(fn, "w", encoding="utf-8") as f:
        f.write(text)
    time.sleep(1.0)
    return text


def x(s):
    return html.escape(s, quote=False)


def clean(s):
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def reading_kind(label):
    l = label.lower()
    if "psalm" in l or "psalter" in l:
        return "psalm"
    if "zweiten testament" in l or "neuen testament" in l:
        return "nt"
    if "ersten testament" in l or "alten testament" in l:
        return "ot"
    if "evangel" in l:
        return "gospel"
    if "lesung" in l:
        return "day"
    return None


def convert(page):
    m = re.search(r'<div class="text wrap">(.*?)</div>', page, re.S)
    if not m:
        raise ValueError("no text block")
    paras = re.findall(r"<p>(.*?)</p>", m.group(1), re.S)
    out = []
    for p in paras:
        p = p.strip()
        mk = re.fullmatch(r"<mark>(.*?)</mark>", p, re.S)
        if mk:
            label = clean(mk.group(1))
            kind = reading_kind(label)
            if kind:
                out.append(f'<p type="x-phos-reading" subType="x-{kind}">{x(label)}</p>')
            else:
                out.append(f'<p type="x-rubric">{x(label)}</p>')
            continue
        lines = [ln for ln in re.split(r"<br\s*/?>", p) if clean(ln)]
        ls = []
        for ln in lines:
            t = clean(ln)
            typ = "x-all" if re.match(r"\s*<strong>", ln) else "x-leader"
            ls.append(f'<l type="{typ}">{x(t)}</l>')
        out.append("<lg>" + "".join(ls) + "</lg>")
    # the intercession slot: before the Lord's Prayer, else before the last block
    at = next((i for i, b in enumerate(out) if "Vater unser" in b), max(len(out) - 1, 0))
    out.insert(at, '<p type="x-phos-intercession">Fürbitten</p>')
    return out


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--cache", default=os.path.join(here, ".cache"))
    ap.add_argument("--out", default=os.path.join(here, "deuLichtteilchen.xml"))
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace">',
             '<osisText osisIDWork="Lichtteilchen" osisRefWork="Bible" xml:lang="de">',
             '<header><work osisWork="Lichtteilchen"><title>Lichtteilchen Liturgie</title></work></header>',
             '<div type="x-phos-liturgy" osisID="Woche">', "<title>Woche</title>"]
    n = 0
    for d in DAYS:
        dn = d.capitalize()
        parts.append(f'<div osisID="{dn}"><title>{dn}</title>')
        for t in TIMES:
            tn = t.capitalize()
            page = fetch(f"{BASE}/{d}/{t}", a.cache)
            body = convert(page)
            parts.append(f'<div osisID="{tn}"><title>{dn} {tn.lower()}</title>' + "\n".join(body) + "</div>")
            n += 1
        parts.append("</div>")
    parts += ["</div>", "</osisText>", "</osis>"]
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "\n")
    print(f"{n} prayer times -> {a.out}")


if __name__ == "__main__":
    sys.exit(main())
