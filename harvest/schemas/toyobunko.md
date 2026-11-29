# Toyo Bunko / NII Digital Silk Road, and Internet Archive: page references into books

How "Chavannes 1910, p. 138" becomes a link to that page. Harvesters in
`harvest/books/`, output `digitised-books.json`, copied to the app.

## The licence rule, first, because it governs the design

**Toyo Bunko: metadata and links only. Never embed an image.** Their licence page
(<https://dsr.nii.ac.jp/toyobunko/license/>) says:

> The materials provided on this website cannot be used beyond personal use defined by copyright
> law. If you are thinking about such usage, please contact Toyo Bunko to get permission for
> copying.

So `fetch_toyobunko.py` fetches no image and writes `embed: false` on every record. The app links
to their page and opens their own high-res viewer in a separate window, which is navigation, not
copying. `build_books.py` prints `Toyo Bunko embeddable: N (must be 0)` as a standing check.

**Internet Archive: embeddable.** `embed: true`. Some items state `NOT_IN_COPYRIGHT`, others state
nothing; none asserts a restriction. IA is therefore the source for images the app puts in its own
IIIF viewer.

The better scans are the ones we may not embed. That is the whole reason the design splits
metadata from images.

## Toyo Bunko URL grammar

Everything is deterministic from the call number plus the volume.

| what | URL |
|---|---|
| volume page, carries the DOI | `/toyobunko/<shelf>/V-<n>/` |
| IIIF manifest (Presentation 2) | `/toyobunko/<shelf>/V-<n>/manifest.json` |
| **printed-page index** | `/toyobunko/<shelf>/V-<n>/number/` |
| caption index | `/toyobunko/<shelf>/V-<n>/caption/` |
| figure regions, IIIF curation | `/toyobunko/<shelf>/V-<n>/iiif/graphic.json` |
| one page | `/toyobunko/<shelf>/V-<n>/page/NNNN.html.en` |
| high-res viewer | `/toyobunko/viewer/index.html?pages=<shelf>/V-<n>&lang=en` |
| contents, all volumes | `/toyobunko/<shelf>/toc/` |
| author's volumes | `/toyobunko/creator/<slug>.html.en` |

`NNNN` is the scan, 1-based, zero-padded to four. Canvas URIs take a different shape again:
`/toyobunko/iiif/<shelf>/V-<n>/canvas/NNNN`, optionally with `#xywh=`.

**The DOI is per work, not per volume.** All five Mission archéologique volumes return
`10.20676/00000254`. Recorded as found rather than assumed unique.

## The concordance, and why it is needed

`/number/` is a grid. Each cell that has a scan is a link whose **href carries the scan** and whose
**text carries the printed page**, with `@` and `-` for covers, blanks and unnumbered front matter:

```html
<a href="/toyobunko/III-6-A-2/V-1/page/0017.html.ja" title="17">3</a>
```

Printed page 3 is scan 17.

Internet Archive cannot be read this way: its canvas labels are the scan position. Canvas `$200`
of Le T'ai Chan is labelled "201". The concordance there comes from `<id>_scandata.xml`:

```xml
<page leafNum="13">
  <pageType>Chapter</pageType>
  <addToAccessFormats>true</addToAccessFormats>
  <pageNumber>1</pageNumber>
</page>
```

`leafNum` is 0-based over every photographed leaf. Leaves with `addToAccessFormats = false`
(colour cards and the like) are dropped from the derived formats and are absent from the manifest,
so

> canvas index = the number of included leaves that precede this one

and the canvas is `https://iiif.archive.org/iiif/<id>$<index>/canvas`.

`fetch_ia.py` asserts that the included-leaf count equals the manifest's canvas count and writes
`page_map_verified`. Where it is false the resolver must link the item, not a page.

**Each side keeps its own map.** Le T'ai Chan is 636 scans at Toyo Bunko and 632 canvases at IA, so
one shared offset would be wrong somewhere.

### Verified

For Le T'ai Chan the two independent concordances agree on **all 590 shared printed pages at a
constant offset of 3**, with no monotonicity breaks. Toyo Bunko photographed three more front
leaves than IA included. Printed p. 138 is Toyo Bunko scan 154 and IA canvas 151, and the OCR of
that scan is Chavannes on the inscriptions of the Taishan precinct, as it should be.

## Plates, figures and front matter: the same index carries them

The `/number/` grid is not only page numbers. Its cells carry whatever label is printed on the
leaf, and the plate volumes are labelled exactly the way a citation writes them:

```html
<a href="/toyobunko/III-6-A-2/V-4/page/0009.html.ja" title="9">Pl. CLVIII</a>
```

Plate CLVIII is scan 9. Verified by hand in the served HTML of `III-6-A-2/V-4/number/`, and
independently on `III-11-C-9/V-1/page/0150`, whose caption reads `[Figure] PLANCHE II` where the
index cell for that scan reads `Est. 2`.

The labels that occur across these eight volumes:

| form | kind | map |
|---|---|---|
| `138` | printed page | `page_map` |
| `Pl. CLVIII`, `Pl. CCXIV-A`, `Est. 12` | plate, foldout half, estampage | `plate_map` |
| `Fig. 40`, `Fig. 54 bis` | figure | `figure_map` |
| `xlii` | front matter, Roman | `roman_map` |
| `Facing 23` | an unnumbered leaf facing a page | `facing_map` |
| anything else, e.g. `Inscription No 6` | kept verbatim | `other_labels` |
| `@`, `-` | cover, blank, unlabelled | `unnumbered_scans` |

The key is the label normalised (`Pl. CCXIV-A` to `CCXIV-A`, `Fig. 54 bis` to `54bis`); nothing is
inferred from plate order. The resolver looks a citation up in the map for its unit and matches on
the numeral's value, so `Pl. CDLXXXVIII` finds the volume's `CCCCLXXXVIII` and `Pl. II` finds
`Est. 2`.

**Mission archéologique's plates come out as a partition**, which is the check that the reading is
sound: each volume holds one unbroken stretch and no label is claimed twice.

| volume | printed labels | plates | scans with figures |
|---|---|---|---|
| III-6-A-2 V-1 | pages 1 to 290, Roman front matter | - | 60 |
| III-6-A-2 V-2 | pages 291 to 614 | **544 to 587** | 15 |
| III-6-A-2 V-3 | pages 1 to 15 | **1 to 157** | 131 |
| III-6-A-2 V-4 | - | **158 to 326** | 153 |
| III-6-A-2 V-5 | - | **327 to 488** | 158 |

Pagination runs straight through the two text volumes, so a page cited without a volume still
names one. 531 of the 587 plates are here; plate 8 and plates 489 to 543 are not in these five
volumes, and the resolver returns null for them rather than guessing.

`figure_scans` still records which scans carry a figure at all, for "browse the plates of this
volume". `/caption/` adds printed captions where a volume has them: Le T'ai Chan 107, La Sculpture
sur Pierre 71, Mission archéologique none.

## Current coverage

Four works, eight Toyo Bunko volumes, five IA items. On the Toyo Bunko side **1415 printed pages,
653 plates and estampages, 11 figures and 97 Roman front-matter pages**; on the Internet Archive
side **981 printed pages**, which is where embeddable images come from.

Two IA scans carry no page numbers at all and are flagged `page_map_verified: false` with
`scandata carries no pageNumber values`: `dixinscriptions00bonigoog` (Google) and
`in.ernet.dli.2015.530103` (DLI).

## Adding a work

One line in `harvest/books/seeds.tsv`, then re-run the three scripts. Toyo Bunko holds 20
Chavannes volumes in all, including the Stein documents and Mémoires Concernant l'Asie Orientale;
the archive is 245 books and 72,591 pages. Author index:
<https://dsr.nii.ac.jp/toyobunko/creator/edouard_chavannes.html.en>

## Manners

`PAUSE = 0.7` between requests, a User-Agent naming the project and its repository, retries only
on transient errors, and never on a 404. This is someone else's server and the whole harvest is
a few hundred requests.
