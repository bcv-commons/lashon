; The stored questions to the Hebrew and Aramaic tree of the Tanakh (--source=hbo). Its words are parts of words already, and the stem and the form of a verb are fields of their own
; (20, 41), so no query is needed. What is written has the same numbers as the answers of the two Hebrew New Testaments in questions.lisp: 530 stem, 534 form.

(entry person-and-number (asks source 11 12) (of (8 20)) (writes (category 11 12)))
(entry person (asks source 11) (of (8 20)) (writes (category 11)))
(entry owner (asks source 11 12) (of (8 12) (70 1)) (writes (category 11 12)))
(entry number (asks source 12) (of (8 10)) (unmarked 1) (writes (category 12)))

; causative: hiphil, and the Aramaic haphel / aphel, among verbs that also stand without it
(entry causative (asks source 20) (of (8 20) (20 1 5 25 30 31)) (only 5 30 31) (varies 3) (writes (category 530 1)))
; niphal beside the plain stem of the same verb
(entry middle (asks source 20) (of (8 20) (20 1 2)) (only 2) (varies 3) (writes (category 530 2)))

(entry story-form (asks source 41) (of (8 20)) (only 3) (writes (category 534 1)))
(entry open-form (asks source 41) (of (8 20)) (only 2) (writes (category 534 3)))
(entry participle (asks source 41) (of (8 20)) (only 10) (writes (category 534 4)))
(entry infinitive (asks source 41) (of (8 20)) (only 8) (writes (category 534 5)))
(entry order-verb (asks source 41) (of (8 20)) (only 5) (writes (category 17 4)))
(entry wish-verb (asks source 41) (of (8 20)) (only 6 7) (writes (category 534 8)))

; who acts on another (1), only acts (2), is acted on (3): as in questions.lisp; verbs of a passive stem (and niphal) left out
(field 572 (from 84) (of 10 11 12) (verb 76) (not 20 2 4 6 16 17 26 27) (seldom 7) (acts 2) (acted-on 3))
; who is acted on, seen at the verb: me (1), you (2), him / her / it (3), us (4), you all (5), them (6), or a noun (7): does the verb carry a sign for it? Tried on 60 languages with Grambank as the judge: 3 of 3 right from 5 in 100
(field 573 (from 84 3) (of 10 11) (verb-of 76) (not 20 2 4 6 16 17 26 27) (says (1 1 1) (2 2 1) (3 3 1) (4 1 2) (5 2 2) (6 3 2)) (else 7))
(entry object-person (asks source 573) (of (8 20) (573 1 2 3 4 5 6 7)) (unmarked 7) (writes (category 573)))
(entry acted-on (asks source 572) (of (8 10 11 12)) (only 3) (writes (category 572)))
(entry acting-on-another (asks source 572) (of (8 10 11 12) (572 1 2)) (only 1) (right .85) (wide .5 (572 1 2 3)) (writes (category 572)))

; the noun before its 'of'
(entry its-of (asks source 19) (of (8 10)) (only 2) (writes (category 531 1)))

; what Hebrew does not mark, seen through the Septuagint (layer 560 tense, 563 case: septuagint.py). Tried and left out: the ongoing past, the subjunctive, the participle, the passive
(entry septuagint-tense (asks layer 560) (of (8 20)) (writes (category 15)))
(entry septuagint-future (asks layer 560) (of (8 20)) (only 3) (writes (category 15)))
(entry septuagint-case (asks layer 563) (of (8 10)) (unmarked 1) (writes (category 14)))
