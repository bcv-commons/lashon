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

**One command for a language.** From the plain files of an onboarding to the tree and the kit:

    python -m lashon.kitengine run IN_FOLDER OUT [--view=EARLIER_OUT/view]

It runs its steps, each a process of its own, into a new folder: the intake, a kit, the tree built by it, the cut as a view of
that tree with the aligner on parts, the part ties as one more witness of the intake, the intake again with that witness, the
kit learned again on it with the part ties, and the tree built by that kit. `run.json` names
the steps and their seconds. For one language this takes a few minutes. The aligner has no seed, so the part runs of the view
differ a little from one run to the next, and the second kit with them (two runs of one language shared 98.5 % of the second
kit's lines); every other step gives the same bytes. With `--view=` the part ties of an earlier run are read and the run is
repeated exactly, byte for byte.

**From the text.** The onboarding before it is a command of the package too, and one command does both:

    python -m lashon.kitengine onboard EDITION OUT [--sister=INTAKE_TREE]     the text to the intake's plain files
    python -m lashon.kitengine language EDITION OUT [--sister=INTAKE_TREE]    that (OUT/in) and the whole path (OUT/run)

The onboarding loads the text verse by verse beside the source, runs the aligner, and writes every pair any run proposes with
what each run and each witness says of it; it decides nothing. Its runs: the text against the source's dictionary words (nine
runs); the text against each translation of the source into a third language that is tied to the source word by word (nine
runs each; a pair is confirmed when a word of that translation tied to the source word is tied to the word of the text); the
text cut to its first four and its first six letters (three runs each); and the language's own books of the second source,
where it has enough of them. Names are compared by their spelling, without the aligner; the finished input tree of a related
language may be given as one more witness. The runs go a few side by side and their files are kept in `OUT/aligner`.

What it needs on the machine, all named in the local paths file and none in the package: the aligner's binary; the texts; the
tables of the loader (the source verse by verse, the split of the chapters, the ledger folder); the published parts and
bridges of the translations to go through; and the list of closed languages. Three rules are part of the command: the loader
writes its ledger line before a text is opened and reads every chapter
(`all_chapters` in the settings; switched off, the chapters of an exam list stay closed); a fifth of the chapters is
kept apart as `held` (scored on, never learned from); and an edition of a closed language is refused, as is everything when
the list of closed languages is missing. Every number of the onboarding is in `settings.json` under `onboard`.

Tried on one language from its text: 4,453 verses read and 1,078 held, 33 aligner runs, 256,972 pairs written; the whole
command, text to tree, took 280 seconds (the six steps after the onboarding 191 of them). The aligner has no seed, so a second
onboarding of the same text is another draw: against an earlier one, 82.5 % of the sure ties of either are in both.

## Where it stands

Figures of December 2026, on eleven test languages from seven families (Turkic, Uralic, Quechuan, Nakh-Daghestanian,
Pama-Nyungan, Trans-New Guinea, Reefs-Santa Cruz). The measure is agreement with trees made earlier by about 180 separate
programs. Those trees are not a gold standard; they are the best description we had.

- The earlier trees can be carried by kits: 99.4 % of their rows are reproduced, 85.9 % by kit lines and the rest as exceptions
  kept by place. A second run gives the same bytes.
- Learned from nothing, with a first set of about thirty steps, half of those rows are said (54.7 %; a row counts as said when
  a row of the new tree holds all its values, the place in the word aside). The gap is known by kind: most of it is what the
  earlier programs learned from the text in ways that are not yet written as steps; about a seventh of the earlier rows came
  from grammar books and word tables and belongs in a kit as given lines.
- The engine makes its own input tree. Learned and built from it, the kits say 54.7 % of the earlier trees' rows, a little more
  than from the links the earlier programs had worked over.
- A case of the language is not the case of the source: an ending such as the Turkish genitive goes with the Greek genitive
  only about half of the time. The judge therefore has a second profile for endings that are strongly skewed without being
  near-certain, and the weight of a row says how often it holds.
- An ending that says "in" or "from" is no case, though its nouns go with one case of the source: Turkish *-den* stood over a Greek
  genitive in 77 % of the places behind a Greek preposition and in 25 % of the others. So case is counted only on nouns on which no
  preposition of the source hangs, and the steps `place-ending` and `place-ending-on-noun` give an ending the meaning of the
  preposition it goes with. They count only prepositions that no word of the text is tied to: where "in" is a word of its own
  (Russian, Polish, Spanish, Arabic) the ending is just a case and gets no such line. Found this way without any grammar: Hungarian
  *-ban / -ben* in, *-ba* into, *-ből* out of, *-re* onto; Finnish *-ssa* in; Georgian *-dan* out of, *-ze* on; Quechua *-pi* in, *-man* to.
- Forms that stand without a source word (helping words, particles) are marked as such, not left unexplained.

Not done: steps that build on what earlier steps found, steps for pieces inside a word and for chains of pieces in a fixed
order, and a first set of links made without the earlier programs.

## The intake: from the aligner's pairs to the input tree

The aligner (three runs, both directions) is the given start. It is the first witness, and nothing of it is re-expressed here. The
intake reads three plain files and writes the input tree that the learner and the engine use:

| File | What it holds |
|---|---|
| `words.tsv` | verse, part (read or held back), place of the word, the word, its count of letters, and whether it is written with a hyphen onto the word before |
| `pairs.tsv` | per proposed pair: the word, the source word, its class and dictionary word, the six passes, how steadily the short forms are tied, and one column per witness (1 confirmed, -1 against, 0 silent, empty = no answer) |
| `witnesses.json` | the witnesses' names in column order, and how each answers a pair dealt by lot |

What the intake does with them:

1. It names each pair's kind from the aligner alone.
2. It measures, inside the text, how each witness answers a right pair and a wrong pair the aligner itself proposed.
3. It gives each kind its share of right pairs, by unmixing the first witness's confirmations.
4. It moves a pair's chance from its kind's share by each witness's vote, and decides the sureness from the chance.
5. It writes every proposed pair as a link row. A pair decided against is kept with sureness 0, so that a kit line can raise it.

Beside the tree it writes `sureness.tsv`: per link the kind, the kind's share, each witness's vote and the chance the link would
have without that witness. So what came from what can be read off any link, and `--without=NAME` takes a witness out in one step.
Every number of the intake is in `settings.json` under `intake`.

    python -m lashon.kitengine intake IN_FOLDER OUT_TREE [--without=WITNESS,...]

**A witness that cannot answer for a class.** A witness's answers to a right and to a wrong pair are measured on the text. A
witness that goes through another language may be unable to confirm pairs of some class of source word: a language that writes
'and' or 'the' as part of the next word has no word of its own to carry the tie, and the witness then counts as speaking
against a right pair. Measured on one language, a Hebrew witness spoke against 43 % of the aligner's steady pairs with the
article and 29 % of those with a conjunction, against 3 % of those with a noun. So where the text gives enough pairs of a class
(`class_min`), and the witness speaks against right pairs of that class at least `class_unable` times as often as against right
pairs in general, its answers are measured for that class by itself; elsewhere one measure serves all classes. The intake's
report names the classes this applies to. Nothing about any language is written down: the text decides. Over twenty-one
languages this raised the ties to articles, conjunctions and pronouns (in the language of the example, sure ties to the article
989 to 3,617) and left the answers about the languages' features as they were. The same fact makes a held-out witness of this
kind unfit as a judge for those classes.

On the eleven languages the intake gives the same sureness, link for link, as the earlier program did with the same witnesses, in
nine exactly; the two others differ because their folders changed afterwards. The three files are written by the onboarding
(above). It replaced earlier programs outside the package; run on the same aligner files of one language, it writes the same
words and source words byte for byte and the same pairs line for line (in another order), and the intake gives every one of
255,658 pairs the same chance and sureness.

## The aligner's unsteadiness, and the anchor

The aligner never gives two equal runs. The same text onboarded twice, with three runs each, shares 78 % of its sure links (one
language, measured through the whole path). Two things reduce that.

**More runs.** The intake takes any number of runs and counts in how many of them a pair is tied both ways. With nine runs and a
majority count, two independent groups of runs share 84 % of their steady pairs and keep a third more pairs than "all of three".
Asking for all nine does not help.

**The anchor: the kit ties what it is sure of, the aligner decides only the rest.** A link line of the kit (a form, or words
beginning alike, go to one dictionary word; its weight says how often that held wherever both stood in one verse) ties a word to
a source word when both are the only candidates in the verse. A line may anchor only when the kits of two independent onboardings
both have it, so the anchor is the same on every run. The intake writes anchored links as the kit's, named by their line, and
sets aside what the aligner proposed for those words.

    python -m lashon.kitengine anchor KIT_FOLDER IN_FOLDER OUT_FILE [--also=OTHER_KIT,...]
    python -m lashon.kitengine intake IN_FOLDER OUT_TREE --anchor=OUT_FILE

**The witnesses are unsteady too.** Two onboardings made fully apart (their own aligner runs and their own witness runs, nine
runs each) share 80 % of their sure links without the anchor and 83 % with it, in two languages alike. When the two share the
witness runs, the figure is 87 to 95 %: about ten points of the unsteadiness come from the aligner runs inside the witnesses.

Measured on one language: the anchor covers 14 % of the words; a witness outside the loop confirms 86 % of the anchored links and
votes against 2 %, against 65 % and 8 to 9 % for the aligner's own steady links. Which lines anchor matters: lines that only say
"this form renders this dictionary word" were confirmed 75 %. Running the aligner again on what is left (on the remainder alone,
or on the whole text with the anchor as starting knowledge) changed nothing measurable, so the gain is where the anchor is, and
the anchor grows as the kit gains link lines.

## The cut as a view, and the aligner on parts

The word stays whole in the tree. What the kit has located inside it gives a
VIEW of the text in which each word stands as its stem and its pieces; the aligner then runs on that view. Nothing of the view is kept
in the tree: it is made from the tree and feeds the next round.

```
python -m lashon.kitengine view TREE OUT              # the view, the aligner on it (runs side by side), parts.tsv
python -m lashon.kitengine learn TREE KIT --parts=OUT/parts.tsv
python -m lashon.kitengine partwitness INTAKE_IN OUT INTAKE_IN_2
```

- **The target side: one cutter, guided by the kit alone.** The cutter is the same program for every language and reads three things:
  the tree's piece rows (each made by a named line of a kit), the kit's rows "these letters belong to the stem", and nothing of its
  own. It guesses nothing; a word the kit says nothing about stays whole; every cut names the kit line that made it. Three things
  that the view once did by itself are lines of a kit now:
  - *Endings the text writes on many stems.* The step `cut-ending` proposes an ending that stands on enough stems that are written
    words themselves (judge `cut-stems`: 30 stems, and the rest is a written word for a fifth of the words that end so); its line
    cuts the ending wherever what is left is a written word, and that condition stands in the line.
  - *An ending cut again before another ending.* Three lines of the universal kit (blocks 3 to 5): what is left of a word before
    the endings already cut (relation `ends-left`) ends in an ending the kit cuts at the end of other words (`cut-ending`), and
    what is before it is a written word. The rows are in the tree like any other.
  - *Where a cut needs a written word before it,* the kit line says so itself; the cutter has no such filter.

  Measured over twenty-one languages against the cutter that guessed: the same answers about the languages' features (123 of 152),
  source words tied 1,028,803 against 1,028,383, pieces tied to a source word of their own 90,975 against 90,630, 3.6 % fewer cuts;
  against a key of known cuts for one language, cut points right 51.9 % to 54.9 %, the key's cut points found 62.2 % to 60.7 %.
  Languages that write few endings are cut less than before (what was guessed there did not pass the judge).
- **The source side.** Each source word as its dictionary word, followed by one token per MARKED value: a finite verb's person and
  number unless third singular, a plural (settings `view.field_tokens`). A written ending of the source fuses several things and has
  several shapes; a field has one name. The published parts of the source words can be used instead (`--source=parts`).
- **A tie** counts by the runs in which it stands both ways; for a piece also when the source token chooses it in every run.

What the learner reads from it, as relations of the step language:

| relation | what it says |
|---|---|
| `(part ?a ?P ?g KIND)` | the last piece of word `?a`, letters `?P`, is tied to source word `?g`; KIND is the token's name, or `mark` (any token of a marked field), `closed` / `open` (a dictionary word of a closed / an open class) |
| `(inner-part ?a ?P ?g KIND)`, `(front-part ...)` | the same for a piece after the stem that is not the last, and for a piece before the stem; `?P` is the piece's own letters |
| `(ends-left ?a ?P ?s)` | what is left of word `?a` before the endings already cut (rows of lower blocks, one after the other up to the end of the word) ends in the letters `?P`; `?s` = the letters before them |
| `(cut-ending ?P)` | the kit cuts the letters `?P` off the end of some word (a row of a lower block) |
| `(stem-part ?a ?F ?g)` | what the view leaves of `?a` before its pieces, letters `?F`, is tied to the dictionary word of `?g` |

and the steps that use them:

- **An ending that renders a source word of its own**: 'in' said by an ending, 'your' by another, 'if', 'not', 'is'. No whole-word tie
  can give this: the word's own tie goes to another source word. The line ties the piece to that source word.
- **The same for a piece inside the word or before the stem**: 'not' said inside the verb or before it, 'my' before a case
  ending. Only closed-class source words are taken there: inside a word a wrong cut of the stem is common, and it is tied to the
  noun or verb the stem renders.
- **Where to cut, judged by the aligner.** An ending tied to marks or to closed-class words is a real piece; an ending tied to nouns
  and verbs, standing on a few words only, belongs to the stem, and the view no longer cuts there.
- **A stem tied to one dictionary word**: words that begin so render it, also where the whole word has no tie.

The part runs can also vote in the intake (`partwitness`): a word whose stem they tie to a source word in every run confirms that
pair and speaks against the pair's rivals. A witness made with the aligner itself is no independent voice, so its vote moves a
pair's chance less (`intake.dependent_power`); the intake can also count a pair's support by the word's stem and not only by its
whole form (`intake.support_by_stem`).

A second vote of the same kind (`beginwitness`, the run's step `beginnings`) sees one word in its several forms. In a language with many
forms one dictionary word of the source is said with words that share only their beginning, and a form that comes once is never tied
steadily. For each content word of the source the beginnings that keep company with it are learned from the verses alone, without any
tie; a word with such a beginning confirms the pair, another word of the verse that has it speaks against it, and a pair the aligner
never proposed is added when only one word of the verse fits. The numbers are in the settings under `beginnings`.

How much less was set with a second judge. A Hebrew translation held out as the judge is silent on most weak pairs and cannot
answer for words of grammar, so on languages a language model knows well (nine languages of seven families, 60 verses each) a model
was asked, verse by verse and outside the engine, which Greek word each word renders. It names the same Greek word as 93 % of the
sure ties. With the weight at 0.7 in place of 0.3 two more words in a hundred are surely tied and the model agrees with the sure
ties as often as before; at 1.0 the added ties are right only four times in five. The model is a judge on known languages only:
nothing in the engine or in a kit asks it, and what it shows becomes a setting that holds for every language.

**What was measured** (Turkish, one Hebrew witness held out as the judge; the word tables for Turkish, Finnish and Cusco Quechua):

- In the intake the part runs lift about 3,000 ties to the top rung at the same share confirmed (95 %); they do not tie the words
  that were open. The intake's short forms (a word cut off after four or six letters) already do most of what a cut does there.
- Reading person, number or case off a piece adds no row that the whole word's tie does not give; without a count against it writes
  wrong rows where an ending has two uses. These steps were taken out.
- New, and only from part ties: pieces tied to a source word of their own (1,500 in Turkish, 2,800 in Cusco Quechua, 1,000 in
  Hungarian; few in languages that write such words apart), and with them 1 to 2 points more source words tied.
- A second round changes little by repetition (lines at the bar come and go; one language lost 700 ties, others gained);
  what it adds comes from the steps for inner and front pieces (500 to 750 more source words tied in three languages that
  mark 'not' or a person before the stem).
- The view cuts better than the dedicated cutter of an earlier stage did: against a small key of known cuts for Turkish, half of its
  cut points are right and it finds 63 % of the key's (before: 32 % and 32 %).

## One local database per run

The last step of a run writes one database file for the language (`language.duckdb`, DuckDB). It is made fresh by every run,
is not kept from run to run, and is a local tool only: the files stay the truth, and the file is never published (it holds
the language's words and puts source sets of different licences side by side).

    python -m lashon.kitengine database RUN_FOLDER
    python -m lashon.kitengine ask RUN_FOLDER/language.duckdb "SQL"

The language is kept in three levels, because the cut is only a view of the tree and the tree must stay whole beside it:

- `word`: the root of each word's mini tree, one line per word: its place (book, chapter, verse, place in the verse), its letters,
  how many rows it has, how many of them are live, how many have no place in the word, how many parts.
- `row`: the mini tree as the tree file has it: one line per word and per row of a word, a column per numbered field.
- `part`: the pieces of one cut of the word, in order, not overlapping, together the word's letters: the number of the part in
  the word and of how many, from letter, to letter, its kind (stem, before, after), and who cut it: the name and step of the kit
  line. `cut` names the cutter and a checksum of its settings; each part names its cut, so another cut can stand beside it.
- `row_place` says where a row stands in its word: nowhere (built into the word, place unknown), the whole word, or a stretch.
  `part_row` says how a row with a stretch stands to each part it touches: exactly this part, inside it, spanning this and
  other parts, overlapping a boundary. A row of the whole word or without a place belongs to the word, never to a part.
- Views `tie` and `value` give every tie to a source word and every value said, at the level where it stands (of a part or of
  the word). `tree(word id)` returns a word's whole mini tree in order: the word, each part with the rows that touch it, then
  the rows of the word.
- `form`, `tie_why` (the intake's attribution of each tie), `part_tie` (the aligner on parts), `kit_line` (each line with its
  English comment; `line_use` counts the rows a line made).
- The source side, whole: words and groups of every source text, the ties between the texts, every other data file of the
  source sets as a table of its own, the names of the numbers, and `cf_node`: every Context Fabric node that has a numbered id,
  so that the answer of a Context Fabric query can be joined to the words and parts of the language.

Where the source sets are on the machine is said by the local paths file; without it the step is left out and the run says so.
The source side is the same for every language. Where the paths file names a folder for it, it is built once per state of
the source sets into a database of its own there and copied into each language's database; the language's file stays whole.

The kit is learned twice in a run, before and after the cut. The second learning finds again every line of the first, except
for the steps that read the part ties. So the learner writes down what each step found (`learned.json` in the kit's folder),
and the second learning (`learn ... --after=FIRST_KIT`) takes those lines and runs only the steps that read the part ties.
The kit is the same, byte for byte, as when everything is learned again; an earlier kit from another text, steps file or
settings is refused. Since the run makes the intake again with the part witness, its second kit is learned on other links
and in full; `--after` serves where the links stay the same.

## More ties from the whole text at once

The intake judges each pair by itself, from counts of how often a witness is right. The last step of the one command (`wholetext.py`)
asks another kind of question: with which ties is the whole text shortest to describe? The sure ties stay fixed. Every other word is
either unexplained or tied to a source word of its verse, and its price follows from what the rest of the text already says: how often
that dictionary word is said at all, how far it stands from where its neighbours' sure ties point, whether another word holds it, which
stems and ends that dictionary word and its class have had. A search draws every open word again and again from these prices.

One search locks frequent words together by luck: on invented languages whose verses were mixed up, where nothing is to be found, a
single one was sure of hundreds of ties. The mean of six that start apart was sure of two at most, and still found three quarters of the
true ones. So six are averaged.

Alone that mean is no better than the intake's own chance; the two together know more than either. They are joined by fixed weights
(settings `wholetext`), for words without a sure tie only, so nothing sure changes. The weights were set on seventeen languages a model
knows well, each scored with the weights of the other sixteen: of 7,190 open words 352 reach 85 in 100, and 88 % of those are right;
the intake's chance joined the same way without the whole text gives 100 words, 79 % right. From 85 in 100 a tie is sure, from 50
likely (about two in three right). The model stands outside: it set and measured, it takes no part in a run.

What did not work: saying that a word has no counterpart (right one time in four), a second round from the raised ties (nothing more),
and a yes-or-no vote inside the intake (it took sure ties down that were right).

The rows stand in `whole/ties.tsv` and in the table `tie_whole` of the run's database, apart from the ties of the tree. The
second command reads both. With the added ties the catalog gave 67 answers it had not given and dropped 32; the model called 42 in 100 of
the new ones right and 22 in 100 of the dropped ones.

## Small source words inside another word

"Not", "my" or "in" is a word of its own in the source and often only a piece of a word in the language: Swahili *ha-*, Turkish *-de*,
Quechua *-yki*. The aligner ties whole words, so such a source word stayed open. The run's very last step (`headpiece.py`) looks for it where
the source tree says it belongs: in the word that is surely tied to the word it hangs on (field 76).

For each small source word the words of heads that have it are set beside the words of heads of the same classes that do not. A beginning,
an ending, both together or a piece inside is taken for the small word when it is far more common in the first; its worth is 1 minus the
share without it over the share with it. It must stand in eight different words and under six different heads, none with more than 30 % of
its places: otherwise it is a stem or a name. From a worth of .90 the tie is sure, from .80 likely, below that there is none. The program knows
no language; the numbers stand in the settings (`headpiece`).

The bars were tried on verses not learned from, and then by a model outside the engine that named, for every Greek word of 500 verses in ten
languages, the word expressing it: of the sure ties 171 of 181 were right, of the likely ones 48 of 64. Languages that write their
small words apart get next to nothing (Vietnamese, Tongan and Yoruba one sure tie together), Arabic gets most.

Some languages write such a piece behind the word with a hyphen, and the text then has it as a word of its own (Warlpiri *-kurra* "to", Yupik
*-mun*). So up to three words joined behind the head's word are looked at in the same way, and the tie goes to the joined word itself. In 35 of
39 editions this changes nothing.

The step ties small words only, and only where the head has a sure tie. One word may then answer several source words. The rows stand in
`small/ties.tsv`, each with its piece, and in the table `tie_head` of the run's database, apart from all other ties.

## The second word of a neighbour's tie

One source word is often said with two words side by side: a preverb and its verb, a noun and its helper. Only one of them gets the tie. The
step `second` (`secondword.py`) asks of every word without a sure tie whether its form keeps company with the words tied to one dictionary word far
more than with those tied to others of its class. From a worth of .95 it is taken for a second word: sure when its own likely tie already names
that source word, likely when it has no tie and stands right beside.

The rule was fixed before it was checked by a model outside the engine on new verses of ten languages: of the sure ones 77 of 82 were right, of the likely
ones 43 of 62; half of the sure ones checked were Vietnamese. It brings most where words are short and many (Vietnamese 3.6 % of the
words, Huli 1.5 %, Tongan 1.2 %) and little elsewhere. The rows stand in `second/ties.tsv` and in the table `tie_second`: such a word shares a
neighbour's tie, it does not answer a source word of its own.

A second kind of row (`helper`) is a small word that keeps company with a class and not with one dictionary word: a word of tense beside any verb,
a word of number beside any noun. Its form is hardly ever tied (open in 98 % of its places), and in at least 40 % of its open places the word on
one side is surely tied to that class, twice what open words in general show. The rule was set on one sample of the outside judge and checked once
on a second: 72 of 80 right in ten languages (the built step 64 of 71 there, 69 of 87 on the sample it was set on, where Tongan is the weakest).
A looser rule for likely ties failed its bar (33 of 57) and was not built. It adds most in Tongan (2.4 % of the words), Yoruba 1.2, Spanish 1.1.

**A left-over word for "be"** (kind `left-over`, always likely, never sure). "Be" is the source word most often left without a tie. The step
learns the text's own words for it: forms of whose ties half or more, and at least five, go to "be". Where a verse has such a word and such a
"be", both without a sure tie, they are put together; in order when they are equally many, by place when there is one on either side. A word
directly beside one tied to another verb is passed over: there it is a helper verb ("have come"), and only 3 of 14 were right. Alone, 72 of 84
were right in the 17 languages the rule was made on, and 68 of 93 in six others. Unlike the two kinds above it shares no neighbour's tie.

**A preposition word beside its noun** (kind `preposition`). About half of the source's prepositions stay without a tie in most languages. An
outside judge finds a word of its own for a third of them, mostly a form the text uses as a preposition elsewhere. So an open word whose form is
a preposition word (half or more of its ties, five at least), one to three places from a word surely tied to a noun, on the side where the form
usually has its noun, gets that noun's open preposition. In six languages the rule was not made on, an outside judge found 90 of 92 right beside
the noun (sure) and 24 of 33 two or three places off (likely). It comes before the three other kinds.

**A pronoun word beside its head** (kind `pronoun`) is the same rule for pronouns ("my" beside its noun, "him" beside its verb), stricter in two
ways: the form must be known for this very pronoun, and the tie is sure only right beside the head and when the word's own likely tie already
names the same pronoun (130 of 142 right on new verses of twelve languages). A word without any tie gets a likely one. For conjunctions the same
rule was right in 40 of 51 cases, below its bar, and was not built.

**A pronoun word for a verb's ending** (kind `subject`). Greek says "we" mostly with the ending of the verb alone, so the word for it in the text has
no source word of its own to go to. Where a form is known for the pronouns of one person and number, no such pronoun of the verse is free, and the
nearest verb of that person and number is surely tied, the word is linked to that verb: sure within two places on the side where the form
usually has its verb, likely up to four places or right beside on the other side. The rule was made on one sample of the outside judge and checked
once on another: 28 of 30 sure ones right, 10 of 14 likely ones. Only the first and second person: for "he" and "they" 22 of 109 were right.
In the alignment file such a link goes to the ending itself (path `e`).
With the Hebrew as the source the third person is allowed too, for the nearest verb on the usual side only and as a likely tie: 18 of 21 right on
fresh verses.

**A changed form of a tied word** (kind `form`). For a word without a sure tie the step takes every beginning and end of its form, four letters and
more, that at least four surely tied words share, and asks which free noun, name, adjective or verb of the verse the ties of such a piece mostly go
to. The best one counts, unless the second best is the same dictionary word. Where it agrees with the word's own likely tie and nine of ten such ties
go there, the tie is sure (Tanakh, 400 fresh verses of five languages: 42 of 44 right). A word without any tie gets a likely one from a share of .4
(46 of 59). On the New Testament the sure ones reached 86 of 99, below the bar, so there the rule gives likely ties only (83 of 138). Tamil gains
2.1 % of its words as sure and 2.9 % as likely in the Tanakh, one Quechua edition 0.8 and 2.6 %; Tongan and Yoruba next to nothing.

**A word that hardly ever stands alone** (kind `run`). A name written in four words is one source word, but only some of the four got a tie. An open
word whose form stands ten times and more, in four of five places beside the same neighbour form as here, takes that neighbour's sure tie as a likely
one; repeated, so that the run fills up. 8 of 8 right on fresh verses, too few to call them sure.

**Each other's best** (kind `pair`). An open word and a free noun or verb of the source, nobody tied to it, get a likely tie when each is the
other's best candidate among the open and the free ones and the intake gave the pair a chance of a tenth or more. It comes last in this step, after
every other kind. Before an outside judge, on 150 fresh verses of six languages, 102 of 168 such ties were right: likely, never sure.

**The word for "and", by its place** (kind `joiner`, Tanakh only). The Hebrew "and" stands in nearly every verse, so counting over verses says nothing of
it: Turkish "ve" stands 14,960 times and was tied to it 310 times. A form most of whose ties answer "and" is taken; the first tied word on its right says
where in the source we are, and the nearest free "and" before that place is its partner. Turkish gains 11,283 sure ties (93 of 95 right on all samples, 23
of 24 on fresh verses). A form keeps these ties only when half of its open places find a partner: without that condition the rule made some 700 ties in
ten other languages, 1 of 5 right, Tamil "he" among them.

**Ties to the article, looked at last.** Some languages have an article of their own, others none; there the search still finds words that
stand where the source has an article (a possessive, a word for "of", a linking piece). The share of the source's articles that got a sure tie
tells the two kinds apart: in Spanish, German, Hungarian, Tongan and one K'iche' edition it is .38 to .59, in the 34 others at most .27. A second sign is how
many of the articles one single form answers: two Mayan editions stand at .27 and .26 but have one article word that answers .23 and .21 of all;
in the 32 others no form answers more than .13. Below .3 and .18 the last step `articles` (`articles.py`) lowers every sure tie to an article to a guess. On 160 new verses of eight such languages an outside judge found
105 of 195 of these ties right, against 1,482 of 1,555 of all other sure ties there. A LIKELY tie to an article becomes a guess in every language (229 of 706 right). Whether a language has an article
is said once: a run on the Tanakh takes the verdict over from the run on the New Testament.
It has to come last: when the step `second` ran after it,
the words set free got new sure ties of which 19 of 43 were right. Changed are the database and what is written from it (the alignment file); the
table `tie_lowered` keeps what was there; the files of the earlier steps stay as they were. The second sign was added after
the judge had found 43 of 54 right in the two Mayan editions, and has not been checked on languages of its own. Where the language is spared no sure tie is touched, though not all is
well there: in Spanish 53 of 72 were right, the wrong ones mostly possessives ("your", "his").

**The books of the Tanakh** (`language EDITION OUT --source=hbo --knows=RUN`, `secondsource.py`). The same steps with another source: the block
`sources / hbo` of the settings and of the local paths file is laid over the others. A source word is a part of a Hebrew or Aramaic word (article,
"and", preposition, stem, possessive ending). Two witnesses are its own: the Septuagint, aligned with the text and tied to the Hebrew word by
word, and what the language's run on the New Testament is sure of (a form known there for the Greek word the Septuagint has at this place).
Hebrew Bibles number many verses otherwise than translations do (a psalm's title is a verse there), so the source tree is first written with the
numbers of the translation; a tree that says its verses itself is taken at its word. Which numbers those are is measured for each book, by the lengths of
the verses, against the numberings in use (English, Hebrew, Septuagint, Vulgate): of 24 editions 19 follow the English one throughout, Russian and Lingala another in
most books, Polish and Finnish the Hebrew one in the Psalms. Tried on four languages before it was
built: of the intake's sure ties an outside judge found 769 of 822 right, of the likely ones 120 of 146. The alignment file of these books keeps the verse numbers of the Hebrew text, as the format has
them; `_verses-hbo.json` in the edition's folder says which verse of the text the places count in where the two differ.

**Digits and references** (`numerals.py`). A text may print "130" where the source writes "thirty and a hundred". The format gives digits no place, but
their value says exactly which source words they answer; the alignment file lists them under `digits`, and those words are open no more. A tie such a
word has all the same is kept: some languages print the number and a word with it. Words of a reference printed inside the text ("(Heb. 1:10)")
answer nothing; they are marked `r`.

**The alignment file** (`alignment RUN EDITION OUT`; the command `language` makes it at its end, in `OUT/alignment`). The second end product
beside the kit: one file per book in the format part-alignments/0.1, numbers only, without a word of the text. It holds the sure links; the
file beside it (`.answers.json`) gives every link with its mark (3 sure, 2 likely) and its path (the word's own tree, the search over the whole
text, a neighbour, a piece inside its head's word, the ending of a verb), a letter for every word of the text (`l` linked, `m` likely only, `o` open) and the source
words nobody is linked to. Nothing is filled in silently: what we do not know is marked open. A link goes to the part of the source word that
carries its meaning, but for a pronoun word that stands for a verb's ending; the Tanakh is not in it yet. The numbered source parts are written
beside it (`_index`) from the published word parts, numbered as in the index of the published alignments, so that their readers open these
files; one dictionary word twice side by side ("amen, amen") is one entry there.

Each Hebrew translation of the New Testament named in the local paths file gets files of its own (`<edition>-<translation>`), with its own index.
Its links go over the Greek: from the word to the Greek word it is tied to, and from there by the published bridge to the Hebrew one. Such a link
is sure only where our tie is sure and the aligner, set on that Hebrew text directly, had found the same pair, likely where our tie alone is
sure, and a guess (mark 1, the word stays open) where our tie is only likely. By an outside judge on 100 verses of four languages: sure words
661 of 699 right, likely ones 279 of 347, guesses 61 of 113.

## How the language shows a fact of the clause

The source says of each of its clauses whether it is denied, a question, a command, a condition, a reason, who its subject is, and more. The
step `facts` (`factmarks.py`) looks up all places with such a fact, wherever they stand, and asks what the pieces of the text over them share
that all other pieces lack: a word, a beginning, an ending. It learns on the odd chapters and keeps only what holds again on the even ones.
On the 39 finished databases every language shows "not", "if", a question and "I / we" as the subject by some mark; on average the marks of
"not" stand in 50 % of the pieces over a denied clause and in 7 % of the others. With the facts dealt out anew, in 23 languages, no mark was
found at all. What a mark says is only that the fact and the piece of text go together: an ending may show the person of a verb and stand
under "command". So the step makes no ties; tried as ties, the marks of "because" and "as" were mostly right, those of "not" were not.

The step comes from a trial of walking the text clause by clause: the language's own clause first, any number of source clauses behind it, and
a tie for what is left over on both sides. As a maker of ties the walk was not taken in: no group of its pairs was right often enough and
large enough, and free translations gained least. The marks stand in `facts/marks.tsv` and in the table `fact_mark` of the run's database.

## Translation families: where the stem starts

The forms of the text that are surely tied to one dictionary word of the source (a noun, a verb, an adjective) are a family, and
a family shares a root: the string that is most specific to it (frequent in the family, rare outside it). The engine computes
this from the input ties alone, as two general relations: `(root ?a ?P ?R)`, word ?a holds its family's root ?R with the
letters ?P before it, and `(root-start ?s)`, the letters ?s begin with some family's root. The step `beginning-before-root`
takes a beginning that stands before the roots of many families as a piece before the stem, and its line cuts only where
what follows begins with such a root. Endings are found from the end of the word; this finds where the stem starts, which
languages that build at the front of the word need. In a language without such pieces the step finds nothing.

**Beginnings one after the other.** As for endings, three universal lines cut a beginning again inward: `(starts-left ?a ?P ?s)`
is the word, or what is left of it after the beginnings already cut; `(cut-beginning ?P)` holds when the kit cuts ?P off the
beginning of some word; `(stem-start ?s)` holds when ?s is a stem (a family's root, or letters the kit places as a stem) followed by
nothing or by endings the kit cuts, or the longest known beginning and then such a stem. Only the longest beginning that holds is
taken, and a word whose stem the kit already places is left alone.

**Cuts given per word form.** A cut made by an earlier program (or a table of cut forms) comes in as a given kit: one line per
piece, `(if (form ?a F)) (then (row ?a ... (at span A B)))`, with origin 4 and, in field 540, the role of the piece in the word
(subject, tense, object, root, extension, final, noun class, ...). A part of the forms is kept back, never given, as the judge of
what the engine finds on its own.

    python -m lashon.kitengine given CUTS.tsv OUT_KIT [--keep-back=N] [--origin=N] [--from=NAME]
    python -m lashon.kitengine run IN_FOLDER OUT --given=OUT_KIT

`CUTS.tsv` has the form and its pieces, `letters=role` separated by spaces. Measured on three languages against the program
the cuts came from: on the given forms the engine then cuts as that program does (95 to 99 % of its cut points); on the
forms kept back the given lines alone change nothing.

**The word template.** From the kit's rows that name a role, the engine takes the pieces per role with the number of forms they
stand in, which role stands directly before which, the stems, and which roles stand in words surely tied to which class of
the source. `(template-stem ?a ?R)` and `(template-piece ?a ?K ?R)` give the pieces of the best split of a word by that
template; two universal lines make the rows. A word is split only when it has no such rows yet, is surely tied to a word of
the source, uses only roles seen with that class, and has a stem the kit's rows hold or a piece before the stem. Without that
gate a split by known pieces can be found in almost any word. Measured on the forms kept back, against the program the cuts
came from: its cut points found rise from 29 to 61 % (Lingala), 13 to 51 % (Swahili), 18 to 56 % (Shona); the share of our
cut points that are also its stays about the same (61, 68, 49 %). The reach is that of the sure ties.

## The solver in Rust (speed only)

`engine.py` holds the solver, in Python: it is the reference. `rust/` holds a program without outside packages that answers
the bodies of the learner's steps: the same bindings in the same order, or "not known" for a body that uses a relation it
has not got, which Python then solves. It knows nothing of any language. The learner hands it the text and the source words
once, and the ties whenever it builds them anew.

    cargo build --release --manifest-path lashon/kitengine/rust/Cargo.toml

This builds both programs, the solver and the search of the whole text (`lashon-wholetext`, see "More ties from the whole text at once").
They are not in the repository: build them once on every machine, and again after a pull that changed `rust/`. Without them everything
still runs, in Python, only slowly.

`settings.json` says `"solver": "rust"` (used where the program is built, Python otherwise) or `"python"`. A test learns
the toy text with both and asks for the same kit, byte for byte. Measured on six learnings (four languages without the part
ties, two with them): the same kit every time; a learning takes about two thirds of the time (51 to 35 s, 96 to 63 s).
What is still Python: the building of the tree, the second look a step takes at its candidate lines, and seven relations.

## The second command: questions asked of a language, and its own tree

The first command ends with a database. The second reads it and never writes it:

    python -m lashon.kitengine answer RUN_FOLDER OUT [--questions=FILE] [--cache=FOLDER]

`data/questions.lisp` holds the questions, one entry each, with its bars and its judge. An entry asks one of three things:

- **the database alone** (`asks database`): in which order the pieces before and after the stem stand. The answer is a slot
  number for every piece; the judge is the share of words of the held chapters whose pieces stand in that order.
- **the source through the sure ties** (`asks source FIELD`): does a piece go with one value of the source words its words
  are tied to (a case, a person, a number, a tense, a mood; a source word of its own class)?
- **the source layers** (`asks layer FIELD`): the same, for a field that another text adds to the source words: whether
  the Hebrew translations give the word its owner as a piece, a causative stem, a gender; the number of the ones spoken to;
  an inclusive 'we'; the relation of the clause to its neighbour.
- **the source texts through Context Fabric** (`asks context-fabric "LINE" "LINE" ...`): a query at clause level, its lines
  nested one under the other; `"raw"` as the first line gives the lines as they stand, for a relation between two clauses
  ("the verb of a clause that is directly followed by a clause with the same subject"). The answer of a query is a set of
  source words. `(against OTHER)` counts the share among the words of this answer and its opposite only.

The same questions are asked of **free words**: a word form that mostly has no sure tie of its own, standing directly before
or after a tied word, is treated as if it were a piece of that neighbour (sides `word-before` and `word-after` in an
entry's `looks`). That is where a language keeps its grammar when it puts it in words of their own: a word for 'not', for
a tense, for 'of', for the one who acts. A name that often stands before a verb passes this test too: the test does not
yet tell a word of grammar from a frequent word of content. A free word that answers is written as a row of its own
(`free.tsv`): its id, the word it stands with (field 76, the word a word hangs on) and the values its neighbours go with.

A piece answers when the share of its words reaches the entry's bar and stands far enough above the general rate. Every
such answer is then counted again on the held chapters, which nothing was learned from: an answer that does not reach
three quarters of its bar there is taken back (`answers.tsv` keeps both figures). This judge tells a steady answer from a
chance one. It does not tell a piece that marks a feature from one that only goes along with it.

Context Fabric is never imported by the engine. Its side is a command of its own, run in an environment that has it:

    python -m lashon.kitengine questions CACHE_FOLDER [QUESTIONS]

It runs each query once and keeps the numbered ids of the words in the answer, one file per query, named by the query's
checksum. The source texts do not change, so every language reads the same files, and the second command stays a matter of
seconds per language. A question whose query is not in the cache is reported as not asked.

What the second command writes is the beginning of the language's own numbered tree. No file of it holds a source id; the
ties to the source are a layer of their own; `forms.tsv` is the only file with letters.

| File | What it holds |
|---|---|
| `tree.tsv` | every part of every word as a row: its place in the word, its slot (field 541), the categories its piece goes with (the source's field numbers and values), a sureness, the entries that wrote it |
| `words.tsv` | every word with its broad class (field 546: a word of names or of verbs), by its own pieces (sureness 2), by its stem or by the free word beside it (1); 0 is an open gap. The stem route checks itself on the learned chapters and is switched off for a language where it falls below its bar (`stem-check`) |
| `groups.tsv` | the language's phrases and clauses: the words surely tied under one group of the source, when they stand together in the language; first and last word of the span (542, 543), words in it (544), tied words (545), the group it stands in |
| `group_ties.tsv` | group to source group: the tie, apart from the tree |
| `apart.tsv` | the source's groups whose words the language does not keep together |
| `pieces.tsv`, `parts.tsv`, `answers.tsv`, `report.json` | every piece in its place, each answer with its held figures and its sureness, the figures per entry |

Open, and said in the files: a group's class is still the class of the source's group; a group needs two surely tied
words, so its reach is that of the sure ties; a word without a piece that answers has no class.

### How sure an answer is

An answer that holds on the held part comes again in text never learned from; that does not make it right. On seventeen languages
a language model knows well, a model was asked as a linguist of each language, outside the engine and without any text of a
translation, whether each answer is right ("the ending -x goes with the third person"): right 46 in 100, partly right 21, wrong 32,
and the answers that hold fare no better than those that do not. What does tell them apart is the answer's own share, the part of
the piece's tied words that have the value: below one half an answer is more often wrong than right, from seven tenths on it is
right about two times in three and wrong one time in five. So every answer carries a sureness: 2 from that share on
(`answers.sure_share`), else 1. A field's unmarked value, the one a word has when nothing marks it (the subject's case, the plain finite
verb, the third person), is declared in the catalog (`(unmarked V)`): any frequent piece goes with it by chance, so an answer that
names it is admitted only from a higher share on (`answers.unmarked_share`) and never passes sureness 1. Of the answers this rule
drops, the model called one half wrong; of the answers of sureness 2 that stay, seven in ten right and one in five wrong. Answers about number, commands, questions and the passive are the most often right; answers about
gender and case, about pieces before the stem and about pieces of one letter the least.

The search runs in a small Rust program (`rust/src/bin/lashon-wholetext.rs`, built with the solver). `wholetext.py` holds the same search
in Python as the reference; both draw the same lots, and a test holds their shares equal to the last bit. Longer searches were tried on
eight languages (four times as many, or four times as long): no more ties and none more often right, so the settings stayed.

#

An answer about a piece that is no piece is nearly always wrong, and how often a piece is cut does not tell. The whole text does
(`pieceworth.py`): over the surely tied content words that carry a piece outermost, writing down stem and piece is compared with writing
down the form as it stands, in bits. A real ending leaves stems its dictionary word has elsewhere too, and saves bits; the last letters
of a stem leave nothing that comes again. Asked piece by piece on seventeen languages, a real one scores above a false one 89 times in
100 (the count of words cut: 61). Two rules follow. A piece with fewer than five such words behind it (`answers.piece_min_words`) gives
no answer: of the answers this drops, 13 in 100 were right. A piece whose cutting costs bits gives no sure one. The sure answers were
right 68 times in 100 before and 83 after; on three languages that had no part in setting this, 69 and 86 (42 and 29 answers).

### What the answers say of each pair: two more witnesses

```
python -m lashon.kitengine answerwitness INTAKE_IN ANSWERS RUN OUT_INTAKE_IN
```

The answers can vote in the intake, like the aligner on parts. The command writes the intake's input again with two more witness
columns:

- **class-fits**: the word's broad class against the class of the pair's source word: for, against, or silent.
- **left-over-in-clause**: in a clause of the language with its source clause, when only a few words and a few content words of
  the source are left without a sure tie, a proposed pair between two of them is confirmed, and a pair from such a word to a source
  word outside these left-overs is spoken against. A surely tied word is asked as if its own tie were not there, so that the intake
  can measure how the witness answers a right pair.

Both are made from the run's own sure ties, so they are entered as dependent witnesses. Measured with one Hebrew translation held
out as the judge: a left-over pair that the aligner itself gives a chance of a fifth or more is right nine times in ten; such
pairs alone are right five or six times in ten. The gain in surely tied words is small (a few points at most): most words without a
sure tie have no usable candidate at all.

## The clause frame

The last weighing also asks where a pair stands. The language's own marks (comma, full stop and so on, settings `frame`) cut a verse into
pieces; the onboarding writes them (`pieces.tsv`). The source's verse is a row of clauses, from its numbered groups. Pieces and clauses are
matched in order, so that their lengths fit, and the sure ties pull the piece and the clause they join together. A source word inside the
matched clause then weighs more, one in the clause beside it less, one further off much less (`wholetext.join_frame`). A source word that
the word right beside already holds counts for the pair too, for one source word is often said with two words side by side; held further off
it counts against. A word is asked about without its own tie, so no tie speaks for itself. A verse with one piece or one clause has no frame and is weighed as before.

On twenty languages a model knows, each scored with weights learned from the other nineteen, 11 in 100 more of the open words are surely tied by
the frame, and 6 in 100 more again by the neighbours, and the model agrees as often as before. Being near in the verse says less than being in the clause. What is merely left over
in a matched clause does not decide a tie: one word and one source word left are right only half the time. Matching the clauses again with the new ties changes
next to nothing. The database keeps the frame as the table `frame` (word, piece, source clause), for questions. The frame can also vote in
the intake (`framewitness`); the run does not use it there, because it adds little.

## Merged verses

A translation may print two or three verses as one block ("26-27"); the text then holds the block under its first number, and all of it would
be set beside the source of that verse alone. `engine.merged` finds such blocks from the lengths (a verse followed by verses the text lacks,
whose length fits the source of them all better than its own), and the onboarding, the engine's verse table, the cutter's view and the search of
the whole text then give the block the source words of all its verses. In four of the texts tried, 6 to 9 in 100 words stand in such blocks
and are surely tied half as often as the rest. Run from scratch with and
without it, 1.4, 3.1 and 2.6 in 100 more content words of the source are surely tied in three such texts, in the one a model knows as often
right as before. A text without blocks is not changed (setting `merged_verses`).

## How free is an edition?

```
python -m lashon.kitengine freeness EDITION...
```

A free translation ties badly, whatever the language: the usual word is often not in the verse at all. How free an edition is can be seen
from the text alone, before any run: how unevenly the lengths of its verses follow the lengths of the source's. Over 36 editions this
number and the share of content words later tied go together (rank correlation -0.83). About .13 is close to the source, .20 and more is
free. Of two Finnish editions the one at .241 has 49 in 100 content words of the source surely tied, the one at .132 has 81; of two Polish
ones .185 has 64 and .132 has 93. So where a language has several editions, the most literal one goes first. The free one can then be given
the finished input tree of the literal one as its helper (`language EDITION OUT --sister=LITERAL/run/intake-2`): in Finnish 51 became 53.
The onboarding writes the number into `witnesses.json`.

## Source layers

The source tree says what a Greek or Hebrew word is. More can be said of the same word by other analyses: the clause it
stands in and that clause's relation to the one before, how the subject is said, whether the subject changes; and what
both Hebrew translations of the New Testament agree on where Greek does not mark it (a causative verb stem, a noun that
carries its owner, gender). Such facts come in as layers: a table of source word id and numbered fields, named in the
local paths file (`source_layers`). The engine merges them into the source word; a rule or a learner step asks for them
like any other field, `(src ?g (119 1))`. A layer can be taken out by removing its line.

A piece need not stand at the end of a word: `(inside ?a F ?s)` holds when the letters F stand inside the word, ?s being
the letters before them; as a learner's hole, `(inside lo hi)`.

## The catalog

What is asked of the analysed source texts, and what each answer fills, is one declaration file, `data/catalog.lisp`.

A **layer** lists its fields; each field has its number, its name, the question put to Context Fabric about one word, and
the numbers of the answers:

```
(field 119 "subject form" (of clause cc_subj_form) (values (zero 1) (pronoun 2) (noun 3) (none 4)))
(field 530 "Hebrew verb stem" (agree (linked heb_mod stem) (linked heb_scg stem)) (values (hiphil 1) (hophal 1) ...))
```

The questions: the word's own feature; the feature of the innermost clause or quotation it stands in; the feature of a word
it is linked to in another text; two questions that must agree; a search template. One fixed tool answers them,
`python -m lashon.kitengine layers OUT_FOLDER`, run where Context Fabric is installed (the engine never imports it). It
writes the layer tables and `filled.json`: per field how many words were filled, by value, and which answers had no number.

An **entry** is one question about a language: what it needs from the layers, the learner steps that ask it, and what its
answer fills in the tree and in the kit:

```
(entry switch-reference
  (asks (greek-clause 525))
  (steps same-subject-ending other-subject-ending) (feature switch-reference)
  (fills (tree 68 (1 "the same") (2 "another")) (kit feature switch-reference)))
```

A **feature** in the step file is the gate: `(feature NAME (needs (STEP N) ...))`. A step tagged `(feature NAME)` has its
lines written only when every step named there found N lines; the answer with its counts stands in the kit under
"features of the language". So an ending that only looks like a feature the language does not have is not written.

A need may count several steps together and only their lines with a given value: `((STEP STEP ...) N (F V V ...))`. "Person
on the verb" asks for two endings of the first or second person, since a third-person "ending" alone is often just a verb form.
A need may also count only lines that rest on many uses, `(STEP N (seen M))`: switch reference asks for two endings for
"the same subject" and one for "another" seen sixty times or more, since one line on few uses may be chance.

The entries so far: switch reference; person on the verb (an ending, a beginning); plural and case on nouns; two words
for "we" (with and without the one spoken to); negation on the verb (an ending, a beginning, letters inside the word) and
by a word of its own; a marker for questions; an ending for commands. An entry may name the same question in a published
list of grammar questions, `(source grambank ID ...)`; with several ids the list says yes when it says yes to one of them.
Letters inside a word need a higher share than an ending does (judge `rare-inner-piece`): two or three letters inside a word are
often there by chance, or belong to another small word such as "also".

**Rare values.** A question, a command or a negation is rare: most clauses are plain statements. A piece that marks one
goes with it perhaps half the time, yet ten times as often as words in general. Such steps are judged by how far the value
stands out (a share and a multiple of the base rate, in the settings), not by a high share alone.

**What unseen languages showed.** Ten languages that no bar was set with were taken in from their text alone and their
answers compared with the published list. Three kinds of false answer came out, each mended in the declarations, not in code:

- a pair of "we" forms resting on eight uses: such forms now need twelve;
- a question *word* ("what", "who") taken for a question *marker*: a use where the form is itself tied to a question
  pronoun of the source is no longer counted;
- one frequent word taken for an ending: after "he said" the subject changes in any language, so a form of "say" looked
  like an ending for "another subject". A judge may now ask that a piece stand on a number of different words
  (`"words"` in the settings).

The last mend leaves no language with switch reference: the step does not find endings for "another subject" yet. An
answer that was right for the wrong reason is counted here as a fault, not as a hit.

## The specific wins

A line that speaks of a whole written word is more specific than a line that speaks of an ending any word may have. Where
both speak of the same word and give another value in the same field, the whole-word row holds and the piece row is
written with sureness 0, still there to be seen. The fields this applies to are named in the settings
("specific_wins_fields": person and number). So a pronoun whose last letters look like a verb's person ending keeps what
the line for the pronoun itself says.

## An outside judge

The earlier trees are a reference, not a key: where a kit's tree and the reference differ, or one has a row the other
lacks, neither is right by default. No single judge exists for that. What exists are witnesses kept OUT of the learning,
each for one kind of row:

- a table of written forms with the values some reading of the form has (person, number, case, tense), for the languages
  that have one: `python -m lashon.kitengine judge TREE TABLE.tsv [OTHER_TREE]`. The table is `form, field, value` in
  the registry's numbers. A row is judged where the table knows the form and the field; with a second tree the rows are
  sorted into: the same, they differ, only the first, only the second. Nothing is learned from the table;
- one of the two Hebrew New Testaments left out of the intake (`intake --without=`), to judge links;
- chapters held back from learning, to judge whether a line holds on text it was not learned from.
- a published list of grammar questions with its coded answers per language, to judge the kit's "features of the
  language": the learner never reads it; a difference is a gap to look at (the kit misses a marker) or a fault (a false yes).

A judge is tested before it is trusted: a table that lacks part of a language's forms calls right rows wrong.

## Given lines

What a grammar book or a word table says of a language cannot be learned from the text. Such lines are a kit of their own, marked
by their origin; a language's kit takes them in through one line of its `kit.json` and still stands when that line is removed.

**Formal rules written from a grammar.** A given kit is authored: someone reads the grammar's tables (the person pieces, the
verb's endings by conjugation, the case endings and the shape each takes after which stem) and writes them as rules in the kit
language, not as lists of forms. The first given kits were written this way by an AI model reading the grammars; a language
expert can write them just as well. Two conditions hold for every given kit:

- it is attributed: the kit says which grammar it was written from, section by section, and who or what wrote the rules;
- it is data and nothing else: formal rules over numbers, with the language's letters only in the kit's tables. The engine reads
  no prose and calls no model, at no point of its processing; the English line above a rule is a comment for the reader.

So the authoring happens once, before any processing, and is not reproducible in the way a program is; everything after it is.
The figures of the engine are therefore always given without given kits first, and with them beside.

*Planned:* tools with a user interface that help language experts write such rules themselves, from a grammar or from their own
knowledge, with the text's verdict on each line shown as they write.

**Weighed by the text.** Where the grammar gives pieces and their order but not every written shape, the shapes are tried as
candidate lines. Then the text weighs every line:

    python -m lashon.kitengine weigh KIT_FOLDER TREE OUT.tsv

For each line the table says how often it fires; where its word has a sure link, how often the source word has the line's values,
field by field; and how often the verse has a source word with these values, beside the same for a word taken by lot. The book
says what a piece means; the text says how far that holds here. A line the text contradicts usually shows a clash the grammar
does not warn of (a frequent word that only looks like a verb form, a topic piece that looks like a person piece), and is
mended or left out with its reason.

Three languages so far, each from one grammar: 174 lines alone say half of what the earlier programs had found for the first
(under one row in a hundred with another value); twelve verb endings kept out of 110 candidates add two points to the second,
which had no grammar material before; 47 lines for the third hold in the text almost without exception (the linked source word
has the pronoun's person 99 to 100 times in a hundred) but say less than the earlier lists of single forms did.

## The alignment made from the kit

`fromkit.py` turns the kit into something that can align on its own, and the alignment file into what the kit does not say.

- `python -m lashon.kitengine tietable RUN KIT` writes `ties.tsv` into a kit: what each form of the language is usually tied to (the source's
  dictionary word, at how many of the places where both stand in one verse), and the same for families of forms that share a beginning or an ending.
  Numbers only; the letters stay in the kit's forms.
- `python -m lashon.kitengine rest RUN KIT OUT` makes the ties the kit gives for the text, from the kit and the source alone (no aligner, no witness:
  `made.tsv`), and writes the run's alignment only where it differs (`rest.tsv`). It checks that kit and rest together are the run's alignment again,
  link for link, and refuses to write otherwise. `report.json` says which share of the alignment the kit gave: a measure of how much of the language
  the kit holds.

The rule is the same for every language (settings `fromkit`): a word takes the source word of its verse that its form, else its family, is tied to at
the highest share of places; of several equal source words the free one nearest to its own place; a form no line speaks for stays open. A word
so tied also takes the small word hanging on its source word (a preposition on its noun) where the table says the language does so and no other word has it. Nothing is
judged here: the rest is what is needed to get the run's alignment back. The kit's other rules are not used by this step yet.

**The sparse alignment file** (`sparse.py`; command `sparse RUN INDEX EDITION OUT [--tree=...] [--cut=...]`). A full file in the format
part-alignments/0.1 minus what the kit gives. The format stays the same: per book one JSON list, per verse one string of entries
`unit:places`. A unit that is not there is given by the kit or has no link; an entry wins over the kit, as it is written; `7:_` says that unit 7
has no link though the kit would give one. The channel `parts` (`unit:word.part`, links to parts of the translation's words) is treated the same way.

The kit's side is learned from the full file and is plain text: `ties.tsv` (a word of this form renders this dictionary word), `places.tsv`
(where a unit no form spoke for stands: the word after the unit before it, the last word of the unit it hangs on, no word at all) and `parts.tsv`
(which piece of a word cut this way a unit goes to). The lines by place work from the true links around a unit, because a reader has the
corrections at hand. A line stays only if it saves more letters than it costs. Settings: `sparse`.

`splitfile RUN OUT.json` writes the kit's own cut of every form of a run in the shape of a delivered cut. It has not been measured as the input of an
alignment part to part; on Ganda 54 % of its cut points are also points of the family cutter's, and it finds 21 % of those, so languages with a
cutter of their own keep it.

Packing refuses unless the full file comes back letter for letter from the written files. A reader needs the kit's lines, the sparse files, the
index, the words of each verse exactly as the aligner's build cuts them, the numbered source trees (class and head of a source word) and, for the
parts, the edition's cut. The aligner's own build calls `pack_edition` and `unpack_edition` with its own words.

Measured on published files, plain size without the kit's lines / with them: Swahili part to part, both lines, New Testament 35 % / 44 %;
word files of the New Testament: Russian 30 / 42, German 31 / 41, Arabic 35 / 53, Swahili 48 / 58, Turkish 53 / 66, Vietnamese 58 / 65. Nothing
is said here about whether a link is right: the file that comes back is the file that went in.
