# Background

## Where it comes from, and the two sources

lashon grew out of alignment work in [anaf](https://github.com/bcv-commons/anaf) (alignment of translations to the Hebrew and
Greek source), with [geza](https://github.com/bcv-commons/geza) (source-side analysis, and the bridge between Hebrew and Greek)
and a drafting project as its first users. The Bible is the first corpus because it exists in more languages than any other
text, with a source analysed word by word.

- **Hebrew**: every tool built for the Hebrew Bible stays and is kept up.
- **Greek**: for a language with only a New Testament, the Greek source is the main one. lashon adds tools that read the Greek
  side more fully, in a part of their own (`lashon/greek/`); the rest of the code is shared with the alignment project and names
  Greek words only by identifier ([../scope.md](../scope.md), principle 8).

## What already exists elsewhere

A survey of about 90 methods and 75 resources (`research/SUMMARY.md`) found no open project that keeps a maintained, versioned
description per language learned from parallel text; the closest work publishes papers or one-off tables. lashon takes in open
resources as checks, baselines and tools (Grambank and WALS as answer keys, CLDF as a publishing form, Morfessor as a fixed
baseline for every cut, collections of linguists' glossed examples), each only after its licence is read again on its own page.

For the kit engine, the nearest established forms were looked at as well: finite-state descriptions of word building (slot
order as data, sound rules by context), constraint grammars for context across words, and the mode declarations of inductive
logic programming for saying what shape of rule may be tried. None of them carries a sureness per statement, and none learns a
description from parallel text alone; lashon's notation borrows their ideas and keeps one small core of its own.

## Not only the Bible

The analysis needs a **parallel text**: the same content in two or more languages, aligned by sentence or verse. Any such text
can feed a kit (other translated books, legal or UN texts, subtitles, FLORES-style sentence sets). A corpus enters through an
adapter that supplies units (verses, sentences), and optionally word alignments and a source-side analysis; see
[../scope.md](../scope.md).

Texts under any licence can be learned from: `import/` files each text by its licence, keeps texts that may not be republished
on the local machine only, and publishes what was learned from them (word cuts, lists, rules, statistics), never the text.
