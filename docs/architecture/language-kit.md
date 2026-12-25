# The language kit

lashon keeps what it learns about a language as a versioned **language kit**: one per language, made once, improved over time,
usable by any program. The file format is in [../kit-format.md](../kit-format.md).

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

Every item says how well it was tested (`confirmed`, `development`, or `carried` from another text) and where it came from
(`cited` from a source, `found` in the texts, or written from a language `model`). A repair adopted for a language is used for
every text of that language, and marked as carried wherever it was not measured.

## The kit in the kit engine

In the kit engine ([kit-engine.md](kit-engine.md)) the kit is also what carries the analysis: a tree of a text is built from the
text, the first links and the kit alone. Its rules are lines in Lisp notation over the numbered tree; each line has a weight, a
sureness and an origin (learned from the text, taken from a grammar used as a tool, taken from an outside table). The letters of
the language stand in one table of forms and nowhere else. How this form and the format above become one is still open.
