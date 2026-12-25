# Three languages, three roles

lashon keeps what it knows apart from the programs that use it.

| | role | what is written in it |
|---|---|---|
| **Lisp notation** | the knowledge | the kit of each language (what was found) and the steps (what may be tried) |
| **Python** | the fixed programs | a reader, a solver and a judge, the same for every language |
| **Rust** | speed only | a fixed program moved over when it has become the slow part |

## What this means

**Knowledge about a language, and about how to find it, is not in the code.**

- What was found about a language stands in its **kit**: rules written in Lisp notation over a tree of numbers.
- What may be tried stands in the **steps**: a step is a kit rule with holes in it, the evidence that is counted for it, and the
  kit line it proposes.
- How sure something has to be stands in **one settings file**: one judge, the same for every language and every step.

This is not Python code translated into Lisp programs. The steps are declarations that say *what may be tried*; one small fixed
program reads them. By design there is no Lisp code that could loop, or give another result on another run: that is a decision, kept so that
every kit has one meaning and every run can be repeated. When code moves from Python to
Rust, the same logic moves, for speed. Here it is the knowledge that moves, out of the code, and the code that remains shrinks
to a reader, a solver and a judge.

**New ground is covered by adding declarations (steps or kit lines), not by adding code.** A change to a program is a change to
the reader, the solver or the judge, and so a change for all languages at once.

## Why

- **One meaning.** A kit read by the same program always gives the same tree, byte for byte.
- **Readable.** A rule is one line, under one line of plain English that says what it means. Letters of the language stand in
  one table only; everything else is numbers that mean the same thing in every language.
- **Comparable.** Two languages differ by their kits, not by programs written for each.
- **Honest.** A step cannot quietly be tuned to one language: its numbers are in the one settings file.

## What a line looks like

A kit line (an ending found in a Turkish text; form 1 stands for the letters, kept in the kit's table of forms; 14 is the field
"case", 2 its value "genitive"):

```lisp
; ending 'in' on a stem that is itself a written word: case = genitive (1791 uses, holds 99%)
(piece P1 (block 1) (end 1) (env (written ?s 3)) (values (14 2)) (weight 993) (sure 1) (origin 1))
```

A step (what the learner may try, for any language):

```lisp
; an ending whose words go to source words of one case
(step case-ending (judge piece) (prefer shorter)
  (holes (?P (ending 1 4)) (?v (value 14 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (in 10 11 12 30 40)) (14 ?v)) (ends ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (values (14 ?v)))))
```

The learner fills the holes `?P` (an ending of one to four letters) and `?v` (a case) from the text, counts the words that end so
and are linked to a source word of that case, and writes the kit line only if the judge lets it pass.
