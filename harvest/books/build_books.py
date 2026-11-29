#!/usr/bin/env python3
"""Merge the two harvests into the file the app reads.

    python3 fetch_toyobunko.py
    python3 fetch_ia.py
    python3 fetch_ndl.py
    python3 build_books.py      ->  digitised-books.json   (copy to the app)

One record per WORK, with a volume list under it, because a citation names a
work and a page, not a scan.  Each volume carries up to two resolvable sides:

    toyobunko   better scans, complete sets, a DOI, captions.  embed=false:
                their licence confines use to personal use and requires
                permission for copying, so the app links and opens their own
                viewer in a separate window.
    ia          embed=true.  This is what goes into our own IIIF viewer.
    ndl         National Diet Library, PDM items only, so embed=true as well.
                It holds what Toyo Bunko does not: the Sekino and Tokiwa surveys
                the corpus cites most often.  Its page anchors are the library's
                table of contents, section starts only, so a page that is not a
                section start resolves to the nearest preceding section and says
                so.  See harvest/schemas/ndl.md.

Both sides carry their own page_map, printed label -> position, because the two
platforms photograph different numbers of leaves: Le T'ai Chan is 636 scans at
Toyo Bunko and 632 canvases at IA.  A single shared offset would be wrong.  The
resolver picks the map belonging to the side it is linking to.

PLATES.  The /number/ index turns out to carry them: its cells read "Pl. CLVIII",
"Est. 12", "Fig. 54 bis" beside the plain page numbers, so each kind of printed
label gets its own map (page_map, plate_map, figure_map, roman_map, facing_map)
and a citation is resolved in the map belonging to its unit.  Nothing is
inferred from plate order.  Mission archeologique comes out as a clean
partition, V-3 plates 1-157, V-4 158-326, V-5 327-488 and V-2 544-587, which is
531 of the 587 plates; the rest are not in Toyo Bunko's five volumes.
figure_scans still records which scans carry a figure at all, which supports
"browse the plates of this volume".
"""

import json
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TB = HERE / "toyobunko-books.json"
IA = HERE / "ia-books.json"
NDL = HERE / "ndl-books.json"
OUT = HERE / "digitised-books.json"


def load(path, key):
    if not path.exists():
        print(f"  ! {path.name} missing; run its fetcher first")
        return []
    return json.loads(path.read_text(encoding="utf-8")).get(key, [])


def main():
    tb_vols = load(TB, "volumes")
    ia_items = load(IA, "items")
    ndl_items = load(NDL, "items")

    works = {}

    def work(citekey, title):
        if citekey not in works:
            works[citekey] = {
                "citekey": citekey,
                "work_title": title,
                "volumes": [],
                "ia_items": [],
                "ndl_items": [],
            }
        return works[citekey]

    for v in tb_vols:
        w = work(v["citekey"], v["work_title"])
        w["volumes"].append({
            "volume": v["vol"],
            "label": v.get("label", ""),
            "canvases": v.get("canvases", 0),
            "toyobunko": {
                "shelfmark": v["shelfmark"],
                "vol": v["vol"],
                "doi": v.get("doi", ""),
                "volume_url": v["volume_url"],
                "manifest": v["manifest"],
                "viewer": v["viewer"],
                "page_url_template": v["page_url_template"],
                "figure_curation": v["figure_curation"],
                "embed": False,
                "rights_note": v.get("rights_note", ""),
                "licence_url": v.get("licence_url", ""),
            },
            # One map per kind of printed label, all from the same /number/
            # index.  Mission archeologique's pagination runs on across its two
            # text volumes (V-1 is 1-290, V-2 is 291-614), so a bare page number
            # identifies a volume on its own; the plates are labelled in the
            # same Roman form a citation uses.
            "page_map": v.get("page_map", {}),
            "plate_map": v.get("plate_map", {}),
            "figure_map": v.get("figure_map", {}),
            "roman_map": v.get("roman_map", {}),
            "facing_map": v.get("facing_map", {}),
            "other_labels": v.get("other_labels", {}),
            "page_map_source": v.get("page_map_source", ""),
            "unnumbered_scans": v.get("unnumbered_scans", []),
            "captions": v.get("captions", {}),
            "figure_scans": v.get("figure_scans", []),
        })

    for it in ia_items:
        w = work(it["citekey"], it["work_title"])
        w["ia_items"].append({
            "identifier": it["identifier"],
            # A work split into parallel series names them, so the resolver can
            # tell 石索 3 from 金索 3 instead of taking the third item.
            "series": it.get("series", ""),
            "vol": it.get("vol", ""),
            "details_url": it["details_url"],
            "manifest": it["manifest"],
            "canvas_url_template": it["canvas_url_template"],
            "canvases": it.get("canvases", 0),
            "embed": True,
            "licenseurl": it.get("licenseurl", ""),
            "rights": it.get("rights", "") or it.get("possible_copyright_status", ""),
            "page_map": it.get("page_map", {}),
            "page_map_source": it.get("page_map_source", ""),
            "page_map_verified": it.get("page_map_verified", False),
            "page_map_problem": it.get("page_map_problem", ""),
        })

    for it in ndl_items:
        if not it.get("embed") and not it.get("link_only"):
            continue                      # refused upstream; never reaches the app
        w = work(it["citekey"], it["work_title"])
        w["ndl_items"].append({
            "pid": it["pid"],
            "series": it.get("series", ""),
            "vol": it.get("vol", ""),
            "title": it.get("ndl_title", ""),
            "volume_title": it.get("volume_title", ""),
            "published": it.get("published", ""),
            "canvases": it.get("canvases", 0),
            "doi": it.get("doi", ""),
            "item_url": it["item_url"],
            # A link-only volume has no manifest and must never acquire one: it
            # is the absence that keeps the app from trying to show the images.
            "manifest": it.get("manifest") if it.get("embed") else None,
            "frame_url_template": it.get("frame_url_template", "") if it.get("embed") else "",
            "canvas_url_template": it.get("canvas_url_template", "") if it.get("embed") else "",
            "embed": bool(it.get("embed")),
            "link_only": bool(it.get("link_only")),
            "tier": it.get("tier", ""),
            "access": it.get("access", ""),
            "rights_note": it.get("rights_note", ""),
            # Exact page anchors, and the ordered sections behind them so a page
            # between two anchors can be placed approximately and labelled.
            "page_map": it.get("page_map", {}),
            "page_map_source": it.get("page_map_source", ""),
            "sections": it.get("sections", []),
            # Plate number -> the frame of the passage that discusses it, from
            # this volume's own prose. A plate concordance to the discussion,
            # not to the image: the plate volumes cannot be addressed plate by
            # plate. See harvest/schemas/ndl.md.
            "plate_refs": it.get("plate_refs", {}),
            "plate_refs_source": it.get("plate_refs_source", ""),
            "plate_refs_count": it.get("plate_refs_count", 0),
            "plate_volume_pid": it.get("plate_volume_pid", ""),
            "plate_range": it.get("plate_range", []),
            "toc_checked_pages": it.get("toc_checked_pages", 0),
            "toc_agree": it.get("toc_agree", True),
        })

    records = sorted(works.values(), key=lambda w: w["citekey"])

    tb_pages = sum(len(v["page_map"]) for w in records for v in w["volumes"])
    tb_plates = sum(len(v["plate_map"]) for w in records for v in w["volumes"])
    tb_figs = sum(len(v["figure_map"]) for w in records for v in w["volumes"])
    ia_pages = sum(len(i["page_map"]) for w in records for i in w["ia_items"])
    ia_bad = [i["identifier"] for w in records for i in w["ia_items"]
              if not i["page_map_verified"]]
    no_doi = [f"{v['toyobunko']['shelfmark']}/{v['volume']}"
              for w in records for v in w["volumes"] if not v["toyobunko"]["doi"]]
    embeddable = [i["identifier"] for w in records for i in w["ia_items"] if i["embed"]]
    tb_embed = [v["toyobunko"]["shelfmark"] for w in records for v in w["volumes"]
                if v["toyobunko"]["embed"]]
    ndl_vols = [i for w in records for i in w["ndl_items"]]
    ndl_anchors = sum(len(i.get("page_map") or {}) for i in ndl_vols)
    ndl_open = [i for i in ndl_vols if i["embed"]]
    ndl_link = [i for i in ndl_vols if i.get("link_only")]
    ndl_plates = sum(len(i.get("plate_refs") or {}) for i in ndl_vols)
    ndl_bad = [i["pid"] for i in ndl_open if not i.get("toc_agree", True)]
    # The two standing checks. An embeddable volume must be PDM, and a link-only
    # volume must carry no manifest: between them they are what stops a closed
    # item's images from ever being requested.
    ndl_closed = [i["pid"] for i in ndl_open if i["access"] != "PDM"]
    ndl_leaky = [i["pid"] for i in ndl_link if i["manifest"] or i["embed"]]

    payload = {
        "generated": time.strftime("%Y-%m-%d"),
        "note": ("Resolvable page references into digitised books. Toyo Bunko is "
                 "metadata and links only (embed=false, personal-use licence); "
                 "Internet Archive is embeddable (embed=true); the NDL has both, "
                 "PDM volumes embeddable and 図書館・個人送信対象 volumes link-only, "
                 "the latter carrying no manifest at all."),
        "count_works": len(records),
        "count_volumes": sum(len(w["volumes"]) for w in records),
        "count_ia_items": sum(len(w["ia_items"]) for w in records),
        "count_ndl_items": len(ndl_vols),
        "works": records,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"{OUT.name}: {len(records)} works | "
          f"{payload['count_volumes']} Toyo Bunko volumes | "
          f"{payload['count_ia_items']} IA items | "
          f"{len(ndl_vols)} NDL volumes")
    print(f"  resolvable printed pages: {tb_pages} Toyo Bunko, {ia_pages} IA")
    print(f"  resolvable plates: {tb_plates} | figures: {tb_figs} (Toyo Bunko index)")
    print(f"  embeddable: {len(embeddable)} IA items; Toyo Bunko embeddable: {len(tb_embed)} "
          f"(must be 0)")
    print(f"  NDL: {len(ndl_open)} embeddable, {len(ndl_link)} link-only | {ndl_anchors} exact "
          f"page anchors | {ndl_plates} plates placed in their discussion")
    print(f"  embeddable NDL volumes that are not PDM: {len(ndl_closed)} (must be 0); "
          f"link-only volumes carrying a manifest: {len(ndl_leaky)} (must be 0)")
    if ndl_bad:
        print(f"  NDL volumes whose two tables of contents disagree: {', '.join(ndl_bad)}")
    if ia_bad:
        print(f"  IA items with no usable page map: {', '.join(ia_bad)}")
    if no_doi:
        print(f"  volumes without a DOI: {', '.join(no_doi)}")


if __name__ == "__main__":
    main()
