# Language kit format (format 0.5, 2026-12-11; SETTLED by the drafting project's reading, open points in section 8 stay open)

A **kit** is everything lashon knows about one language, in one versioned folder. It is made once and improved over time;
programs pin a kit version and apply it to every text of the language.

Sources of this draft:
- the proposal (internal, 2026-12-11) and the feedback of the source-side project (geza) and the drafting project;
- the drafting project's completeness review of 0.4 (internal, 2026-12-11);
- the owner's decisions of 2026-12-11.

**One version number.** This document is format 0.5; a kit names the format version it follows (`format: 0.5`). The number
changes with every change of this document that changes what a kit holds.

## 1. Folder

```
kits/<iso>/
  kit.yaml            identity, format and kit version, sections present, licence, texts, routes, source tables
  cut/                how the language's words divide into parts
  grammar/            rules of the language, as data
  lists/              learned word lists
  profile/            typological description
  lexicon/            stems per source lexeme, with counts per part of the work
  nouns/              noun classes and their roles
  rules/              target-side rule book (readable rule lines)
  repairs.yaml        alignment repairs that are on for this language
  trust/              measured reliability of signals; fitted trust models
  record/             evidence per item and place; origin and licence; verdict copies; held-back material
```

A kit has only the sections that exist for the language. `<iso>` is the ISO 639-3 code; `kit.yaml` also gives the Glottolog code.

Beside the kits, the repository keeps one **repository-level record** (`record/` at the top; section 6): the held-back material
that crosses languages, and the tables every kit's rules refer to.

## 2. Words used throughout

- **Text**: one translation or document, named by its import id (`import/<licence>/<language>/<text-id>/text.yaml`), for
  example `swh_ulb`. A text id never names a route.
- **Route**: the source a text was aligned against. Values now: `grc` (the Greek New Testament), `tanakh` (the Hebrew Bible),
  `heb_scg` and `heb_mod` (two Hebrew New Testaments). A future source adds a value. A text is aligned on one or more routes.
- **Place**: a (text, route) pair, written `{text: swh_ulb, route: heb_scg}` or `swh_ulb/heb_scg`. Everything that is measured is
  measured on a place. (The alignment project's edition ids such as `swh-hm_ulb` are that project's names for a place; a kit
  writes the pair.)
- **Item**: one entry of a section (a rule, a list, a table row group, a repair, a trust model).

## 3. Rules that hold for every section

1. **Evidence per item AND place.** An item's level is given for each place in `record/items.tsv` (section 5, record/):
   - `confirmed`: a registered verdict holds on material of that place not read before;
   - `development`: measured on material read during development, or described without a bar;
   - `carried`: applied at that place, measured at another place (another text, route or language); never tested there.

   One item can be `confirmed` on one place and `carried` on others (Hindi's helper-verb list: confirmed on `HINIRV/grc` and
   `HINIRV/tanakh`, carried on `HINWTC/grc`, `hin_HNDSKV/grc`, `hin_cvb/grc`). A consumer reads the level of the place it uses, never a single
   level of the item.
2. **Basis beside evidence.** Where an item states something about the language (grammar rules, rule lines, noun classes,
   profile values), `basis` says where it came from: `cited` (a source checked page by page), `found` (read from texts by a
   stated procedure), `model` (a language model's knowledge, not checked against a source). `evidence` says how well it was
   tested; `basis` says where it came from. Both are given per item, and per row where rows differ.
3. **Origin and licence per file, and per row where rows differ** (`origin`, `licence`). Items derived from a source with its
   own conditions sit in their own file, named in `record/items.tsv` with `removable: own file`, so that they can be removed in
   one step (example: a TBTA-derived file, section 5, rules/).
4. **Texts are named by id**, never copied. For a text outside the open licence folders a kit publishes no word positions and
   nothing from which the running text can be rebuilt.
5. **Source-side tables are pinned, never copied**: `record/depends.json`. A new source version shows which kit items to
   measure again. The core assumes no particular source: Hebrew and Greek are the Bible adapter's; any language with an
   analysed text can be a source in the same sense.
6. **Counts by part of the work** (book, chapter, document) wherever counts are given, so that a consumer can leave parts out.
7. **Held-back material** (units set aside for testing) is listed in the kit's `record/held_back.json` (this language only) and
   in the repository-level `record/held_back.json` (sets that cross languages, section 6). Every builder reads both and reads no
   listed material.
8. **Visibility per file**: `public` or `local`. A `local` file is named in `kit.yaml` with its checksum and stays out of the
   published kit (for example a cut whose form the rights holder has not agreed to).
9. **What a build learns from a text is stored.** A repair or a cut that learns something from the text itself (the text's own
   list, its own cut) writes the result into the kit: the file, its checksum and the build that learned it (`learned_by`:
   program, version, place, date). A later build of the same text reads the stored result; it learns again only when the text or
   the program changed, and then stores the new result beside the old. A verdict names the stored result it judged.

## 4. `kit.yaml`

```yaml
kit: swh                 # ISO 639-3
glottocode: swah1253
name: Swahili
format: 0.5              # the format version this kit follows
version: 2026-12-11.1    # date + counter; `sum` is the checksum of the kit's file list with checksums
sum: ""
licence: CC-BY-4.0       # files under another licence are listed under `other_licences`
sections: [cut, grammar, lists, profile, lexicon, nouns, rules, repairs, trust, record]
texts:                   # every text the kit was learned from or applies to
  - {id: swh_ulb, work: bible, licence_folder: CC-BY-SA, parts: 66 books, routes: [grc, tanakh, heb_scg]}
  - {id: swh_bib, work: bible, licence_folder: non-free, parts: 66 books, routes: [grc, tanakh]}
no_cut:                  # every listed text has a cut in cut/, or a line here saying why not
  - {text: swh_bib, why: "aligned by whole words so far; its cut exists as a development state only"}
depends: record/depends.json
local_files: []          # {file, sha256, why}: files that stay out of the published kit
```

## 5. Sections

### cut/
- `cut/spec.json`: the language's cut specification (the language-level corrections to the open cut), with its version.
- `cut/<text-id>/words.parquet`: the cut of one text's word forms (word form, parts, a label per part: prefix kinds, stem
  kinds, suffix kinds), with `_split.json` naming the text's fingerprints, the specification version, the delivery id and
  `learned_by` (rule 9).
- `cut/tables/`: sound changes, stem identity, perfect stems and similar tables the cut uses.
- `cut/verdict.json`: the split verdict (placement / amount judged on links the cut did not learn from).

A cut is per text because it lists that text's word forms; the specification and tables are per language. A cut does not
depend on the route.

### grammar/
`grammar/<iso>.json`: rules as data (slot order of the verb, class concords, negation, tense markers ...), each rule with
`evidence`, `basis` and `origin`. Rules may be published; a protected grammar book they were checked against is never copied.
A grammar file written from a model's knowledge says `basis: model` on every rule until the rule is checked against a source
or found in the texts (Ganda's present file is `model`).

### lists/
One JSON file per list:
`{"list": [...], "learned_from": [places], "learned_by": {...}, "method": "...", "counts": {...}}`, with its evidence per place
in `record/items.tsv`. A list learned from one text for that text's own use (rule 9) is stored as `lists/<name>/<text-id>.json`;
a list pooled over the language's texts as `lists/<name>.json`.
Examples: helper verbs that follow a finite verb word (the verb-complex repair); the closed function words of a cut
specification.

### profile/
Typological features, one row each: feature id (Grambank / WALS id where one exists), value read from the texts, how it was
read (counts, place), `evidence`, `basis`.

**A language reserved for testing methods**: some languages are set aside so that methods for languages without a reference can
be tested on them once. For such a language:
- `profile/` holds the kit's own readings only, WITHOUT the key column (no Grambank / WALS value);
- a builder or check reads the key values only through the repository's guard (`record/guard.py`), which refuses a reserved
  language unless the registration that spends it names it;
- the list of reserved languages is in the repository-level `record/held_back.json`.

An export in CLDF form is planned so that linguists' tools read the profile directly.

### lexicon/
Stems per source lexeme: source lexeme id WITH ITS SCHEME (`hbo:0430`, `grc:26`, as in the source project's id standard, so that
routes never collide), the route it was read on, stem, count, counts by part of the work, trust. A verb's forms are grouped by
stem base (`stem_base`), so that one verb is one answer. The lexeme ids' dataset and revision are in `record/depends.json`.
Keyed by lexeme and unit (verse, sentence), never by word position, for texts outside the open folders.

### nouns/
Noun classes in two columns (class by form, class by agreement) with the evidence roles (subject, object, "of", adjective ...)
and the forms found or cited, each with its procedure. The number column is the CLASS's own (2, 4, 6, 8, 10, 13 are plural),
not the number of the pattern a noun was found in.

**Filled rows**: where a rule filled cells the evidence did not give, the table says so per row (`filled_by`: the rule), and
`record/items.tsv` gives that rule's own evidence (for example: rule P1, `development`, held on 19 nouns). Where two versions of a
table are in use (one with the fills, one without), the kit names both and says which is the default.

### rules/
Target-side rules as readable lines (condition -> form), each with `origin`, `evidence` and `basis`, in the drafting project's
rule language. The kit names:
- the rule-language version (`rk-rule/2`); lashon keeps a copy of that specification (`docs/rule-language.md`);
- the **vocabulary** the lines use: the drafting project's rule vocabulary and the source project's feature codes, each pinned in
  `record/depends.json` with its version or checksum.

**Files derived from a source with its own conditions**: such rules sit in a file of their own (`rules/<iso>.tbta.rules`),
every line naming its origin, the file listed in `record/items.tsv` with `removable: own file`, so that removing the file
removes every trace. Example in `kits-draft/swh/`.

### repairs.yaml
```yaml
repairs:
  - id: verb_complex
    kind: move            # add | move | remove
    setting: {arm: M, list: lists/helper_verbs.json}
    library: lashon-repairs>=0.1
    measured_on: [{text: HINIRV, route: grc}]   # where it was measured; every other place of the language: carried
    verdict: verb_complex_v1                     # copy in record/verdicts/
```
The evidence per place is in `record/items.tsv`.

How a consumer applies a repair (owner, 2026-12-11):
- **Every adopted repair is applied to every text of the language and every route** (Greek, Hebrew, any later source).
- Where it was measured its changes are plain; **at every other place every change is marked `carried`**.
- **A repair of kind `remove` deletes the link everywhere and writes every deleted link to a side channel** (`removed`:
  source unit, target position, repair id, `carried` where not measured), so that nothing disappears without a marked trace and
  any deletion can be checked or restored.
- A repair that needs something learned from the text itself learns it once and stores it (rule 9).
- **A repair's condition is carried whole.** Where a condition cannot be evaluated at a place, the repair does only what is safe
  there: the kind-mismatch removal is "mismatch AND fewer than three runs", so at a place built with ONE run it deletes nothing
  and only marks (every link there has fewer than three runs); it deletes once that place is built in three runs.
- **A trust value attached to a repair is never copied** to another place or cut: it is derived again there, or the item is
  marked `carried` without a value.
- Carrying a repair to ANOTHER language is not covered by a kit: each language's kit states its own repairs. (Reference-free
  checks were tried as a way to judge such a carry, and failed: carry_checks_blind_v1, 2026-12-11.)

### trust/
- `trust/signals.tsv`: measured wrong shares of link signals (rows from registered counts only: registration, place, cut
  version, material, whether it was read before, pairs, wrong share with interval, base).
- `trust/models/<name>.json`: fitted trust models. **Each names the place and the cut version it was fitted on, and every place
  and cut version it was read on**:
  `fitted_on: {text: swh_ulb, route: heb_scg, cut: swh_ulb@c612340a9a69}`,
  `read_on: [{text: swh_bib, route: heb_scg, cut: ...}]`.
  A new cut or route means the value is measured again (the Ndebele lesson: a new cut changed a carried value).

### record/
- `items.tsv`: one row per (item, place): section, file, item id, text, route, `evidence`, `basis`, origin, licence, verdict
  id, `removable` (own file / no). The consumer's one source for "plain or carried".
- `depends.json`: pinned source-side tables and vocabularies, one entry each:
  ```json
  {"table": "word-parts", "dataset": "bcv-commons/...", "revision": "<commit>", "tag": "v1.1",
   "key": "part id (level 1)", "used_for": ["lexicon", "lists/helper_verbs"], "public": true}
  ```
  `revision` is the pin, `tag` a label. `key` names the id level the kit joins on (word id, part id, level-2 part, clause id,
  lexeme), because a recut can shift ids below the word. `used_for` keeps "measure again" narrow. A table given by path and
  checksum is local: `public: false`, and `kit.yaml` lists it like a local file, so a published kit says plainly that it rests
  on a table others cannot fetch.
- `rules.md`: conditions an item must honour. First rule (from the source project, narrowed 2026-12-11): "The Hebrew concept
  table (hebrew-word-concepts-model) was formed with 28 openly licensed translations as one input: the model saw how each edition
  GROUPS a word's occurrences, never its wording. A kit that learns from one of those 28 EDITIONS may use the table, but must not
  count agreement with it on that edition as evidence; such items carry evidence at most `development`. A kit built on another
  edition of the same language is not bound, but carries a caution note (editions of one language group alike). The Greek concept
  table (greek-nt-concepts-model) is not covered: no translation was shown to it." The 28 editions are data at the repository
  level: `record/concept_tables_editions_shown.tsv` (sha256 a73fa452e6db). 39 further editions were held back in every stage as
  the independent check (`record/concept_tables_editions_held.tsv`, sha256 9625c878b7e4; join on the id exactly as written, the
  case is mixed); agreement on those is fair evidence.
- `verdicts/`: read-only copies of the verdicts that items cite; the source of record stays with whoever gave the verdict.
- `held_back.json`: this language's held-back material (units no builder reads).
- `changes.md`: one dated line per change of the kit.

## 6. Repository-level record (`record/` at the top)

Held-back material that crosses languages, and the tables every kit refers to. Every builder reads `record/held_back.json`
before it reads any text or key. Each set names its registration, the file that defines it with its checksum, and who may
change it (whoever gives the verdicts).

```json
{"sets": [
  {"id": "language_lab_split_v1", "what": "languages split into development / confirm / sealed for the language laboratory",
   "file": "...", "sha256": "...", "free": ["slices freed under the pivot of 2026-12-11"]},
  {"id": "reserved_r3", "what": "languages reserved for methods for languages without a reference; keys only through the guard",
   "file": "reserved.json", "sha256": "53206e864902...", "guard": "guard.py", "guard_sha256": "526e06b5a0b5..."},
  {"id": "rule_pool_split_v2"}, {"id": "nguni_reference_split_v1"}, {"id": "setswana_split_v1"},
  {"id": "morphscore_split_v1"}, {"id": "masakha_split_v1"},
  {"id": "nde_sample2_split", "what": "the second Ndebele reference sample's TRUST part"},
  {"id": "closed_chapters", "what": "the drafting project's closed chapters: a builder that reads a closed chapter's gold spoils
   the drafter's tests", "file": "closed.json", "version": 4, "sha256": "6c6d3da70098..."}
]}
```

Also at this level: `concept_tables_editions_shown.tsv`, `concept_tables_editions_held.tsv` (section 5, record/), and the guard
program. The registry is filled when the first kit moves; its sets are named here so that no builder starts without it.

## 7. Which changes need a verdict from outside the builder

| Change | Verdict needed |
|---|---|
| A repair switched on, or its setting changed, so that links change | yes, registered before the count |
| A cut changed in a way that changes published links | yes |
| A trust value or model that a consumer filters on | yes |
| A new list for a place where the repair was not measured (result marked `carried`) | no |
| A description (profile row, grammar rule, lexicon, noun table) at level `development` | no |
| Raising an item's level to `confirmed` at a place | yes |
| A repair of kind `remove` switched on | yes, as for any repair |
| A repair (also a removal) carried to another place of the same language | no; marked `carried`, removals with the `removed` channel |
| An item lowered to a weaker level after a failed verdict | no; recorded with the verdict id |
| A change to a `held_back.json` (kit or repository) or to the closed list | yes: whoever gives the verdicts decides what material counts as unread |

The builder builds and counts; it never judges its own trials.

## 8. Open points
- Where kits are published (in this repository under `kits/`, or as a dataset beside it; large files such as cuts favour a dataset).
- CLDF export of `profile/`: from the start, or later.
- Two scripts of one language: ONE kit with script sections (cuts and lists are per text anyway; grammar and profile are per
  language). Proposed by the source project; to confirm.
- A published cut of a text outside the open folders lists that text's word forms (its vocabulary, not its order). Whether that
  is acceptable per text is the owner's call (`visibility: local` until then).

Settled since 0.4: the `removed` channel's form in the alignment files (items `srcOrd:target:<rule>`, with `:c` where the rule is
carried; written by the alignment project's builder).

## Changes
- 0.5 (2026-12-11): evidence per (item, place); text and route apart; `basis`; learned results stored (rule 9); repository-level
  held-back record with the closed list pinned; reserved languages' profiles without keys, read through the guard; filled rows;
  trust models name place and cut; every text has a cut entry or a reason; rule vocabulary pinned; one format number.
- 0.4: the source project's rule on the concept tables, narrowed; the two edition lists.
- 0.3: the drafting project's points (verdict rows, lexicon route, rule language, class number, conditions carried whole).
- 0.2: the source project's points (depends.json fields, lexeme scheme, script sections).
- 0.1: first draft.
