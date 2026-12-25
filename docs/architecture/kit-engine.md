# The kit engine (in development, December 2026)

The kit engine is the design lashon is moving to. It is not yet in this repository; this page describes it so that the direction
is clear. The engine that is in the repository today is described in [first-engine.md](first-engine.md).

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
- Learned from nothing, with a first small set of steps, about a third of those rows are said. The gap is known by kind: most of
  it is what the earlier programs learned from the text in ways that are not yet written as steps; about a seventh came from
  grammar books and word tables and belongs in a kit as given lines.
- Forms that stand without a source word (helping words, particles) are marked as such, not left unexplained.

Not done: steps that build on what earlier steps found, steps for pieces inside a word and for chains of pieces in a fixed
order, a first set of links made without the earlier programs, and the move of the engine into this repository.
