#!/usr/bin/env python3
"""Turn an NDL title search into reviewable seed lines.

    python3 discover_ndl.py 書道全集 ShodoZenshu1930_32 > /tmp/seeds.tsv

Seeds are committed and read by a person, so this writes candidates rather than
feeding the harvester directly: the volume labels the library prints are not
always the volume numbering a citation uses, and that mapping is a judgement.

WHAT IT READS. Two endpoints, because neither alone answers the question:

    ndlsearch OpenSearch   title, volume label, year, and the pid of the
                           digitised item, paged 200 at a time
    ndlsearch OAI-PMH      dcterms:accessRights, which is the only place the
                           access tier is stated in machine-readable form

THE THREE TIERS, in the library's own words:

    インターネット公開            anyone, anywhere. The manifest is served and the
                             images may be embedded (PDM).
    図書館・個人送信対象          a registered NDL user, from home. The manifest is
                             refused; only the item page can be linked.
    国立国会図書館内限定公開       inside the library only. Nothing to link.

An item often carries the second and third together, which reads as "in-library,
and eligible for transmission": the transmission is what decides, because that is
what a reader with an account can actually open.
"""

import re
import sys
import time
import urllib.parse
import urllib.request

UA = "epiwen-harvest (https://github.com/epiwen/epiweb)"
PAUSE = 0.7
SEARCH = "https://ndlsearch.ndl.go.jp/api/opensearch?title={q}&cnt=200&idx={idx}"
OAI = ("https://ndlsearch.ndl.go.jp/api/oaipmh?verb=GetRecord&metadataPrefix=dcndl"
       "&identifier=oai:ndlsearch.ndl.go.jp:R100000039-I{pid}")

OPEN = "インターネット公開"
SEND = "図書館・個人送信対象"
INHOUSE = "国立国会図書館内限定公開"


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
        except Exception:
            if i == tries - 1:
                return ""
            time.sleep(1.5 * (i + 1))
    return ""


def search(title):
    """Every digitised item whose title matches, as {pid: {...}}."""
    q = urllib.parse.quote(title)
    out = {}
    for idx in (1, 201, 401, 601):
        s = get(SEARCH.format(q=q, idx=idx))
        if not s:
            break
        items = re.findall(r"<item>.*?</item>", s, re.S)
        for it in items:
            pid = re.findall(r"dl\.ndl\.go\.jp/pid/(\d+)", it)
            if not pid:
                continue

            def f(tag):
                m = re.search(r"<" + tag + r"[^>]*>(.*?)</" + tag + r">", it, re.S)
                return (m.group(1).strip() if m else "")

            out[pid[0]] = {"title": f("dc:title"), "volume": f("dcndl:volume"),
                           "year": f("dc:date"), "publisher": f("dc:publisher")}
        if len(items) < 200:
            break
        time.sleep(PAUSE)
    return out


def access(pid):
    """The tier, read from the library's own dcterms:accessRights."""
    s = get(OAI.format(pid=pid))
    rights = re.findall(r"<dcterms:accessRights>([^<]*)</dcterms:accessRights>", s)
    if OPEN in rights:
        return "open"
    if SEND in rights:
        return "restricted"
    if INHOUSE in rights:
        return "inhouse"
    return "?" if not rights else "/".join(rights)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    title, citekey = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "CITEKEY")
    found = search(title)
    print(f"# {len(found)} digitised items whose title matches {title!r}", file=sys.stderr)
    rows = []
    for i, (pid, m) in enumerate(sorted(found.items())):
        if title not in m["title"]:
            continue                      # 現代書道全集 is a different work
        tier = access(pid)
        rows.append((pid, m, tier))
        print(f"  {i+1:>3}/{len(found)} {pid} {tier:<10} {m['volume'][:28]:<30} {m['year']}",
              file=sys.stderr, flush=True)
        time.sleep(PAUSE)

    by_tier = {}
    for pid, m, tier in rows:
        by_tier.setdefault(tier, []).append(pid)
    print("\n# tiers: " + ", ".join(f"{k} {len(v)}" for k, v in sorted(by_tier.items())),
          file=sys.stderr)

    print(f"# candidates for {citekey}, from discover_ndl.py. Check the volume column.")
    print("# citekey\twork_title\tseries\tvol\tpid\ttier\tvolume_label")
    for pid, m, tier in rows:
        print(f"{citekey}\t{m['title']}\t\t\t{pid}\t{tier}\t{m['volume']}")


if __name__ == "__main__":
    main()
