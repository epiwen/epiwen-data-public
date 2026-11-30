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

Four routes were tried, and the fourth is somebody else's OCR, which does exist.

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

**4. Someone else's OCR, which does exist and is good.** The NDL's 次世代デジタルライブラリー
holds the whole book as twelve items, 2599834 to 2599845 for 卷 [1] to [12], that is 金索 一
to 六 and then 石索 一 to 六, printed from the 道光元年 blocks on the 雙桐書屋 board with a
道光16 colophon. It serves real OCR: one text file and one JSON of column boxes per frame,
a whole volume in one zip at `lab.ndl.go.jp/dl/api/book/fulltext/<id>`. The volume
assignment was checked against content rather than assumed: [8] carries 褒斜道, 乙瑛, 孔宙,
史晨 and 西狹頌, so it is 石索 二; [10] carries 武氏, 張遷 and 山陽麐鳳, so it is 石索 四.

It is incomparably better than IA's. For 石索 四 it yields 15,196 characters that can be
read, against IA's 29,094 characters of noise in which not one of our 33 names occurs. It
also confirmed a reading taken by hand: the note beside 漢麃麟碑 comes back as
本名麒麟鳳皇碑洪氏失去鳳皇一紙止存麒麟.

And it still does not give the table of contents. Measured against the hand-read list by
the longest run of four characters or more, folding the 新字体 this OCR produces (畫 to 画,
禪 to 禅, 麐 to 麟):

| volume | anchors | OCR frames | names present | absent |
| --- | --- | --- | --- | --- |
| 石索 四 | 33 | 89 | 22 | 11 |
| 石索 二 | 28 | 103 | 13 | 15 |

The absences are not random. What drops out is largely what the narrow band also missed:
headings set horizontally across a plate (黃初石刻, 吳天璽紀功碣) and short ones (漢殘碑,
石獸膊題字). Perhaps 170 characters come back from a frame, so a plate page is read only in
part. The positives are leads worth following; the silences prove nothing.

### The affine frame model, refuted a second time

NDL scanned by opening, not by half-leaf: 89 frames against our 171 leaves, 103 against our
194. On 石索 四 `leaf = 2·frame − 4` holds for all sixteen clean hits, which looks exactly
like a concordance. On 石索 二 it holds for 8 of 28, and the error grows with the leaf: leaf
145 predicts frame 74.5 while the name sits on 77, leaf 191 predicts 97.5 while it sits on
100. The NDL copy carries frames ours does not, so the offset accumulates. This is the same
shape as the rejected NDL page model, which fitted volume 12 and failed in ten of twelve. A
model that fits one volume of a set is not a model.

### The model that was not shipped

One scan is one half-leaf, so `scan = offset + 2·(leaf − 1) + side` is arithmetically
plausible and would have produced a link for every 卷/葉 citation. It was rejected because
**there is no printed number anywhere in these scans to test it against**. The NDL plate
model was rejected after a test found it wrong; this one cannot be tested at all, which is
a weaker position, not a stronger one. An untestable model that silently sends a reader to
the wrong leaf is worse than no link.

## What is linked instead

**The volume**, always, and **single leaves read by hand**, in `ia-anchors.tsv`.

Each entry of 石索 opens with its heading at the top of a leaf, cut large and legible. Those
can be read one leaf at a time, and four volumes have now been read that way, exhaustively
rather than by sampling: **111 anchors**, which between them are those volumes' tables of
contents, something the book itself does not print.

| volume | read | band | entries |
|---|---|---|---|
| 石索 二 | all 194 leaves | right margin | **28, the Han steles** |
| 石索 三 | all 181 leaves | right margin | 1: the whole volume is the Wu family shrine, its plates numbered rather than named |
| 石索 四 | all 171 leaves | full width | **33**, the Wu family pictorial stones, the Han steles, then Wei and Wu |
| 石索 五 | all 185 leaves | right margin | 49, Northern Wei to Yuan |

石索 一 was mapped and left alone: 石鼓文, the Qin carvings and numbered pictorial stones,
with no Han stele in it. 石索 六 is roof tiles and bricks.

### The Han steles, and what the catalogue already holds

石索 二 is the Han stele volume and 石索 四 carries the rest. **Twenty-six** of the
register's inscriptions now reach a leaf read by hand. That figure is counted mechanically,
not by eye: a register name or one of its `alt` forms must equal an anchor's name or one of
its `also` aliases, or contain it, or be contained in it, with containment allowed only from
four characters up so that a short form such as 紀功碑 cannot match at large.

From **石索 二**: 魯相韓勑造孔廟禮器碑 (leaf 64), 乙瑛碑 (56), 孔宙碑 (80), 史晨碑 front and
back (96 and 102), 司隸校尉魯峻碑 (145), 衡方碑 (165), 婁壽碑 (175), 李翕西狹頌 (119),
成陽靈臺碑 (133), 西嶽華山廟碑 (155), 淳于長夏承碑 (107), 嵩山太室神道石闕銘 (10),
北海相景君碑 (36), 石門頌 (48) and 郙閣頌 (126).

From **石索 四**: 武梁祠堂畫像 (leaves 22 and 30), 張遷碑 (60), 後漢竹邑侯相張壽碑 (91),
吉成侯州輔碑 (101), 魯相謁孔廟殘碑 (105), 魏公卿上尊號奏 (111), 受禪表 (129), 孔羨碑 (139)
and 吳天璽紀功碑 (157). Five of those nine came out of the full-width sweep.

From **石索 五**: 尖山摩崖 (88).

For a stele the surveys also photograph, the index now shows all three at once: 孔宙碑 gives
the 1939 plate, the text volume's discussion of it, and the 1821 woodcut.

### The five that matter to the stone-sutra sites

| leaf | heading | what the leaf shows |
|---|---|---|
| 石索 五 scan 70 | 北齊王子椿徂來山摩崖 | the woodcut of the rubbing: 般若波羅蜜經 冠軍將軍梁父縣令王子椿, which is CLS 2 and 3 |
| 石索 五 scan 72 | 徂來山摩崖二 | the second Culai Shan piece, on its own leaf |
| 石索 五 scan 88 | 北齊尖山韋子深摩崖 | the large characters 大沙門僧安與漢大丞相京兆韋賢 |
| 石索 五 scan 90 | 北周大象岡山摩崖 | the woodcut dated 大象二年七月三[日], naming 比丘惠暉, 比丘尼法會, 比丘道成 and 苑主鄭思祖 |
| 石索 五 scan 92 | 尖山大佛頂摩崖 | 大空王佛 in characters three 尺 across, which local people call 大佛頂 |

鐵山, 葛山 and 水牛山 are **not** in 石索 五. Of the four mountains the Fengs give only
尖山 and 岡山. That is a finding, not a gap in the sweep.

Scan 91, which an earlier pass had recorded as the 崗山 anchor, is the **continuation** of the
岡山 entry rather than its start. The exhaustive sweep found the heading at scan 90, and both
leaves are now recorded for what they are.

`scan` is the 0-based index used both in the IIIF id (`<id>$N`) and in IA's own
`/page/nN` reader URL. Leaf N+1 of the sequence.

### Method, including what failed

Every leaf was fetched through the IIIF image API and laid out as contact sheets; every leaf
that showed a heading was fetched again, larger, and read a second time; the few still
unclear were fetched whole.

Deciding by eye which leaves carry a heading is the weak link in that, so it was measured
instead: a heading is cut large and continuation prose small, which should show as the
horizontal run-length of ink in the margin. **It does not.** The woodcut facsimiles of the
rubbings are solid black and produce runs as long as any large character, so headings scored
5 to 15 and continuations 5 to 19, with no separation at all. The detector was dropped and
the spotting stayed visual, at twice the magnification.

**The band was widened for 石索 四, and it mattered.** The first three volumes were read
through the rightmost 27 per cent of each leaf, on the reasoning that an entry's first column
is its rightmost. 石索 四 was read that way as far as leaf 115 and then again across the full
width, which is the reading recorded here. The wider band found six headings the narrow one
cannot see:

- four set **horizontally across the top** of a wide plate, reading right to left over the
  middle of the leaf: 漢山陽麐鳳碑 (78), 漢竹邑侯相張壽殘碑 (91), 漢永初殘石六種 (95) and
  黃初石刻 (153);
- one standing in the **second** column, because the first still carried the end of the
  previous plate: 魏太和景元石門摩崖 (149);
- the **opening leaf**, where the entry heading 武氏左右室畫像十石 sits beside the volume
  title and the compilers' names rather than in the margin (leaf 2).

A second distinction had to be drawn in the pictorial section, and it is a judgement rather
than a rule the book states. Every plate carries a label at its right edge. Labels cut
**white on black** belong to the rubbing: they are the cartouches carved on the stone,
naming an auspicious omen or a figure. Labels printed **black on white** are the editors',
and they are of two kinds, a plate number within one monument (左石三, 畫像石二 餘二石未錄)
and the name of a new monument (嘉祥劉村洪福院漢畫像石). Only the second kind is an entry,
which is why leaves 46, 52, 53 and 57 are anchored while their neighbours are not.

So **the three volumes read through the narrow band may hold horizontal headings that were
never in view.** Nothing says they do; nothing says they do not. They have not been swept
again.

What the full-width sweep still cannot see: it reads the top third of a leaf, where a heading
belongs. One would be missed only if a new entry began lower down a leaf whose upper part
still carried the previous entry. Nothing of the kind appears in 石索 四, but the sweep
cannot prove the absence.

Four readings remain uncertain and say so in the file rather than being tidied up: the fourth
character of 漢永元[?]閣石刻, the third of 漢金[?]闕, the second of 隋[?]魏曹子建碑 and the
seventh of 唐普樂寺僧九宅等造像石刻.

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
