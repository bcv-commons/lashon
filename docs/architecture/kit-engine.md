# The kit engine (in development, December 2026)

The kit engine is the design lashon is moving to. Its programs are in `lashon/kitengine/`; the kits and trees of the test
languages are not published. The earlier engine is described in [first-engine.md](first-engine.md).

```
python -m lashon.kitengine learn  TREE_IN KIT_FOLDER      the kit proposed from the text and the first links
python -m lashon.kitengine build  KIT_FOLDER TREE_IN OUT  text + first links + kit -> tree
```

| file | what it is |
|---|---|
| `data/steps.lisp` | the steps: what the learner may try |
| `data/shapes.lisp` | the shapes of a kit's tables: a table row is a short writing of one rule |
| `data/settings.json` | every number of the judge, one file for all languages |
| `data/row_kinds.tsv` | which field makes a row "about" person, tense, case ... |
| `data/universal/` | the kit of what holds in every language so far |
| `engine.py`, `sexp.py` | reader and solver |
| `learner.py` | the learner and its judge |
| `build.py`, `refs.py`, `bystep.py`, `gap.py` | the build command and the comparisons with a reference tree |

## The idea

Every word of a text is described by **rows of a numbered tree**. A row says one thing about a word, or about a piece of it: its
class, its case, the person of its subject, the source word it is linked to. Each row has a sureness and, where it is known, the
place in the word (from which letter to which). The word stays whole; a cut of the word into parts is one view of these rows.

The source side (Koine Greek, Hebrew, Aramaic) is a fixed, published tree with the same numbers, made by
[geza](https://github.com/bcv-commons/geza). One number means one thing in every language: field 14 is always "case", value 2 of
it always "genitive". Names in English exist only as a table beside the numbers.

## The parts

| part | what it is | written in |
|---|---|---|
| kit | what is known about one language: rules, pieces, per-form lines, exceptions; its only letters stand in one table of forms | Lisp notation and tables |
| steps | what the learner may try: a kit rule with holes, the evidence counted for it, the line it proposes | Lisp notation |
| settings | every number the judge uses; one file for all languages | data |
| reader, solver, judge | the fixed programs: read a kit, find where a rule holds, decide whether a proposed line passes | Python |

Why it is split this way: [three-languages.md](three-languages.md).

## From text to tree

1. **Input**: the text of the language, a first set of word links from a statistical aligner (a tool at a fixed version), and
   the numbered source tree.
2. **Learning**: the learner reads the steps, fills each step's holes from the text and counts the evidence. The judge lets a
   line pass only if it has enough instances, holds on enough of them, holds more often than chance for that value, and holds in
   each half of the text.
3. **Building**: one command reads the kit and writes the tree. Rules are grouped in blocks that are evaluated in rising order;
   a rule sees the input and the rows of lower blocks only, so every kit has one meaning and always ends. A rule may also make a
   link, which later blocks see.
4. **Weights**: every row carries the rule that made it and a weight. Rows said by several rules are combined in one fixed way.

A kit may inherit kits of a higher level (what holds in all languages, what holds in a family), so that a language starts from
what is already known above it.

## Where it stands

Figures of December 2026, on eleven test languages from seven families (Turkic, Uralic, Quechuan, Nakh-Daghestanian,
Pama-Nyungan, Trans-New Guinea, Reefs-Santa Cruz). The measure is agreement with trees made earlier by about 180 separate
programs. Those trees are not a gold standard; they are the best description we had.

- The earlier trees can be carried by kits: 99.4 % of their rows are reproduced, 85.9 % by kit lines and the rest as exceptions
  kept by place. A second run gives the same bytes.
- Learned from nothing, with a first set of about thirty steps, half of those rows are said (53.1 %; a row counts as said when
  a row of the new tree holds all its values, the place in the word aside). The gap is known by kind: most of it is what the
  earlier programs learned from the text in ways that are not yet written as steps; about a seventh of the earlier rows came
  from grammar books and word tables and belongs in a kit as given lines. Of the rest, 58 % are said.
- What "from nothing" still leans on: the kits are learned from the aligner's links as the earlier programs had cleaned them
  (many weak links had been set aside). Learned from the links as the aligner first gave them, six of the languages say 45 %
  instead of 51 %; built from them as well, 43 %. A kit line can now set a link aside, and one universal line does so for the
  aligner's weakest links; what is still taken over is how sure each link is, which the earlier programs decided with other
  witnesses. Producing that from the aligner's files is the engine's next part.
- A case of the language is not the case of the source: an ending such as the Turkish genitive goes with the Greek genitive
  only about half of the time. The judge therefore has a second profile for endings that are strongly skewed without being
  near-certain, and the weight of a row says how often it holds.
- Forms that stand without a source word (helping words, particles) are marked as such, not left unexplained.

Not done: steps that build on what earlier steps found, steps for pieces inside a word and for chains of pieces in a fixed
order, and a first set of links made without the earlier programs.
