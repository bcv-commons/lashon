; THE STEPS: what the learner may try, the same for every language. A step is a kit rule with holes.
;   (holes (?X KIND)...)   KIND: (ending LO HI) | (beginning LO HI) | form | (value FIELD [(not V...)])
;   (evidence ATOM...)     counted on the text, the aligner's links and the source tree, with the engine's own relations
;   (against ATOM...)      what speaks against it (without it: the same evidence with another value)
;   (propose LINE)         the kit line written when the judge (settings.json, "judge") lets it pass
;   (judge NAME) (prefer shorter)
;   (stage N)              steps of stage N see the rows and links that the lines of the stages before them give (without it: stage 1)
;   (recheck ATOM...)      counted only for a line that passed, with its holes filled: what else speaks against it
;   (feature NAME)         the step's lines are written only when the feature of that name holds: (feature NAME (needs (STEP N) ...)), each step N lines; ((STEP STEP ...) N) = those steps together; (... N (F V V ...)) = only their lines that say field F = one of V; (... N (seen M)) = only their lines that rest on M uses or more
;   (count ?X ...)         what is counted (without it: the pairs ?a ?g); (count verse) = the verses of ?a
;   (sure ?a ?g evidence)  a link sure enough to learn from (settings.json, "evidence_link_sureness")
;   (written ?s often)     the letters ?s are themselves a written word, often enough (settings.json, "written_often")
;   (also ?s F)            the letters ?s are also written with the ending F (a kit's form; as a hole: every other ending the stem is written with)
;   (class N) in a piece   the piece counts only on a word that a line before gave this class
;   (dropped ?a ?g)        the aligner linked ?a to ?g and dropped the link (sureness 0)
;   (not A B ...)          no way to hold A, B ... together;   (or A B) one body per alternative

; an ending whose words go to source words of one case
(step case-ending (judge piece) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 14 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (in 10 11 12 30 40)) (14 ?v)) (ends ?a ?P ?s) (not (verse ?a ?p) (src ?p (8 50)) (hangs ?p ?g)))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (values (14 ?v)))))

; an ending that says what the source says with a preposition ('in', 'from', 'to'): its nouns have that preposition hanging on them
(step place-ending (judge piece) (prefer shorter)
  (holes (?P (ending 1 5)) (?d (value 6)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (in 10 11 12 30 40))) (ends ?a ?P ?s) (verse ?a ?p) (src ?p (8 50) (6 ?d)) (hangs ?p ?g) (free ?p))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (values (6 ?d) (8 50) (40 3)))))

; an ending whose words go to plural nouns
(step plural-ending (judge piece) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 12 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 10) (12 ?v)) (ends ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (values (12 ?v) (40 3) (8 92)))))

; an ending whose words go to verbs of one person and number
(step person-ending (judge piece) (prefer shorter)
  (holes (?P (ending 1 5)) (?p (value 11)) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 (in 1 2 3 4)) (11 ?p) (12 ?n)) (ends ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (values (11 ?p) (12 ?n) (40 3) (63 1) (8 12)))))

; a beginning whose words go to verbs of one person and number
(step person-beginning (judge piece) (prefer shorter)
  (holes (?P (beginning 1 5)) (?p (value 11)) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 (in 1 2 3 4)) (11 ?p) (12 ?n)) (starts ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 1) (start ?P) (values (11 ?p) (12 ?n) (40 1) (63 1) (8 12)))))

; an ending whose words go to indicative verbs of one tense
(step tense-ending (judge piece) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 15)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 1) (15 ?v)) (ends ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (values (15 ?v) (40 3) (8 92)))))

; an ending whose words go to verbs of one mood other than the indicative
(step mood-ending (judge piece) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 17 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 ?v)) (ends ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (values (17 ?v) (40 3) (8 92)))))

; a form whose links go to source words of one class
(step form-class (judge form)
  (holes (?F form) (?c (value 8)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 ?c)) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (8 ?c) (97 1) (at whole))))))

; a form that goes to one dictionary word: link it where that word stands free in the verse
(step form-link (judge link)
  (holes (?F form) (?d (value 6)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (6 ?d)) (form ?a ?F))
  (recheck (form ?a ?F) (verse ?a ?g) (src ?g (6 ?d)) (not (tie ?a ?g)))
  (propose (rule (block 0) (if (form ?a ?F) (once ?a) (not (tie ?a ?x)) (verse ?a ?g) (src ?g (6 ?d) (8 ?c)) (free ?g) (alone ?g))
                 (then (row ?a (8 ?c) (97 1) (60 ?g) (at whole))))))

; words beginning alike that go to one dictionary word: the same, place in the word not known
(step stem-link (judge stem-link)
  (holes (?F (beginning 5 5)) (?d (value 6)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (6 ?d)) (starts ?a ?F ?s))
  (recheck (starts ?a ?F ?s) (verse ?a ?g) (src ?g (6 ?d)) (not (tie ?a ?g)))
  (propose (rule (block 0) (if (starts ?a ?F ?s) (once ?a) (not (tie ?a ?x)) (verse ?a ?g) (src ?g (6 ?d) (8 ?c)) (free ?g) (alone ?g))
                 (then (row ?a (8 ?c) (97 4) (60 ?g))))))

; a form that stands without a source word
(step no-source-form (judge open-form)
  (holes (?F form))
  (evidence (word ?a) (form ?a ?F) (not (tie ?a ?x)))
  (against (tie ?a ?x) (form ?a ?F))
  (propose (rule (block 3) (if (form ?a ?F) (not (tie ?a ?x))) (then (row ?a (516 1) (97 1) (at whole))))))

; a form whose links go to one dictionary word: the word is that word, with its class
(step form-word (judge form)
  (holes (?F form) (?d (value 6)) (?c (value 8)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (6 ?d) (8 ?c)) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (6 ?d) (8 ?c) (97 1) (at whole))))))

; a form whose links go to verbs of one person and number: it carries them, place in the word not known
(step form-person (judge form)
  (holes (?F form) (?p (value 11)) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 (in 1 2 3 4)) (11 ?p) (12 ?n)) (form ?a ?F))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (not 20))) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (11 ?p) (12 ?n) (63 1) (8 12) (97 4))))))

; a form whose links go to indicative verbs of one tense
(step form-tense (judge form)
  (holes (?F form) (?v (value 15)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 1) (15 ?v)) (form ?a ?F))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (not 20))) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (15 ?v) (8 92) (97 4))))))

; a form whose links go to verbs of one mood other than the indicative
(step form-mood (judge form)
  (holes (?F form) (?v (value 17 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 ?v)) (form ?a ?F))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (not 20))) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (17 ?v) (8 92) (97 4))))))

; a form whose links go to nouns of one case other than the nominative
(step form-case (judge form)
  (holes (?F form) (?v (value 14 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (in 10 11 12 30)) (14 ?v)) (form ?a ?F))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (not 10 11 12 30))) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (14 ?v) (97 4))))))

; a form whose links go to plural nouns
(step form-plural (judge form)
  (holes (?F form) (?v (value 12 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 10) (12 ?v)) (form ?a ?F))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (not 10))) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (12 ?v) (8 92) (97 4))))))

; a form whose links go to pronouns of one person and number: the word is that pronoun
(step form-pronoun (judge form)
  (holes (?F form) (?p (value 11)) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 12) (11 ?p) (12 ?n)) (form ?a ?F))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (not 12))) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (11 ?p) (12 ?n) (8 12) (97 1) (at whole))))))

; an ending whose words go to source words of one case, counted only on stems that are themselves written words
(step case-ending-on-word (judge piece-skew) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 14 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (in 10 11 12 30 40)) (14 ?v)) (ends ?a ?P ?s) (written ?s often) (not (verse ?a ?p) (src ?p (8 50)) (hangs ?p ?g)))
  (recheck (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (in 10 11 12 30 40))) (ends ?a ?P ?s) (written ?s often) (verse ?a ?p) (src ?p (8 50)) (hangs ?p ?g) (free ?p))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (env (written ?s often)) (values (14 ?v)))))

; an ending whose words go to plural nouns, counted only on stems that are themselves written words
(step plural-ending-on-word (judge piece-skew) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 12 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 10) (12 ?v)) (ends ?a ?P ?s) (written ?s often))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (env (written ?s often)) (values (12 ?v) (40 3) (8 92)))))

; an ending whose words go to verbs of one person and number, counted only on stems that are themselves written words
(step person-ending-on-word (judge piece-skew) (prefer shorter)
  (holes (?P (ending 1 5)) (?p (value 11)) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 (in 1 2 3 4)) (11 ?p) (12 ?n)) (ends ?a ?P ?s) (written ?s often))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (env (written ?s often)) (values (11 ?p) (12 ?n) (40 3) (63 1) (8 12)))))

; an ending whose words go to indicative verbs of one tense, counted only on stems that are themselves written words
(step tense-ending-on-word (judge piece-skew) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 15)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 1) (15 ?v)) (ends ?a ?P ?s) (written ?s often))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (env (written ?s often)) (values (15 ?v) (40 3) (8 92)))))

; an ending whose words go to verbs of one mood other than the indicative, counted only on stems that are themselves written words
(step mood-ending-on-word (judge piece-skew) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 17 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 ?v)) (ends ?a ?P ?s) (written ?s often))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (env (written ?s often)) (values (17 ?v) (40 3) (8 92)))))

; a form that goes to one dictionary word: where the aligner linked a use of it to that word and dropped the link, and the source word is still free, the link is raised
(step form-raise (judge raise)
  (holes (?F form) (?d (value 6)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (6 ?d)) (form ?a ?F))
  (propose (rule (block 0) (if (form ?a ?F) (dropped ?a ?g) (free ?g) (src ?g (6 ?d) (8 ?c))) (then (row ?a (8 ?c) (97 1) (60 ?g) (at whole))))))

; the same for every word that begins so, place in the word not known
(step stem-raise (judge raise)
  (holes (?F (beginning 5 5)) (?d (value 6)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (6 ?d)) (starts ?a ?F ?s))
  (propose (rule (block 0) (if (starts ?a ?F ?s) (dropped ?a ?g) (free ?g) (src ?g (6 ?d) (8 ?c))) (then (row ?a (8 ?c) (97 4) (60 ?g))))))

; a form whose links go mostly, not nearly always, to source words of one class: that class, with the weight it has
(step form-class-likely (judge form-skew)
  (holes (?F form) (?c (value 8)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 ?c)) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (8 ?c) (97 1) (at whole))))))

; a form whose links go to pronouns that have no person of their own (third person in the source): a third-person pronoun
(step form-pronoun-third (judge form)
  (holes (?F form) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 12) (11 none) (70 (in 1 2)) (12 ?n)) (form ?a ?F))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (not 12))) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (11 3) (12 ?n) (8 12) (97 1) (at whole))))))

; an ending whose linked words go to source words of one class: an unlinked word that is a written word plus that ending is of that class
(step class-ending (judge piece) (prefer shorter)
  (holes (?P (ending 2 5)) (?c (value 8)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 ?c)) (ends ?a ?P ?s) (written ?s often))
  (stem ?s written)
  (propose (rule (block 1) (if (ends ?a ?P ?s) (written ?s often) (not (tie ?a ?x))) (then (row ?a (8 ?c) (97 1) (at whole))))))

; an ending of VERBS that goes with one person and number, placed only on words known as verbs (by a link or by a line before)
(step person-ending-on-verb (judge piece-skew) (stage 2) (prefer shorter)
  (holes (?P (ending 1 5)) (?p (value 11)) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 (in 1 2 3 4)) (11 ?p) (12 ?n)) (ends ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 2) (end ?P) (class 20) (values (11 ?p) (12 ?n) (40 3) (63 1) (8 12)))))

; the same for an ending that says what the source says with a preposition, by its skew: 'from' stands for several source words
(step place-ending-on-noun (judge piece-skew) (stage 2) (prefer shorter)
  (holes (?P (ending 1 5)) (?d (value 6)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 10)) (ends ?a ?P ?s) (verse ?a ?p) (src ?p (8 50) (6 ?d)) (hangs ?p ?g) (free ?p))
  (stem ?s written)
  (propose (piece (block 2) (end ?P) (class 10) (values (6 ?d) (8 50) (40 3)))))

; an ending of NOUNS that goes with one case, placed only on words known as nouns
(step case-ending-on-noun (judge piece-skew) (stage 2) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 14 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 10) (14 ?v)) (ends ?a ?P ?s) (not (verse ?a ?p) (src ?p (8 50)) (hangs ?p ?g)))
  (recheck (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 10)) (ends ?a ?P ?s) (verse ?a ?p) (src ?p (8 50)) (hangs ?p ?g) (free ?p))
  (stem ?s written)
  (propose (piece (block 2) (end ?P) (class 10) (values (14 ?v)))))

; an ending of verbs of one person and number, on stems that are also written with one other ending
(step person-ending-paired (judge piece) (prefer shorter)
  (holes (?P (ending 1 5)) (?Q (ending 1 5)) (?p (value 11)) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 (in 1 2 3 4)) (11 ?p) (12 ?n)) (ends ?a ?P ?s) (also ?s ?Q) (differs ?P ?Q))
  (stem ?s written)
  (propose (rule (block 1) (if (ends ?a ?P ?s) (also ?s ?Q)) (then (row ?a (8 12) (11 ?p) (12 ?n) (40 3) (63 1) (97 1) (at piece))))))

; an ending found from the text alone: many written words are also written with it (counted in stems, no source word asked)
(step piece-ending (judge paradigm)
  (holes (?P (ending 2 5)))
  (count ?s)
  (evidence (word ?a) (ends ?a ?P ?s) (written ?s 1))
  (against (word ?a) (ends ?a ?P ?s) (not (written ?s 1)))
  (propose (piece (block 1) (end ?P) (env (written ?s 1)) (values (8 92) (40 3)))))

; where the cutter cuts when no other line speaks: an ending the text writes on many stems that are words themselves is cut wherever
; what is left is a written word (one letter and more; counted in stems; the line's weight is the share of the rests that are written)
(step cut-ending (judge cut-stems)
  (holes (?P (ending 1 5)))
  (count ?s)
  (evidence (word ?a) (ends ?a ?P ?s) (written ?s 1))
  (against (word ?a) (ends ?a ?P ?s) (not (written ?s 1)))
  (propose (piece (block 1) (end ?P) (env (written ?s 1)) (values (8 92) (40 3)))))

; a beginning found from the text alone: many written words are also written with it before them
(step piece-beginning (judge paradigm)
  (holes (?P (beginning 2 5)))
  (count ?s)
  (evidence (word ?a) (starts ?a ?P ?s) (written ?s 1))
  (against (word ?a) (starts ?a ?P ?s) (not (written ?s 1)))
  (propose (piece (block 1) (start ?P) (env (written ?s 1)) (values (8 92) (40 2)))))

; a beginning that stands before the roots of many translation families: the forms tied to one dictionary word of the source share a
; root, and what stands before it is a piece before the stem (cut only where what follows begins with such a root)
(step beginning-before-root (judge roots)
  (holes (?P (beginning 1 6)))
  (count ?R)
  (evidence (root ?a ?P ?R))
  (propose (rule (block 1) (if (starts ?a ?P ?s) (root-start ?s)) (then (row ?a (8 92) (40 2) (at piece))))))

; ---- catalog: features of the language, asked before their lines are written ----

; switch reference: the language marks on a verb whether the next verb has the same subject, with two endings for 'the same' AND one for 'another' that rests on many uses (one line on few uses may be chance)
(feature switch-reference (needs (same-subject-ending 2) (other-subject-ending 1 (seen 60))))

; an ending of verbs after which the next verb (within eight words) has the same subject; written whatever the feature's answer: a same-subject verb form exists without switch reference too
(step same-subject-ending (judge contrast) (feature switch-reference) (prefer shorter)
  (holes (?P (ending 2 5)))
  (count ?a)
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (525 ?r) (523 none)) (ends ?a ?P ?s) (within ?a ?b 8) (tie ?b ?h) (sure ?b ?h evidence) (differs ?g ?h) (src ?h (8 20) (525 ?r) (523 none)) (not (src ?h (115 (in 5 6)))))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (525 ?r) (523 none)) (ends ?a ?P ?s) (within ?a ?b 8) (tie ?b ?h) (sure ?b ?h evidence) (src ?h (8 20) (525 ?q) (523 none)) (not (src ?h (115 (in 5 6)))) (differs ?q ?r))
  (propose (piece (block 1) (end ?P) (values (8 92) (68 1) (40 3)))))

; (both steps count a pair of verbs only outside quotations, the second not in a speech or complement clause: after 'he said' the subject changes, after 'want' it stays, in any language)
; an ending of verbs after which the next verb (within eight words) has another subject, on stems that are also written with a same-subject ending
(step other-subject-ending (judge contrast-piece) (feature switch-reference) (stage 2) (prefer shorter)
  (holes (?P (ending 2 5)))
  (count ?a)
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (525 ?r) (523 none)) (ends ?a ?P ?s) (also ?s ?Q) (known-ending ?Q (68 1)) (within ?a ?b 8) (tie ?b ?h) (sure ?b ?h evidence) (src ?h (8 20) (525 ?q) (523 none)) (not (src ?h (115 (in 5 6)))) (differs ?q ?r))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (525 ?r) (523 none)) (ends ?a ?P ?s) (also ?s ?Q) (known-ending ?Q (68 1)) (within ?a ?b 8) (tie ?b ?h) (sure ?b ?h evidence) (differs ?g ?h) (src ?h (8 20) (525 ?r) (523 none)) (not (src ?h (115 (in 5 6)))))
  (propose (piece (block 1) (end ?P) (values (8 92) (68 2) (40 3)))))

; ---- features answered from what the steps above found (no step waits for them) ----
; a language that marks person has endings for the first or the second person: two such lines (a third-person 'ending' alone is often just a verb form)
(feature person-suffix-on-verb (needs ((person-ending person-ending-paired person-ending-on-verb person-ending-on-word) 2 (11 1 2))))
(feature person-prefix-on-verb (needs (person-beginning 1)))
(feature plural-on-nouns (needs ((plural-ending plural-ending-on-word) 2)))
(feature case-on-nouns (needs ((case-ending case-ending-on-word case-ending-on-noun) 2)))

; two words for 'we': a form whose links go to a 'we' that includes the one spoken to, or to one that does not
(feature clusivity (needs (we-form 1 (109 1)) (we-form 1 (109 2))))
(step we-form (judge form-contrast) (feature clusivity)
  (holes (?F form) (?v (value 109)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (109 ?v)) (form ?a ?F))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (109 ?v) (97 1) (at whole))))))

; a person ending that need not stand on the verb: an ending whose verses have a first- or second-person verb of one person and number (counted in verses)
(step person-ending-anywhere (judge piece-skew) (prefer shorter)
  (holes (?P (ending 2 5)) (?p (value 11 (not 3))) (?n (value 12)))
  (count verse)
  (evidence (word ?a) (ends ?a ?P ?s) (verse ?a ?g) (src ?g (8 20) (17 (in 1 2 3 4)) (11 ?p) (12 ?n)))
  (propose (piece (block 1) (end ?P) (values (8 12) (11 ?p) (12 ?n) (40 3) (63 1)))))
(feature person-ending-off-the-verb (needs (person-ending-anywhere 2)))

; negation on the verb: an ending whose words go to the verbs of negative clauses
(step negative-ending (judge piece-skew) (prefer shorter)
  (holes (?P (ending 2 4)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (113 2)) (ends ?a ?P ?s))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (113 1)) (ends ?a ?P ?s))
  (propose (piece (block 1) (end ?P) (values (8 92) (113 2) (40 3)))))
; negation by a word of its own: a form that stands up to three words before the verbs of negative clauses
(step negative-word (judge contrast)
  (holes (?F form))
  (count ?b)
  (evidence (form ?a ?F) (within ?a ?b 3) (tie ?b ?g) (sure ?b ?g evidence) (src ?g (8 20) (113 2)))
  (against (form ?a ?F) (within ?a ?b 3) (tie ?b ?g) (sure ?b ?g evidence) (src ?g (8 20) (113 1)))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (113 2) (97 1) (at whole))))))
(feature negation-on-the-verb (needs ((negative-ending negative-beginning negative-inside) 1)))
(feature negation-by-a-word (needs (negative-word 1)))

; negation on the verb: a beginning whose words go to the verbs of negative clauses, and what is left is itself a written word (else the stem of 'be able' passes: 'cannot' is frequent)
(step negative-beginning (judge piece-skew) (prefer shorter)
  (holes (?P (beginning 2 4)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (113 2)) (starts ?a ?P ?s))
  (against (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (113 1)) (starts ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 1) (start ?P) (values (8 92) (113 2) (40 2)))))

; the force of a clause said on a word: an ending whose words go to the verbs of questions (or of commands, prohibitions, exhortations) far more often than words in general
(step force-ending (judge rare-piece) (prefer shorter)
  (holes (?P (ending 2 4)) (?v (value 114 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (114 ?v)) (ends ?a ?P ?s))
  (propose (piece (block 1) (end ?P) (values (8 92) (114 ?v) (40 3)))))
; the force of a clause said by a word of its own: a form that stands up to three words before or after such verbs; a use where the form is itself tied to a question pronoun of the source ('who', 'what') is not counted: a question WORD is not a question marker
(step force-word (judge rare-value)
  (holes (?F form) (?v (value 114 (not 1))))
  (count ?b)
  (evidence (form ?a ?F) (not (tie ?a ?x) (src ?x (70 4))) (or (within ?a ?b 3) (within ?b ?a 3)) (tie ?b ?g) (sure ?b ?g evidence) (src ?g (8 20) (114 ?v)))
  (propose (rule (block 1) (if (form ?a ?F)) (then (row ?a (114 ?v) (97 1) (at whole))))))
; a marker for questions (an ending or a word of its own); a marker for commands on the word itself
(feature question-marker (needs ((force-ending force-word) 1 (114 2))))
(feature command-ending (needs (force-ending 1 (114 3 4))))

; negation inside the word: letters after a stem that is itself written, in words that go to the verbs of negative clauses far more often than words in general
(step negative-inside (judge rare-inner-piece)
  (holes (?P (inside 2 3)) (?v (value 113 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (113 ?v)) (inside ?a ?P ?s) (written ?s 1))
  (propose (rule (block 1) (if (word ?a) (inside ?a ?P ?s) (written ?s 1)) (then (row ?a (113 ?v) (97 1) (at whole))))))

; (each line is placed only on words the kit knows as nouns, or as verbs: the count sees only tied pieces, so a short ending like -n would else be written on every word that ends so)
; ---- by the part view: the last piece of a word, tied by the aligner on parts to an ENDING of a source word (learn ... --parts=FILE; without it no line) ----
; an ending that the part view ties to a source word of its own: 'in' said by an ending, 'your' by another, 'if', 'not', 'is'
; (the tie is new knowledge: no whole-word tie can give it, the word's own tie goes to another source word; counted against it: words of that
; ending in a verse where such a source word is free and the part view does not tie the ending to it; the ending must stand on several
; different words: a frequent word cut wrongly is no ending)
(step ending-renders-word (judge piece-word) (stage 2)
  (holes (?P (ending 1 8)) (?d (value 6)))
  (evidence (part ?a ?P ?g word) (src ?g (6 ?d)))
  (recheck (ends ?a ?P ?s) (verse ?a ?g) (src ?g (6 ?d)) (free ?g) (not (part ?a ?P ?g word)))
  (propose (rule (block 2) (if (ends ?a ?P ?s) (verse ?a ?g) (src ?g (6 ?d) (8 ?c)) (free ?g) (alone ?g))
                 (then (row ?a (8 ?c) (40 3) (60 ?g) (at piece))))))
; the same for a piece INSIDE the word (after a stem that is itself written, before the last piece) and for a piece BEFORE the stem: 'not'
; said inside the verb, 'my' before the case ending. Only closed-class source words: inside the word a wrong cut of a stem is common, and it
; is tied to the noun or verb the stem renders
(step inner-piece-renders-word (judge piece-word) (stage 2)
  (holes (?P (inside 1 6)) (?d (value 6)))
  (evidence (inner-part ?a ?P ?g closed) (src ?g (6 ?d)))
  (recheck (word ?a) (inside ?a ?P ?s) (written ?s 1) (verse ?a ?g) (src ?g (6 ?d)) (free ?g) (not (inner-part ?a ?P ?g closed)))
  (propose (rule (block 2) (if (word ?a) (inside ?a ?P ?s) (written ?s 1) (verse ?a ?g) (src ?g (6 ?d) (8 ?c)) (free ?g) (alone ?g))
                 (then (row ?a (8 ?c) (40 4) (60 ?g) (at piece))))))
(step beginning-renders-word (judge piece-word) (stage 2)
  (holes (?P (beginning 1 6)) (?d (value 6)))
  (evidence (front-part ?a ?P ?g closed) (src ?g (6 ?d)))
  (recheck (starts ?a ?P ?s) (verse ?a ?g) (src ?g (6 ?d)) (free ?g) (not (front-part ?a ?P ?g closed)))
  (propose (rule (block 2) (if (starts ?a ?P ?s) (verse ?a ?g) (src ?g (6 ?d) (8 ?c)) (free ?g) (alone ?g))
                 (then (row ?a (8 ?c) (40 2) (60 ?g) (at piece))))))
; WHERE TO CUT, judged by the aligner on parts. An ending it ties to a mark of the source (a person, a plural) or to a closed-class word of
; its own is a real piece of the word, whatever it says (written as a cut only where what is left is itself a written word)
(step ending-is-a-piece (judge cut) (stage 2)
  (holes (?P (ending 1 8)))
  (evidence (or (part ?a ?P ?g mark) (part ?a ?P ?g closed)))
  (against (part ?a ?P ?g open))
  (propose (rule (block 2) (if (ends ?a ?P ?s) (written ?s 1)) (then (row ?a (8 92) (40 3) (at piece))))))
; an ending it ties to nouns, verbs or describing words of the source, and that stands on a few words only: part of the stem, not to be cut
(step ending-is-stem (judge cut-stem) (stage 2)
  (holes (?P (ending 1 8)))
  (evidence (part ?a ?P ?g open))
  (against (or (part ?a ?P ?g mark) (part ?a ?P ?g closed)))
  (propose (piece (block 2) (end ?P) (values (8 92) (40 1)))))

; a stem (what the part view leaves before the pieces) tied by the aligner on parts to the stem of one dictionary word: words that begin so render it
; (the tie is new knowledge: it needs no sure tie of the whole word; counted against it: such words in a verse with that dictionary word and no tie to it)
(step stem-link-by-part (judge stem-link-part)
  (holes (?F (beginning 2 12)) (?d (value 6)))
  (evidence (stem-part ?a ?F ?g) (src ?g (6 ?d)))
  (recheck (starts ?a ?F ?s) (verse ?a ?g) (src ?g (6 ?d)) (not (tie ?a ?g)) (not (stem-part ?a ?F ?g)))
  (propose (rule (block 0) (if (starts ?a ?F ?s) (once ?a) (not (tie ?a ?x)) (verse ?a ?g) (src ?g (6 ?d) (8 ?c)) (free ?g) (alone ?g))
                 (then (row ?a (8 ?c) (97 4) (60 ?g))))))
