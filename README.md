# lashon

*lashon* (Hebrew לָשׁוֹן: tongue, language). Learning the structure of little-known languages from translated texts.

**The aim** is better knowledge of languages that are mostly undescribed: how their words are built, how their sentences are
ordered, what agrees with what. For most of them the only large text that exists, and that is aligned word by word with an
analysed source, is a translation of the New Testament (from Koine Greek) and often of the Hebrew Bible. lashon uses those
translations as its first material because they are the widest parallel text there is, not because its aim is Bible
translation.

**Status (December 2026): being set up.** What exists now:
- the kit format, version 0.7, settled for a first use ([`docs/kit-format.md`](docs/kit-format.md));
- the rule language that kits write target-side rules in ([`docs/rule-language.md`](docs/rule-language.md));
- two example kits used to settle the format (Hindi, Swahili; [`kits-draft/`](kits-draft/));
- an import layout that files every text by its licence ([`import/`](import/));
- a survey of existing research and resources we may build on, with licences ([`research/`](research/)).

- the code (`lashon/`), moved from the alignment project anaf on 2026-12-11: reading a translated text and its source, the
  word-cut learner (built first for Bantu languages), learned word lists and profiles, and the per-language repairs the
  alignment builder applies. anaf now imports it from here.

Next: the first real kits (Hindi, then Swahili), read by the alignment builder in place of its own configuration; tools that
use the Greek source more fully.

lashon learns how a language builds its words and sentences from texts that exist in translation, and keeps what it learns as a
versioned **language kit**: one per language, made once, improved over time, usable by any program.

A kit holds, for one language:
- **cut**: how its words divide into parts (prefixes, stems, endings), with labels;
- **grammar**: rules of the language, written as data;
- **lists**: learned word lists (helper verbs, small grammatical words, ...);
- **profile**: a typological description (word order, agreement, ...);
- **lexicon** and **nouns**: stems per source word, noun classes;
- **rules**: target-side rules in a readable rule language;
- **repairs**: rules that correct word alignments for this language;
- **trust**: how reliable each item is, and what it was measured on;
- **record**: origin, licence and evidence level of every item, for every text and source it was measured on.

Every item says how well it was tested (`confirmed`, `development`, or `carried` from another text) and where it came from (`cited`
from a source, `found` in the texts, or written from a language `model`). A repair adopted for a language is used for every text
of that language, and marked as carried wherever it was not measured.

## Where it comes from, and the two sources

lashon grew out of alignment work in [anaf](https://github.com/bcv-commons/anaf) (alignment of translations to the Hebrew and Greek
source), with [geza](https://github.com/bcv-commons/geza) (source-side analysis, and the bridge between Hebrew and Greek) and a
drafting project as its first users. The Bible is the first corpus because it exists in more languages than any other text, with a
source analysed word by word.

- **Hebrew**: every tool built for the Hebrew Bible stays and is kept up.
- **Greek**: for a language with only a New Testament, the Greek source is the main one. lashon adds tools that read the Greek
  side more fully, in a part of their own (`lashon/greek/`); the rest of the code is shared with the alignment project and names
  Greek words only by identifier (`docs/scope.md`, principle 8).

## What already exists elsewhere

A survey of about 90 methods and 75 resources (`research/SUMMARY.md`) found no open project that keeps a maintained, versioned
description per language learned from parallel text; the closest work publishes papers or one-off tables. lashon plans to take in
open resources as checks and baselines (Grambank and WALS as answer keys, CLDF as a publishing form, Morfessor as a fixed baseline for
every cut, collections of linguists' glossed examples), each only after its licence is read again on its own page.

## Not only the Bible

The analysis needs a **parallel text**: the same content in two or more languages, aligned by sentence or verse. Any such text can
feed a kit (other translated books, legal or UN texts, subtitles, FLORES-style sentence sets). A corpus enters through an adapter that
supplies units (verses, sentences), and optionally word alignments and a source-side analysis; see `docs/scope.md`.

Texts under any licence can be learned from: `import/` files each text by its licence, keeps texts that may not be republished
on the local machine only, and publishes what was learned from them (word cuts, lists, rules, statistics), never the text.

Linguists and anyone interested in the languages themselves are the people lashon is for; no interest in Bible translation is
needed.

## Layout

```
docs/        scope, kit format, rule language
import/      translated texts, filed by licence; texts outside the open licences stay local, what is learned from them is published
kits-draft/  example kits used to settle the format
record/      held-back material and tables every kit refers to
research/    survey of existing work and resources we may build on (with licences)
kits/        one folder per language (to come; possibly a dataset of its own)
lashon/      the code: base/ (texts, verse references, versification, the source, the paired corpus), cuts/ (word cuts),
             lists/ (learned word lists), profile/ (typology), repairs/ (per-language rules for alignments),
             adapters/ (the one place that reaches into anaf, only when it is installed)
tests/       checks that lashon stands alone
```

## Licence

- Code: MIT (`LICENSE`; `NOTICE` says where it came from).
- Language kits and other data made here: CC BY 4.0, unless a file's record states another licence it inherits.
- Material that may not be republished (protected texts, grammar books, answer keys under non-commercial licences) is never in this
  repository.
