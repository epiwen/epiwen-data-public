#!/usr/bin/env python3
"""National Diet Library Digital Collections: the volumes the corpus actually cites.

    python3 fetch_ndl.py        ->  ndl-books.json

Toyo Bunko is a Silk Road archive and holds Chavannes but neither Sekino nor
Tokiwa.  The works our own records cite most often, 支那文化史蹟 and 支那佛教史蹟,
are at the NDL instead, and the complete 24 volumes of the former are served as
PDM.

RIGHTS, and this one is the opposite of Toyo Bunko's.  Each manifest carries an
"Access Restrictions" field.  PDM means Public Domain Mark: the images may be
embedded, so these volumes go into the app's own IIIF viewer like the Internet
Archive's.  Everything else (国立国会図書館内限定, 図書館・個人送信) is refused
outright rather than linked, because a link the reader cannot open is worse than
no link.  The newer digitisation of 支那文化史蹟 (pids 1466xxxx) is exactly that
case, which is why the seeds name the older PDM pids.

THE CONCORDANCE, and it is weaker than Toyo Bunko's, so it is reported as what
it is.  Canvas labels are コマ番号, the frame position, like the Internet
Archive's.  What the library does give is its own table of contents, in the
manifest's `structures` and again in the Lab book API, as

    孔子廟/1        (frame 7)
    徂徠山 映佛巖/72 (frame 48)

a section name, the printed page it starts on, and the frame.  So:

  * a cited page that IS a section start resolves exactly.  This is the common
    case in our corpus, because a citation of this kind of survey names the
    section about the site.
  * any other page gets the frame of the nearest preceding section, marked
    approximate and carrying that section's name, so the reader can see what
    they were sent to and why.
  * NOTHING is interpolated.  An affine model (frame = page//2 + c) was tested
    against all 65 anchors of 解説 12 and fits perfectly, and then against the
    other eleven text volumes, where it fails badly: 22 of 53 anchors in 解說 7.
    Inserted plates and maps break the spread rhythm.  So the model is not used.

PLATES.  A plate volume cannot be addressed plate by plate, and three routes
were tried before saying so:

  * the plate volumes' own index lists site names with frames, no numbers;
  * a fixed step from plate number to frame, fitted on captions the OCR does
    find on the plates, is refuted outright: in 第十一輯 plate 76 is on frame 85
    and plate 100 on frame 106, so the step drifts;
  * the plate numbers ARE printed on the plates and the OCR does pick some of
    them up, but a search for "75" is a substring search that hits noise on
    dozens of frames, and the clean cases are too few to build on.

What the books DO state is which plates show what, in the text volume's prose:

    徂徠山 映佛巖(圖版第七十五、七十六)

So `plate_refs` on a text volume maps a plate number to the frame of the
passage that discusses it, with the caption where the sentence carries one.
That is a plate concordance to the discussion, not to the image, and the
resolver labels it as such.  Across 支那文化史蹟 it places 1326 plate numbers.

The extraction is bounded by the plate volume's own frame count, since a plate
number cannot exceed the leaves the volume has.  The check that it is reading
real enumerations and not stray numerals is that the numbers come out running
from 1 to about 120 per volume with almost no gaps, against a frame count
consistently six to ten higher, which is the front matter.
"""

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEEDS = HERE / "ndl-seeds.tsv"
OUT = HERE / "ndl-books.json"

UA = "epiwen-harvest (https://github.com/epiwen/epiweb)"
PAUSE = 0.7
MANIFEST = "https://dl.ndl.go.jp/api/iiif/{pid}/manifest.json"
LAB = "https://lab.ndl.go.jp/dl/api/book/{pid}"
ITEM_URL = "https://dl.ndl.go.jp/pid/{pid}"
FRAME_URL = "https://dl.ndl.go.jp/pid/{pid}/1/{frame}"
CANVAS = "https://dl.ndl.go.jp/api/iiif/{pid}/canvas/{frame}"
TOC_FACET = "https://dl.ndl.go.jp/api/meta/search/toc/facet/{pid}"
FULLTEXT = "https://dl.ndl.go.jp/api/fulltext/search"

# Only this one may be embedded.  Anything else is a refusal, not a link.
OPEN = "PDM"

# The library states the tier in dcterms:accessRights, served by NDL Search's
# OAI-PMH endpoint.  It is the only machine-readable statement of it: for an item
# that is not openly served the IIIF manifest answers {"checkResult": "NG"} and
# says nothing about why.
OAI = ("https://ndlsearch.ndl.go.jp/api/oaipmh?verb=GetRecord&metadataPrefix=dcndl"
       "&identifier=oai:ndlsearch.ndl.go.jp:R100000039-I{pid}")
RIGHT_OPEN = "インターネット公開"          # anyone, anywhere
RIGHT_SEND = "図書館・個人送信対象"        # a registered NDL user, from home
RIGHT_INHOUSE = "国立国会図書館内限定公開"  # inside the library only


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None                      # never retry a 404
            if i == tries - 1:
                raise
        except Exception:
            if i == tries - 1:
                raise
        time.sleep(1.5 * (i + 1))
    return None


# A plate reference in the prose: a caption, then the plates that show it.
# "徂徠山 映佛巖(圖版第七十五、七十六)" is the whole of the evidence used.
CAPTION = re.compile(r"([\u4e00-\u9fff]{2,14})\s*[(\uff08]$")
PLATE_NUM = re.compile(r"\u7b2c?([\u3007\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e]{1,6})")
# An enumeration runs over numerals, 第 and 至, separators and a plate's
# bracketed sub-number; the first character outside that set ends it.
ENUM = re.compile("^[\u3007\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e"
                  "\u7b2c\u81f3\\s,\uff0c\u3001\u30fb\u00b70-9()\uff08\uff09]+")
CJK_DIGIT = {"\u3007": 0, "\u4e00": 1, "\u4e8c": 2, "\u4e09": 3, "\u56db": 4,
             "\u4e94": 5, "\u516d": 6, "\u4e03": 7, "\u516b": 8, "\u4e5d": 9}


def cjk_num(s):
    if not s or any(c not in CJK_DIGIT and c not in "\u5341\u767e" for c in s):
        return None
    if "\u767e" not in s and "\u5341" not in s:
        v = 0
        for c in s:
            v = v * 10 + CJK_DIGIT[c]
        return v or None
    total, cur = 0, 0
    for c in s:
        if c in CJK_DIGIT:
            cur = CJK_DIGIT[c]
        elif c == "\u5341":
            total += (cur or 1) * 10
            cur = 0
        elif c == "\u767e":
            total += (cur or 1) * 100
            cur = 0
    return (total + cur) or None


def bundle_id(pid):
    """The content bundle the full-text search addresses."""
    body = get(TOC_FACET.format(pid=pid))
    if not body:
        return ""
    d = json.loads(body)
    bundles = d.get("contentsBundles") or []
    return bundles[0]["id"] if bundles else ""


def frame_count(pid):
    """How many images the item has, from the TOC facet API.

    That endpoint answers for a restricted item, where the manifest does not, so
    a link-only volume can still state its size.
    """
    body = get(TOC_FACET.format(pid=pid))
    if not body:
        return 0
    bundles = (json.loads(body).get("contentsBundles") or [])
    return len(bundles[0].get("contents") or []) if bundles else 0


def fulltext(pid, bid, keyword):
    """Every frame of one item whose OCR contains the keyword, with context."""
    payload = json.dumps({
        "keyword": keyword, "keywords": [keyword],
        "targets": [{"pid": pid, "bids": [bid]}],
        "mode": "CONTENT", "sort": "CONTENT", "size": 10000,
        "fullTextInterval": False, "ftInterval": 400,
    }).encode("utf-8")
    req = urllib.request.Request(FULLTEXT, data=payload, headers={
        "User-Agent": UA, "Content-Type": "application/json"})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace"))
    except Exception:
        return []
    return d.get(pid, {}).get("contents", [])


def plate_references(text_pid, bid, cap_max):
    """{plate number: {frame, caption}} out of the text volume's own prose."""
    out, refs = {}, 0
    for c in fulltext(text_pid, bid, "\u5716\u7248"):
        for m in c.get("matches", []):
            em = ENUM.match(m.get("tail") or "")
            if not em:
                continue
            nums = [n for n in (cjk_num(x) for x in PLATE_NUM.findall(em.group(0)))
                    if n and 1 <= n <= cap_max]
            if not nums:
                continue
            refs += 1
            nm = CAPTION.search(m.get("head") or "")
            cap = nm.group(1) if nm else ""
            for n in nums:
                # First mention wins: later ones are cross-references back to it.
                # The full-text index is 0-based while frames are 1-based, checked
                # against the table of contents: 孔子廟 p.1 is index 6 and frame 7.
                out.setdefault(str(n), {"frame": c["index"] + 1, "caption": cap})
    return out, refs


def seeds():
    rows = []
    for line in SEEDS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 5:
            print(f"  ! malformed seed line, skipped: {line[:60]}")
            continue
        citekey, title, series, vol, pid = parts
        rows.append({"citekey": citekey, "work_title": title,
                     "series": series, "vol": vol, "pid": pid})
    return rows


def sections_from_structures(manifest):
    """[(label, page or None, frame)] out of the manifest's own table of contents."""
    out = []
    for st in manifest.get("structures", []):
        label = (st.get("label") or "").strip()
        canvases = st.get("canvases") or []
        if not label or not canvases:
            continue
        tail = canvases[0].rsplit("/", 1)[-1]
        if not tail.isdigit():
            continue
        m = re.search(r"/\s*(\d+)\s*$", label)
        out.append({
            "label": re.sub(r"/\s*\d+\s*$", "", label).strip(),
            "page": int(m.group(1)) if m else None,
            "frame": int(tail),
        })
    return out


def sections_from_lab(doc):
    """The same table of contents from the Lab API: '孔子廟/1  (0007.jp2)'.

    A second, independently served witness to the same thing.  Used to check the
    manifest rather than to replace it.
    """
    out = []
    for entry in doc.get("index") or []:
        m = re.search(r"\((\d+)\.jp2\)\s*$", entry)
        if not m:
            continue
        head = entry[: m.start()].strip()
        p = re.search(r"/\s*(\d+)\s*$", head)
        out.append({
            "label": re.sub(r"/\s*\d*\s*$", "", head).strip(),
            "page": int(p.group(1)) if p else None,
            "frame": int(m.group(1)),
        })
    return out


def access_tier(pid):
    """open | restricted | inhouse | unknown, in the library's own words.

    An item routinely carries 国立国会図書館内限定公開 and 図書館・個人送信対象
    together, which reads as "in-library, and eligible for transmission". The
    transmission is what decides, because it is what a reader with an account can
    actually open.
    """
    body = get(OAI.format(pid=pid))
    rights = re.findall(r"<dcterms:accessRights>([^<]*)</dcterms:accessRights>", body or "")
    if RIGHT_OPEN in rights:
        return "open", rights
    if RIGHT_SEND in rights:
        return "restricted", rights
    if RIGHT_INHOUSE in rights:
        return "inhouse", rights
    return "unknown", rights


def harvest(seed):
    pid = seed["pid"]
    rec = dict(seed)
    body = get(MANIFEST.format(pid=pid))
    # A refused item answers 200 with {"itemId": ..., "checkResult": "NG"}, so an
    # empty body is not the only way to be told no.
    served = False
    if body:
        try:
            served = bool(json.loads(body).get("sequences"))
        except ValueError:
            served = False
    if not served:
        # No manifest means the item is not openly served. Which of the two
        # closed tiers it is decides whether there is anything worth linking:
        # a 個人送信 volume opens for a reader with an NDL account, and a link to
        # its item page is a real link; an in-library-only volume is not.
        tier, rights = access_tier(pid)
        time.sleep(PAUSE)
        rec["tier"] = tier
        rec["access"] = "/".join(rights) if rights else "unknown"
        rec["embed"] = False
        rec["manifest"] = None
        rec["item_url"] = ITEM_URL.format(pid=pid)
        rec["doi"] = "10.11501/" + pid
        if tier == "restricted":
            rec["link_only"] = True
            rec["canvases"] = frame_count(pid)
            rec["rights_note"] = ("図書館・個人送信対象: readable by a registered NDL user. "
                                  "No manifest is served, so the app links the item page "
                                  "and embeds nothing.")
            rec["page_map"] = {}
            rec["sections"] = []
            rec["plate_refs"] = {}
        else:
            rec["problem"] = (f"tier {tier!r}: the library serves no manifest and the item "
                              "cannot be opened from outside")
        return rec
    man = json.loads(body)
    md = {x.get("label"): x.get("value") for x in man.get("metadata", [])}
    access = md.get("Access Restrictions", "?")
    canvases = len(man.get("sequences", [{}])[0].get("canvases", []))

    rec["access"] = access
    rec["tier"] = "open" if access == OPEN else "other"
    rec["embed"] = access == OPEN
    rec["link_only"] = False
    rec["ndl_title"] = str(man.get("label", ""))
    rec["canvases"] = canvases
    rec["doi"] = md.get("DOI", "") or "10.11501/" + pid
    rec["item_url"] = ITEM_URL.format(pid=pid)
    rec["manifest"] = MANIFEST.format(pid=pid)
    rec["frame_url_template"] = FRAME_URL.format(pid=pid, frame="{frame}")
    rec["canvas_url_template"] = CANVAS.format(pid=pid, frame="{frame}")
    rec["rights_note"] = ("Public Domain Mark: embeddable" if rec["embed"]
                          else "not openly served; refused")

    if not rec["embed"]:
        rec["problem"] = f"access is {access!r}, not {OPEN}"
        return rec

    secs = sections_from_structures(man)
    time.sleep(PAUSE)
    lab_body = get(LAB.format(pid=pid))
    lab = json.loads(lab_body) if lab_body else {}
    lab_secs = sections_from_lab(lab)

    # Cross-check the two witnesses, on the pages they BOTH carry.  They often
    # differ in coverage without disagreeing: the Lab index shortens some labels
    # and loses the page with them ("大覺寺" against the manifest's
    # "大覺寺(雲門寺)/88").  That is one witness being poorer, not a conflict, so
    # only a page the two place on different frames counts as a disagreement.
    a = {s["page"]: s["frame"] for s in secs if s["page"]}
    b = {s["page"]: s["frame"] for s in lab_secs if s["page"]}
    shared = set(a) & set(b)
    conflicts = sorted(pg for pg in shared if a[pg] != b[pg])
    rec["toc_sources"] = ["manifest:structures", "lab:index"] if lab_secs else ["manifest:structures"]
    rec["toc_checked_pages"] = len(shared)
    rec["toc_agree"] = not conflicts
    rec["toc_only_in_manifest"] = sorted(set(a) - set(b))[:20]
    rec["toc_only_in_lab"] = sorted(set(b) - set(a))[:20]
    if conflicts:
        rec["toc_conflicts"] = [{"page": pg, "manifest_frame": a[pg], "lab_frame": b[pg]}
                                for pg in conflicts[:10]]

    # page -> frame, exact, only where the table of contents says so outright.
    page_map, dup = {}, 0
    for s in secs:
        if s["page"] is None:
            continue
        k = str(s["page"])
        if k in page_map:
            dup += 1
            continue                              # first wins; a page starts once
        page_map[k] = s["frame"]
    rec["page_map"] = page_map
    rec["page_map_source"] = "ndl:table-of-contents (section starts only)"
    rec["page_map_exact"] = True        # every entry is stated, none interpolated
    rec["duplicate_page_anchors"] = dup
    # The locator for every other page: section starts, in order.
    rec["sections"] = [s for s in secs if s["page"] is not None]
    rec["unpaged_sections"] = [s for s in secs if s["page"] is None]
    rec["volume_title"] = lab.get("volume", "") or ""
    rec["published"] = str(lab.get("publishyear") or lab.get("published") or "")
    return rec


def add_plate_references(records):
    """Give each text volume the plates its own prose discusses.

    Bounded by the matching plate volume's frame count, because a plate number
    cannot exceed the leaves that volume has.
    """
    plates = {}
    for r in records:
        if r.get("embed") and r.get("series") == "plates":
            plates[(r["citekey"], str(r["vol"]))] = r
    for r in records:
        if not r.get("embed") or r.get("series") != "text":
            continue
        mate = plates.get((r["citekey"], str(r["vol"])))
        if not mate:
            r["plate_refs"] = {}
            r["plate_refs_note"] = "no matching plate volume in the register"
            continue
        bid = bundle_id(r["pid"])
        time.sleep(PAUSE)
        if not bid:
            r["plate_refs"] = {}
            r["plate_refs_note"] = "no content bundle; full-text search unavailable"
            continue
        refs, n = plate_references(r["pid"], bid, mate["canvases"])
        r["plate_refs"] = refs
        r["plate_refs_source"] = "ndl:full-text of the text volume (圖版 references)"
        r["plate_refs_count"] = n
        r["plate_volume_pid"] = mate["pid"]
        r["plate_volume_canvases"] = mate["canvases"]
        over = [k for k, v in refs.items() if v["frame"] > r["canvases"]]
        if over:
            r["plate_refs_problem"] = f"{len(over)} references point past the volume's last frame"
        keys = sorted(int(k) for k in refs)
        r["plate_range"] = [keys[0], keys[-1]] if keys else []
        r["plate_gaps"] = len([n2 for n2 in range(1, keys[-1] + 1) if str(n2) not in refs]) if keys else 0
        print(f"    {r['pid']} text vol {r['vol']:>2}: {n:>4} references -> "
              f"{len(refs):>3} plates {r['plate_range']} | never named {r['plate_gaps']:>2} "
              f"| plate volume {mate['canvases']} frames")
        time.sleep(PAUSE)


def main():
    rows = seeds()
    print(f"{len(rows)} seeded NDL volumes")
    out = []
    for s in rows:
        rec = harvest(s)
        out.append(rec)
        if rec.get("link_only"):
            print(f"  {rec['pid']:>9} {rec['citekey']:<24} vol {str(rec.get('vol','')):>2} "
                  f"| {rec.get('canvases', 0):>4} frames | LINK ONLY (図書館・個人送信対象)")
        elif not rec.get("embed"):
            print(f"  {rec['pid']:>9} {rec['citekey']:<24} REFUSED: {rec.get('problem','')}")
        else:
            print(f"  {rec['pid']:>9} {rec['citekey']:<24} {rec['series']:<6} vol {rec['vol']:>2} "
                  f"| {rec['canvases']:>4} frames | {len(rec['page_map']):>3} page anchors "
                  f"| toc {rec['toc_checked_pages']:>3} checked"
                  f"{'' if rec['toc_agree'] else ' CONFLICT'}")
        time.sleep(PAUSE)

    # Two kinds reach the app and they are not the same thing. An embeddable
    # volume is PDM: its images may be shown. A link-only volume is
    # 図書館・個人送信対象: nothing of it may be shown, but its item page is a
    # real door for a reader with an NDL account, so withholding the link would
    # help nobody. Anything else is still refused outright.
    embeddable = [r for r in out if r.get("embed")]
    link_only = [r for r in out if r.get("link_only")]
    usable = embeddable + link_only
    print("\n  plate references, from each text volume's own prose:")
    add_plate_references(embeddable)
    anchors = sum(len(r["page_map"]) for r in embeddable)
    plate_refs = sum(len(r.get("plate_refs") or {}) for r in embeddable)
    bad = [r["pid"] for r in embeddable if not r["toc_agree"]]
    payload = {
        "generated": time.strftime("%Y-%m-%d"),
        "source": "National Diet Library Digital Collections",
        "note": ("Two tiers reach the app. PDM items are embeddable and carry page "
                 "anchors from the library's own table of contents, section starts only, "
                 "nothing interpolated. 図書館・個人送信対象 items are link-only: no "
                 "manifest is served, so the register holds the item page and nothing "
                 "else, and a reader needs an NDL account to open it. Everything else is "
                 "refused. The tier is read from dcterms:accessRights over OAI-PMH."),
        "count": len(usable),
        "embeddable": len(embeddable),
        "link_only": len(link_only),
        "items": usable,
        "refused": [{"pid": r["pid"], "citekey": r["citekey"], "series": r.get("series", ""),
                     "vol": r.get("vol", ""), "tier": r.get("tier", ""),
                     "problem": r.get("problem", "")}
                    for r in out if not r.get("embed") and not r.get("link_only")],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{OUT.name}: {len(embeddable)} embeddable volumes, {anchors} exact page anchors, "
          f"{plate_refs} plates placed in their discussion; {len(link_only)} link-only; "
          f"{len(payload['refused'])} refused")
    if bad:
        print(f"  table-of-contents mismatch between the two witnesses: {', '.join(bad)}")


if __name__ == "__main__":
    main()
