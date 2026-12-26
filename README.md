# lashon

*lashon* (Hebrew לָשׁוֹן: tongue, language). Learning the structure of little-known languages from translated texts.

**For any language with a translated text, lashon aims to produce:**
- **a language kit:** how the language builds its words and sentences, as readable rules and data;
- **a full alignment:** every word of the text linked to the source by the language's own grammar, or openly marked as open;
- **a grammatical cut of every word** into its parts (stem, beginnings, endings, marks of tone), labelled the same way in every
  language.

All of it comes from running programs on a translated text. No linguist has to prepare anything and no language model is asked.
The programs read a text in the language beside the same text in a well-analysed source, and work out which words stand for
which, how words are built, what order the sentence takes and what agrees with what.

It is meant for languages that are mostly undescribed. Large language models are weak on exactly those languages, because they
have seen almost none of their text; a description learned from the text itself is what is missing. For most such languages the
one large text that exists beside an analysed source is a translation of the New Testament (from Koine Greek) and often of the
Hebrew Bible. lashon uses these translations because they are the widest parallel text there is, not because its aim is Bible
translation.

## Three languages, three roles

lashon keeps what it knows apart from the programs that use it.

| | role | what is written in it |
|---|---|---|
| **Lisp notation** | the knowledge | the kit of each language (what was found) and the steps (what may be tried) |
| **Python** | the fixed programs | a reader, a solver and a judge, the same for every language |
| **Rust** | speed only | a fixed program moved over when it has become the slow part |

**Knowledge about a language, and about how to find it, is not in the code.** What was found stands in the language's kit, as
rules in Lisp notation over a tree of numbers. What may be tried stands in step declarations: a rule with holes, the evidence
counted for it, and the kit line it proposes. How sure something has to be stands in one settings file.

This is not Python code translated into Lisp programs. The steps are declarations that say *what may be tried*; one small fixed
program reads them. By design there is no Lisp code that could loop, or give another result on another run: that is a decision, kept so that
every kit has one meaning and every run can be repeated. When code moves from Python to
Rust, the same logic moves, for speed. Here it is the knowledge that moves, out of the code, and the code that remains shrinks
to a reader, a solver and a judge. **New ground is covered by adding declarations, not by adding code.**

A kit line, as it was found in a Turkish text (14 is the field "case", 2 its value "genitive"; the letters stand in the kit's
table of forms):

```lisp
; ending 'in' on a stem that is itself a written word: case = genitive (1791 uses, holds 99%)
(piece P1 (block 1) (end 1) (env (written ?s 3)) (values (14 2)) (weight 993) (sure 1) (origin 1))
```

More, with a step declaration: [docs/architecture/three-languages.md](docs/architecture/three-languages.md).

This principle is the design of the kit engine (`lashon/kitengine/`, below). The earlier engine (`lashon/loop/`), written in
Python with its inner loop in Rust, still has much of its knowledge in the code.


**A catalog of questions.** What is asked of the analysed Greek and Hebrew, and what each answer fills, is itself a
declaration file: layers of facts about the source words (each field with its number, the question put to Context Fabric,
and the numbers of the answers) and entries, each one question about a language ("does it mark on a verb whether the next
verb has the same subject?") with the steps that ask it and the places its answer fills. An entry may point to the same
question in a published list of grammar questions (Grambank); that list's own answer for a language is then a judge of
ours, never an input. See [the kit engine](docs/architecture/kit-engine.md).

## Where it stands (December 2026, development)

| | what it is | state |
|---|---|---|
| **the first engine** (`lashon/loop/`) | starts from nothing and works in rounds; a round proposes something and keeps it only if it describes the text more shortly; ends with a report and a first kit in one file | in this repository; one command, `python -m lashon analyse TEXT_FOLDER --name NAME`; good on four well-known test languages (Swahili, Ganda, Hindi, Arabic), clearly less on little-known ones |
| **the kit engine** (`lashon/kitengine/`) | every word described by rows of a numbered tree, each with a sureness; a tree is built from the text, a first set of links and the kit alone; the learner is driven by step declarations | in this repository, in development; `python -m lashon.kitengine` (learn, build, and two checks); the kits and trees of the test languages are not published; carries the analyses of eleven test languages from seven families and gives the same bytes on every run |

Development figures for the kit engine, measured against trees made earlier by about 180 separate programs (not a gold
standard): kits reproduce 99.4 % of those trees' rows, 85.9 % by rules and the rest as listed exceptions; learned from nothing,
with a first set of about thirty steps, half of the rows are said (54.7 %), and two thirds (66 %, ten languages) when the lines
from grammar books and word tables stand beside the learned kit. The engine makes its own input from the aligner's pairs and
the votes of outside witnesses, and a kit's surest lines tie words before the aligner is asked.

What a grammar says of a language can be added as formal rules written from it, in a part of the kit that is attributed and
removable; the engine itself never reads prose and never calls a model. Tools that help language experts write such rules are
planned.

**Not done yet:**
- the first set of links for the kit engine made without the earlier programs, and one command from a text to its kit;
- good kits for little-known languages, which is what all of this is for;
- most of what the earlier programs found, written as steps; pieces inside a word; chains of pieces in a fixed order;
- much of grammar beyond agreement, order and the marks of person, tense and case (negation, how words are derived);
- the small words (and, in, is, that): many are now marked as words of the language without a source word, few are explained;
- the analysed source as a package that comes with lashon, so that the commands run anywhere;
- checks by outside reviewers: all results here are checked by our own measures and reading only.

Details: [the kit engine](docs/architecture/kit-engine.md), [the first engine](docs/architecture/first-engine.md).

## How it sees a sentence

The source is a fixed tree with standard numbers: every word has a class (noun 10, verb 20, ...), every group a head, every
link a name (owner, describing, article, ...). One number means one thing in every language. The numbered trees of the Greek New
Testament and of the Hebrew Bible (with its Aramaic) are made and published by [geza](https://github.com/bcv-commons/geza), from
MACULA and other open analyses; lashon reads them at fixed versions. The builder in this repository
([`lashon/trees/`](lashon/trees/numbers.py)) is kept for comparing.

The text of the language is laid against this tree. What is not yet matched is a gap, and the work is to close the gaps: every
word gets rows that say what is in it (class, case, person, the source word it goes to), each with a sureness that further
evidence raises or lowers. The word stays whole; a cut into parts is one view of its rows.

## The language kit

One kit per language, versioned, made once and improved over time, usable by any program. It holds how words divide into parts,
rules of the language as data, learned word lists, a typological profile, stems per source word and noun classes, and for every
item how well it was tested and where it came from. See [docs/architecture/language-kit.md](docs/architecture/language-kit.md)
and the file format in [docs/kit-format.md](docs/kit-format.md).

## Not only the Bible

The analysis needs a **parallel text**: the same content in two or more languages, aligned by sentence or verse. Any such text
can feed a kit. Texts under any licence can be learned from: texts that may not be republished stay on the local machine, and
what is published is what was learned from them (rules, word cuts, lists, statistics, links without the words), never the text.

Linguists and anyone interested in the languages themselves are the people lashon is for; no interest in Bible translation is
needed. Where lashon comes from, its sister projects and what exists elsewhere:
[docs/architecture/background.md](docs/architecture/background.md).

## Layout

```
docs/        scope, kit format, rule language; architecture/ (the three languages, both engines, the kit, background)
import/      translated texts, filed by licence; texts outside the open licences stay local
kits-draft/  example kits used to settle the format
record/      held-back material and tables every kit refers to
research/    survey of existing work and resources we may build on (with licences)
kits/        one folder per language (to come; possibly a dataset of its own)
lashon/      the code: kitengine/ (the kit engine: reader, solver, judge; data/ holds the steps, the table shapes, the
             settings and the kit of universals), loop/ (the first engine), trees/ (numbered source trees, for comparing), base/ (texts, verse
             references, the source), cuts/ (word cuts), lists/ (learned word lists), profile/ (typology),
             repairs/ (per-language rules for alignments), adapters/ (the one place that reaches into anaf, only when
             it is installed)
tests/       the tests, on invented languages whose answer is known
```

## Building the fast programs

The kit engine runs in Python alone. Two small Rust programs make it fast; they are not in the repository, so build them once on every
machine, and again after a pull that changed them (no packages are fetched):

    cargo build --release --manifest-path lashon/kitengine/rust/Cargo.toml

## Licence

- Code: MIT (`LICENSE`; `NOTICE` says where it came from).
- Language kits and other data made here: CC BY 4.0, unless a file's record states another licence it inherits.
- Material that may not be republished (protected texts, grammar books, answer keys under non-commercial licences) is never in this
  repository.
