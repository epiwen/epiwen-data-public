#!/usr/bin/env python3
"""What these volumes actually document: inscriptions, sites, rubbings.

    python3 fetch_ndl_entities.py      ->  ndl-entities.json

The two Sekino and Tokiwa surveys are the standard photographic record of
Chinese monuments, and the corpus cites them. Knowing which stele, cave or
rubbing each volume treats, and on which frame, is what lets a record in the
catalogue reach the survey's own treatment of it.

HOW IT READS THEM. The NDL full-text search returns, for a keyword, every frame
whose OCR contains it with the surrounding characters. A monument's name is the
run of Han characters ending at its classifying word:

    漢韓勅造孔廟禮器碑        a stele
    興隆寺僧九寶等造像         a votive image
    冥福寺經幢              a dharani pillar

Japanese prose bounds that run with kana and punctuation, which is what keeps
the name from swallowing the previous sentence. A plate caption carries no kana
at all, so a name taken from a caption page is marked and capped.

THE BULLET. The books print a mark before each monument heading, and the OCR
reads it inconsistently as 關, 當, 常, 開 or 闘. It is not part of any name, so
it is stripped; but it is a useful signal, because a name carrying it is a
heading in the book rather than a passing mention, and that is recorded as
`heading: true`.

WHAT IS AND IS NOT CLAIMED. These are candidates read out of OCR, not an
authority list. A name is kept only when something precedes the classifying
word, when it is at least three characters, and when what precedes is more than
a bare dynasty or qualifier (漢碑, 古碑, 小碑 and the like are dropped as
generic). Frequency and the heading flag are recorded so a reader can judge.
Nothing here is matched against the catalogue automatically: that is a decision
about identity, and it belongs to a person.
"""

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
NDL = HERE / "ndl-books.json"
OUT = HERE / "ndl-entities.json"

UA = "epiwen-harvest (https://github.com/epiwen/epiweb)"
PAUSE = 0.45
TOC_FACET = "https://dl.ndl.go.jp/api/meta/search/toc/facet/{pid}"
FULLTEXT = "https://dl.ndl.go.jp/api/fulltext/search"

HAN = "㐀-䶿一-鿿豈-﫿"
TAIL_RUN = re.compile("[" + HAN + "]{1,16}$")

# The OCR's readings of the bullet the books print before a monument heading.
BULLET = "關當常開闘"          # 關 當 常 開 闘

# A stem that is only one of these says nothing: 漢碑 is "a Han stele", not a name.
GENERIC = {
    "漢", "魏", "晋", "唐", "宋", "元", "明", "清",
    "雋", "齊", "周", "秦", "北魏", "東魏", "北齊",
    "古", "小", "大", "又", "此", "同", "本", "該",
    "一", "二", "三", "四", "五", "新", "舊", "全",
    "石", "諸", "各", "其", "上", "下", "前", "後",
}

# classifier -> what kind of thing it names
MARKERS = [
    ("碑", "inscription"),            # 碑
    ("銘", "inscription"),            # 銘
    ("碣", "inscription"),            # 碣
    ("造像", "inscription"),      # 造像
    ("題記", "inscription"),      # 題記
    ("墓誌", "inscription"),      # 墓誌
    ("經幢", "inscription"),      # 經幢
    ("石幢", "inscription"),      # 石幢
    ("畫像石", "inscription"),  # 畫像石
    ("刻經", "inscription"),      # 刻經
    ("摩崖", "inscription"),      # 摩崖
    ("石闕", "inscription"),      # 石闕
    ("石室", "inscription"),      # 石室
    ("寺", "site"),                   # 寺
    ("廟", "site"),                   # 廟
    ("祠", "site"),                   # 祠
    ("觀", "site"),                   # 觀
    ("洞", "site"),                   # 洞
    ("窟", "site"),                   # 窟
    ("塔", "site"),                   # 塔
    ("拓本", "rubbing"),          # 拓本
    ("摐本", "rubbing"),          # 搨本
]


def get(url, body=None, tries=3):
    data = json.dumps(body).encode("utf-8") if body else None
    h = {"User-Agent": UA}
    if body:
        h["Content-Type"] = "application/json"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            return json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == tries - 1:
                return None
        except Exception:
            if i == tries - 1:
                return None
        time.sleep(1.5 * (i + 1))
    return None


def bundle_id(pid):
    d = get(TOC_FACET.format(pid=pid))
    b = (d or {}).get("contentsBundles") or []
    return b[0]["id"] if b else ""


def fulltext(pid, bid, keyword):
    d = get(FULLTEXT, {
        "keyword": keyword, "keywords": [keyword],
        "targets": [{"pid": pid, "bids": [bid]}],
        "mode": "CONTENT", "sort": "CONTENT", "size": 10000,
        "fullTextInterval": False, "ftInterval": 400,
    })
    return (d or {}).get(pid, {}).get("contents", [])


def clean(stem, marker):
    """A candidate name, or None when what precedes the classifier says nothing."""
    heading = False
    while stem and stem[0] in BULLET:
        stem = stem[1:]
        heading = True
    stem = stem.strip()
    if not stem:
        return None, heading
    if stem in GENERIC:
        return None, heading
    # A stem ending in a generic qualifier that is the whole of it, e.g. 又小.
    if all(ch in "".join(GENERIC) for ch in stem) and len(stem) <= 2:
        return None, heading
    name = stem + marker
    if len(name) < 3 or len(name) > 16:
        return None, heading
    return name, heading


def harvest_volume(item):
    pid = item["pid"]
    bid = bundle_id(pid)
    if not bid:
        return {"pid": pid, "problem": "no content bundle"}
    found = {}
    counts = {"inscription": 0, "site": 0, "rubbing": 0}
    raw = 0
    for marker, kind in MARKERS:
        for c in fulltext(pid, bid, marker):
            frame = c["index"] + 1
            for m in c.get("matches", []):
                raw += 1
                r = TAIL_RUN.search(m.get("head") or "")
                name, heading = clean(r.group(0) if r else "", marker)
                if not name:
                    continue
                e = found.setdefault(name, {"name": name, "kind": kind,
                                            "frames": [], "mentions": 0, "heading": False})
                e["mentions"] += 1
                e["heading"] = e["heading"] or heading
                if frame not in e["frames"]:
                    e["frames"].append(frame)
        time.sleep(PAUSE)
    for e in found.values():
        e["frames"].sort()
        counts[e["kind"]] += 1
    return {"pid": pid, "citekey": item["citekey"], "series": item.get("series", ""),
            "vol": item.get("vol", ""), "canvases": item.get("canvases", 0),
            "raw_mentions": raw, "counts": counts,
            "entities": sorted(found.values(), key=lambda e: (-e["mentions"], e["name"]))}


def main():
    if not NDL.exists():
        print("  ! ndl-books.json missing; run fetch_ndl.py first")
        return
    items = [i for i in json.loads(NDL.read_text(encoding="utf-8"))["items"] if i.get("embed")]
    print(f"{len(items)} PDM volumes to read")
    out = []
    for it in items:
        r = harvest_volume(it)
        out.append(r)
        c = r.get("counts") or {}
        print(f"  {r['pid']:>9} {r.get('citekey',''):<24} {r.get('series',''):<6} vol {str(r.get('vol','')):>2} "
              f"| {r.get('raw_mentions',0):>5} mentions -> "
              f"{c.get('inscription',0):>4} inscriptions, {c.get('site',0):>4} sites, "
              f"{c.get('rubbing',0):>3} rubbings", flush=True)
        time.sleep(PAUSE)

    tot = {"inscription": 0, "site": 0, "rubbing": 0}
    names = {"inscription": set(), "site": set(), "rubbing": set()}
    for r in out:
        for e in r.get("entities", []):
            tot[e["kind"]] += 1
            names[e["kind"]].add(e["name"])
    payload = {
        "generated": time.strftime("%Y-%m-%d"),
        "source": "National Diet Library full-text search over the PDM volumes",
        "note": ("Candidate names read out of OCR, not an authority list. A name is the run of "
                 "Han characters ending at a classifying word; the heading bullet is stripped and "
                 "recorded; generic stems are dropped. Nothing is matched to the catalogue here."),
        "volumes": len(out),
        "counts_with_duplicates": tot,
        "distinct": {k: len(v) for k, v in names.items()},
        "items": out,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{OUT.name}: {len(out)} volumes")
    print(f"  per volume: {tot['inscription']} inscription names, {tot['site']} sites, "
          f"{tot['rubbing']} rubbing mentions")
    print(f"  distinct across the set: {len(names['inscription'])} inscriptions, "
          f"{len(names['site'])} sites, {len(names['rubbing'])} rubbings")


if __name__ == "__main__":
    main()
