# National Diet Library Digital Collections: the Sekino and Tokiwa surveys

How `Tokiwa_Sekino1939-1941, Text 11: 72` becomes a link to that page. Harvester
`harvest/books/fetch_ndl.py`, seeds `harvest/books/ndl-seeds.tsv`, merged by `build_books.py`
into `digitised-books.json`.

## Why this source at all

Toyo Bunko is a Silk Road archive. It holds twenty Chavannes volumes and neither Sekino nor
Tokiwa, and the epidoc-cn corpus cites Chavannes **nowhere** while citing
`Sekino_Tokiwa1925_31` and `Tokiwa_Sekino1939-1941` five times between them. The works the
project actually uses are at the NDL.

## The access rule, first

The library serves three tiers, and the register treats them differently because what a
reader can do with each is different.

| tier, in the library's words | who can open it | what the register holds |
|---|---|---|
| `インターネット公開` (PDM) | anyone, anywhere | the manifest, the page anchors, embeddable images |
| `図書館・個人送信対象` | a registered NDL user, from home | **the item page, and nothing else** |
| `国立国会図書館内限定公開` alone | inside the library only | nothing; refused |

An item routinely carries the second and third together, which reads as "in-library, and
eligible for transmission". The transmission is what decides, because it is what a reader
with an account can actually open.

**How the tier is read, not assumed.** For a PDM item it is the manifest's **Access
Restrictions** field. For anything else there is no manifest to read: the endpoint answers
`200` with `{"itemId": "...", "checkResult": "NG"}` and says nothing about why. The tier
then comes from `dcterms:accessRights` in NDL Search's OAI-PMH record:

```
https://ndlsearch.ndl.go.jp/api/oaipmh?verb=GetRecord&metadataPrefix=dcndl
  &identifier=oai:ndlsearch.ndl.go.jp:R100000039-<pid>
```

This is the only machine-readable statement of it that was found. The item page is a
JavaScript shell of four kilobytes; `dl.ndl.go.jp/api/item/<pid>` and the OAI endpoint on
`dl.ndl.go.jp` both answer with errors; SRU by identifier returns nothing.

### Why the link-only tier exists at all

The register's rule was originally PDM or nothing, on the ground that a link a reader cannot
open is worse than no link. 書道全集 is the case that showed the rule was too blunt. All 27
volumes of the Heibonsha 1930–1932 set are digitised, and every one is
`図書館・個人送信対象`: closed to the open web, and open to anyone with a free NDL account.
That is a door, not a wall, and withholding the link helps nobody.

So the tier enters the register as **link-only**, and the distinction is kept mechanically
rather than by intention:

- `embed` and `link_only` are exclusive, and the test asserts it;
- a link-only volume's `manifest`, `canvas_url_template` and `frame_url_template` are
  **null and empty**, set so in `build_books.py` regardless of what the harvest produced,
  so the viewer has nothing to take even if some later change asked it to;
- the resolver returns one side, `kind: "volume"`, `restricted: true`, `embeddable: false`;
- the interface labels the chip **sign-in** rather than leaving the reader to discover it.

`build_books.py` prints both standing checks: `embeddable NDL volumes that are not PDM: N
(must be 0)` and `link-only volumes carrying a manifest: N (must be 0)`.

This matters because the same work exists at two access levels. 支那文化史蹟 was digitised twice:

| batch | pids | access |
|---|---|---|
| old (近代デジタルライブラリー) | `190xxxx` | **PDM**, open to everyone |
| recent | `1466xxxx`, `1462xxxx` | 国立国会図書館内限定, readable only inside the library |

The seeds name the old pids for exactly this reason. Checked at the item page, not guessed:
pid 14669698 (解説 第1巻) is in-library only, pid 1902022 (解説 第12巻) is PDM.

PDM means these images **may be embedded**, so unlike Toyo Bunko the NDL side feeds the app's own
IIIF viewer.

## URL grammar

| what | URL |
|---|---|
| item | `https://dl.ndl.go.jp/pid/<pid>` |
| **one frame** | `https://dl.ndl.go.jp/pid/<pid>/1/<frame>` |
| IIIF manifest (Presentation 2) | `https://dl.ndl.go.jp/api/iiif/<pid>/manifest.json` |
| canvas | `https://dl.ndl.go.jp/api/iiif/<pid>/canvas/<frame>` |
| image (Image API 2, level 1) | `https://dl.ndl.go.jp/api/iiif/<pid>/R<frame:07d>/full/full/0/default.jpg` |
| table of contents, second witness | `https://lab.ndl.go.jp/dl/api/book/<pid>` |
| DOI | `10.11501/<pid>` |

Frames are 1-based and the canvas number is the frame number. `/pid/<pid>/1/48` was opened and
confirmed to land on frame 48.

## The concordance, and how far it reaches

Canvas labels are コマ番号, the frame position, exactly as at the Internet Archive. What the
library does give is its own table of contents, in the manifest's `structures` and again in the
Lab book API:

```
孔子廟/1          (frame 7)
徂徠山 映佛巖/72   (frame 48)
```

a section name, the printed page it starts on, and the frame. So:

- **a cited page that is a section start resolves exactly.** This is the common case here,
  because a citation of a survey like this names the section about the site.
- **any other page** gets the frame of the nearest preceding section, is marked approximate in
  the interface, and carries that section's name so the reader can see where they were sent.
- **beyond ten pages from the nearest section the volume is offered instead.** Across these 30
  volumes 93 % of the gaps between sections are five pages or less and 97 % ten or less, but the
  worst is 63, and a reader sent sixty pages early is misled rather than helped.

### What was tried and rejected

An affine model, `frame = page // 2 + c`, fits **all 65** anchors of 解説 第12巻 perfectly, which
is what a two-page spread should look like. Tested against the other eleven text volumes it
fails badly: 22 of 53 anchors in 解說 第七卷, 25 of 36 in 解說 第十一卷. Inserted plates and maps
break the rhythm. So nothing between two anchors is interpolated. Had the model been accepted on
the strength of the first volume it would have produced wrong links in ten volumes out of twelve.

### Cross-checked

The two witnesses, the IIIF manifest and the Lab book API, are served independently. Over
**633 pages they both carry, they disagree nowhere**. They differ only in coverage: the Lab index
shortens some labels and loses the page with them (`大覺寺` against the manifest's
`大覺寺(雲門寺)/88`), which is one witness being poorer, not a conflict, and the harvester reports
it as such.

Verified against the page itself: frame 48 of pid 1902772 carries the section heading
徂徠山 映佛巖 and its reference to 圖版第七十五、七十六, which is the Culai Shan cliff the CLS
records describe and the plate the corpus cites as `Plates 11: 75`.

## Series, not sub-series qualifiers

支那文化史蹟 is 24 volumes: twelve 圖版 (plates) beside twelve 解說 (text). The corpus writes
`Text 11: 72` and `Plates 11: 75`. The register models the split as a `series` field, so the
resolver sends a page to the text series and a plate to the plate series, and the citation needs
no qualifier at all: a bare `11: 72` lands in the same place. The written qualifiers are still
read, because they now name something the register knows.

## Plates: to the discussion, not to the image

A plate volume **cannot be addressed leaf by leaf**, and three routes were tried before
accepting that.

**1. The plate volumes' own index.** It lists site names with frames and no numbers. Dead end.

**2. A fixed step from plate number to frame.** The plate volumes' OCR does carry some captions,
so a caption named in the text volume beside its plate numbers can be located in the plate
volume, which yields observations of the form *plate p is on frame f*. In 第十一輯 six of those
agreed on a step of +6. It is wrong all the same: searching the plate volume for the numbers
themselves finds **plate 76 on frame 85 and plate 100 on frame 106**, so the step drifts from 9
to 6 inside one volume. Had the step been accepted on the strength of the agreeing six, it would
have produced wrong links across the set.

**3. The numbers printed on the plates.** They are there and the OCR does pick some of them up:
a search for `76` returns frame 85 with that number as the entire page text. But the search is a
substring search, so `1` matches noise on sixty-two frames of a hundred and fourteen, and the
clean cases are too few and too unevenly spread to build a map from.

### What the books do state

The text volume names a monument and the plates that show it:

```
徂徠山 映佛巖(圖版第七十五、七十六)
刻經石(圖版第百七、百八)
```

So `plate_refs` on a text volume maps **a plate number to the frame of the passage that discusses
it**, with the caption where the sentence carries one. A plate citation therefore resolves to two
places: the plate volume, whole, and the paragraph written about that plate. The resolver marks
the second `kind: "discussion"` and the interface labels it, because it is precise about
something other than the plate image.

The extraction reads only the enumeration that follows `圖版`, stopping at the first character
outside numerals, `第`, `至` and separators, and it is bounded by the plate volume's frame count,
since a plate number cannot exceed the leaves that volume has.

### Why this is trustworthy

Per volume the numbers come out running from 1 to about 120 **with almost no gaps**, against a
frame count consistently six to ten higher, which is the front matter. A parser picking up stray
numerals would not produce a dense run bounded exactly where the volume ends.

| volume | plates placed | range | never named | plate volume frames |
|---|---|---|---|---|
| 解說 1 | 111 | 1–120 | 9 | 128 |
| 解說 2 | 119 | 1–120 | 1 | 130 |
| 解說 4 | 119 | 1–119 | **0** | 127 |
| 解說 11 | 101 | 1–106 | 5 | 114 |
| 評解 1 | 147 | 1–150 | 3 | 155 |

Checked against the page image and against the second witness: plates 75 and 76 of 第十一輯 land
on frame 48 of 解說 第十一卷, which is the frame the table of contents gives for 徂徠山 映佛巖 on
printed page 72, and the frame whose image carries that heading followed by `(圖版第七十五、七十六)`.
Two derivations from different data, one answer, confirmed on the page itself.

**1618 plate numbers** are placed this way across the fourteen text volumes that have a matching
plate volume in the register. 評解 3 has none, because plate volume 3 is in-library only, and its
`plate_refs` is empty with that reason recorded.

### The full-text API

The plate references come from the search the item page uses, which is not documented but is a
plain POST and needs no cookies:

```
POST https://dl.ndl.go.jp/api/fulltext/search
{"keyword":"圖版","keywords":["圖版"],
 "targets":[{"pid":"1902772","bids":["<content bundle id>"]}],
 "mode":"CONTENT","sort":"CONTENT","size":10000,
 "fullTextInterval":false,"ftInterval":400}
```

The bundle id comes from `https://dl.ndl.go.jp/api/meta/search/toc/facet/<pid>`. The response is
keyed by pid and gives one entry per frame with `index`, and per match a `head`, the `word`, a
`tail` and the `x`/`y` of the match on the page. **`index` is 0-based while frames are 1-based**,
checked against the table of contents: 孔子廟 on printed page 1 is index 6 and frame 7.

## Current coverage

| work | citekey | volumes | page anchors | plates placed |
|---|---|---|---|---|
| 支那文化史蹟 (1939–1941) | `Tokiwa_Sekino1939-1941` | 12 plates + 12 text, **complete** | 609 | 1326 |
| 支那佛教史蹟 (1925–1931) | `Sekino_Tokiwa1925_31` | 3 plates + 3 text, partial | 42 | 292 |

| 書道全集 (1930–1941) | `ShodoZenshu1930_32` | 27, complete | **link-only** | — |

**30 embeddable volumes, all PDM, 639 exact page anchors, 1618 plates placed in their discussion, and 27 link-only volumes.** 支那佛教史蹟 plate volume 3 and the later
volumes are digitised but in-library only, so they are deliberately absent.

Not at the NDL as open items, though cited by the corpus: 支那佛教史蹟踏査記 (`Tokiwa1938`) and
支那佛教史迹 1923 (`Tokiwa1923`).

## 書道全集, and what was left out

The corpus cites neither 書道全集 edition, but the bibliography registers both
(`ShodoZenshu1930_32`, 27 volumes, 平凡社; `ShodoZenshu1954_68`, 26 volumes), and it is a
standard plate collection, so a reader who meets the citekey should be able to reach the
volume.

Discovery is `harvest/books/discover_ndl.py`, which turns a title search into reviewable
seed lines with the tier already read. It found **83 digitised items** under that title,
every one restricted and none PDM:

| items | what they are | in the register |
|---|---|---|
| 27 | 平凡社 1930–1932, the set the biblio record registers | **yes**, link-only |
| 27 | the same set digitised a second time, titled 書道全集 : 27巻 | no; one copy is enough |
| 20 | the 漢字部 reissue, 1935–1936 | no |
| 3 | the 1954–1968 set (volume 1 and two 別巻) | no; the set is not complete and uncited |
| (12) | 現代書道全集, a different work | excluded by the title filter |

Neither edition is on the Internet Archive (a title search returns nothing) or at Toyo
Bunko. The NDL is the only digitisation, and that is the tier it comes at.

## Adding a work

Find the pids through NDL Search's OpenSearch API
(`https://ndlsearch.ndl.go.jp/api/opensearch?title=…&cnt=200`), which carries `dl.ndl.go.jp`
links for digitised items, then add one line per volume to `ndl-seeds.tsv` and re-run. A volume
that is not PDM is reported as refused and never reaches the app.

## Manners

`PAUSE = 0.7` between requests, a User-Agent naming the project and its repository, retries only
on transient errors and never on a 404. The whole harvest is about seventy requests.
