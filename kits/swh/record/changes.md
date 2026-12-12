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
