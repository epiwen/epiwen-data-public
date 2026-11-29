#!/usr/bin/env python3
"""Harvest page concordances and rights from Internet Archive book scans.

    python3 fetch_ia.py  ->  ia-books.json

WHY IA AS WELL AS TOYO BUNKO.  Toyo Bunko has the better scans and the more
complete sets, but its licence confines use to personal use and requires
permission for copying, so the app links out rather than embedding.  Internet
Archive asserts nothing of the kind, so IA is the source for images the app
actually embeds in its own IIIF viewer.

THE CONCORDANCE, AND A CORRECTION.  The obvious route, reading canvas labels
from the IIIF manifest, does not work: IA labels canvases with the scan
position, verified on Le T'ai Chan where canvas $200 is labelled "201".  So a
reference to printed page 138 cannot be resolved from the manifest.

It CAN be resolved from <id>_scandata.xml, which IA publishes for scanned books:

    <page leafNum="13">
        <pageType>Chapter</pageType>
        <addToAccessFormats>true</addToAccessFormats>
        <pageNumber>1</pageNumber>
    </page>

leafNum is 0-based over every photographed leaf, including colour cards and
other leaves that IA drops from the derived formats (addToAccessFormats =
false).  The IIIF manifest contains only the INCLUDED leaves, so:

    canvas index = how many included leaves precede this one

and the canvas URI is  https://iiif.archive.org/iiif/<id>$<index>/canvas .

The build asserts that the number of included leaves equals the manifest's
canvas count.  When they disagree the mapping is not trustworthy, and the
record is written with page_map_verified = false so the resolver can fall back
to linking the item instead of a page.
"""

import json
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEEDS = HERE / "seeds.tsv"
OUT = HERE / "ia-books.json"

UA = "epiwen-harvest/0.1 (+https://github.com/epiwen/epiweb)"
PAUSE = 0.5
socket.setdefaulttimeout(60)

LEAF = re.compile(r'<page\s+leafNum="(\d+)"\s*>(.*?)</page>', re.S)


def get(url, binary=False, tries=3):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req) as r:
                raw = r.read()
            return raw if binary else raw.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            if attempt == tries - 1:
                print(f"    ! HTTP {e.code} {url}", file=sys.stderr)
                return None
        except Exception as e:
            if attempt == tries - 1:
                print(f"    ! {type(e).__name__} {url}", file=sys.stderr)
                return None
        time.sleep(2 * (attempt + 1))
    return None


def tag(block, name):
    m = re.search(r"<" + name + r">([^<]*)</" + name + r">", block)
    return (m.group(1) or "").strip() if m else ""


def concordance(ident, files):
    """printed label -> 0-based canvas index, from scandata."""
    name = next((f["name"] for f in files
                 if f.get("name", "").endswith("_scandata.xml")), None)
    if not name:
        return {}, {}, 0, 0, "no scandata file in the item"

    raw = get(f"https://archive.org/download/{ident}/{urllib.parse.quote(name)}")
    if not raw:
        return {}, {}, 0, 0, f"scandata {name} unreadable"

    leaves = LEAF.findall(raw)
    pages, types, included = {}, {}, 0
    for leaf_num, block in leaves:
        if tag(block, "addToAccessFormats").lower() == "false":
            continue                      # dropped from the derived formats
        idx = included                    # 0-based canvas index
        included += 1
        label = tag(block, "pageNumber")
        ptype = tag(block, "pageType")
        if ptype:
            types.setdefault(ptype, 0)
            types[ptype] += 1
        if label:
            pages.setdefault(label, idx)  # first wins; plates often restart at 1
    return pages, types, len(leaves), included, ""


def item(ident, citekey, title, series="", vol=""):
    print(f"  {ident}" + (f"  [{series} {vol}]" if series or vol else ""))
    rec = {
        "citekey": citekey,
        "work_title": title,
        "identifier": ident,
        # A work split into parallel parts names them here, exactly as the NDL
        # side does, so the resolver can send 石索 3 to the right volume instead
        # of to the third item in the list.
        "series": series,
        "vol": vol,
        "details_url": f"https://archive.org/details/{ident}",
        "manifest": f"https://iiif.archive.org/iiif/{ident}/manifest.json",
        "canvas_url_template": f"https://iiif.archive.org/iiif/{ident}${{index}}/canvas",
        "embed": True,
    }

    meta = get(f"https://archive.org/metadata/{ident}")
    md, files = {}, []
    if meta:
        try:
            parsed = json.loads(meta)
            md = parsed.get("metadata", {}) or {}
            files = parsed.get("files", []) or []
        except ValueError:
            pass
    time.sleep(PAUSE)

    rec["ia_title"] = md.get("title", "")
    rec["year"] = md.get("year", "") or md.get("date", "")
    rec["licenseurl"] = md.get("licenseurl", "")
    rec["rights"] = md.get("rights", "")
    rec["possible_copyright_status"] = md.get("possible-copyright-status", "")
    rec["scanner_institution"] = md.get("contributor", "") or md.get("sponsor", "")

    pages, types, leaves, included, problem = concordance(ident, files)
    time.sleep(PAUSE)

    man = get(rec["manifest"])
    canvases = 0
    if man:
        try:
            m = json.loads(man)
            canvases = len(m.get("items", [])) or len(
                (m.get("sequences") or [{}])[0].get("canvases", []))
        except ValueError:
            pass
    time.sleep(PAUSE)

    rec["canvases"] = canvases
    rec["leaves_total"] = leaves
    rec["leaves_included"] = included
    rec["page_map"] = pages
    rec["page_types"] = types
    rec["page_map_source"] = f"ia:{ident}_scandata.xml"
    # The self-check: included leaves must equal the manifest's canvases, or the
    # index arithmetic is off and page links would silently land on the wrong leaf.
    rec["page_map_verified"] = bool(pages) and included == canvases and canvases > 0
    if problem:
        rec["page_map_problem"] = problem
    elif rec["page_map_verified"]:
        rec["page_map_problem"] = ""
    elif not pages:
        # Google and DLI scans routinely ship scandata with no <pageNumber> at
        # all, so the leaf counts can agree while there is nothing to map.
        rec["page_map_problem"] = "scandata carries no pageNumber values"
    elif canvases == 0:
        rec["page_map_problem"] = "manifest unreadable or empty"
    else:
        rec["page_map_problem"] = (
            f"included leaves {included} != manifest canvases {canvases}")

    flag = "ok" if rec["page_map_verified"] else "UNVERIFIED"
    print(f"    canvases {canvases:>4} | leaves {leaves:>4} incl {included:>4} "
          f"| pages {len(pages):>4} | {flag}"
          + (f" ({rec['page_map_problem']})" if rec["page_map_problem"] else ""))
    print(f"    rights: {rec['licenseurl'] or rec['possible_copyright_status'] or '(none stated)'}")
    return rec


def read_seeds():
    rows = []
    for line in SEEDS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("citekey\t"):
            continue
        parts = line.split("\t")
        if len(parts) >= 5:
            rows.append(parts)
    return rows


def main():
    out = []
    for parts in read_seeds():
        citekey, title, ia_ids = parts[0], parts[1], parts[4]
        ids = [i.strip() for i in ia_ids.split(",") if i.strip() not in ("", "-")]
        if not ids:
            continue
        print(f"{citekey}  {title}")
        for spec in ids:
            # "id" or "id@series:vol" — the second form for a work whose volumes
            # are parallel parts, such as 金石索's 金索 1-6 beside 石索 1-6.
            ident, _, part = spec.partition("@")
            series, _, vol = part.partition(":")
            out.append(item(ident, citekey, title, series, vol))
    payload = {
        "generated": time.strftime("%Y-%m-%d"),
        "source": "Internet Archive",
        "note": ("Page concordances read from <id>_scandata.xml, not from canvas labels, "
                 "which carry the scan position only. embed=true: IA states no "
                 "restriction on these public-domain scans."),
        "count": len(out),
        "items": out,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{OUT.name}: {len(out)} items")


if __name__ == "__main__":
    main()
