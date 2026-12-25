
; the word 'sa' is the imperfective marker
(rule 74 (if (form ?a 1)) (then (row ?a (118 2) (at whole))) (weight 910) (origin 2))
; 'sa' followed by an irrealis verb says future
(rule 75 (block 2) (if (form ?a 1) (next ?a ?b) (row ?b (17 501))) (then (row ?a (15 3) (at whole))) (weight 630) (origin 2))
; after 'sc', a word beginning tq- is realis
(rule 62 (if (form ?a 2) (next ?a ?b) (starts ?b 3 ?s) (not (row ?b (17 ?m)))) (then (row ?b (17 500) (at piece))) (weight 970) (origin 2))
; the hyphen-joined piece -kurra says 'towards'
(rule 69 (if (joined ?a) (form ?a 4)) (then (row ?a (14 500) (at whole))) (weight 460) (origin 2))
; ergative -rlu on a stem that ends in a vowel and is a written word
(piece 70 (block 1) (end 5) (env (match ?s 1) (written ?s 2)) (values (14 502)) (weight 530) (origin 2))
