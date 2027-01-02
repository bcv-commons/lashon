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
(entry case (asks source 14) (unmarked 1) (looks after before word-before word-after) (min 150) (share 40) (lift 20) (writes (category 14)) (of-pieces (asks source 570) (of (8 10 11 12)) (only 2 3 4)))
; Greek has four cases, many languages more: 'in', 'from', 'to', 'with' are asked by the preposition that hangs on the noun (570); 571: the dative and 'to' as one, as in Turkish
(field 570 (from 14) (of 10 11 12) (hung 50) (says (503 (1722) (3)) (501 (575 1537) (2)) (500 (1519 4314) (4 3)) (504 (3326) (2)) (504 (4862) (3))))
(field 571 (from 14) (of 10 11 12) (hung 50) (says (503 (1722) (3)) (501 (575 1537) (2)) (3 (1519 4314) (4 3)) (504 (3326) (2)) (504 (4862) (3))))
; (of-pieces ...): how the question is asked of the pieces of words (asker.py); the rest of the entry is for the tree (answer.py). The three entries share their cases: a genitive without a preposition stands against 'from', which Greek also says with a genitive.
(entry case-with-word (asks source 570) (of (8 10 11 12)) (only 500 501 503 504) (writes (category 570)))
(entry case-to (asks source 571) (of (8 10 11 12)) (only 3) (writes (category 571)))
; A public list's answer about the language decides between two true ways to say it: many cases (WALS 49A: 8 or more): 'to' is a case of its own; fewer: one with the dative. No answer: both stay.
(choose (by WALS49A 7 8) (quiet 571 3))
(choose (by WALS49A 2 3 4 5 6) (quiet 570 500))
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
(entry owner (asks layer 532) (of (8 10)) (else-none) (looks after before word-before word-after) (min 60) (share 25) (lift 40) (writes (category 532)))
; Does a piece go with a word that stands before its 'of' in the Hebrew translations (the owned thing of an 'of' pair)?
(entry before-its-of (asks layer 531) (of (8 10)) (else-none) (looks after before word-before word-after) (min 60) (share 30) (lift 30) (writes (category 531)))
; Does a piece go with a verb whose Hebrew stem is the causative one?
(entry hebrew-causative (asks layer 530) (looks after before word-before word-after) (only 1) (min 40) (share 25) (lift 40) (writes (category 530)))
; ... or the middle or passive one?
(entry hebrew-passive (asks layer 530) (looks after before word-before word-after) (only 2) (min 40) (share 25) (lift 40) (writes (category 530)))
; Does a piece go with the gender the Hebrew translations give the word?
(entry gender (asks layer 533) (unmarked 1) (looks after before word-before word-after) (min 100) (share 70) (lift 15) (writes (category 533)))
; Does a piece go with the number of the ones spoken to (a 'you' that is one or many)?
(entry spoken-to-number (asks layer 524) (one-word 12) (looks after before word-before word-after) (min 60) (share 40) (lift 20) (writes (category 524)))
; Does a piece go with a 'we' that includes or leaves out the ones spoken to?
(entry inclusive-we (asks layer 109) (one-word 12) (looks after before word-before word-after) (min 15) (share 30) (lift 50) (writes (category 109)))
; Does a piece go with one relation of the clause to its neighbour (cause, purpose, condition, time ...)?
(entry clause-relation (asks layer 115) (looks after before word-before word-after) (min 60) (share 30) (lift 40) (writes (category 115)))

; --- questions asked piece to piece only (asker.py)
; Does the verb say whether the subject of the NEXT verb, in the language's own order, is the same or another (switch reference in a chain of clauses)?
(entry chain-same (asks next-verb 525 same) (writes (category 68 1)))
(entry chain-other (asks next-verb 525 other) (writes (category 68 2)))
; Which piece of a verb says who acts, one or many ('I', 'we', 'they')?
(entry person-and-number (asks source 11 12) (of (8 20)) (writes (category 11 12)))
; Which piece of a verb says the future, among plain statements?
(entry future-verb (asks source 15) (of (8 20) (17 1)) (only 3) (writes (category 15)))
; Which piece of a verb says a command, against plain statements?
(entry order-verb (asks source 17) (of (8 20) (17 1 4)) (only 4) (writes (category 17)))
; Which piece of a verb says that it is denied (a word for 'not' at most three words before it)?
(entry denied-verb (asks near-word 3 3756 3361) (of (8 20)) (writes (category 6 3756)))

; Which piece or small word goes with the role of a noun or pronoun: the subject (2), the object (3), the receiver (5), a circumstance (7)?
(entry role (asks source 84) (of (8 10 11 12) (84 2 3 5 7)) (writes (category 84)))
; Who acts on another, who only acts, who is acted on: read from the role (84) of a noun, name or pronoun and from whether the verb it hangs on (76) has an object too; passive verbs (17=3) are left out,
; and one who acts without an object at a verb that often has one: who says something acts on another in many languages, and the tree has no noun there. 'Only acts' needs a verb with an object in less than 7 of 100 places.
; An ending for the third is an accusative. One for the first is asked among those who act only, and must be right in 85 of 100: so it is an ergative and not the ending of every subject (against all words, two nominatives passed as ergatives).
(field 572 (from 84) (of 10 11 12) (verb 76) (not 17 3) (seldom 7) (acts 2) (acted-on 3))
; who is acted on, seen at the verb: me (1), you (2), him / her / it (3), us (4), you all (5), them (6), or a noun (7): does the verb carry a sign for it? Tried on 60 languages with Grambank as the judge: 3 of 3 right from 5 in 100
(field 573 (from 84 3) (of 10 11) (verb-of 76) (not 17 3) (says (1 1 1) (2 2 1) (3 3 1) (4 1 2) (5 2 2) (6 3 2)) (else 7))
(entry object-person (asks source 573) (of (8 20) (573 1 2 3 4 5 6 7)) (unmarked 7) (writes (category 573)))
(entry acted-on (asks source 572) (of (8 10 11 12)) (only 3) (writes (category 572)))
(entry acting-on-another (asks source 572) (of (8 10 11 12) (572 1 2)) (only 1) (right .85) (wide .5 (572 1 2 3)) (writes (category 572)))
; Does the verb say how its clause hangs on its neighbour (reason, purpose, condition, relative clause ...)?
(entry verb-clause-relation (asks layer 115) (of (8 20)) (writes (category 115)))
; Does the verb say that its clause goes on at the same time as the next one, or stands before it in time?
(entry same-time (asks context-fabric "raw" "text name=greek_nt" "  clause ta_time=simultaneous" "    word role=v") (writes (category 117 4)))
(entry time-before (asks context-fabric "raw" "text name=greek_nt" "  clause ta_time=anterior" "    word role=v") (writes (category 117 5)))
; Which piece goes with a noun that has the article?
(entry article-noun (asks context-fabric "raw" "text name=greek_nt" "  word rs_definite=article") (of (8 10)) (writes (category 553 1)))
; Does the verb say how the event is seen: whole, going on, in progress?
(entry aspect-whole (asks context-fabric "raw" "text name=greek_nt" "  clause ta_aspect=perfective" "    word role=v") (writes (category 118 1)))
(entry aspect-open (asks context-fabric "raw" "text name=greek_nt" "  clause ta_aspect=imperfective" "    word role=v") (writes (category 118 2)))
(entry aspect-going-on (asks context-fabric "raw" "text name=greek_nt" "  clause ta_aspect=progressive" "    word role=v") (writes (category 118 3)))
; Does the verb carry a piece when one acts on oneself?
(entry oneself (asks context-fabric "raw" "text name=greek_nt" "  clause cx_reflexive=reflexive" "    word role=v") (writes (category 555 1)))
; Which piece or small word goes with 'more' and 'most'?
(entry comparison (asks context-fabric "raw" "text name=greek_nt" "  word degree=comparative") (of (8 30 31)) (writes (category 18 1)))
; Does a verb inside quoted speech carry a piece that a verb of the story does not?
(entry in-speech (asks layer 523) (of (8 20)) (else-none) (writes (category 523)))

; this and that, each against the other (five of six are near ones: its bar is higher); a thing named for the first time; a verb whose speech follows.
; Tried in ten languages and left out: a thing named before (weak everywhere), speaking up to God or a parent, for politeness (too few places)
(entry near-one (asks context-fabric "raw" "text name=greek_nt" "  word rs_proximity=near") (against far-one) (right .9) (writes (category 565 1)))
(entry far-one (asks context-fabric "raw" "text name=greek_nt" "  word rs_proximity=remote") (against near-one) (writes (category 565 2)))
(entry new-thing (asks context-fabric "raw" "text name=greek_nt" "  word rs_status=new") (of (8 10)) (writes (category 564 2)))
(entry speech-follows (asks context-fabric "raw" "text name=greek_nt" "  c2:clause cc_line=speech" "  c1:clause cc_line=main|background|setting" "    word role=v" "c1 <: c2") (writes (category 566 1)))

; a question to the language itself: no source tree has a dual, but it knows whom a verb is about. Verbs of exactly two against the other plural verbs. The tree does not know every pair.
(entry pair-verb (asks pair-subject 4 1417 297) (of (8 20) (12 2)) (right .25) (writes (category 12 3)))

; the two Hebrew New Testaments, each asked by itself and each the other's witness: a piece is sure only when both translations point to it.
; causative / simple: only verbs (Strong numbers) that both translations' own text uses in the plain and in the causative stem.
(entry story-form-delitzsch (asks context-fabric "raw" "h:word hna_form=wayyiqtol" "w:word role=v" "w -heb_mod> h") (writes (category 534 1)) (with story-form-salkinson))
(entry story-form-salkinson (asks context-fabric "raw" "h:word hna_form=wayyiqtol" "w:word role=v" "w -heb_scg> h") (writes (category 534 1)) (with story-form-delitzsch))
(entry infinitive-delitzsch (asks context-fabric "raw" "h:word hna_form~infinitive.construct" "w:word role=v" "w -heb_mod> h") (writes (category 534 5)) (with infinitive-salkinson))
(entry infinitive-salkinson (asks context-fabric "raw" "h:word hna_form~infinitive.construct" "w:word role=v" "w -heb_scg> h") (writes (category 534 5)) (with infinitive-delitzsch))
(entry open-form-delitzsch (asks context-fabric "raw" "h:word hna_form=yiqtol" "w:word role=v" "w -heb_mod> h") (writes (category 534 3)) (with open-form-salkinson))
(entry open-form-salkinson (asks context-fabric "raw" "h:word hna_form=yiqtol" "w:word role=v" "w -heb_scg> h") (writes (category 534 3)) (with open-form-delitzsch))
(entry owned-delitzsch (asks context-fabric "raw" "h:word hna_definite=suffix" "w:word" "w -heb_mod> h") (of (8 10)) (writes (category 532 1)) (with owned-salkinson))
(entry owned-salkinson (asks context-fabric "raw" "h:word hna_definite=suffix" "w:word" "w -heb_scg> h") (of (8 10)) (writes (category 532 1)) (with owned-delitzsch))
(entry its-of-delitzsch (asks context-fabric "raw" "h:word state=construct" "w:word" "w -heb_mod> h") (of (8 10)) (writes (category 531 1)) (with its-of-salkinson))
(entry its-of-salkinson (asks context-fabric "raw" "h:word state=construct" "w:word" "w -heb_scg> h") (of (8 10)) (writes (category 531 1)) (with its-of-delitzsch))
(entry definite-delitzsch (asks context-fabric "raw" "h:word hna_definite=article" "w:word" "w -heb_mod> h") (of (8 10)) (writes (category 553 2)) (with definite-salkinson))
(entry definite-salkinson (asks context-fabric "raw" "h:word hna_definite=article" "w:word" "w -heb_scg> h") (of (8 10)) (writes (category 553 2)) (with definite-delitzsch))
(entry causative-delitzsch (asks context-fabric "raw" "h:word stem=hiphil strong=0006|0215|0935|0982|0995|1431|1540|1980|2142|2421|3045|3190|3205|3259|3318|3381|3782|4191|4784|5060|5117|5186|5307|5437|5493|5674|5927|5975|6293|6485|6584|6965|7126|7185|7200|7235|7392|7503|7725|8085|8213|8582" "w:word role=v" "w -heb_mod> h") (against simple-delitzsch) (writes (category 530 1)) (with causative-salkinson))
(entry simple-delitzsch (asks context-fabric "raw" "h:word stem=qal strong=0006|0215|0935|0982|0995|1431|1540|1980|2142|2421|3045|3190|3205|3259|3318|3381|3782|4191|4784|5060|5117|5186|5307|5437|5493|5674|5927|5975|6293|6485|6584|6965|7126|7185|7200|7235|7392|7503|7725|8085|8213|8582" "w:word role=v" "w -heb_mod> h") (against causative-delitzsch) (writes (category 530 4)) (with simple-salkinson))
(entry causative-salkinson (asks context-fabric "raw" "h:word stem=hiphil strong=0006|0935|0995|1431|1980|2142|2363a|2388|2421|2498|3045|3190|3205|3318|3381|3427|3772|4191|5050|5060|5117|5186|5307|5462|5493|5674|5927|5975|6293|6485|6965|7126|7200|7235|7311|7503|7725|8085|8213|8582" "w:word role=v" "w -heb_scg> h") (against simple-salkinson) (writes (category 530 1)) (with causative-delitzsch))
(entry simple-salkinson (asks context-fabric "raw" "h:word stem=qal strong=0006|0935|0995|1431|1980|2142|2363a|2388|2421|2498|3045|3190|3205|3318|3381|3427|3772|4191|5050|5060|5117|5186|5307|5462|5493|5674|5927|5975|6293|6485|6965|7126|7200|7235|7311|7503|7725|8085|8213|8582" "w:word role=v" "w -heb_scg> h") (against causative-salkinson) (writes (category 530 4)) (with simple-delitzsch))

; --- when does it stand there (when.py): a rule of one or two facts for a piece that is there in some places and not in others. ---
(when object (of (84 3) (14 4) (8 10 11)) (facts 8 12 113) (head 17) (beside 1 (8 40)) (beside 2 (8 12) (14 2)) (beside 3 (70 2)) (beside 4 (8 30)) (kind 1 "raw" "text name=greek_nt" "  word rs_animacy=person") (kind 2 "raw" "text name=greek_nt" "  word rs_animacy=thing") (kind 3 "raw" "text name=greek_nt" "  word rs_animacy=deity") (kind 4 "raw" "text name=greek_nt" "  word rs_animacy=place") (kind 5 "raw" "text name=greek_nt" "  word rs_animacy=animal") (order))
(when subject (of (84 2) (14 1) (8 10 11)) (facts 8 12 113) (head 16 17) (beside 1 (8 40)) (beside 2 (8 12) (14 2)) (beside 3 (70 2)) (beside 4 (8 30)) (kind 1 "raw" "text name=greek_nt" "  word rs_animacy=person") (kind 2 "raw" "text name=greek_nt" "  word rs_animacy=thing") (kind 3 "raw" "text name=greek_nt" "  word rs_animacy=deity") (kind 4 "raw" "text name=greek_nt" "  word rs_animacy=place") (kind 5 "raw" "text name=greek_nt" "  word rs_animacy=animal") (order))
(when verb (of (8 20)) (facts 11 12 15 16 17 113 114 115 522) (order) (next 15 17))

; --- a yes about the language, by the number a public list of questions gives it (here Grambank's). (yes ID (share N) (from QUESTION (says VALUES...) (where PLACE...))...):
; yes when at least N in a hundred cases of the meaning carry a sure piece in one of the places (0 the word itself, 1 the word before, 2 the word after). (both): a sign for each of two answers, the weaker counts. A 'no' comes only
; from the line `silence` at the end, for a text may be cut too little. The list's own answer for a language is a judge and never read here.
(yes GB089 (share 5) (from person-and-number (where "0 suffix")))
(yes GB090 (share 5) (from person-and-number (where "0 prefix")))
(yes GB044 (share 5) (from number (says "12=2") (where "0 suffix" "0 prefix")))
(yes GB070 (share 5) (from case (says "14=4") (where "0 suffix" "0 prefix")))
(yes GB072 (share 5) (from case (says "14=3" "14=2") (where "0 suffix" "0 prefix")))
(yes GB082 (share 5) (from tense (says "15=1") (where "0 suffix" "0 prefix")))
(yes GB083 (share 5) (from tense (says "15=2" "15=4") (where "0 suffix" "0 prefix")))
(yes GB084 (share 5) (from future-verb (says "15=3") (where "0 suffix" "0 prefix")))
(yes GB107 (share 5) (from denied-verb (where "0 suffix" "0 prefix")))
(yes GB299 (share 5) (from denied-verb (where "1 whole" "2 whole")))
(yes GB147 (share 5) (from passive-verb (where "0 suffix" "0 prefix")))
(yes GB151 (share 5) (from chain-same (where "0 suffix" "0 prefix")) (from chain-other (where "0 suffix" "0 prefix")) (from next-subject-same-verb (where "0 suffix" "0 prefix")) (from next-subject-other-verb (where "0 suffix" "0 prefix")))
(yes GB155 (share 5) (from hebrew-causative (where "0 suffix" "0 prefix")) (from causative-delitzsch (where "0 suffix" "0 prefix")) (from causative-salkinson (where "0 suffix" "0 prefix")))
(yes GB113 (share 5) (from causative-delitzsch (where "0 suffix" "0 prefix")) (from causative-salkinson (where "0 suffix" "0 prefix")))
(yes GB312 (share 5) (from mood (says "17=2" "17=4") (where "0 suffix" "0 prefix")))
(yes GB028 (share 5) (from inclusive-we (both) (where "0 suffix" "0 prefix" "0 whole" "1 whole" "2 whole")))
(yes GB093 (share 5) (from object-person (where "0 suffix")))
(yes GB094 (share 5) (from object-person (where "0 prefix")))
(yes GB408 (share 5) (from acted-on (says "572=3") (where "0 suffix" "0 prefix")))
(yes GB409 (share 5) (from acting-on-another (says "572=1") (where "0 suffix" "0 prefix")))
(yes GB430 (share 5) (from case (says "14=2") (where "0 prefix")))
(yes GB432 (share 5) (from case (says "14=2") (where "0 suffix")))
(yes GB431 (share 5) (from owner (where "0 prefix")))
(yes GB433 (share 5) (from owner (where "0 suffix")))
(yes GB079 (share 5) (from tense (where "0 prefix")) (from mood (where "0 prefix")) (from denied-verb (where "0 prefix")))
(yes GB080 (share 5) (from tense (where "0 suffix")) (from mood (where "0 suffix")) (from denied-verb (where "0 suffix")))

; --- answers about the language read from its word order (orders.tsv, orders.py). (order ID (class C...) (head H...) (role R) (relation R) (says ANSWER WHEN)...): the rows of these two words together;
; WHEN: before, after, either. (verb-place ID first|middle|last): where the verb stands to a noun that is its subject and one that is its object; here the order itself also says no.
(order GB193 (class 30) (head 10) (relation 2) (says 1 before) (says 2 after) (says 3 either))
(order GB065 (class 10 11) (head 10) (relation 1) (says 1 before) (says 2 after) (says 3 either))
(order GB025 (class 12) (head 10) (relation 2) (says 1 before) (says 2 after) (says 3 either))
(order GB024 (class 13) (head 10) (relation 2) (says 1 before) (says 2 after) (says 3 either))
(order GB130 (class 10 11) (head 20) (role 2) (says 1 before) (says 2 after) (says 3 either))
(order GB074 (class 50) (head 10 11 12) (least 300) (says 1 before))
(order GB075 (class 50) (head 10 11 12) (least 300) (says 1 after))
(verb-place GB131 first (subject 2) (object 3))
(verb-place GB132 middle (subject 2) (object 3))
(verb-place GB133 last (subject 2) (object 3))

; --- asked of the text itself (itself.py): (itself ID doubled (of CLASS...) (share N)): yes when of a thousand forms for source words of the class at least N are doubled. The bars were learned
; on one half of the language families and were right on the other for 10 of 10 (verbs) and 10 of 11 (nouns); for other words no bar was better than always yes. Silence is no 'no'.
(itself GB158 doubled (of 20) (share 12))
(itself GB159 doubled (of 10) (share 21))
; (itself ID agrees (of (FIELD VALUES)...) (but WORDS) (share N) (none M) (cases K)): does the form of a word that hangs on a noun tell whether the noun is one or many? Yes from N thousandths of a bit
; a case, no up to M. Left out: words of quantity (all, one, much, three, whole) and owners, which change with the number without agreeing. A bar from either half of the families was right on the
; other (this: 15 of 15 and 4 of 5; describing words: 10 of 10 and 2 of 2). Only 'this' has a no: many languages agree in describing words too seldom to be seen.
(itself GB184 agrees (of (8 30)) (but 3956 537 1520 4183 5140 3650 1699 4674 2251 5212 2398 3745 5118) (share 80) (cases 200))
(itself GB185 agrees (of (8 12) (70 2)) (share 80) (none 40) (cases 200))
; the same for gender or noun class: does a noun take the same 'this' in all chapters, and another noun another? The eight highest of 60 languages all have it by Grambank; of 34 others not looked at before
; seven are above the bar, and the four WALS speaks of are as it says. No 'no': four languages with gender stay below the bar. Describing words and numerals did not pass.
(itself GB171 classes (of (8 12) (70 2)) (share 120) (cases 200))

; --- when silence means no (asker.py, no): nothing found may be the language's no, or a text cut too little. The chance of a no = the world's share of no among languages (in a hundred), how much was found after all,
; and how many DIFFERENT word forms the text has in 20,000 words (few in a language without endings, many in one with them, however it was cut). Weights in thousandths (a fixed part, world, found, forms), learned on 55
; languages of 20 families, nine of them also in a second, much too thin cut, with Grambank as the judge. With each family left out in its turn a no of at least 80 in a hundred was right 135 of 151 times, in the thin cuts 14
; of 16. What other questions find in the same places was tried in place of the forms and is not safe: a text that is hardly cut looks like a language without endings (23 of 32 in the thin cuts). Less than `cases` places: nothing is said.
(silence (bar 80) (cases 100) (weights -4044 952 -581 -817) (world (GB028 47) (GB044 44) (GB070 66) (GB072 53) (GB079 32) (GB080 16) (GB082 66) (GB083 48) (GB084 55) (GB089 60) (GB090 58) (GB107 53) (GB113 30) (GB147 57) (GB151 83) (GB155 27) (GB299 35) (GB312 30) (GB430 92) (GB431 79) (GB432 72) (GB433 64)))
