<!-- Copied from make-tanakh-research lab/rk/RULES.md (rk-rule/2), public form of 2026-12-12: paths of the private repository
     replaced by file names marked '(drafting project)'; content otherwise unchanged. -->
# The rule language (rk-rule/2)

Designed 2026-11-26 on the user's word: one formal language for the rules of every language we evaluate, close to what TBTA
has, easy to read and to write. Code: `rulelang.py` (drafting project) (reader, writer, checker, English sentence, converter from the first
register format). Examples: `rules/{swh,ind,tgl,tpi}.rules` (drafting project). Checked by expectation `ev_r2_rule_language` (section 9).

## 1. The idea in five lines

- A rule is one line. The line is the rule; the English sentence is generated from it and never written beside it.
- A rule says: **at a Hebrew part where these tests hold, the target writes this.** The Hebrew side is always the starting point.
- There are **five kinds of rule**, applied in a fixed order: `word`, `add`, `form`, `order`, `sound`.
- There are **three declarations**: `template`, `table`, `fact`, after one `language` line.
- Counts, status and source are kept beside the rule in the register, not in the rule.

## 2. A rule

```
[ID] KIND [PLACE] : TEST TEST ... => OUTCOME
```

| Kind | Decides | Place | Example |
|---|---|---|---|
| `word` | the word (or part) written for the Hebrew part; `-` = nothing is written | none | `word : class=cj lemma=וְ => na` |
| `add` | a function word beside the part's word | `before` / `after` | `add before : class=noun role=s definite!=name => ang` |
| `form` | the form of the word: one decision per `CLASS.NAME` | a slot of the class's template, or a named affix decision | `form verb.subject : person=first number=singular => ni` |
| `order` | where the part's word stands | none | `order : class=adj => after head` |
| `sound` | letters where parts or words meet | none | `sound : N => m / _ + b\|f` |

The ID in square brackets is optional in a file and always present in a register.

## 3. Tests

A test is `PATH=VALUE`. Several values: `PATH=a|b|c`. Not: `PATH!=a|b`. Has a value: `PATH?`. A beginning: `PATH=a*`.
Numbers: `PATH>=0.95`, `PATH<=3`. A value with a space or a sign stands in double quotes: `form="infinitive construct"`.
`-` is the value of an empty field, and of every field of a related part that does not exist (so `PATH?` means `PATH!=-`).
All tests of a rule must hold. A rule without tests is the default of its decision.

A path is a field, reached through relations from the Hebrew part the rule stands at:

| Relation | Reaches |
|---|---|
| (none) | the part itself: `lemma`, `strong`, `class`, `form`, `person`, `number`, `gender`, `state`, `definite`, `role`, `rel`, `stem`, `sem_role`, `who_kind`, ... (the fields of bcv-query's layers, by their names) |
| `prev`, `next` | the Hebrew part before / after it |
| `host` | the part before it in the same Hebrew word (a suffix pronoun's noun, verb or preposition) |
| `head` | its head in the tree |
| `subject`, `object` | of a verb: the part that is its subject / object in the clause (for a clause's predicate, the head part of the scheme's s / o constituent, with that constituent's `frame_role`, `ref_form`, ... and `phrase_class`) |
| `referent` | what a pronoun or an unnamed subject refers to (bcv-query's referents) |
| `clause` | its clause: `kind`, `force`, `polarity`, `time`, `aspect`, `voice`, `mood`, `relation`, ...; from the clause scheme (`scheme.py` (drafting project)): `pattern` (`V-O-PP`), `fronted`, `subject_form` (zero / noun / pronoun / none), `transitivity`, `pred_kind`, `neg_scope`, `subject_switch`, `line_kind`, `clause_kind` |
| `constituent` | the scheme constituent the part stands in: `role` (s o o2 v p pp adv), `class`, `prep`, `frame_role` (A0 A1 AA), `frame_role_basis` (given / derived / model), `sem_role`, `ref_status`, `ref_form`, `ord`, `head` (yes / no) |
| `unsaid` | of a predicate verb: its unsaid subject (scheme `added`): `person`, `number`, `gender`, `frame_role`, `frame_role_basis`, `where`, `form`; `-` when the subject is said |
| `pair`, `under` | of a noun (or suffix pronoun): the noun pair it heads / depends in (bcv-query's noun relations, `layers.py` (drafting project)): `form` (construct / suffix), `relation`, `animacy`, `carried` (on a Hebrew NT: `pair`, `dependent`, `no`; on the Tanakh `unknown`); `-` when there is no pair |
| `grc` | on a Hebrew NT part only: the grammar of the Greek form behind it: `tense`, `mood`, `voice`, `case`, `article`; `none` where no Greek form stands behind it, `-` on the Tanakh. Structure only: no Greek word and no meaning taken from one is read |
| `word` | crosses to the target: the word written for that part. After it: `text`, `syllables`, `prev` / `next` (its neighbours in the draft), or the name of a lexical fact (`noun_class`) |

Relations chain: `subject.word.noun_class` is the noun class of the word written for the verb's subject.
Values are spelled as the layers spell them. For bcv-query's Hebrew labels of seven fields (time, time_abs, aspect, mood,
relation, ref_status, sem_role) a rule writes bcv-query's own published English code (`clause.time=past`,
`sem_role=actor`), read from the pinned clause scheme's `clause-scheme.toml` by `rule_vocab.py` (drafting project) (since 2026-11-30;
not names of ours). Either spelling is read, the code is written.

## 4. Outcomes

| Outcome | Written | Used by |
|---|---|---|
| a unit | `ni`; `-` = nothing; `OTHER` = left to the lexicon | word, add, form |
| options | `ni \| tu`; the first is what the rule writes, the others are known alternatives. A share may follow each: `ni 0.76 \| - 0.12` | word, add, form |
| a table lookup | `subject_concord[subject.word.noun_class]` | word, add, form |
| an affix operation | `prefix X`, `suffix X`, `infix X`, `redup first` / `redup whole`, `clitic X` | form |
| a position | `before` / `after` + `head`, `prev`, `next`, `subject`, `object`; or `first`, `last` (in the clause) | order |
| a sound change | `FROM => TO / LEFT _ RIGHT`; `+` = where two parts meet, `#` = a word's edge, `V` = a vowel of the language line, `-` = nothing | sound |

## 5. Declarations

```
language swh route=parts vowels=aeiou
template verb = negative subject tam infinitive relative object root extension final
table subject_concord by noun_class = 1:a 2:wa 3:u 4:i 5:li 6:ya 7:ki 8:vi 9:i 10:zi
fact noun_class kitabu = 7
```

- `language`: the ISO code and settings (`route` is copied from onboarding, never decided here).
- `template`: the slots of a word class, in order. A `form` rule that names a slot gives its filler; the template gives its place.
- `table`: forms listed by one field. It turns twenty rules that differ only in one value into one rule and one table.
- `fact`: a lexical fact of a target word (a noun's class, a verb's affix class). Rules read facts through `word`.

## 6. Which rule wins

- One **decision** is one kind and place (`form verb.subject`; `word`; `add before`). Each decision has one winner per site.
- Among the rules of a decision that match, the **surest** wins: the one whose first option has the larger share (a rule
  written by hand without shares counts as sure). Then the one with more tests; then the later one in the file.
  Measured 2026-11-26 (`ev_r2_winner_order`): surest first drafts better than most tests first in all four languages.
- A file still reads from general to specific: the default first, exceptions below it (as in TBTA's tables).
- The kinds run in the order word, add, form, order, sound: each sees what the earlier ones wrote.

## 7. What is kept beside a rule (the register)

`id`, `status` (candidate / log / question / tendency / data-backed / grammar-backed; `decided` only in production),
`source` (a cited grammar, or the finder's run), and per Hebrew NT the bar's figures (sites, share, the options with their
shares, bits saved, cost: `gate.py` (drafting project)). The English sentence is `rulelang.gloss(rule)`.

Since 2026-11-29 also `truth`: the rule's precision on all the text of both Hebrew NTs by the **filled reading** (read where
the reference writes a filler in the rule's slot, or a word for its part), with the status sure / likely / tendency / not
borne out / thin / not read; the figures of the former reading (every site) are kept beside it (`SCHEMA.md` (drafting project), Truth).

**The family reading (2026-11-29, `combo.py` (drafting project), `families.py` (drafting project)).** A rule with several options is also read as
a family: at its written sites, how often the reference writes ONE of the options, with the family's size and its base (the
same fillers' share over the whole decision; a family is informative when the base is below 0.6). A family says which
fillers are possible, never which is written; the rule that decides is a single-outcome rule with one more test (a member
rule).

## 8. TBTA's rule types against ours

| TBTA (27 tables, 17 rule types) | Ours |
|---|---|
| lexicon mappings, complex concepts, pronoun spellout, collocation correction | `word` (tests on `lemma`, `strong`, neighbours) |
| structural adjustment (insertions), theta grid adjustments (adpositions per verb sense) | `add`, with a test on the verb's lemma |
| spellout: simple, table, form selection; lexical form rules; tense / aspect / mood | `form`, with `table` and `template` |
| feature copying (agreement) | no rule of its own: a path through a relation (`subject.word.noun_class`) |
| pronoun identification, relative clause strategies, speech styles | tests on `referent`, `clause.relation`, `clause.force` in `word` / `form` / `add` rules |
| phrase structure, movement, clitic | `order` (and the template for clitics inside a word) |
| morphophonemic spellout, word morphophonemic, find / replace | `sound` |
| noun-noun relationships, feature collapsing, text preprocessing | not rules of ours: source-side facts, bcv-query's layers |

TBTA starts from a hand-made meaning representation and needs rules to restructure it; we start from the Hebrew parts with
bcv-query's layers, so the restructuring types fall away and five kinds are enough.

## 9. What was checked, and what runs

- Every rule of the five registers (228) converts to the language, reads back identically and selects the same Hebrew sites
  as before; each conversion keeps its generated sentence.
- The things the first format could not state are stated in the example files: agreement with a related word, the Hebrew
  stem, affixes and repetition on the words route, a test on the word's syllables or its neighbours, sound changes.
- TBTA's twenty Swahili cells are stated (a TBTA-derived file of its own).
- **Runs today:** `word`, `add`, `form` with a slot and a unit, `order` relative to a neighbour or the head (through the old
  effects write / insert / replace / order), with tests on the part, `prev`, `next`, `head`, `host`, `clause`, and on the
  draft's neighbours. The finder (`find.py` (drafting project)) reads and writes the language, including `subject` and `object`.
- **Clause level (2026-11-28):** `constituent`, `unsaid` and the scheme's clause fields are read by `rulelang.get`
  when the site carries them (`find.py --clause`, from `scheme.py`); without the switch, sites are as before.
- **Stated, not run yet:** tables, facts through a relation, `referent`, affix operations, `sound`, `first` / `last`.
  The `sound` lines are rewrite rules of the kind the finite-state toolkit foma compiles; their notation is fixed when the
  first engine runs them.

## 10. Open points

- Settled 2026-11-30: the English keys are bcv-query's published codes (`rule_vocab.py`); our former names were rewritten
  in every stored rule (`vocab_convert.py` (drafting project)).
- `referent.count` (dual / trial pronouns) and an applied argument have no field on the Hebrew side yet.
- The register still stores the first format; moving it to store the line itself is one step (the converter exists).
