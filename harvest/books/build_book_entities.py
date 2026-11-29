#!/usr/bin/env python3
"""The app's copy of what the surveys document: one compact, filtered index.

    python3 build_book_entities.py   ->  book-entities.json   (copy to the app)

`ndl-entities.json`, which fetch_ndl_entities.py writes, is 1.5 MB of every
candidate the OCR yielded, noise included, because the harvest's job is to keep
what it read. This file is the part fit to put in front of a reader, and it is
smaller for three reasons: the noise is dropped, the volume is referenced by
index instead of repeated, and the keys are one letter.

WHAT IS DROPPED, and why each rule exists

    a character repeated three or more times      窟窟窟, 碑碑碑. The OCR doubles
                                                  a character at a column break.
    a repeated run of two to five characters      中第第窟, 徂徠山徂徠山同映佛巖刻經.
                                                  A caption page prints a name
                                                  beside itself and the OCR reads
                                                  both. Checked by eye over the 47
                                                  longer cases: no real name among
                                                  them.
    fewer than four characters                    漢碑 says nothing a reader can
                                                  look up; the generic-stem rule
                                                  upstream already took the worst.
    a bare 第N form                               第五窟 is "cave 5", which names
                                                  nothing without its site.

Everything dropped stays in ndl-entities.json, so the filter is reversible and
can be argued with. The counts of what each rule removed are written into the
file itself.

WHAT IS NOT CLAIMED. These are names read out of OCR of two 1930s surveys. They
are not an authority list, they are not matched to the catalogue here, and a
name carrying `h` (the book printed its heading bullet before it) is a monument
the volume treats rather than mentions. The app presents them as candidates and
says so.
"""

import json
import re
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "ndl-entities.json"
NDL = HERE / "ndl-books.json"
IA = HERE / "ia-books.json"
ANCHORS = HERE / "ia-anchors.tsv"
OUT = HERE / "book-entities.json"

KIND = {"inscription": "i", "site": "s", "rubbing": "r"}
SERIES_JA = {"text": "解說", "plates": "圖版", "jin": "金索", "shi": "石索"}

TRIPLE = re.compile(r"(.)\1{2,}")
DOUBLE_RUN = re.compile(r"(.{2,5})\1")
ENUM_ONLY = re.compile(r"^第[一二三四五六七八九十百零〇\d]+[^一-鿿]*[寺廟窟洞塔碑銘]$")


def reject(name):
    if TRIPLE.search(name):
        return "a character repeated three or more times"
    if DOUBLE_RUN.search(name):
        return "a repeated run of two to five characters"
    if len(name) < 4:
        return "fewer than four characters"
    if ENUM_ONLY.match(name):
        return "a bare enumeration"
    return None


def read_anchors(volumes):
    """Leaves someone opened and read, from ia-anchors.tsv.

    These are not OCR: each is a heading a person read off the leaf. They enter
    the same index so a record's panel shows the woodcut witness beside the
    photographs, and they carry `src: "anchor"` and the date so the difference
    is never lost.
    """
    if not ANCHORS.exists():
        return []
    ia = {}
    if IA.exists():
        for i in json.loads(IA.read_text(encoding="utf-8"))["items"]:
            ia[i["identifier"]] = i
    out, ix = [], {}
    for line in ANCHORS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        f = line.split("\t")
        if len(f) < 7:
            continue
        ident, scan, zh, en, kind, shows, verified = (x.strip() for x in f[:7])
        also = [x.strip() for x in (f[7] if len(f) > 7 else "").split(";") if x.strip()]
        if ident not in ix:
            b = ia.get(ident, {})
            ser = SERIES_JA.get(b.get("series", ""), b.get("series", ""))
            part = " ".join(x for x in [ser, str(b.get("vol", ""))] if x)
            ix[ident] = len(volumes)
            volumes.append({
                "pid": ident,
                "citekey": b.get("citekey", ""),
                "title": b.get("work_title", ""),
                "series": b.get("series", ""),
                "series_ja": SERIES_JA.get(b.get("series", ""), ""),
                "vol": b.get("vol", ""),
                "label": " ".join(x for x in [b.get("work_title", ""), part] if x) or ident,
                "canvases": b.get("canvases", 0),
                "item_url": f"https://archive.org/details/{ident}",
                "url_template": f"https://archive.org/details/{ident}/page/n{{n}}/mode/1up",
                "unit": "leaf",
                "source": "ia",
                "embed": True,
            })
        out.append({"n": zh, "k": KIND.get(kind, "i"), "m": 1, "h": 1,
                    "v": [[ix[ident], [int(scan)]]], "a": also,
                    "en": en, "shows": shows, "src": "anchor", "verified": verified})
    return out


def main():
    if not SRC.exists():
        print("  ! ndl-entities.json missing; run fetch_ndl_entities.py first")
        return
    src = json.loads(SRC.read_text(encoding="utf-8"))
    books = {i["pid"]: i for i in json.loads(NDL.read_text(encoding="utf-8"))["items"]}

    volumes, vol_ix = [], {}
    for it in src["items"]:
        pid = it["pid"]
        b = books.get(pid, {})
        ja = SERIES_JA.get(it.get("series", ""), "")
        vol_ix[pid] = len(volumes)
        volumes.append({
            "pid": pid,
            "citekey": it.get("citekey", ""),
            "title": b.get("work_title", ""),
            "series": it.get("series", ""),
            "series_ja": ja,
            "vol": it.get("vol", ""),
            "label": " ".join(x for x in [b.get("work_title", ""), ja, str(it.get("vol", ""))] if x),
            "canvases": it.get("canvases", 0),
            "item_url": f"https://dl.ndl.go.jp/pid/{pid}",
            "url_template": f"https://dl.ndl.go.jp/pid/{pid}/1/{{n}}",
            "unit": "frame",
            "source": "ndl",
            "embed": bool(b.get("embed")),
        })

    merged, dropped = {}, {}
    for it in src["items"]:
        vi = vol_ix[it["pid"]]
        for e in it["entities"]:
            why = reject(e["name"])
            if why:
                dropped[why] = dropped.get(why, 0) + 1
                continue
            m = merged.setdefault(e["name"], {"n": e["name"], "k": KIND[e["kind"]],
                                              "m": 0, "h": 0, "v": []})
            m["m"] += e["mentions"]
            m["h"] = m["h"] or (1 if e["heading"] else 0)
            m["v"].append([vi, e["frames"][:12]])

    anchors = read_anchors(volumes)
    for a in anchors:
        v = [[x[0], list(x[1])] for x in a["v"]]
        m = merged.get(a["n"])
        if m is None:
            m = dict(a)
            m["v"] = v
            merged[a["n"]] = m
        else:                                # a name the OCR also yielded
            m["v"].extend(v)
            m["h"] = 1
            for k in ("en", "shows", "src", "verified"):
                m.setdefault(k, a.get(k))

    ents = sorted(merged.values(), key=lambda e: (e["k"], -len(e["v"]), -e["m"], e["n"]))
    kept = {}
    for e in ents:
        kept[e["k"]] = kept.get(e["k"], 0) + 1

    payload = {
        "generated": time.strftime("%Y-%m-%d"),
        "anchors": len(anchors),
        "source": src.get("source", ""),
        "note": ("Candidate names read out of the OCR of two 1930s photographic surveys, "
                 "filtered for OCR noise. Not an authority list and not matched to the "
                 "catalogue: a match shown in the app is a suggestion for a reader to judge. "
                 "`h` marks a name the book printed its heading bullet before, which is a "
                 "monument the volume treats rather than mentions in passing."),
        "keys": {"n": "name", "k": "i inscription | s site | r rubbing",
                 "m": "mentions across the set", "h": "1 where the book heads a section with it",
                 "v": "[volume index, frames]"},
        "volumes": volumes,
        "kept": kept,
        "dropped": dropped,
        "entities": ents,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    size = OUT.stat().st_size
    print(f"{OUT.name}: {len(ents)} names over {len(volumes)} volumes, {size/1024:.0f} KB")
    print("  kept:    " + ", ".join(f"{k} {v}" for k, v in sorted(kept.items())))
    print("  dropped: " + ", ".join(f"{v} {k}" for k, v in sorted(dropped.items(), key=lambda x: -x[1])))
    if anchors:
        print(f"  plus {len(anchors)} leaves read by hand from ia-anchors.tsv")
    heads = sum(1 for e in ents if e["h"])
    multi = sum(1 for e in ents if len(e["v"]) >= 2)
    print(f"  of those: {heads} carry the heading bullet, {multi} appear in two or more volumes")


if __name__ == "__main__":
    main()
