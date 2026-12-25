# The first engine (in this repository)

This is the engine under `lashon/loop/`. It works, and it is what the one command runs today. The kit engine
([kit-engine.md](kit-engine.md)) is planned to take its place.

## What it does

Given a text and the analysed Greek behind it, the programs start from nothing and work in rounds. Every round proposes
something (a word, an ending, a small word between two nouns) and keeps it only if it describes the text more shortly. The
finished result is measured on chapters the programs never read, and beside a copy of the text with its verses mixed up, which
must give nothing.

One command does it all and ends with a report to read (`report.md`) and a first language kit in one file (`kit.yaml` for
programs, `kit.md` to read), in which every entry is marked sure, likely or guess:

```
python -m lashon analyse TEXT_FOLDER --name swahili
```

Where marks over or under letters come and go on the same letters (tone written only where it matters), the first kit is learned
again with each such mark read apart, and a mark is kept apart only where the text, paying to put it back, gets shorter.

After the first kit the command learns on in stages:

- what other translations of the same text propose, and the language's own books of the Hebrew Bible as more text, where the
  source file names them;
- words for what the source says only inside its words (person, tense, voice, case);
- the wheel: the aligner reads the text again, cut as the kit now cuts it, and what it finds new is offered to the kit, turn
  after turn while that helps;
- beginnings and endings chosen by the tense of the source, and beginnings and endings made of several pieces in a row
  (Swahili *a-li-*);
- one source word said by several words of the language (a phrase), unless `--no-phrases` is given.

A stage is kept only where the language's own text gets shorter by it (more text of the language is always kept), so nothing has
to be set for a language or its family. Count on several hours for a New Testament on a laptop; started again, the command goes
on where it stopped. Where the analysed source lies is said once, in a small source file (`python -m lashon` explains the
options). That source is not yet packaged with lashon; until it is, the command runs only where the source has been set up.
First guesses come from an outside word aligner (eflomal), if one is named there.

| what it does | what comes out |
|---|---|
| learns the words | which stems, beginnings and endings stand for which source word; words that go with a kind of word and have no source word behind them, such as a helping verb |
| finds the grammar | kinds of nouns and rules of agreement, as readable lines |
| takes the account | what every letter of the text is, and how much is still unexplained |
| writes the report | how far it got, the order of the sentence, small words, marks of person, the surest words, what is still open |

## The verb's slots

For verbs that carry many parts (tables of thousands of forms, as in Papuan and Bantu languages) the beginning and the ending
are taken apart into slots (who does it, when, to whom, ...), guided by what the source says: each slot a small table, the order
found, a piece that says two things at once kept as one, a sound rule where the language has one. On Swahili, Ganda, Hindi and
Arabic the slot tables write 3.8 points more verb beginnings and endings of unread text right than the tables before them, in 16
of 16 runs. Papuan texts gain little so far, because their verbs are not yet cut well. "How many" (two, three, a few) is tested
on invented languages only.

## A full alignment beside the kit

`python -m lashon.loop.links` links every word of the text to the source, marked sure, likely or guess, or openly marked as the
language's own grammar or as not known. It can also be kept as the kit and the exceptions (`python -m lashon.loop.compact`): what
the kit's own reading gives is not written down, only what differs from it. Both are run on their own, not by the one command.

## Tone

Where a spelling writes tone with marks on the vowels, the marks are first written as separate Unicode marks after their vowel,
then cut like any other part. The text decides which marks are grammar: a mark that comes and goes on the same letters and goes
with something in the source (future, a command, a person) is a part; a mark the writer leaves out counts as unknown, not as "no
tone"; any other mark stays part of its letter. Tone that is not written at all cannot be cut; forms that differ only by it are
marked open.

## What it was tried on

Four well-known languages, used as tests because their grammar can be checked: Swahili, Ganda, Hindi and Arabic, with the same
program. Hindi and Arabic were learned from nothing. Swahili and Ganda, which are related, were also given a start from each
other: how often each kind of step is taken, no words. The only other setting was for the script (Arabic read without its vowel
points). It finds, for example, the noun classes of Swahili and Ganda with their words for "of", masculine and feminine in
Hindi, the person marks on verbs, and the word order of each language (in Hindi the verb comes last; in Arabic the object and
the owner follow). These are development results: checked by the measures above and by our own reading, not yet by outside
reviewers. On little-known languages it finds clearly less; the small words (and, in, is, that) stay mostly unexplained.
