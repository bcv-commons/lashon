# lashon

*lashon* (Hebrew לָשׁוֹן: tongue, language). Learning the structure of little-known languages from translated texts.

**Analysing any language and producing for that language:**
- **a rule kit:** how the language builds its words and sentences, as readable rules and data;
- **a grammatical aligner,** as a replacement for an only statistical aligner: every word of a text linked to the source by the language's own grammar;
- **a standardized grammatical tokenizer:** every word cut into its parts (stem, beginnings, endings, marks of tone), each part labelled the same way in every language.

All three come from running a script on a translated text. No linguist has to prepare anything and no language model is asked.
The script reads a text in the language beside the same text in a well-analysed source, and works out by itself which words stand
for which, how words are built, what order the sentence takes and what agrees with what.

It is meant for languages that are mostly undescribed. Large language models are weak on exactly those languages, because they
have seen almost none of their text; a description learned from the text itself is what is missing. For most such languages the
one large text that exists beside an analysed source is a translation of the New Testament (from Koine Greek) and often of the
Hebrew Bible. lashon uses these translations because they are the widest parallel text there is, not because its aim is Bible
translation.

## The three products, and how far each is

| product | what it is | where it stands (December 2026, development) |
|---|---|---|
| rule kit | stems, beginnings and endings per source word, kinds of nouns, agreement, word order, small words, each marked sure, likely or guess | made by the one command (`kit.yaml`, `kit.md`); good on four well-known test languages, clearly less on little-known ones so far |
| grammatical aligner | every word of the text linked to the source by the kit, or openly marked as the language's own grammar or as not known; can be kept as the kit plus its exceptions | runs on its own (`python -m lashon.loop.links`, `python -m lashon.loop.compact`); an outside statistical aligner (eflomal) still gives first guesses, and the kit takes over more with every turn of the wheel |
| grammatical tokenizer | the cut of every word into labelled parts; for verbs that carry many parts (tables of thousands of forms, as in Papuan and Bantu languages) the beginning and the ending are taken apart into slots (who does it, when, to whom, ...), guided by what the source says: each slot a small table, the order found, a piece that says two things at once kept as one, a sound rule where the language has one; tone marks are cut like any part where they are grammar | the cut and the verb's slot tables are in the kit, made by the one command (on Swahili, Ganda, Hindi and Arabic the new tables write 3.8 points more verb beginnings and endings of unread text right than the earlier ones, in 16 of 16 runs); the Papuan texts gain little so far, because their verbs are not yet cut well; "how many" (two, three, a few) is tested on invented languages only |

## What it does today (December 2026, development)

Given a text and the analysed Greek behind it, the programs start from nothing and work in rounds. Every round proposes
something (a word, an ending, a small word between two nouns) and keeps it only if it describes the text more shortly. The
finished result is measured on chapters the programs never read, and beside a copy of the text with its verses mixed up, which
must give nothing.

One command does it all and ends with a report to read (`report.md`) and a first language kit in one file (`kit.yaml` for programs,
`kit.md` to read), in which every entry is marked sure, likely or guess:

```
python -m lashon analyse TEXT_FOLDER --name swahili
```

Where marks over or under letters come and go on the same letters (tone written only where it matters), the first kit is learned again with each such mark read apart, and a mark is kept apart only where the text, paying to put it back, gets shorter.

After the first kit the command learns on in stages:

- what other translations of the same text propose, and the language's own books of the Hebrew Bible as more text, where the source file names them;
- words for what the source says only inside its words (person, tense, voice, case);
- the wheel: the aligner reads the text again, cut as the kit now cuts it, and what it finds new is offered to the kit, turn after turn while that helps;
- beginnings and endings chosen by the tense of the source, and beginnings and endings made of several pieces in a row (Swahili *a-li-*);
- one source word said by several words of the language (a phrase), unless `--no-phrases` is given.

A stage is kept only where the language's own text gets shorter by it (more text of the language is always kept), so nothing has to be set for a language or its family. Count on several hours for a New Testament on a laptop; started again, the command goes on where it stopped. Where the analysed source
lies is said once, in a small source file (`python -m lashon` explains the options). That source is not yet packaged with lashon;
until it is, the command runs only where the source has been set up. First guesses come from an outside word aligner (eflomal), if one is named there.

| what it does | what comes out |
|---|---|
| learns the words | which stems, beginnings and endings stand for which source word; words that go with a kind of word and have no source word behind them, such as a helping verb |
| finds the grammar | kinds of nouns and rules of agreement, as readable lines |
| takes the account | what every letter of the text is, and how much is still unexplained |
| writes the report | how far it got, the order of the sentence, small words, marks of person, the surest words, what is still open |

Tried so far on four well-known languages, used as tests because their grammar can be checked: Swahili, Ganda, Hindi and
Arabic, with the same program. Hindi and Arabic were learned from nothing. Swahili and Ganda, which are related, were also given a
start from each other: how often each kind of step is taken, no words. The only other setting was for the script (Arabic read
without its vowel points). It finds, for example, the noun classes of
Swahili and Ganda with their words for "of", masculine and feminine in Hindi, the person marks on verbs, and the word order of
each language (in Hindi the verb comes last; in Arabic the object and the owner follow). These are development results: checked by the measures above and by
our own reading, not yet by outside reviewers.

**Beside the kit, a full alignment** (`python -m lashon.loop.links`): every word of the text linked to the source, marked sure, likely or guess, or
openly marked as the language's own grammar or as not known. It can also be kept as the kit and the exceptions
(`python -m lashon.loop.compact`): what the kit's own reading gives is not written down, only what differs from it. Both are run on their own so far, not yet by the one command.

**Tone.** Where a spelling writes tone with marks on the vowels, the marks are first written as separate Unicode marks after their
vowel, then cut like any other part. The text decides which marks are grammar: a mark that comes and goes on the same letters and goes
with something in the source (future, a command, a person) is a part; a mark the writer leaves out counts as unknown, not as "no tone";
any other mark stays part of its letter. Tone that is not written at all cannot be cut; forms that differ only by it are marked open.

**Not done yet:**
- the analysed source as a package that comes with lashon, so that the command runs anywhere;
- good kits for little-known languages, which is what all of this is for: a first run on one has been made, and finds clearly less than in the four above;
- much of grammar beyond agreement, order and the marks of person and tense (negation, how words are derived);
- turning the one-file kit the programs write now into the full **language kit** described below;
- the aligner and the tokenizer run by the one command, so that the outside statistical aligner is no longer needed;
- the small words (and, in, is, that): the programs still leave most of them unexplained.

## How it sees a sentence

The source is a fixed tree with standard numbers: every word has a class (noun 10, verb 20, ...), every group a head, every
link a name (owner, describing, article, ...). The table of numbers is in [`lashon/trees/numbers.py`](lashon/trees/numbers.py)
and maps onto Universal Dependencies. The text of the language is laid against this tree; what is not yet matched is a gap, and
the work is to close the gaps, clause by clause. The Greek New Testament is built this way from MACULA Greek; the Hebrew Bible
(with its Aramaic) from the same project's trees, as a layer under its own licence (CC BY-SA 4.0). Kits are not learned from the Hebrew tree yet;
it serves as a second way to check a kit learned from the Greek.

## The language kit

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
lashon/      the code: loop/ (learning a language from nothing, the grammar page, the account), trees/ (the numbered source
             trees), base/ (texts, verse references, the source), cuts/ (word cuts), lists/ (learned word lists),
             profile/ (typology), repairs/ (per-language rules for alignments), adapters/ (the one place that reaches into
             anaf, only when it is installed)
tests/       the tests, on invented languages whose answer is known
```

## Licence

- Code: MIT (`LICENSE`; `NOTICE` says where it came from).
- Language kits and other data made here: CC BY 4.0, unless a file's record states another licence it inherits.
- Material that may not be republished (protected texts, grammar books, answer keys under non-commercial licences) is never in this
  repository.
