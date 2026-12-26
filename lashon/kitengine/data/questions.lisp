; The catalog of the next phase: what is asked of a frozen database, and what each answer fills in the language's own tree.
; One entry = one question. (asks database) reads the parts and rows of the language only; (asks source FIELD) reads what the
; surely tied source words say; (asks context-fabric "QUERY") runs a query on the source texts and reads the words and parts
; of the language that stand where the answers are. Numbers are bars; the judge says how the entry is scored.

; In which order do the pieces after the stem stand? A slot number for every piece.
(entry order-after (asks database) (looks after) (min 10) (ratio 90) (writes slot) (judge held-admitted))
; In which order do the pieces before the stem stand?
(entry order-before (asks database) (looks before) (min 10) (ratio 90) (writes slot) (judge held-admitted))
; A piece written alike in two places of the word is two pieces: split it when it is the outermost piece, if more words are then admitted.
(entry split-outermost (asks database) (looks after before) (candidates 12) (min 50) (gain 20) (writes piece-in-place))
; Which word forms are free words (mostly without a sure tie of their own)? One standing directly before or after a tied word is then asked
; the questions below as if it were a piece of that neighbour (sides word-before and word-after).
(entry free-words (asks database) (min 80) (share 70) (writes free-word))
; (unmarked V): the value a word has when nothing marks it (the subject's case, the plain finite verb, the third person). Any frequent piece goes
; with it by chance, so an answer that names it needs a higher share and is never more than a likely answer.
; Does a piece go with one case of the source words? Then the pieces of its slot that do so form the language's case.
(entry case (asks source 14) (unmarked 1) (looks after before word-before word-after) (min 150) (share 40) (lift 20) (writes (category 14)))
; The same for person.
(entry person (asks source 11) (unmarked 3) (looks after before word-before word-after) (min 150) (share 40) (lift 20) (writes (category 11)))
; The same for number.
(entry number (asks source 12) (looks after before word-before word-after) (min 150) (share 40) (lift 20) (writes (category 12)))
; The same for tense.
(entry tense (asks source 15) (looks after before word-before word-after) (min 150) (share 40) (lift 20) (writes (category 15)))
; The same for mood.
(entry mood (asks source 17) (unmarked 1) (looks after before word-before word-after) (min 150) (share 40) (lift 20) (writes (category 17)))
; Does a piece render a source word of its own class (a conjunction, a preposition, an adverb, a pronoun)?
(entry renders-class (asks source 8) (looks after before word-before word-after) (min 150) (share 40) (lift 20) (only 12 31 50 51 52) (writes (renders 8)))
; Which words of the language form a phrase or a clause? The words surely tied to the words under one group of the source, when they
; stand together in the language (no word between them that is tied outside the group). The span runs from the first to the last of them.
(entry groups (asks source-groups 200 110 150 120) (min-words 2) (tie-sure 2) (writes group) (judge together-against-chance))
; Is a word a word of names (noun, name, pronoun, describing word) or of verbs? A piece in its place says so when the surely tied words that
; carry it are tied to such source words; a word gets what its pieces say (sureness 2), else what the words of its stem have (sureness 1).
(entry word-class (asks host-class 8) (names 10 11 12 30) (verbs 20) (min 30) (share 75) (stem-min 3) (stem-share 90) (stem-check 75) (writes (word 546)) (judge held-source-class))

; --- questions asked of the source texts through Context Fabric (clause level). The answer of a query is a set of source words; a piece of
; --- the language answers when the words that carry it are tied to those words far more often than words are in general.
; Does the verb of a negative clause carry a piece of its own?
(entry negative-verb (asks context-fabric "clause cx_polarity=negative" "word role=v") (looks after before word-before word-after) (min 60) (share 40) (lift 30) (writes (category 113 2)))
; Does any word of a negative clause carry a piece of its own (a negation that sits on another word than the verb)?
(entry negative-any (asks context-fabric "clause cx_polarity=negative" "word") (looks after before word-before word-after) (min 60) (share 60) (lift 30) (writes (category 113 2)))
; Does the verb of a command carry a piece of its own?
(entry command-verb (asks context-fabric "clause cc_force=imperative" "word role=v") (looks after before word-before word-after) (min 60) (share 40) (lift 30) (writes (category 114 3)))
; Does the verb of a prohibition carry a piece of its own?
(entry prohibition-verb (asks context-fabric "clause cc_force=prohibitive" "word role=v") (looks after before word-before word-after) (min 30) (share 30) (lift 50) (writes (category 114 4)))
; Does a word of a question carry a piece of its own?
(entry question-any (asks context-fabric "clause cc_interrog=1" "word") (looks after before word-before word-after) (min 60) (share 40) (lift 30) (writes (category 114 2)))
; Does the verb of a passive clause carry a piece of its own?
(entry passive-verb (asks context-fabric "clause cc_voice=passive" "word role=v") (looks after before word-before word-after) (min 60) (share 40) (lift 30) (writes (category 16 3)))
; Does the verb of a causative clause carry a piece of its own?
(entry causative-verb (asks context-fabric "clause cc_causative=1" "word role=v") (looks after before word-before word-after) (min 60) (share 40) (lift 30) (writes (category 517 1)))
; Does the verb carry a piece when the next clause has ANOTHER subject (switch reference)?
(entry subject-switch-verb (asks context-fabric "clause cc_subj_switch=switch" "word role=v") (looks after before word-before word-after) (min 100) (share 75) (lift 15) (writes (category 522 2)))
; Does the verb carry a piece when the subject stays the SAME?
(entry subject-same-verb (asks context-fabric "clause cc_subj_switch=same" "word role=v") (looks after before word-before word-after) (min 100) (share 60) (lift 15) (writes (category 522 1)))
; Does the verb of a conditional clause ('if') carry a piece of its own?
(entry conditional-verb (asks context-fabric "clause cx_mood=conditional" "word role=v") (looks after before word-before word-after) (min 30) (share 30) (lift 50) (writes (category 33 4)))
; Switch reference proper: does the verb carry a piece when the NEXT clause has another subject? (the verb of the clause standing before such a clause)
(entry next-subject-other-verb (asks context-fabric "raw" "text name=greek_nt" "  c2:clause cc_subj_switch=switch" "  c1:clause" "    word role=v" "c1 <: c2") (against next-subject-same-verb) (looks after before word-before word-after) (min 60) (share 80) (lift 12) (writes (category 68 2)))
; ... and when the next clause keeps the same subject?
(entry next-subject-same-verb (asks context-fabric "raw" "text name=greek_nt" "  c2:clause cc_subj_switch=same" "  c1:clause" "    word role=v" "c1 <: c2") (against next-subject-other-verb) (looks after before word-before word-after) (min 60) (share 60) (lift 15) (writes (category 68 1)))

; --- questions asked of the source LAYERS (fields that other texts add to the source words: the Hebrew translations, the clause layer)
; Does a piece go with a word that carries its owner in the Hebrew translations ('his house' as one word)? Then it is a piece for the owner.
(entry owner (asks layer 532) (looks after before word-before word-after) (min 60) (share 25) (lift 40) (writes (category 532)))
; Does a piece go with a word that stands before its 'of' in the Hebrew translations (the owned thing of an 'of' pair)?
(entry before-its-of (asks layer 531) (looks after before word-before word-after) (min 60) (share 30) (lift 30) (writes (category 531)))
; Does a piece go with a verb whose Hebrew stem is the causative one?
(entry hebrew-causative (asks layer 530) (looks after before word-before word-after) (only 1) (min 40) (share 25) (lift 40) (writes (category 530)))
; ... or the middle or passive one?
(entry hebrew-passive (asks layer 530) (looks after before word-before word-after) (only 2) (min 40) (share 25) (lift 40) (writes (category 530)))
; Does a piece go with the gender the Hebrew translations give the word?
(entry gender (asks layer 533) (unmarked 1) (looks after before word-before word-after) (min 100) (share 70) (lift 15) (writes (category 533)))
; Does a piece go with the number of the ones spoken to (a 'you' that is one or many)?
(entry spoken-to-number (asks layer 524) (looks after before word-before word-after) (min 60) (share 40) (lift 20) (writes (category 524)))
; Does a piece go with a 'we' that includes or leaves out the ones spoken to?
(entry inclusive-we (asks layer 109) (looks after before word-before word-after) (min 15) (share 30) (lift 50) (writes (category 109)))
; Does a piece go with one relation of the clause to its neighbour (cause, purpose, condition, time ...)?
(entry clause-relation (asks layer 115) (looks after before word-before word-after) (min 60) (share 30) (lift 40) (writes (category 115)))
