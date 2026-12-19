# Language kit format (format 0.7, 2026-12-15; read and agreed by the drafting project, open points in section 8 stay open)

A **kit** is everything lashon knows about one language, in one versioned folder. It is made once and improved over time;
programs pin a kit version and apply it to every text of the language.

Sources of this draft:
- the proposal (internal, 2026-12-11) and the feedback of the source-side project (geza) and the drafting project;
- the drafting project's completeness review of 0.4 (internal, 2026-12-11);
- the owner's decisions of 2026-12-11 and 2026-12-12 (Greek words have one place: `docs/scope.md`, principle 8), with the answers
  of the source project and the drafting project to them.

**One version number.** This document is format 0.7; a kit names the format version it follows (`format: 0.7`). The number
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
  associations/       forms that go with a source condition: observations, not rules; a reader may skip it
  repairs.yaml        alignment repairs that are on for this language
  trust/              measured reliability of signals; fitted trust models
  record/             evidence per item and place; origin and licence; verdict copies; held-back material
  greek/              what can only be said with Greek words; a reader may skip it
```

Every section except `greek/` is written with identifiers only (rule 10). `greek/` and `associations/`
are listed in `kit.yaml` under `skippable`; a kit is complete for every builder and reader without them.

A kit has only the sections that exist for the language. `<iso>` is the ISO 639-3 code; `kit.yaml` also gives the Glottolog code.

Beside the kits, the repository keeps one **repository-level record** (`record/` at the top; section 6): the held-back material
that crosses languages, and the tables every kit's rules refer to.

## 2. Words used throughout

- **Text**: one translation or document, named by its import id (`import/<licence>/<language>/<text-id>/text.yaml`), for
  example `swh_ulb`. A text id never names a route.
- **Route**: the source a text was aligned against. Values now: `grc` (the Greek New Testament), `tanakh` (the Hebrew Bible),
  `heb_scg` and `heb_mod` (two Hebrew New Testaments). A future source adds a value. A text is aligned on one or more routes.
  A route's source edition is recorded with the route in `record/depends.json` (for `grc`: which Greek text the source spine is
  built on), since alignments against different editions of the Greek are otherwise not told apart.
- **Place**: a (text, route) pair, written `{text: swh_ulb, route: heb_scg}` or `swh_ulb/heb_scg`. Everything that is measured is
  measured on a place. (The alignment project's edition ids such as `swh-hm_ulb` are that project's names for a place; a kit
  writes the pair.)
- **Item**: one entry of a section (a rule, a list, a table row group, a repair, a trust model).

## 3. Rules that hold for every section

1. **Evidence per item AND place.** An item's level is given for each place in `record/items.tsv` (section 5, record/):
   - `confirmed`: a registered verdict holds on material of that place not read before for this question; an earlier reading for
     other questions, named at registration, stays as a limit in the verdict cell;
   - `development`: measured on material read during development, or described without a bar;
   - `carried`: applied at that place, measured at another place (another text, route or language); never tested there.

   One item can be `confirmed` on one place and `carried` on others (Hindi's helper-verb list: confirmed on `HINIRV/grc` and
   `HINIRV/tanakh`, carried on `HINWTC/grc`, `hin_HNDSKV/grc`, `hin_cvb/grc`). A consumer reads the level of the place it uses, never a single
   level of the item.

   **A file kind may set a highest level.** Sweep facts (section 5, associations/) stay at `development`, because the registered
   verdict is about the set of candidates at a place, not about each fact, and because the confirming chapters had been read by
   other work before.

   **Carried between routes.** Where an item learned on one route is applied on another (Greek New Testament, Hebrew Bible, a
   Hebrew New Testament), `record/items.tsv` says how it got there in the column `carried_by`:
   - `same_id`: by the identical lexeme id (between the Hebrew Bible and a Hebrew New Testament, which share the `hbo:` ids).
     On a Hebrew New Testament this rests on that edition's lexeme tagging, which is machine-made (`hebrew-nt-source`,
     `lexeme_basis`); the `hbo:new...` ids exist only in the Hebrew New Testaments and cannot carry.
   - `occurrence`: word by word over a Hebrew New Testament (the source project's `hebrew-nt-bridge`, its `kept` class): each
     Greek word has its Hebrew word part in the same verse. The bridge and the `hebrew-nt-source` version it was built on are
     pinned TOGETHER in `record/depends.json`; where the versions differ, part ids are joined through the source's `id_map.tsv`
     (a recut shifts part ids).
   - `concept`: by concept code (the Greek concept table mapped onto the Hebrew concept codes). The row names the confidence cut
     it used; the item is share-alike (rule 3) and sits in a file of its own; the rule on the 28 editions applies (record/).
     Coverage is partial and the row says so: Hebrew concept codes exist only for the lexemes that translations split, and not
     for the held-back chapters; the Greek table labels content words only. A word outside these has no concept code, which
     means "not covered", never "no carry possible".
   - `candidates`: a lexeme bridge (Septuagint links, the lexeme bridge model, a Hebrew New Testament's pair counts) used ONLY
     as a list of candidates. A bridge is a translation correspondence, not sameness of meaning: an item never rests on it
     alone and needs its own evidence at the place.
   - empty: the item does not depend on the source words (a repair's setting, a cut).

   The level at the place an item was carried to stays `carried` until it is measured there.
2. **Basis beside evidence.** Where an item states something about the language (grammar rules, rule lines, noun classes,
   profile values), `basis` says where it came from: `cited` (a source checked page by page), `found` (read from texts by a
   stated procedure), `model` (a language model's knowledge, not checked against a source). `evidence` says how well it was
   tested; `basis` says where it came from. Both are given per item, and per row where rows differ.
3. **Origin and licence per file, and per row where rows differ** (`origin`, `licence`). Items derived from a source with its
   own conditions sit in their own file, named in `record/items.tsv` with `removable: own file`, so that they can be removed in
   one step (example: a TBTA-derived file, section 5, rules/).

   **Share-alike sources.** A table under CC BY-SA 4.0 (today: the Hebrew and the Greek concept tables, the UBS semantic domains
   and what derives from them, such as the `relation` column of the noun relations) makes what is learned from it share-alike.
   Such items sit in FILES of their own, licensed CC BY-SA 4.0 and listed in `kit.yaml` under `other_licences` with the source
   table; the kit's `licence` line covers the other files only. A share-alike COLUMN inside a CC BY file is not enough. An item
   carried by concept code (rule 1) is such an item.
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
   program, version, the program file's checksum, place, date; the checksum because a version number alone does not always tell
   two states of a program apart). A later build of the same text reads the stored result; it learns again only when the text or
   the program changed, and then stores the new result beside the old. A verdict names the stored result it judged.
10. **Greek words have one place.** Outside `greek/` no file of a kit holds a Greek word, in Greek script or in Latin letters, a
    Greek lemma, or a gloss of a Greek word. A source word is named there by identifier only: its lexeme id (`grc:2316`,
    `hbo:0430`), a function name of the pinned class table (section 5, lists/), a concept code, an entity code (section 5,
    lexicon/), an ending or feature code. This holds for comments, notes and example fields too. Hebrew is not restricted by
    this rule. The repository's check (`python -m lashon.greek_rule`) reads every kit file outside `greek/` and fails on Greek
    script. A Greek word in Latin letters or a gloss it cannot see: the display pin (section 5, record/) is the ONLY table a
    kit's generator may join words from, so such a word can only enter by hand, and every hand-written text field is a review
    point, named in the kit's `record/changes.md`.

## 4. `kit.yaml`

```yaml
kit: swh                 # ISO 639-3
glottocode: swah1253
name: Swahili
format: 0.7              # the format version this kit follows
version: 2026-12-11.1    # date + counter; `sum` is the checksum of the kit's file list with checksums
sum: ""
licence: CC-BY-4.0       # files under another licence are listed under `other_licences`
other_licences:          # {file, licence, source}: share-alike files (rule 3) and files with a source's own conditions
  - {file: nouns/swh_ulb.fills.tsv, licence: CC-BY-SA-4.0, source: "UBS semantic domains, through the noun relations"}
skippable: [greek, associations]   # sections a reader may leave unopened
sections: [cut, grammar, lists, profile, lexicon, nouns, rules, associations, repairs, trust, record, greek]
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

**Classes of source words by name.** Where a list or a rule line refers to a class of source words (negation, article, personal
pronoun, preposition ...), it names the function of the source project's class table (`source-lexeme-classes`, pinned in
`record/depends.json` with its version) and is read from that table directly; the names are not copied into another
vocabulary. The first function is the rule; a second function only where the item names it. An id list stays possible for a
set the table has no function for; it is then keyed by lexeme id and says why. An item names the table version it was measured
with: a new version means measure again where the function's membership changed.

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

**Names** of persons, places and groups are keyed by the source project's entity code (`entity-mentions`, pinned; one code per
entity across the Hebrew Bible and the Greek New Testament), in `lexicon/names.tsv`: entity code, route, the form(s) in the
language, counts by part of the work. A name is never keyed by its Greek or Hebrew spelling outside `greek/`.

### nouns/
Noun classes in two columns (class by form, class by agreement) with the evidence roles (subject, object, "of", adjective ...)
and the forms found or cited, each with its procedure. The number column is the CLASS's own (2, 4, 6, 8, 10, 13 are plural),
not the number of the pattern a noun was found in.

**Filled rows**: where a rule filled cells the evidence did not give, the table says so per row (`filled_by`: the rule), and
`record/items.tsv` gives that rule's own evidence (for example: rule P1, `development`, held on 19 nouns). Where two versions of a
table are in use (one with the fills, one without), the kit names both and says which is the default.

Fills learned from a share-alike table (rule 3; today rule P1, from the UBS domains) are a FILE of their own
(`nouns/<text>.fills.tsv`, CC BY-SA 4.0, joined by noun). The default table is the classes file WITHOUT them; a reader that
wants the fills opts in and makes the join itself, so that the default stays under the kit's own licence.

### rules/
Target-side rules as readable lines (condition -> form), each with `origin`, `evidence` and `basis`, in the drafting project's
rule language. The kit names:
- the rule-language version (`rk-rule/2`); lashon keeps a copy of that specification (`docs/rule-language.md`);
- the **vocabulary** the lines use: the drafting project's rule vocabulary and the source project's feature codes, each pinned in
  `record/depends.json` with its version or checksum.

**Files derived from a source with its own conditions**: such rules sit in a file of their own (`rules/<iso>.tbta.rules`),
every line naming its origin, the file listed in `record/items.tsv` with `removable: own file`, so that removing the file
removes every trace. Example in `kits-draft/swh/`.

### associations/
**Sweep facts**, one file per place: `associations/<text-id>.<route>.tsv`. A sweep fact says that a form of the language
goes together with a condition on the source side more often than the surrounding chapters lead one to expect. It is an
observation, NOT a rule: it does not say "write this form", it names no word that carries the form, and it gives no cause.
A reader may skip this section (`kit.yaml`, `skippable`). No repair, list, cut or rule line that a builder applies may depend
on it. A rule line that was suggested by a sweep fact is an item of its own, with its own evidence from other chapters than
those the fact was found or confirmed on.

The unit is the verse. Terms: the **finding halves** are the two parts of the text on which a fact was looked for, each half
checking what the other gave; the **confirming part** is a third part, read once, in a registered count.

| Column | Meaning |
|---|---|
| `condition` | the source-side condition, `<feature path>=<value>`, from the source project's feature vocabulary pinned in `record/depends.json`. Met when at least one source part in the verse has this value; not tied to the word that carries the form |
| `condition_kind` | `lexical` when the condition names a source word by its id (`lex:...`), otherwise `grammatical`; describes the condition, not the result |
| `position` | where the form stands: `word` (a whole word), `prefix` (a longer word begins with it), `suffix` (a longer word ends with it) |
| `form` | the form in lower case; for `prefix` and `suffix` a string of letters, not a claimed morpheme |
| `verses_confirm` | verses of the confirming part in which the condition is met |
| `verses_with_form_confirm` | those of them that have the form |
| `expected_rate` | the share expected from the chapters in which these verses lie |
| `p` | one-sided binomial: the chance of so many verses with the form, or more, at the expected share; NOT corrected for the number of candidates |
| `rate_other_half` | the share of the condition's verses that have the form, on the finding half the fact was NOT found on; for a fact found on both halves, the lower of the two shares |
| `evidence` | always `development` (see below) |
| `measured_on` | the place, `<text>/<route>` |
| `method` | the sweep program's version |
| `plan` | the registered plan of the count |
| `source_sha256` | the first 12 characters of the checksum of the count's output file |

**Held.** A candidate was testable with at least 8 verses in the confirming part. It held if it passed the false-discovery
cut at .05 (Benjamini and Hochberg) over all testable candidates of the place. The file has only candidates that held, and
only for a place whose registered verdict holds.

**Selection.** Because only facts that passed are in the file, their shares in the confirming part are on average too high.
`rate_other_half` was not selected in that last step.

**The misses stay visible.** `record/associations/<text-id>.<route>.tested.tsv` lists every candidate that went to the
confirming part, with the same columns and `outcome` (`held`, `not held`, `not testable`). A place whose verdict is "not shown"
has no file in `associations/`, but it has this list and its verdict.

**Level.** `development`, as the highest level of this section (rule 1).

**Record.** `record/items.tsv` has one row per file (`item`: `sweep_facts`; `basis`: `found`; `removable`: `own file`). Its `verdict`
cell names the plan; the candidates tested, held and not held; and the limits word for word: "association at verse level inside
chapters; the word that carries the form is not known; source and text verse numbering taken as equal; blindness of reserve 1
rests on the session's statement, not on file history". The verdict copy names the chapters of the finding halves AND of the
confirming part. The numbers cannot be split by book or chapter (an exception to rule 6): whoever tests on one of those
chapters leaves the whole file out.

**Licence.** It follows the source table of the conditions (rule 3), for the facts and for the list of tested candidates alike:
conditions from a share-alike table make the file share-alike, and it is listed under `other_licences`.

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
  Each entry also names the table's own `licence`. The **display pin** (lexeme id -> word, for readers) is an entry like any
  other with `"used_for": ["display"]`: the source project's word spine release, plus `hebrew-nt-source` `new_lexemes.tsv` for
  lexemes only a Hebrew New Testament has. No builder loads it; only the generator of a reader's rendering (`greek/`) does.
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
- `source_faults.tsv`: faults of a source table found while building the kit (word id, table and version, what is wrong, the date
  it was reported to the source project). The source project corrects its own tables; a kit never patches a pinned table.

### greek/
Material that needs the Greek word itself, each file with `origin`, `evidence` and `basis` like any other:
- loanword evidence (a word of the language set beside the Greek form it was taken from);
- name adaptation stated in letters (which letters of the language render which Greek letters), where it is not stated by
  entity code alone;
- a reader's rendering: any file of the kit written out again with the Greek and Hebrew words beside the ids, generated from the
  kit and the display pin, never edited by hand.

Nothing outside `greek/` refers into it. No item's evidence, and no repair, list or rule that a builder applies, depends on a
file in `greek/`: what a builder needs from it is written into another section as identifiers (for example the result "this
entity is written so in the language"). That is what makes skipping it safe.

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
| Sweep facts (associations/) added at level `development` | no (their count was registered) |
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
- 0.7 (2026-12-15): `associations/`, sweep facts in a skippable section with the list of tested candidates in the record; a file kind may
  set a highest level. A kit without the section stays valid as 0.6.
- 0.6 (2026-12-12): Greek words have one place (rule 10, the skippable `greek/` section); classes of source words by the pinned
  class table; names by entity code; licence per pinned table and the display pin; share-alike items in files of their own (the
  noun tables' fills among them, default table without fills); `carried_by` with `same_id`, `occurrence`, `concept`,
  `candidates`; routes name their source edition; `source_faults.tsv`.
- 0.5 (2026-12-11): evidence per (item, place); text and route apart; `basis`; learned results stored (rule 9); repository-level
  held-back record with the closed list pinned; reserved languages' profiles without keys, read through the guard; filled rows;
  trust models name place and cut; every text has a cut entry or a reason; rule vocabulary pinned; one format number.
- 0.4: the source project's rule on the concept tables, narrowed; the two edition lists.
- 0.3: the drafting project's points (verdict rows, lexicon route, rule language, class number, conditions carried whole).
- 0.2: the source project's points (depends.json fields, lexeme scheme, script sections).
- 0.1: first draft.

## 9. The kit as one file (`lashon-kit-file/1`, 2026-12-19)

`python -m lashon analyse` ends with a kit in one file, made by programs alone: `kit.yaml` for programs and `kit.md`, the same to
read. It is the raw state a kit folder (section 1) can be made from; it does not replace the folder and claims no `confirmed` item.

| key | holds |
|---|---|
| `made_from`, `licence` | the text, how many verses were read and left out, the source tree and its layers, the program version; the licence is the owner's to settle |
| `how_sure` | what `sure`, `likely` and `guess` mean for each part, and how the entries of each mark did on the chapters left out |
| `words` | source word by number: its kind, and for each stem the uses, the places the source word has (`of`), the mark, and the commonest whole forms |
| `person_words` | words for the person of a verb, where the source says it inside the verb only |
| `form_words` | words for a tense, a voice or a case that the source says inside its verb or noun (`t:`, `v:`, `k:`) |
| `of_words`, `words_after` | words between a noun and its owner; words of the language's own that follow a kind of word |
| `order` | the side on which each part of a sentence stands |
| `verb_and_noun_marks`, `written_onto_others` | beginnings and endings by form (`by_tense`, where the language asks for it: those of verbs under each tense or mood of the source); source words written onto others |
| `verb_table` | the beginning and the ending of a verb as a row of slots (who, when, whom, voice), each piece with its uses and mark; only where it writes more verbs right than the commonest form does |
| `rules`, `noun_kinds` | the grammar rules as lines (rk-rule) and sentences, with places and share right; nouns that agree alike |

Rules 4 and 10 of section 3 hold: no running text, and source words by number only. `kit.md` shows dictionary forms and a gloss as a
help for the reader; it is not part of the kit. Counts by part of the work (rule 6) are not in the file yet.
