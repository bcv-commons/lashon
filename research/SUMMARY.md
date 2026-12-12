# External research phase: summary (2026-12-11, draft)

Two surveys: `external/methods-and-prior-work.md` (about 90 entries, 8 areas) and `external/data-and-resources.md` (about 75 resources,
6 areas). Each entry states its licence and how it was checked (own page / secondary / not verified). Spot checks by hand on
2026-12-11: 5 of 6 data licences and 3 of 3 code licences matched their sources, 3 of 3 paper links opened to the stated title;
UniMorph's licence was not confirmed. **Any resource actually taken in gets its licence read again on its own page first.**

## 1. Is anyone already doing this?
No open project was found that publishes a versioned per-language kit learned from parallel text. The closest lines of work:
- annotation projection from the Bible (Nicolai & Yarowsky 2019; Nicolai et al. 2020: analysers for 1,000+ languages);
- typology from parallel Bible text (word order, tense marking across 1,000 languages);
- rule extraction in readable form (AutoLEX: agreement and word-order rules with examples and a score);
- corpus explorers over many Bible translations (ParCourE).
These publish papers, models or one-off tables; none keeps a maintained, versioned, licence-tracked description per language.

## 2. What to adopt first
| What | Why | Licence |
|---|---|---|
| Grambank / WALS as answer keys; CLDF as a publishing form | an external check for every typological feature we induce; a standard format linguists already read | CC BY 4.0 |
| Morfessor FlatCat (and MorphAGram, run only) as fixed baselines for every cut | a kit's cut should be shown against a known baseline | BSD-2 (FlatCat); MorphAGram states none |
| SADiLaR Nguni corpus, MorphScore, the SIGMORPHON 2022 scorer | ready boundary measures | CC BY 4.0 / CC BY-SA (keys) |
| ODIN, IMTVault, GlossLM corpus | linguists' cuts and labels for hundreds of languages | CC BY 4.0 |
| Multiparallel graph repair (Imani et al. 2021); posterior link confidence (Huang 2009) | published ways to get per-link trust without gold data: candidates for our trust score | methods (papers) |
| AutoLEX's rule form | how to write a learned rule so that a person can read and check it | method; code states no licence |
| The iterative projection loop of Nicolai & Yarowsky | the published version of "alignment and analysis improve each other" | method |

## 3. Text beyond the Bible (for the corpus-neutral core)
Open and usable: SMOL + GATITOS (CC BY 4.0, ~239 languages), TICO-19 (CC0, 36 languages), Tatoeba (CC BY 2.0 FR), the CC BY stories of
African Storybook and StoryWeaver, the cleared translations of the eBible corpus. Key only: FLORES+ (asks not to be trained on).
Avoid: JW300, scraped Bible corpora, web-mined bitext, OpenSubtitles, Tanzil.

## 4. Share-alike material
UniMorph, most UD treebanks, Wiktionary extracts are CC BY-SA. Kits are CC BY 4.0, so these are answer keys, or go into a separately
licensed part; never mixed into a CC BY kit.

## 5. Gaps lashon could fill
- No openly licensed morpheme-segmentation resource for Luganda, Chichewa, Kikuyu or Sesotho; no shared Bantu segmentation benchmark.
- No open multi-language resource of Bantu verb templates.
- No maintained, versioned, per-language structure description learned from parallel text.

## 6. To check next
The ~26 items the surveys could not open; UniMorph's licence per language; whether a CLDF export of a kit's `profile` is worth
making from the start.
