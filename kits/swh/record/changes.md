# Changes of the Swahili kit

- 2026-12-12.1: first kit. The kind-mismatch repair (drop + mark), copied from the alignment project's switch configuration without
  change: confirmed on swh_ulb's Hebrew-sourced New Testament (route heb_scg, published as swh-hm_ulb), carried on its Greek and
  Hebrew Bible routes. The other Swahili texts have no labelled cut, so the repair does not apply there. Hand-written text fields
  reviewed for rule 10, no Greek word. Not yet in the kit (next versions): the cut, the noun tables, the profile, the lexicon, the
  rules (see the example in kits-draft/swh/).
- 2026-12-12.1 (same day, after the drafting project's check): the verdict names both parts of the repair, "bantu_kind_check_v1
  (D5 drop; D1-D3 mark)". The trust model swh.M2 stays out (not installed or published; it comes as a version of its own).
- 2026-12-12.1: the alignment builder reads this kit (lashon's switch reader takes a kit first; the configuration stays as
  fallback). Check (alignment project, kit-swh-check): the kind step on copies of the published swh-hm_ulb (54 files) and swh_ulb
  (132 files), from the kit and from the configuration: 0 files differ, manifest entries equal; swh_ulb's meta files equal the
  published ones. From the next build the step's manifest note names the kit ("; settings from lashon kit swh").
- 2026-12-12.2: the noun table of swh_ulb (2,375 nouns; class of the form and class of the agreement), copied byte for byte from
  the two-column table of noun-roles-v5, arm all (equal to version 5.1 without the cells rule P1 filled). Evidence development: the class rules
  were shaped on reported faults, and the drafting project's key counts on them are not an independent test. The P1 fills are left
  out (CC BY-SA source, not published; the owner's decision).
- 2026-12-12.2 (after the drafting project's check): the second arm, nosubj (classes learned without the subject's agreement), as
  nouns/swh_ulb.classes.nosubj.tsv, not the default: the file for checks of subject agreement. Rows per route: development on
  swh_ulb/grc and swh_ulb/tanakh (the whole swh_ulb dump), carried on swh_ulb/heb_scg (used there, never measured there).
- 2026-12-12.3: rule P1's class 1 fills as a file of their own under CC BY-SA 4.0 (owner 2026-12-12: "a separate part in the kit for
  CC-SA"): nouns/swh_ulb.fills.tsv, 59 cells (24 in arm all, 35 in arm nosubj). Not the default; joined onto the two noun files they
  give version 5.1 exactly.
- 2026-12-12.4: the fills' rows on the right route. Rule P1 read swh_ulb's links to the Hebrew New Testament (heb_scg), so the fills
  are development on swh_ulb/heb_scg and carried on swh_ulb/grc and swh_ulb/tanakh (they were the other way round in .3).
- 2026-12-15.1: format 0.7. Sweep facts of swh_ulb on the Hebrew Bible: associations/swh_ulb.tanakh.tsv, 318 forms that go with a source
  condition (515 tested, 318 held; plan phase2-sweep-swh, counted once on 2026-12-15), CC BY-SA 4.0, level development; a reader may
  skip them. All 687 candidates, those that failed or could not be tested included, are in record/associations/; the verdict copy in
  record/verdicts/. The New Testament (heb_scg) held too (135 of 219); its lists are left out until the licence of their source table
  (hebrew-nt-analysis) is settled. No repair, noun table or setting changed.
