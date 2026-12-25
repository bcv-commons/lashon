; THE SHAPES of the kit's tables: a table row is a short writing of one rule. Read by the engine for every kit.
;   (columns ...)  the table's columns; F and D are numbers (a form of the kit, a dictionary word of the source)
;   values         the row's 'f=v' pairs; 'f=src' takes the value from the source word, which `srcvalues` then asks for
;   (at at)        the row's place: none | whole | span:a:b

; a form, on every use
(shape lexicon (file lexicon.tsv) (columns id block F at values weight origin uses sure)
  (if (form ?a F))
  (then (row ?a values (at at))))

; a form, once in its verse, and the only free source word of a dictionary word there: a new link
(shape links (file links.tsv) (columns id block F D at values weight origin sure)
  (if (form ?a F) (once ?a) (verse ?a ?g) (src ?g (6 D) srcvalues) (free ?g) (alone ?g))
  (then (row ?a values (60 ?g) (at at))))

; the same for every word that begins so
(shape stemlinks (file stemlinks.tsv) (columns id block F D at values weight origin sure)
  (if (starts ?a F ?s) (once ?a) (verse ?a ?g) (src ?g (6 D) srcvalues) (free ?g) (alone ?g))
  (then (row ?a values (60 ?g) (at at))))

; a linked form: values passed on from its source word
(shape tied (file tied.tsv) (columns id block F D at values weight origin sure)
  (if (form ?a F) (tie ?a ?g) (src ?g srcvalues))
  (then (row ?a values (60 ?g) (at at))))
