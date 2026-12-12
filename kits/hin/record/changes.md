# Changes of the Hindi kit

- 2026-12-12.1: first kit. The helper-verb list (26 words, pooled over HINIRV, HINWTC, hin_HNDSKV, hin_cvb) and the verb-complex
  repair, copied from the alignment project's switch configuration (verb_complex.hin.json, sha256 a89c103d1264) without change.
  Hand-written text fields (`what`, `method`, notes): reviewed for rule 10, no Greek word.
- 2026-12-12.1 (same day, after the drafting project's check): the repair's rows have basis `found` (fixed by measurement on
  the text); `removable` is `switch off` for the repair (its setting in repairs.yaml) and `with the repair` for the list. The list's
  row on HINIRV/tanakh stays `confirmed`: verb_complex_pooled_v1 read HINIRV's SEALED-1, which holds 97 Tanakh chapters and 41
  New Testament chapters.
- 2026-12-12.1: the alignment builder reads this kit (its `kit_settings`; the configuration stays as fallback). Check: HINIRV
  (198 files) and HINWTC (81 files) built from the kit and from the configuration are byte-identical, and equal the published
  files; the manifest entries differ only in the note "settings from lashon kit hin".
- 2026-12-12.1: checked again through lashon's kit-first switch reader (alignment project, kit-hin-check2): HINIRV (198 files) and
  HINWTC (81 files), kit and configuration, 0 files differ, both equal to the published files.
