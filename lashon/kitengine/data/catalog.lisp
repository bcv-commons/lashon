; The catalog: what is asked of the analysed source texts, and what each answer fills.
;
;   (layer NAME (text T) FIELD...)       a table of more fields on the words of source text T, made by the fixed tool `layers`
;   (field N "name" ASK [(values (ANSWER NUMBER)...)])
;        N: the field's number (geza's, or 500-599 = our block). With (values ...) only the listed answers are kept, as their numbers.
;        ASK, a question to Context Fabric about one word:
;          (own FEATURE)                         the word's own feature
;          (of UNIT FEATURE)                     the feature of the innermost UNIT (clause, quotation ...) the word stands in; FEATURE `id` = the unit's id in the published table of unit ids (paths: unit_ids), else its node with the data's version; `node` = the node alone
;          (linked EDGE FEATURE [(where F V...)]) the feature of a word this word is linked to by EDGE, only where that word's F is one of V
;          (agree ASK ASK)                       both give the same answer
;          (search "TEMPLATE" (word K) (value V)) the word is the K-th unit of a match of the search template: answer V
;   (entry NAME (asks (LAYER FIELD)...) (steps STEP...) [(feature F)] (fills (tree FIELD (VALUE "name")...)... [(kit feature F)]))
;        one question about a language: what it needs from the source, the learner steps that ask it, and the places its answer fills.
;        (source LIST ID ...): the question as an outside list of questions numbers it (several ids: the list says yes when it says yes to one of them; a pointer; the list's own answer for a language, where it has one, is a judge, never read by the learner).

; of the clause a Greek word stands in
(layer greek-clause (text greek_nt)
  (field 109 "inclusive we" (own we_value) (values (i 1) (e 2)))
  (field 113 "polarity" (of clause cx_polarity) (values (affirmative 1) (negative 2)))
  (field 114 "clause force" (of clause cc_force) (values (declarative 1) (interrogative 2) (imperative 3) (prohibitive 4) (hortatory 7)))
  (field 115 "clause relation" (of clause cn_relation)
    (values (continuation 1) (asyndetic 2) (coordination 3) (relative 4) (speech 5) (complement 6) (causal 7) (purpose 8) (circumstantial 9) (embedded 10) (temporal 11)
            (conditional 12) (parallel 13) (vocative 14) (consequence 15) (subject 16) (comparison 17) (inquit 18) (adversative 19) (place 20) (concession 21)))
  (field 119 "subject form" (of clause cc_subj_form) (values (zero 1) (pronoun 2) (noun 3) (none 4)))
  (field 520 "clause" (of clause id))
  (field 521 "person of the clause's subject" (of clause cc_person))
  (field 522 "subject compared with the clause before" (of clause cc_subj_switch) (values (same 1) (switch 2) (first 3)))
  (field 523 "depth of quoted speech" (of quotation lay_quote_level))
  (field 524 "number of the one spoken to" (of quotation ad_number) (values (singular 1) (plural 2)))
  (field 525 "the clause's subject (what it refers to)" (of clause cc_subj)))

; what BOTH Hebrew translations of the New Testament say on the word a Greek word is linked to, where Greek does not mark it
(layer greek-hebrew (text greek_nt)
  (field 530 "Hebrew verb stem" (agree (linked heb_mod stem) (linked heb_scg stem))
    (values (hiphil 1) (hophal 1) (niphal 2) (hithpael 2) (piel 3) (pual 3) (qal 4)))
  (field 531 "before its 'of'" (agree (linked heb_mod state (where pos noun adj)) (linked heb_scg state (where pos noun adj))) (values (construct 1)))
  (field 532 "carries its owner" (agree (linked heb_mod hna_definite (where pos noun adj)) (linked heb_scg hna_definite (where pos noun adj))) (values (suffix 1)))
  (field 533 "gender" (agree (linked heb_mod gender (where pos noun adj)) (linked heb_scg gender (where pos noun adj))) (values (masculine 1) (feminine 2)))
  (field 534 "Hebrew verb form" (agree (linked heb_mod hna_form) (linked heb_scg hna_form))
    (values (wayyiqtol 1) (qatal 2) (yiqtol 3) ("participle active" 4) ("participle passive" 4) ("infinitive construct" 5) ("infinitive absolute" 5) (imperative 6) (weqatal 7))))

; does the language mark on a verb whether the next verb has the same subject?
(entry switch-reference
  (asks (greek-clause 525))
  (source grambank GB151)
  (steps same-subject-ending other-subject-ending) (feature switch-reference)
  (fills (tree 68 (1 "the same") (2 "another")) (kit feature switch-reference)))

; is the person of the subject marked by an ending on the verb?
(entry person-suffix-on-verb (source grambank GB089)
  (steps person-ending person-ending-paired person-ending-on-verb person-ending-on-word) (feature person-suffix-on-verb)
  (fills (tree 11) (tree 12) (kit feature person-suffix-on-verb)))

; is the person of the subject marked by a beginning on the verb?
(entry person-prefix-on-verb (source grambank GB090)
  (steps person-beginning) (feature person-prefix-on-verb)
  (fills (tree 11) (tree 12) (kit feature person-prefix-on-verb)))

; is the plural marked on nouns?
(entry plural-on-nouns (source grambank GB044)
  (steps plural-ending plural-ending-on-word) (feature plural-on-nouns)
  (fills (tree 12 (2 "plural")) (kit feature plural-on-nouns)))

; is case marked on nouns?
(entry case-on-nouns (source grambank GB070)
  (steps case-ending case-ending-on-word case-ending-on-noun) (feature case-on-nouns)
  (fills (tree 14) (kit feature case-on-nouns)))

; does the language have two words or endings for 'we': one that includes the one spoken to, one that does not?
(entry clusivity (source grambank GB028)
  (asks (greek-clause 109))
  (steps we-form) (feature clusivity)
  (fills (tree 109 (1 "inclusive") (2 "exclusive")) (kit feature clusivity)))

; is 'not' said on the verb itself (an ending, a beginning, or letters inside the word)?
(entry negation-on-the-verb (source grambank GB107)
  (asks (greek-clause 113))
  (steps negative-ending negative-beginning negative-inside) (feature negation-on-the-verb)
  (fills (tree 113 (2 "negative")) (kit feature negation-on-the-verb)))

; is 'not' said by a word of its own (one that changes its form, or one that does not)?
(entry negation-by-a-word (source grambank GB298 GB299)
  (asks (greek-clause 113))
  (steps negative-word) (feature negation-by-a-word)
  (fills (tree 113 (2 "negative")) (kit feature negation-by-a-word)))

; does the language mark a question by an ending or by a word of its own? (the list asks it in four questions: a particle first, last or elsewhere in the clause, or on the verb)
(entry question-marker (source grambank GB262 GB263 GB264 GB286)
  (asks (greek-clause 114))
  (steps force-ending force-word) (feature question-marker)
  (fills (tree 114 (2 "interrogative")) (kit feature question-marker)))

; is a command said by an ending of its own?
(entry command-ending
  (asks (greek-clause 114))
  (steps force-ending) (feature command-ending)
  (fills (tree 114 (3 "imperative") (4 "prohibitive")) (kit feature command-ending)))
