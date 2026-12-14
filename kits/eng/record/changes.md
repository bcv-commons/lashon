# Changes of the English kit

- 2026-12-12.1: first kit. Five repairs as the alignment project's switch configuration holds them, without change: grammar_words
  (its table copied from grammar_words.eng.json, sha256 705e086c7556), verb_article_drop, shared_target_low (value `all`),
  reattach (five rules; its word table copied from reattach.eng.json, sha256 16754b610c25) and trust_score (the model copied from
  trust.eng.json, sha256 1acee6f7a1a9, lists hand-2). Copies keep every data field; the alignment project's notes are replaced by
  the kit's own fields (what, learned_by, fitted_on, read_on).
  Evidence: grammar_words, reattach (four rules: small_word_reattach_v1; of-genitive-np: near_miss_eng_v1) and the trust model are
  `confirmed` on eng_BSB at the routes their verdicts read; verb_article_drop (a measurement without a registered trial) and
  shared_target_low (a description, no bar) are `development` on eng_BSB; every other English text is `carried`. Each reattach rule and
  verb_article_drop acts on one route only (the source grammar it reads); the rows say which.
  The word table's group `to` is used by no adopted rule (it belongs to to-article, which is not adopted); it is kept so the copy
  equals the builder's table, and the file says so (`unused`).
  The trust model was read (trust_score_eng_v1) with the hand-1 lists; the installed model is its hand-2 refit on the same fit books
  of the rebuilt edition, adopted as a correction (source_classes_v1 step A: 5 of 20,805 links changed kind) and not read again.
  Description, not a reading: C1's count (source_classes_v1) read the hand-2 model as its baseline on unread SEALED material,
  precision at recall - .01: Hebrew side .851 / .846, Greek side .840 / .837 (two builds).
  Hand-written text fields (`what`, `method`, notes): reviewed for rule 10, no Greek word.
- 2026-12-12.1 (same day, after the drafting project's check): `described_on` for shared_target_low stands; of-genitive-np stays
  `confirmed` with its limit in the verdict cell; the word table's basis is `model` (written from an AI session's knowledge of
  English); the trust model's rows and fields say it was read with hand-1 and refitted with hand-2.
- 2026-12-12.1: checked by the alignment builder through lashon's kit-first switch reader (alignment project, kit-eng-check):
  eng_BSB (198 files) and ENGWEB (187 files, a carried edition), trust step included, built from the kit and from the configuration
  (ALIGNER_KITS=0): 0 files differ, both equal to the published files; manifest entries equal. eng_BSB's build: verb_article_drop
  1,460 links, grammar_words 3,420, reattach 15,289; trust 31,060 verses. The builder still reads the word tables and the trust model
  from its configuration's files (equal to the kit's copies in every data field, tested); moving those reads is its own later step.
