# 金石索: a woodblock book, and what can honestly be linked in it

How the 1821 《金石索》 enters the register, and why its concordance is three lines of a
hand-written file rather than a harvested table. Seeds in `harvest/books/seeds.tsv`,
anchors in `harvest/books/ia-anchors.tsv`.

## Why this work

The corpus cites it, and it cites it as **evidence**, not as literature. CLS_1 classes the
1821 compendium under `witness.woodcut`: a woodcut reproduction of a rubbing, the 金石學
transmission layer as a witness class in its own right. For the Culai Shan inscriptions,
whose stone is weathered, the Fengs' woodcut is one of the witnesses the record rests on.
So a link to the leaf is a link to a piece of evidence.

## The digitisation

**Internet Archive, complete, twelve volumes**, scanned by CADAL from the 北京大學圖書館
copy: identifiers `02090574.cn` through `02090585.cn`, 2,019 scans in all.

| part | volumes | IA identifiers |
|---|---|---|
| 金索 1–6 (bronzes) | 一 to 六 | `02090574.cn` … `02090579.cn` |
| 石索 1–6 (stone) | 七 to 十二 | `02090580.cn` … `02090585.cn` |

Verified by opening the volumes: `02090580.cn` opens with 夏禹王岣嶁碑, the first entry of
石索; `02090585.cn` is the 瓦當 and 磚 section that closes it.

Everything else was checked and is not available. **The NDL** holds 53 copies and has
digitised **none** of them. **Toyo Bunko** is a Silk Road archive and does not hold it.
**ctext** has no scan. The National Archives of Japan has a copy in Japan Search, which was
not pursued once the IA set proved complete and embeddable.

## Rights

IA states none (`licenseurl` empty, `possible-copyright-status` absent), as for their other
scans in the register. An 1821 woodblock book is out of copyright by any measure, and the
register marks these `embed: true` like the other IA items.

## The concordance, and why there is none

Three routes were tried.

**1. OCR.** IA ran tesseract over it. The result for 石索 五 is noise: the first leaf comes
back as `果 《ww 攻 全 况 可 Wo 是 人 p 路 瘦 严 起`. Woodblock-cut running script in vertical
columns is outside what that OCR does. Nothing can be searched.

**2. The scandata.** `<id>_scandata.xml` is present and well formed, 232 leaves for volume
one, every leaf `Normal` and `addToAccessFormats true`. Not one carries a `<pageNumber>`.
The harvester reports it as `scandata carries no pageNumber values`, which is its existing
wording for Google and DLI scans, and the volumes are registered with no page map.

**3. The printed leaf number.** A Chinese woodblock book numbers its leaves in the 版心,
the centre fold. These scans are one half-leaf each, and the fold is at the cut edge: the
number is not in the image. There is nothing to read.

### The model that was not shipped

One scan is one half-leaf, so `scan = offset + 2·(leaf − 1) + side` is arithmetically
plausible and would have produced a link for every 卷/葉 citation. It was rejected because
**there is no printed number anywhere in these scans to test it against**. The NDL plate
model was rejected after a test found it wrong; this one cannot be tested at all, which is
a weaker position, not a stronger one. An untestable model that silently sends a reader to
the wrong leaf is worse than no link.

## What is linked instead

**The volume**, always, and **single leaves read by hand**, in `ia-anchors.tsv`.

Each entry of 石索 opens with its heading in the right margin of the leaf, cut large and
legible. Those can be read one leaf at a time, and **石索 五 has now been read in full**:
all 185 leaves, not a sample. The right quarter of every leaf was fetched through the IIIF
image API and laid out as fourteen contact sheets; the 51 leaves that showed a heading were
fetched again, larger, and read a second time; five that were still unclear were fetched
whole. That yields **49 anchors**, which between them are the volume's table of contents,
something the book itself does not print.

| leaves | what they cover |
|---|---|
| 10–20 | Jin and Liang: the Duke Tai tablet, Lu Ji's Mount Qin chant, the Xiao pillar |
| 22–43 | the Zheng Daozhao group at 雲峯山 and 大基山, nine entries, three of them marked 新出 |
| 45–74 | Eastern Wei and Northern Qi: 洪寶造像, 張景暉造像, 鄭述祖, the 隴東王感孝頌, **徂來山摩崖 and 徂來山摩崖二**, the 臨淮王像碑 |
| 88–94 | **尖山韋子深摩崖**, **北周大象岡山摩崖**, **尖山大佛頂摩崖**, and the Sui stele for Cao Zhi |
| 102–139 | Sui, Tang and Later Zhou: 舍利塔下銘, 嶧陽山摩崖二種, 普樂寺造像, 季桓子古井記, 李陽冰, 元結, 韓詩外傳殘石, 醉翁亭記 |
| 150–174 | Song, Jin and Yuan: 穆氏墓表, 蒼巖詩, the 曲阜 group (杏壇二字碑, 闕里行教圖, 杏壇小影), 王荆公詩, 太白酒樓記 |

The five that matter most to this project:

| leaf | heading | what the leaf shows |
|---|---|---|
| scan 70 | 北齊王子椿徂來山摩崖 | the woodcut of the rubbing: 般若波羅蜜經 冠軍將軍梁父縣令王子椿, which is CLS 2 and 3 |
| scan 72 | 徂來山摩崖二 | the second Culai Shan piece, on its own leaf |
| scan 88 | 北齊尖山韋子深摩崖 | the large characters 大沙門僧安與漢大丞相京兆韋賢 |
| scan 90 | 北周大象岡山摩崖 | the woodcut dated 大象二年七月三[日], naming 比丘惠暉, 比丘尼法會, 比丘道成 and 苑主鄭思祖; the note places the stone on 岡山 north of 鄒縣城 |
| scan 92 | 尖山大佛頂摩崖 | 大空王佛 in characters three 尺 across, which local people call 大佛頂 |

Scan 91, which an earlier pass had recorded as the 崗山 anchor, is the **continuation** of the
岡山 entry rather than its start. The exhaustive sweep found the heading at scan 90, and both
leaves are now recorded for what they are.

`scan` is the 0-based index used both in the IIIF id (`<id>$N`) and in IA's own
`/page/nN` reader URL. Leaf N+1 of the sequence.

### The one blind spot

An entry's first column is its rightmost, so a heading always falls in the margin this sweep
read. A heading would be missed only if a new entry began partway down a leaf whose top still
carried the previous entry's text. Nothing of the kind appears in 石索 五, where every entry
starts on its own leaf, but a sweep of the margin cannot prove the absence.

Two readings remain uncertain and say so in the file rather than being tidied up: the second
character of 隋[?]魏曹子建碑 (scan 94), which may be 刻, and the seventh of
唐普樂寺僧九宅等造像石刻 (scan 110), which may be 寶.

These anchors go into `book-entities.json` beside the names read out of the Sekino and
Tokiwa OCR, carrying `src: "anchor"` and the date they were read, so the app can show the
woodcut witness next to the photographs and still say which is which. In the record panel
they are badged **read by hand** rather than inferred.

**Finding them in the app.** Three ways, described on the About page: a citation resolves by
itself; *What these volumes document* on the Digitised Books page searches the index by name,
with a **read by hand** filter that lists the anchors as a set when the query is left empty;
and a record shows *In the digitised surveys* under its bibliography when its title meets a
name in the index. The anchors' `also` column is what makes the third work here, since the
catalogue titles these texts by sutra and the book by site.

## The edition trap, and the guard against it

The bibliography registers `Jinshisuo` as **台北 德志出版社 1963, four 册, a reprint of the
1821–1824 edition**, and CLS_1 cites it as `4: 753–754`: volume 4, page 753, in that
reprint's running pagination. The scans are the 1821 original in twelve 卷. **753 is not a
number that exists in this book.**

So the resolver must not take `4` for a volume of the digitised set, or a reader asking for
the Culai Shan woodcut would be handed 金索 4, a volume of bronzes. The rule, in
`cite-resolve.js`:

> where a work's Internet Archive items name parallel series, a locus with no series is
> refused.

`4: 753` names no series, so nothing resolves and the citation renders plain, as it did
before any of this existed. `石索 5` resolves to `02090584.cn`. The series words the parser
accepts are 金索/jin and 石索/shi.

The reprint could be linked too, by registering it as its own work with its own page map,
if a copy is ever digitised. Until then the honest position is that the corpus cites an
edition the app cannot open, and the woodcut it points at is reachable by its name instead.

## Adding an anchor

Open the leaf, read the heading, add a line. The file's own header states the convention
and the reasoning; the only rule that matters is that nothing is inferred from a line's
neighbours, so a wrong line is one wrong link and not a wrong range.
