# lashon

*lashon* (Hebrew לָשׁוֹן: tongue, language). Language structure analysis from translated texts.

**Status: being set up (December 2026). The kit format (version 0.5) is settled for a first use; code and the first kits follow in steps.**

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

## Where it comes from

lashon grows out of Bible-alignment work in [anaf](https://github.com/bcv-commons/anaf) (alignment of translations to the Hebrew and
Greek source), with [geza](https://github.com/bcv-commons/geza) (source-side analysis) and a drafting project as its first users.
The Bible is the first corpus because it exists in more languages than any other text, with a source analysed word by word.

## Not only the Bible

The analysis needs a **parallel text**: the same content in two or more languages, aligned by sentence or verse. Any such text can
feed a kit (other translated books, legal or UN texts, subtitles, FLORES-style sentence sets). A corpus enters through an adapter that
supplies units (verses, sentences), and optionally word alignments and a source-side analysis; see `docs/scope.md`.

Texts under any licence can be learned from: `import/` files each text by its licence, keeps texts that may not be republished
on the local machine only, and publishes what was learned from them (word cuts, lists, rules, statistics), never the text.

People interested only in language structure, not in Bible translation, are welcome.

## Layout (planned)

```
docs/        scope, kit format (docs/kit-format.md), rule language, how results are judged
import/      translated texts, filed by licence; texts outside the open licences stay local, what is learned from them is published
kits-draft/  example kits used to settle the format
record/      held-back material and tables every kit refers to
research/    survey of existing work and resources we may build on (with licences)
kits/        one folder per language (later; possibly a dataset of its own)
lashon/      the code (comes here from anaf in steps)
```

## Licence

- Code: Apache-2.0 (`LICENSE`).
- Language kits and other data made here: CC BY 4.0, unless a file's record states another licence it inherits.
- Material that may not be republished (protected texts, grammar books, answer keys under non-commercial licences) is never in this
  repository.
