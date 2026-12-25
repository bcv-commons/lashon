; THE STEPS: what the learner may try, the same for every language. A step is a kit rule with holes.
;   (holes (?X KIND)...)   KIND: (ending LO HI) | (beginning LO HI) | form | (value FIELD [(not V...)])
;   (evidence ATOM...)     counted on the text, the aligner's links and the source tree, with the engine's own relations
;   (against ATOM...)      what speaks against it (without it: the same evidence with another value)
;   (propose LINE)         the kit line written when the judge (settings.json, "judge") lets it pass
;   (judge NAME) (prefer shorter)
;   (stage N)              steps of stage N see the rows and links that the lines of the stages before them give (without it: stage 1)
;   (recheck ATOM...)      counted only for a line that passed, with its holes filled: what else speaks against it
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
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (in 10 11 12 30 40)) (14 ?v)) (ends ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 1) (end ?P) (values (14 ?v)))))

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
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 (in 10 11 12 30 40)) (14 ?v)) (ends ?a ?P ?s) (written ?s often))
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

; an ending of NOUNS that goes with one case, placed only on words known as nouns
(step case-ending-on-noun (judge piece-skew) (stage 2) (prefer shorter)
  (holes (?P (ending 1 5)) (?v (value 14 (not 1))))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 10) (14 ?v)) (ends ?a ?P ?s))
  (stem ?s written)
  (propose (piece (block 2) (end ?P) (class 10) (values (14 ?v)))))

; an ending of verbs of one person and number, on stems that are also written with one other ending
(step person-ending-paired (judge piece) (prefer shorter)
  (holes (?P (ending 1 5)) (?Q (ending 1 5)) (?p (value 11)) (?n (value 12)))
  (evidence (tie ?a ?g) (sure ?a ?g evidence) (src ?g (8 20) (17 (in 1 2 3 4)) (11 ?p) (12 ?n)) (ends ?a ?P ?s) (also ?s ?Q) (differs ?P ?Q))
  (stem ?s written)
  (propose (rule (block 1) (if (ends ?a ?P ?s) (also ?s ?Q)) (then (row ?a (8 12) (11 ?p) (12 ?n) (40 3) (63 1) (97 1) (at piece))))))
