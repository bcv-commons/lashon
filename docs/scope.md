# Scope and principles (draft 2, 2026-12-12)

Background: an internal proposal of 2026-12-11, with feedback from geza and the drafting project.

## Aim (owner, 2026-12-12)
Better knowledge of languages that are mostly undescribed. lashon is not about Bible translation or Bible texts; it uses
translated texts because for most such languages they are the only large text aligned with an analysed source, and opens to
every other parallel text it can get (corpus adapters below). Since that text is mostly a New Testament translated from Koine
Greek, lashon uses the Greek source as fully as it can, IN ADDITION to the Hebrew tools it inherited, which all stay.

## What lashon is
- A builder of **language kits**: per language, what was learned about its structure, versioned, with evidence and origin per item.
- A set of **methods** that learn structure from parallel text: word cuts from translation families, noun classes, word order,
  agreement, helper-verb and small-word behaviour, repair rules for alignments.
- A place for **measurement**: every method states what it was measured on and how well it held.

## What it is not
- Not an aligner (anaf aligns; any aligner's links can feed lashon).
- Not a source-side analysis (geza analyses Hebrew and Greek; lashon PINS such tables by version, never copies them).
- Not a judge of its own results: adoption of a change to links or cuts needs a verdict from outside the builder.

## Principles carried over
1. **Made once, kept as a tool.** A kit item is learned once and then applied to every text of the language, every source route.
2. **Links are produced freely; confidence is marked clearly.** An item applied where it was not measured is marked "carried".
   A rule that REMOVES links deletes them everywhere and records every deleted link in a side channel (marked "carried" where
   the rule was not measured), so that nothing disappears without a trace.
3. **Evidence level per item**: confirmed / development / carried, untested.
4. **Origin and licence per file and row.** Protected texts and protected grammar books are never republished; rules learned from
   them may be. Answer keys under non-commercial or share-alike licences are keys only, never kit content.
5. **Held-back material is a registry**: every split set aside for testing is recorded so that no builder reads it.
6. **Corpus-neutral core, two sources first.** Methods take a parallel text through an adapter, and the core assumes no particular
   corpus. The Bible adapter is the first, and in it the Greek and the Hebrew source are both first-class: for a language with
   only a New Testament the Greek route is the main one, and items learned on one route reach the other by the means the kit
   format names (`carried_by`).
7. **Source side by reference**: a kit's record names the source tables and versions it was learned against.
8. **Greek words have one place.** The Hebrew tools stay as they are; tools that work with Greek words are added beside them, in
   a part of their own (`lashon/greek/`). All other code is shared with the alignment project, which keeps Greek words out of its
   tools. In the shared code Greek is named only by identifier (`grc:` ids, ending codes, meaning codes) and never written as a
   word, in Greek script or in Latin letters; this holds for comments and data files too. Shared code never imports from the Greek
   part. Greek text that only passes through as data (the forms and lemmas the source reader hands on) is not affected.

## Corpus adapters (planned)
| Adapter | Units | Source analysis | Status |
|---|---|---|---|
| Bible (through anaf / geza) | verses | Hebrew / Greek word parts, clauses, concepts | first |
| Sentence sets (FLORES-200 and similar) | sentences | none (pivot language text only) | planned |
| Other translated books / documents | aligned sentences | optional | planned |

## Decided (owner, 2026-12-11)
- Name: lashon. Code MIT (owner, 2026-12-12; was Apache-2.0 on 2026-12-11, nothing released under it); kits and data CC BY 4.0.
- Public early, labelled as a draft, so that others can join.
- Internal material stays out of this repository (grammar-book tables, TBTA-derived files, keys under non-commercial licences,
  protected texts): it stays local with the projects that hold it.
- Built by moving code from anaf in steps while anaf keeps working (the base layer and the analysis modules moved on 2026-12-11;
  anaf imports them from here).
- Built from the anaf session for the initial phase; a session of its own starts on the owner's word.

- Texts are imported by licence (`import/`, as in make-tanakh): language data may be collected from texts under ANY licence,
  as long as such texts are not republished.
- Rules that REMOVE links: deleted everywhere, and every deleted link is kept in a side channel, marked `carried` where the rule was
  not measured (option C of the alignment project's note on removals).

## Open points (owner)
- Where kits are published (in this repository, or as a dataset beside it).
