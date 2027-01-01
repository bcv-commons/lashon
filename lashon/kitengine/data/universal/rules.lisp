; a verb's link whose place in the word is not known: the word carries the person and number of its source verb's subject, place not known
(rule U1 (block 0) (if (link ?a ?g (97 4)) (src ?g (8 20) (11 ?s11) (12 ?s12))) (then (row ?a (11 ?s11) (12 ?s12) (63 1) (8 12) (97 5) (60 ?g))) (weight 900) (sure 1) (origin 1))
; the same for the tense of an indicative source verb
(rule U2 (block 0) (if (link ?a ?g (97 4)) (src ?g (8 20) (17 1) (15 ?s15))) (then (row ?a (15 ?s15) (8 92) (97 5) (60 ?g))) (weight 900) (sure 1) (origin 1))
; and for the mood of the source verb
(rule U3 (block 0) (if (link ?a ?g (97 4)) (src ?g (8 20) (17 ?s17))) (then (row ?a (17 ?s17) (8 92) (97 5) (60 ?g))) (weight 900) (sure 1) (origin 1))
; a word linked to a pronoun that has a person: the word carries that person and number, place in the word not known
(rule U4 (block 0) (if (tie ?a ?g) (src ?g (8 12) (11 ?s11) (12 ?s12))) (then (row ?a (11 ?s11) (12 ?s12) (8 12) (97 4) (60 ?g))) (weight 900) (sure 1) (origin 1))
; a free preposition of the source that hangs on a linked noun: the noun's word carries it, place in the word not known
(rule U6 (block 0) (if (tie ?a ?g) (src ?g (8 (in 10 11 12 30))) (verse ?a ?q) (hangs ?q ?g) (src ?q (8 50)) (free ?q)) (then (row ?a (8 50) (40 3) (97 4) (60 ?q))) (weight 680) (sure 1) (origin 1))
; a free subject pronoun of the source that hangs on a linked verb: the verb's word carries its person and number
(rule U7 (block 0) (if (tie ?a ?g) (src ?g (8 20)) (verse ?a ?q) (hangs ?q ?g) (src ?q (8 12) (14 1) (11 ?s11) (12 ?s12)) (free ?q)) (then (row ?a (11 ?s11) (12 ?s12) (63 1) (8 12) (97 4) (60 ?q))) (weight 680) (sure 1) (origin 1))
; a weak link of the aligner (seen in one pass only) is set aside; a line of a higher block may raise it again; where nothing says more of the word, its best weak link stays in the tree as a weak link (the writer, engine.py)
(rule U0 (block -1) (if (tie ?a ?g) (not (sure ?a ?g evidence))) (then (drop ?a ?g)) (origin 1))
; an ending cut again before another ending: what is left of a word before the endings already cut ends in an ending the kit cuts at the end of other words, and what is before it is a written word
(rule U8 (block 3) (if (word ?a) (ends-left ?a ?P ?s) (cut-ending ?P) (written ?s 1)) (then (row ?a (8 92) (40 3) (at piece))) (weight 500) (sure 1) (origin 1))
; the same once more inward
(rule U9 (block 4) (if (word ?a) (ends-left ?a ?P ?s) (cut-ending ?P) (written ?s 1)) (then (row ?a (8 92) (40 3) (at piece))) (weight 500) (sure 1) (origin 1))
; the same once more inward
(rule U10 (block 5) (if (word ?a) (ends-left ?a ?P ?s) (cut-ending ?P) (written ?s 1)) (then (row ?a (8 92) (40 3) (at piece))) (weight 500) (sure 1) (origin 1))
; a beginning cut where more beginnings follow: the word begins with a beginning the kit cuts off other words, and what follows begins with a stem (the root of a translation family, or letters the kit says are a stem), or with such beginnings and then a stem
(rule U11 (block 3) (if (word ?a) (starts-left ?a ?P ?s) (cut-beginning ?P) (stem-start ?s)) (then (row ?a (8 92) (40 2) (at piece))) (weight 500) (sure 1) (origin 1))
; the next beginning inward: what is left of the word after the beginnings already cut begins with such a beginning again
(rule U12 (block 4) (if (word ?a) (starts-left ?a ?P ?s) (cut-beginning ?P) (stem-start ?s)) (then (row ?a (8 92) (40 2) (at piece))) (weight 500) (sure 1) (origin 1))
; the same once more inward
(rule U13 (block 5) (if (word ?a) (starts-left ?a ?P ?s) (cut-beginning ?P) (stem-start ?s)) (then (row ?a (8 92) (40 2) (at piece))) (weight 500) (sure 1) (origin 1))
; the word template: where rows of the kit name the role of pieces (given cuts), a word surely tied to the source is split into the pieces of those roles in an order that was seen: its stem
(rule U14 (block 3) (if (word ?a) (template-stem ?a ?R)) (then (row ?a (40 1) (540 ?R) (at piece))) (weight 500) (sure 1) (origin 1))
; and its pieces before and after the stem
(rule U15 (block 3) (if (word ?a) (template-piece ?a ?K ?R)) (then (row ?a (8 92) (40 ?K) (540 ?R) (at piece))) (weight 500) (sure 1) (origin 1))
