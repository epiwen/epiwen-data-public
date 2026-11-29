#!/usr/bin/env python3
"""Harvest page concordances from the NII Digital Silk Road / Toyo Bunko archive.

    python3 fetch_toyobunko.py  ->  toyobunko-books.json

WHAT THIS TAKES AND WHY ONLY THIS.  The Toyo Bunko scans are better than the
Internet Archive ones and the sets are more complete (Mission archeologique is
five volumes here and one on IA).  But their licence says:

    "The materials provided on this website cannot be used beyond personal use
     defined by copyright law.  If you are thinking about such usage, please
     contact Toyo Bunko to get permission for copying."
    https://dsr.nii.ac.jp/toyobunko/license/

So this harvester takes METADATA ONLY: the printed-page concordance, the figure
region list, captions where they exist, the DOI and the canvas count.  Those are
finding aids, not reproductions.  No image is fetched, stored or re-served, and
every record is written with embed=false.  Images that the app embeds come from
Internet Archive instead (fetch_ia.py).  The app links out to Toyo Bunko, and
opens their own high-res viewer in a separate window.

URL grammar, all deterministic from shelfmark + volume:

    /toyobunko/<shelf>/V-<n>/                  volume page, carries the DOI
    /toyobunko/<shelf>/V-<n>/manifest.json     IIIF Presentation 2 manifest
    /toyobunko/<shelf>/V-<n>/number/           printed-page index  <- the concordance
    /toyobunko/<shelf>/V-<n>/caption/          caption index (often empty)
    /toyobunko/<shelf>/V-<n>/iiif/graphic.json IIIF curation of figure regions
    /toyobunko/<shelf>/V-<n>/page/NNNN.html.en one page
    /toyobunko/viewer/index.html?pages=<shelf>/V-<n>&lang=en   high-res viewer

THE CONCORDANCE.  /number/ is a grid of cells.  Each cell that corresponds to a
scan is a link whose href carries the SCAN number and whose text carries the
PRINTED page number, with "@" and "-" for covers, blanks and unnumbered front
matter:

    <a href="/toyobunko/III-6-A-2/V-1/page/0017.html.ja" title="17">3</a>

so printed page 3 is scan 17.  That mapping is what makes "Chavannes 1910,
p. 138" resolvable, and it does not exist on the Internet Archive side, whose
canvas labels are scan numbers only.

PLATES.  The /number/ index carries them.  The plate volumes of Mission
archeologique label their leaves "Pl. CLVIII" and so on, in the same Roman
form a citation uses, and La Sculpture sur Pierre labels its plates "Est."
(estampage).  So classify() sorts every printed label into page, plate,
figure, roman (front matter), facing or other, and each kind gets its own
map.  An earlier pass filed all of them into page_map and concluded plates
were not derivable; they are, from this same index.
"""

import json
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://dsr.nii.ac.jp/toyobunko"
HERE = Path(__file__).resolve().parent
SEEDS = HERE / "seeds.tsv"
OUT = HERE / "toyobunko-books.json"

UA = "epiwen-harvest/0.1 (+https://github.com/epiwen/epiweb) metadata only"
PAUSE = 0.7  # be a polite guest on someone else's server
socket.setdefaulttimeout(30)

LICENCE_URL = BASE + "/license/"
RIGHTS_NOTE = ("personal use only; permission required for copying "
               "(https://dsr.nii.ac.jp/toyobunko/license/). "
               "Metadata harvested; images are NOT embedded.")

# a /number/ or /caption/ cell: href carries the scan, link text the printed label
CELL = re.compile(r'<a[^>]*href="[^"]*?/page/(\d+)\.html[^"]*"[^>]*>(.*?)</a>', re.S)
# <div class="doi"> doi: <a href="https://doi.org/10.20676/00000254">10.20676/00000254</a> </div>
DOI = re.compile(r'doi\.org/(10\.\d{4,9}/[^"<>\s]+)', re.I)
CANVAS_REGION = re.compile(r'/canvas/(\d+)(?:#xywh=([\d,]+))?')


def get(url, tries=3):
    """GET a URL as text.  Returns None on a permanent failure."""
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None            # genuinely absent, do not retry
            if attempt == tries - 1:
                print(f"    ! HTTP {e.code} {url}", file=sys.stderr)
                return None
        except Exception as e:
            if attempt == tries - 1:
                print(f"    ! {type(e).__name__} {url}", file=sys.stderr)
                return None
        time.sleep(1.5 * (attempt + 1))
    return None


def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


ROMAN = r"[IVXLCDM]+"
# Plate labels as the volumes actually print them.  Chavannes uses "Pl." in
# Mission archeologique and "Est." (estampage) in La Sculpture sur Pierre.
# Foldouts photographed in halves get -A / -B.
PLATE = re.compile(r"^(?:Pl|Planche|Est|Taf)\.?\s*(" + ROMAN + r"|\d+)\s*"
                   r"(?:-\s*([AB])|\s*(bis))?$", re.I)
FIGURE = re.compile(r"^(?:Fig|Figs|Abb)\.?\s*(\d+)\s*(bis)?$", re.I)
BARE_ROMAN = re.compile(r"^" + ROMAN + r"$", re.I)
FACING = re.compile(r"^Facing\s*(\d+)$", re.I)


def iiif_label(lab):
    """One readable string out of a IIIF label.

    Presentation 2 gives a plain string or a list of {"@value", "@language"}
    dicts; 3 gives {"en": [...]}.  Prefer English, then Japanese, then whatever
    is first, so the register never carries a JSON blob as a volume title.
    """
    if lab is None:
        return ""
    if isinstance(lab, str):
        return lab.strip()
    if isinstance(lab, dict):                      # Presentation 3
        for want in ("en", "none", "ja"):
            if lab.get(want):
                return str(lab[want][0]).strip()
        for v in lab.values():
            if v:
                return str(v[0]).strip()
        return ""
    if isinstance(lab, list):                      # Presentation 2
        vals = [x for x in lab if isinstance(x, dict) and x.get("@value")]
        for want in ("en", "ja"):
            for x in vals:
                if x.get("@language") == want:
                    return str(x["@value"]).strip()
        if vals:
            return str(vals[0]["@value"]).strip()
        if lab and isinstance(lab[0], str):
            return lab[0].strip()
    return ""


def classify(label):
    """Sort a printed label into a kind and a normalised key.

    Kinds seen across the Chavannes volumes:
      page    290 in Mission archeologique V-1, 291-614 in V-2 (pagination runs
              on across the two text volumes)
      plate   Pl. CLVIII ... Pl. CDXLVIII, with -A / -B halves
      figure  Fig. 27, Fig. 40 bis
      roman   front matter paginated i-lv, printed as bare Roman numerals
      facing  an unnumbered leaf facing a numbered page
      other   anything left, including OCR damage such as "Inscription No 3"
    """
    s = (label or "").strip()
    if not s:
        return None, None
    m = PLATE.match(s)
    if m:
        key = m.group(1).upper()
        if m.group(2):
            key += "-" + m.group(2).upper()
        elif m.group(3):
            key += "bis"
        return "plate", key
    m = FIGURE.match(s)
    if m:
        return "figure", m.group(1) + ("bis" if m.group(2) else "")
    if s.isdigit():
        return "page", s
    if BARE_ROMAN.match(s):
        return "roman", s.upper()
    m = FACING.match(s)
    if m:
        return "facing", m.group(1)
    return "other", s


def page_concordance(shelf, vol):
    """Split the printed-label index into one map per kind of label.

    Returns (maps, unnumbered_scans, cell_count) where maps is
    {"page": {...}, "plate": {...}, "figure": {...}, ...}, each label -> scan.
    """
    html = get(f"{BASE}/{shelf}/{vol}/number/")
    if not html:
        return {}, [], 0
    maps, unnumbered = {}, []
    cells = CELL.findall(html)
    for scan, raw in cells:
        n = int(scan)
        label = strip_tags(raw)
        if not label or label in ("@", "-", "&nbsp;"):
            unnumbered.append(n)
            continue
        kind, key = classify(label)
        if not kind:
            unnumbered.append(n)
            continue
        # First wins.  A label can recur: a plate printed across two leaves, or
        # an inserted leaf repeating the facing page's number.
        maps.setdefault(kind, {}).setdefault(key, n)
    return maps, unnumbered, len(cells)


# The caption index is a three-column table, not the href-plus-text grid the
# /number/ index uses: the scan is in the link, the printed label ("Fig. 1.",
# "Est. 12") in the next cell and the caption itself in a CAPMAIN span.
CAPROW = re.compile(
    r'<tr[^>]*>\s*<td[^>]*>.*?page/(\d+)\.html[^<]*</a>.*?</td>\s*'
    r'<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>',
    re.S | re.I)


def label_value(key):
    """The number a printed label stands for, Roman or Arabic, or None."""
    base = re.split(r"[-]", key)[0].replace("bis", "").strip()
    if base.isdigit():
        return int(base)
    if base and all(c in "IVXLCDM" for c in base.upper()):
        m = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
        total = prev = 0
        for ch in reversed(base.upper()):
            v = m.get(ch, 0)
            total += -v if v < prev else v
            prev = max(prev, v)
        return total or None
    return None


def captions(shelf, vol):
    """{scan: {label, text}} from the caption index.

    Worth more than its name suggests: for Le T'ai Chan the index labels 107
    figures where the printed-page grid labels 11, so the figure concordance
    comes mostly from here.
    """
    html = get(f"{BASE}/{shelf}/{vol}/caption/")
    if not html:
        return {}
    out = {}
    for scan, label, text in CAPROW.findall(html):
        # The cell leads with a bracketed kind, "[Figure]" or "[Photo]" or
        # "[Map]", before the printed label.
        lab = re.sub(r"^\s*\[[^\]]*\]\s*", "", strip_tags(label)).strip()
        txt = strip_tags(text).strip()
        if not lab and not txt:
            continue
        out[str(int(scan))] = {"label": lab, "text": txt}
    return out


def figure_scans(shelf, vol):
    """Scans carrying figures, from the IIIF curation.  Entries are bare canvas
    URIs with #xywh regions and no labels, so this is a page list, not a plate
    map."""
    raw = get(f"{BASE}/{shelf}/{vol}/iiif/graphic.json")
    if not raw:
        return [], 0
    try:
        data = json.loads(raw)
    except ValueError:
        return [], 0
    members = []
    for sel in data.get("selections", []):
        members += sel.get("canvases", []) or []
    scans, regions = set(), 0
    for m in members:
        uri = m if isinstance(m, str) else (m.get("@id") or m.get("id") or "")
        hit = CANVAS_REGION.search(uri)
        if hit:
            scans.add(int(hit.group(1)))
            regions += 1
    return sorted(scans), regions


def volume(shelf, vol):
    print(f"  {shelf}/{vol}")
    rec = {
        "shelfmark": shelf,
        "vol": vol,
        "volume_url": f"{BASE}/{shelf}/{vol}/",
        "manifest": f"{BASE}/{shelf}/{vol}/manifest.json",
        "viewer": f"{BASE}/viewer/index.html?pages={shelf}/{vol}&lang=en",
        "page_url_template": f"{BASE}/{shelf}/{vol}/page/{{scan:04d}}.html.en",
        "figure_curation": f"{BASE}/{shelf}/{vol}/iiif/graphic.json",
        "embed": False,
        "rights_note": RIGHTS_NOTE,
        "licence_url": LICENCE_URL,
    }

    vol_page = get(rec["volume_url"]) or ""
    doi = DOI.search(vol_page)
    # The DOI is per work (all five Mission archeologique volumes share
    # 10.20676/00000254), not per volume.  Recorded as found.
    rec["doi"] = doi.group(1) if doi else ""
    time.sleep(PAUSE)

    man = get(rec["manifest"])
    rec["canvases"] = 0
    rec["label"] = ""
    if man:
        try:
            m = json.loads(man)
            seqs = m.get("sequences") or []
            rec["canvases"] = len(seqs[0].get("canvases", [])) if seqs else len(m.get("items", []))
            rec["label"] = iiif_label(m.get("label"))
        except ValueError:
            pass
    time.sleep(PAUSE)

    maps, unnumbered, cells = page_concordance(shelf, vol)
    rec["page_map"] = maps.get("page", {})
    rec["plate_map"] = maps.get("plate", {})
    rec["figure_map"] = maps.get("figure", {})
    rec["roman_map"] = maps.get("roman", {})
    rec["facing_map"] = maps.get("facing", {})
    rec["other_labels"] = maps.get("other", {})
    rec["unnumbered_scans"] = unnumbered
    rec["page_map_cells"] = cells
    rec["page_map_source"] = f"toyobunko:{shelf}/{vol}/number/"
    time.sleep(PAUSE)

    rec["captions"] = captions(shelf, vol)
    # Fold the caption index's labels into the concordances, but only where the
    # printed-page grid is silent about that NUMBER, not merely about that
    # spelling.  The two indexes can count differently: in La Sculpture sur
    # Pierre the grid's "Est. 7" is scan 160 while the captions' "PLANCHE VII"
    # is scan 164, and they drift by four from plate 7 on.  Two series, not two
    # spellings of one, so a caption that would contradict the grid is kept out
    # of the map and reported.
    added, clash = 0, []
    for scan, cap in sorted(rec["captions"].items(), key=lambda kv: int(kv[0])):
        kind, key = classify(cap["label"].rstrip("."))
        if not key:
            continue
        m = rec.setdefault(kind + "_map", {})
        if key in m:
            continue
        want = label_value(key)
        taken = {k: v for k, v in m.items() if want is not None and label_value(k) == want}
        if taken:
            if int(scan) not in taken.values():
                clash.append({"label": key, "caption_scan": int(scan), "grid": taken})
            continue
        m[key] = int(scan)
        added += 1
    rec["caption_map_added"] = added
    rec["caption_grid_clashes"] = clash
    time.sleep(PAUSE)

    figs, regions = figure_scans(shelf, vol)
    rec["figure_scans"] = figs
    rec["figure_regions"] = regions
    time.sleep(PAUSE)

    print(f"    canvases {rec['canvases']:>4} | pages {len(rec['page_map']):>4} "
          f"| plates {len(rec['plate_map']):>4} | figs {len(rec['figure_map']):>3} "
          f"| roman {len(rec['roman_map']):>3} | other {len(rec['other_labels']):>3} "
          f"| doi {rec['doi'] or '-'}")
    return rec


def read_seeds():
    rows = []
    for line in SEEDS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("citekey\t"):
            continue
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        rows.append(parts)
    return rows


def main():
    out = []
    for parts in read_seeds():
        citekey, title, shelf, vols = parts[0], parts[1], parts[2], parts[3]
        if shelf in ("", "-"):
            continue
        print(f"{citekey}  {title}")
        for vol in [v.strip() for v in vols.split(",") if v.strip() not in ("", "-")]:
            rec = volume(shelf, vol)
            rec["citekey"] = citekey
            rec["work_title"] = title
            out.append(rec)
    payload = {
        "generated": time.strftime("%Y-%m-%d"),
        "source": "NII Digital Silk Road / Digital Archive of Toyo Bunko Rare Books",
        "licence": LICENCE_URL,
        "note": ("Metadata only: page concordances, figure page lists, captions, DOIs. "
                 "No images are fetched or stored. embed=false on every record."),
        "count": len(out),
        "volumes": out,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{OUT.name}: {len(out)} volumes")


if __name__ == "__main__":
    main()
