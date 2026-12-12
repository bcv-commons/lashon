# External data and resources: what may be included, used as a key, or only read

Compiled 2026-12-11 from the resources' own pages (web reading). Purpose: for a project that learns language
structure from parallel text, sort existing resources by what their licence allows.

## How to read this file

Status values:

- **MAY BE INCLUDED**: public domain, CC0, CC BY, ODC-BY, MIT / Apache. Attribution is still owed.
- **INCLUDE ONLY WITH SHARE-ALIKE**: CC BY-SA or GPL. Anything derived from it must carry the same licence.
- **KEY ONLY**: non-commercial or no-derivatives. May be used to score our output, never republished.
- **READ ONLY / UNCLEAR**: no licence, a restricted access agreement, or a licence I could not confirm.

Marks on the licence line:

- **(verified)** = I opened the page named in the link and the licence is stated there.
- **(secondary)** = the licence comes from a search result or a third party's page, not the resource's own page.
- **licence not verified** = I could not open a page that states it.

Two general cautions:

1. A licence on a *collection* (a GitHub repository, a Hugging Face card) does not clear the texts inside it.
   Several entries below carry an open label over material whose rights belong to someone else.
2. "Evaluation only, do not train" requests (FLORES+, NTREX-style test sets) are not licence terms, but the
   maintainers ask for them. A project that publishes derived structure from such sets should honour them.

---

## A. Parallel corpora beyond the Bible

### A1. OPUS (the collection as a whole)
- Maintainer: University of Helsinki language technology group.
- Link: https://opus.nlpl.eu/
- Contains: a catalogue of parallel corpora; the front page lists 102 corpora making up 93.5 % of the collection.
  Largest: OpenSubtitles, NLLB, CCMatrix, ParaCrawl, CCAligned, MultiParaCrawl, HPLT, GNOME, WikiMatrix, UNPC;
  smaller: Europarl, JRC-Acquis, Tatoeba, wikimedia, bible-uedin.
- Licence: **no single licence.** The front page states none (verified); each sub-corpus keeps the terms of its
  source. OPUS has a general takedown policy (secondary: it "will comply to legitimate requests by removing the
  affected sources from the next release"). The per-corpus pages I tried returned errors, so the per-corpus
  licences below come from each corpus's original home.
- Status here: READ ONLY / UNCLEAR as a whole. Decide per sub-corpus, on the original source's page.

### A2. Tatoeba
- Maintainer: Tatoeba Association.
- Link: https://tatoeba.org/en/terms_of_use
- Contains: community-translated sentences, several hundred languages, very uneven sizes.
- Licence: sentences default to "Creative Commons Attribution 2.0 France license (CC-BY 2.0 FR)" (verified).
  Audio has its own licences per recording.
- Status here: MAY BE INCLUDED (with attribution per sentence owner).

### A3. NLLB-Seed / OLDI Seed
- Maintainer: Open Language Data Initiative (OLDI); the old GitHub repository is archived.
- Link: https://huggingface.co/datasets/openlanguagedata/oldi_seed
- Contains: 6,193 English Wikipedia sentences professionally translated into about 40 low-resource languages.
- Licence: "CC BY-SA 4.0" (verified).
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA 4.0).

### A4. FLORES+ (successor of FLORES-200, already known)
- Maintainer: OLDI.
- Link: https://huggingface.co/datasets/openlanguagedata/flores_plus
- Contains: the FLORES evaluation sentences in "currently 231 language varieties".
- Licence: "CC BY-SA 4.0" (verified). The card adds: "It should not be used as training data" and asks not to
  redistribute the files publicly unless protected from scraping; access is gated.
- Status here: KEY ONLY in practice (the licence is share-alike, but the maintainers' request rules out
  republishing the text).

### A5. SMOL (SmolDoc, SmolSent) and GATITOS
- Maintainer: Google Research.
- Link: https://huggingface.co/datasets/google/smol (GATITOS moved here from the url-nlp repository)
- Contains: professionally translated sentences, documents and word lists; about 239 languages, 428 subsets;
  GATITOS = about 4,000 English entries per language.
- Licence: "cc-by-4.0" (verified).
- Status here: MAY BE INCLUDED. GATITOS is the most useful part for us: a word list per language.

### A6. NTREX-128
- Maintainer: Microsoft Translator.
- Link: https://github.com/MicrosoftTranslator/NTREX
- Contains: news test references from English into 128 languages.
- Licence: "The NTREX-128 data set is released under the CC BY-SA 4.0 license" (verified).
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA 4.0); better kept as a test set.

### A7. TICO-19
- Maintainer: Translators without Borders and partners.
- Link: https://tico-19.github.io/
- Contains: 30 documents, 3,071 sentences, translated from English into 36 languages (Swahili, Zulu, Amharic
  among them); the wider collection near 90 languages. Medical domain.
- Licence: "All content is made publicly available through a Creative Commons CC0 license" (verified).
- Status here: MAY BE INCLUDED.

### A8. NLLB mined bitext
- Maintainer: Allen Institute for AI (hosting), mined with Meta's metadata.
- Link: https://huggingface.co/datasets/allenai/nllb
- Contains: automatically mined sentence pairs, 1,613 language pairs, about 450 GB. Noisy.
- Licence: "The dataset is released under the terms of ODC-BY"; users remain bound by the original sources'
  terms (verified).
- Status here: READ ONLY / UNCLEAR for inclusion (web-mined text of unknown owners under a collection licence);
  fine to learn from.

### A9. CCMatrix and CCAligned
- Maintainer: Meta AI (CCMatrix); statmt.org hosts CCAligned.
- Link: https://www.statmt.org/cc-aligned/
- Contains: CCAligned = web document pairs in 137 languages aligned with English, from 68 Common Crawl
  snapshots. CCMatrix = mined sentence pairs from Common Crawl.
- Licence: CCAligned names none: "No claims of intellectual property are made on the work of preparation of the
  corpus" (verified). CCMatrix: licence not verified.
- Status here: READ ONLY / UNCLEAR.

### A10. WikiMatrix
- Maintainer: Meta AI (LASER).
- Link: https://github.com/facebookresearch/LASER/tree/main/tasks/WikiMatrix
- Contains: 134 million mined sentence pairs from Wikipedia, 85 languages, 1,620 pairs.
- Licence: "The mined data is distributed under the Creative Commons Attribution-ShareAlike license" (verified).
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA). Mined, so alignment quality varies.

### A11. Lego-MT data
- Maintainer: the Lego-MT authors.
- Link: https://github.com/CONE-MT/Lego-MT
- Contains: a training set assembled from OPUS; the page gives only a cloud-drive link, no language list.
- Licence: repository "MIT license"; no licence for the data (verified that none is stated).
- Status here: READ ONLY / UNCLEAR (it inherits every OPUS source's terms).

### A12. JW300
- Maintainer: none now (originally built by researchers from jw.org; hosted on OPUS).
- Link: paper https://aclanthology.org/P19-1310/ ; the OPUS pages I tried no longer resolve.
- Contains: Watchtower / Awake! text in over 300 languages; once the widest source for African languages.
- Licence and legal status: **no licence was ever granted.** A 2022 paper states it "is not currently available
  due to it being distributed without permission from the copyright holders" (secondary). A write-up of a 2023
  legal audit by a Nairobi intellectual property centre reports that the site's copyright notice prohibits text
  and data mining and that a formal request for permission was denied; the African NLP community that had used
  it stopped (secondary: https://knowledgegov.org/?p=69). I found no statement from OPUS itself. Copies still
  circulate on Hugging Face under other names.
- Status here: READ ONLY / UNCLEAR: in fact AVOID. Do not download, use as a key, or cite numbers obtained
  from it.

### A13. UN Parallel Corpus v1.0
- Maintainer: United Nations (conference management department).
- Link: https://www.un.org/dgacm/en/content/uncorpus (the page refused my request)
- Contains: UN documents 1990-2014 in the six official languages.
- Licence: no named licence; a disclaimer plus "the user must acknowledge the United Nations as the source"
  (secondary; own page not opened).
- Status here: MAY BE INCLUDED in all likelihood (attribution only), but confirm the disclaimer text first. Six
  large languages only, so of small value here.

### A14. EU corpora: Europarl, DGT-TM
- Maintainer: Europarl by its compiler at statmt.org; DGT-TM by the European Commission's Joint Research Centre.
- Links: https://www.statmt.org/europarl/ ;
  https://joint-research-centre.ec.europa.eu/language-technology-resources/dgt-translation-memory_en
- Contains: Europarl 21 European languages; DGT-TM 24 official EU languages, legal text.
- Licence: Europarl gives none: "We are not aware of any copyright restrictions of the material" (verified).
  DGT-TM: the Commission "grants non-exclusive rights free of charge"; re-use must identify the source
  (verified).
- Status here: MAY BE INCLUDED (attribution). European languages only.

### A15. African Storybook
- Maintainer: Saide (South African Institute for Distance Education).
- Links: https://www.africanstorybook.org/ ; text mirror https://github.com/global-asp/asp-source
- Contains: short illustrated children's stories, many translated across languages; the mirror says "62
  different African languages" (its language table has about 87 entries).
- Licence: "openly licensed"; some stories carry a non-commercial restriction (verified on the terms page). The
  mirror: "either CC BY or CC BY-NC" (verified). The licence is per story.
- Status here: MAY BE INCLUDED for the CC BY stories; KEY ONLY for the CC BY-NC ones. Filter per story.

### A16. StoryWeaver (Pratham Books)
- Maintainer: Pratham Books.
- Links: https://storyweaver.org.in/ (pages render only in a browser) ; mirror
  https://github.com/global-asp/pb-source
- Contains: children's stories translated by a community into several hundred languages (counts differ by
  source and year); the mirror holds 17 Indian languages.
- Licence: the mirror: "All stories in this repository are Creative Commons licensed (CC-BY 4.0)", some public
  domain (verified). The site's own about page: CC BY 4.0 (secondary); one third-party listing also names
  CC BY-NC-ND for some titles (sources disagree). Bulk-download terms not found.
- Status here: MAY BE INCLUDED (CC BY 4.0), after checking each story's licence line.

### A17. Bloom Library
- Maintainer: SIL.
- Links: https://bloomlibrary.org/ ; dataset https://huggingface.co/datasets/sil-ai/bloom-lm
- Contains: community-made books; the dataset card: "364 languages across 31 language families", median 2
  stories per language.
- Licence: per book. The dataset card lists cc-by-4.0, cc-by-nc-4.0, cc-by-nd-4.0 and others and says the set
  is "available only for non-commercial use (except for portions of the dataset labeled with a `cc-by-sa`
  license)" (verified); access is gated.
- Status here: KEY ONLY as a set; single CC BY / CC BY-SA books may be included after a per-book check.

### A18. Global Digital Library
- Maintainer: Norwegian Digital Learning Arena, with the Global Book Alliance.
- Link: https://digitallibrary.io/
- Contains: early-grade reading books; 72 languages by one fact sheet (secondary).
- Licence: "The primary licenses for the GDL will be CC BY and CC BY-SA" (secondary; the licence page I tried
  returned an error). Licence not verified on its own page.
- Status here: READ ONLY / UNCLEAR until checked per book; likely MAY BE INCLUDED / SHARE-ALIKE.

### A19. Quran translations (Tanzil)
- Maintainer: Tanzil Project.
- Link: https://tanzil.net/trans/
- Contains: 115 translations in 44 languages, verse-aligned by nature.
- Licence: "The translations provided at this page are for non-commercial purposes only"; other use needs the
  translator's or publisher's permission; the list may not be redistributed on another site without permission
  (verified).
- Status here: KEY ONLY at most (in practice READ ONLY: redistribution is barred).

### A20. MAFAND-MT (African news translation)
- Maintainer: Masakhane.
- Link: https://github.com/masakhane-io/lafand-mt
- Contains: news-domain translations for 16 African languages plus 5 existing corpora (Swahili, Luganda,
  Shona, Chichewa, Setswana, Xhosa, Zulu among them).
- Licence: "The license of the MT dataset is in CC-BY-4.0-NC"; source news texts under each site's terms; code
  GPL-3.0 (verified).
- Status here: KEY ONLY.

### A21. "The Little Prince" collections
- Maintainer: several unrelated research groups.
- Links: https://aclanthology.org/2020.lincr-1.6/ (26-language corpus for psycholinguistics) ;
  https://universaldependencies.org/treebanks/en_littleprince (500 annotated English sentences)
- Contains: one short book in up to several hundred published translations.
- Licence: the French original is public domain in some countries only (the author died in 1944; France has a
  longer term); **each translation has its own copyright**, most of them recent. No open multi-language set
  with cleared rights was found. Licence not verified for any collection.
- Status here: READ ONLY / UNCLEAR. Not a source for inclusion.

### A22. Universal Declaration of Human Rights (already known)
- One line: the UDHR text collections are treated as free to reuse (already in the project's list); not
  re-checked here.

---

## B. Bible corpora as research datasets

### B1. eBible corpus (BibleNLP)
- Maintainer: BibleNLP community.
- Links: https://github.com/BibleNLP/ebible ; https://huggingface.co/datasets/bible-nlp/biblenlp-corpus
- Contains: verse-per-line files aligned to one verse list (`vref.txt`), verse text only; the Hugging Face
  card: "Partial and complete Bible translations in 833 languages" (paper: 1,009 translations).
- Licence: per translation. The maintainers include only text "either belonging to the Public Domain, with a
  permissive Creative Commons license, or with permission of the rights holder"; "Subsequent use of this
  material is subject to the license terms of the original source"; licences kept per translation in
  `metadata/licenses`; non-redistributable translations are skipped by default (verified). Hugging Face tags:
  "cc-by-4.0" and "other".
- Status here: MAY BE INCLUDED for public-domain / CC BY / CC0 translations; SHARE-ALIKE for CC BY-SA ones;
  KEY ONLY for NC / ND ones. The per-translation licence file is the thing to read. This is the model to copy:
  a licence column per text and a default that leaves restricted texts out.

### B2. Johns Hopkins University Bible Corpus
- Maintainer: a university speech and language centre.
- Link: https://aclanthology.org/2020.lrec-1.352/
- Contains: "over 4000 unique translations of the Christian Bible" in "over 1600 languages", verse-parallel,
  "derived from scraping several online resources and merging them with existing corpora" (verified, abstract).
- Licence: none; the texts are scraped and many are under copyright. The paper has a passage on copyright that
  I could not read (the PDF did not open as text). Common knowledge in the field is that it is shared privately
  with researchers on request, not published: **not verified here.**
- Status here: READ ONLY / UNCLEAR. Not a source; at most a list of which languages have a Bible.

### B3. Parallel Bible Corpus (Mayer and Cysouw)
- Maintainer: two typologists at German universities.
- Link: https://aclanthology.org/L14-1215/ (the project repository I tried returned an error)
- Contains: at publication "over 900 translations in more than 830 language varieties"; later versions are
  larger.
- Licence: "Mainly due to copyright restrictions only portions of the texts are made publicly available";
  instead co-occurrence matrices per translation are offered (secondary, from the paper's abstract). Full text
  goes to researchers under a private agreement: not verified.
- Status here: READ ONLY / UNCLEAR. Worth noting as a method: **they publish derived statistics where the text
  itself may not be published.**

### B4. sPBC (a small slice of the Parallel Bible Corpus)
- Maintainer: a university NLP centre in Munich.
- Link: https://huggingface.co/datasets/cis-lmu/sPBC
- Contains: 103 verses in each of 1,401 language-script labels (8.2 MB).
- Licence: "multiple"; only metadata is CC0; the authors "do not hold any copyright whatsoever"; some source
  data "cannot be redistributed publicly and are provided here solely for research purposes"; access is
  reviewed by hand (verified).
- Status here: KEY ONLY at most (READ ONLY for anything published).

### B5. Bible in 100 languages (bible-uedin on OPUS)
- Maintainer: an Edinburgh researcher.
- Link: https://github.com/christos-c/bible-corpus
- Contains: about 100 languages, one XML file each.
- Licence: repository "CC0-1.0 license" (verified). Caution: the repository licence was set by the compiler;
  whether every included translation is free of rights is not shown on the page.
- Status here: READ ONLY / UNCLEAR for inclusion; usable for experiments.

### B6. 1000Langs
- Maintainer: an individual researcher.
- Link: https://github.com/ehsanasgari/1000Langs
- Contains: not data but a crawler for "1500+ unique languages" from several Bible websites.
- Licence: code "Apache-2.0"; nothing on the rights of the texts it fetches (verified).
- Status here: READ ONLY / UNCLEAR: avoid; crawling those sites may break their terms.

### B7. How research groups handle copyrighted translations (summary)
- Four patterns were seen: (1) publish only cleared texts with a licence per text (eBible corpus); (2) publish
  derived statistics, keep text private (Parallel Bible Corpus); (3) gated access "for research only" with a
  disclaimer that puts the duty on the user (sPBC); (4) publish a crawler, not the text (1000Langs). Only (1)
  and (2) fit a project whose output is openly licensed.
- Already known, one line each: eBible.org (licence per translation), Door43 / unfoldingWord (CC BY-SA 4.0),
  MACULA Hebrew / Greek (CC BY 4.0). Not re-checked here.

---

## C. Morphological resources

### C1. UniMorph
- Maintainer: UniMorph project (international group).
- Link: https://unimorph.github.io/
- Contains: inflection tables (lemma, form, feature bundle) for 169 languages.
- Licence: most languages CC BY-SA 3.0; three (Central Kurdish, Khaling, Northern Kurdish) under LGPLLR
  (verified).
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA 3.0).

### C2. MorphyNet
- Maintainer: university researchers (Trento / Mongolia).
- Link: https://github.com/kbatsuren/MorphyNet
- Contains: 15 languages; 13.5 million inflectional and 696,000 derivational entries **with morpheme
  segmentation**; drawn from Wiktionary.
- Licence: Creative Commons Attribution-ShareAlike 3.0 (verified, stated as a link).
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA 3.0). No African language.

### C3. Universal Dependencies treebanks
- Maintainer: UD consortium.
- Links: https://universaldependencies.org/ ; https://universaldependencies.org/contributing/licensing.html
- Contains: release 2.19 (November 2026), "over 200 treebanks in over 150 languages"; lemma, word class,
  features, syntax.
- Licence: **varies per treebank**: "UD is distributed with a mixed license where the license terms of
  individual treebanks vary"; "New treebank repositories are created with CC BY-SA 4.0 by default"; providers
  may choose CC BY-NC-SA; no-derivatives and GPL are discouraged but a few old treebanks have them (verified).
  Pattern: read the `License:` line at the end of each treebank's README; expect CC BY-SA 4.0 most often,
  CC BY 4.0 for some, CC BY-NC-SA for a sizeable minority.
- Status here: per treebank: SHARE-ALIKE (CC BY-SA), MAY BE INCLUDED (CC BY), KEY ONLY (NC).

### C4. SIGMORPHON 2022 morpheme segmentation shared task
- Maintainer: SIGMORPHON.
- Link: https://github.com/sigmorphon/2022SegmentationST
- Contains: word-level segmentation for Czech, English, French, Hungarian, Italian, Latin, Russian, Spanish,
  Mongolian (19,000 to 926,000 words each); sentence-level for Czech, English, Mongolian.
- Licence: "The data is released under the Creative Commons Attribution-ShareAlike 3.0 Unported License"
  (verified).
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA 3.0); best used as a key for the splitter on non-Bantu
  languages.

### C5. SIGMORPHON 2023 interlinear glossing shared task
- Maintainer: SIGMORPHON.
- Link: https://github.com/sigmorphon/2023GlossingST
- Contains: glossed sentences for Arapaho (39,501 train), Gitksan, Lezgi, Nyangbo, Tsez, Uspanteko, Natugu.
- Licence: code Apache 2.0; "Each dataset is released under a separate license which can be found in the
  data/LAN directory" (verified; the per-language licences were not opened).
- Status here: READ ONLY / UNCLEAR until each language's licence file is read; likely KEY ONLY for some.

### C6. UniSegments (Universal Segmentations)
- Maintainer: a Prague university institute for formal and applied linguistics.
- Link: https://ufal.mff.cuni.cz/universal-segmentations
- Contains: version 1.0 = 38 harmonised segmentation datasets, 30 languages; a version 1.5 (62 datasets, 46
  languages) is reported by a data catalogue (secondary).
- Licence: per resource: CC BY 4.0, CC BY-SA 3.0 / 4.0, CC BY-NC 4.0, CC BY-NC-SA 3.0 / 4.0, MIT, Apache-2.0;
  "The license for each of the harmonized resources included in the collection is specified in the appropriate
  language/resource directory" (verified).
- Status here: per resource. The single most useful answer key for morpheme segmentation outside Bantu.

### C7. Universal Derivations (UDer) and DErivBase
- Maintainer: the same Prague institute (UDer); a Stuttgart institute (DErivBase).
- Links: https://ufal.mff.cuni.cz/universal-derivations ;
  https://www.ims.uni-stuttgart.de/en/research/resources/lexica/derivbase/
- Contains: UDer 1.1 = 31 word-formation networks, 21 languages. DErivBase = German derivational families
  (280,000 lemmas).
- Licence: UDer per resource (CC BY-NC-SA 3.0 for the Czech and French ones, CC BY-SA 4.0, Apache 2.0, others)
  (verified). DErivBase "CC BY-SA 3.0" (secondary; its own page not opened).
- Status here: per resource; DErivBase SHARE-ALIKE.

### C8. MorphoLex (English)
- Maintainer: a Canadian research group.
- Link: https://github.com/hugomailhot/MorphoLex-en
- Contains: about 70,000 English words with morphological variables and segmentation.
- Licence: "Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International Public License" (verified
  in the licence file).
- Status here: KEY ONLY.

### C9. Wiktionary and Wiktextract / kaikki.org
- Maintainer: Wikimedia community (Wiktionary); an individual developer (Wiktextract, kaikki.org).
- Links: https://en.wiktionary.org/wiki/Wiktionary:Copyrights ; https://github.com/tatuylonen/wiktextract ;
  https://kaikki.org/
- Contains: machine-readable dictionary entries (forms, inflection tables, etymology with morphemes, glosses)
  for thousands of languages from the English edition, plus about 20 other editions.
- Licence: Wiktionary text is dual-licensed "Creative Commons Attribution-ShareAlike 4.0 International License"
  and GFDL (verified). The extraction code is MIT (verified). **kaikki.org's pages state no licence for the
  extracted data** (verified that none is stated); the data inherits Wiktionary's CC BY-SA.
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA 4.0).

### C10. Apertium
- Maintainer: Apertium community.
- Link: https://wiki.apertium.org/
- Contains: rule-based analysers and dictionaries; 51 stable language pairs listed (verified count).
- Licence: generally GPL for engine and language data: **licence not verified** (the licensing page returned an
  error; the main page states only the wiki's own GFDL). Each language repository has its own COPYING file.
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (GPL, to be confirmed per repository). GPL on data would bind
  anything that incorporates the lexicon; using an analyser's *output* as a key is the safer use.

### C11. GiellaLT
- Maintainer: a Norwegian university group for Sámi and other minority languages.
- Link: https://giellalt.github.io/
- Contains: finite-state analysers for well over a hundred minority and indigenous languages, in very
  different states of maturity.
- Licence: **licence not verified** (the pages opened state none; licences sit in each language repository).
- Status here: READ ONLY / UNCLEAR until checked per language.

### C12. HFST
- Maintainer: Helsinki finite-state technology group.
- Link: https://github.com/hfst/hfst
- Contains: a toolkit, not lexicons; language data comes from Apertium, GiellaLT, Omorfi and others.
- Licence: "licensed under GNU GPL licence version 3" (verified).
- Status here: a tool (GPL-3); no data to include.

### C13. Swahili: Helsinki Corpus of Swahili 2.0
- Maintainer: Language Bank of Finland; rightholder an individual scholar.
- Link: https://www.kielipankki.fi/corpora/hcs2-group/
- Contains: about 25 million words, morphologically annotated.
- Licence: annotated version "CLARIN ACA +NC" (academic affiliation, non-commercial, no passing to third
  parties); a not-annotated version is listed as CC BY (secondary; records name two versions of the licence).
- Status here: KEY ONLY, and only by someone with an academic login. A Swahili UD treebank built from it could
  not redistribute its annotations (secondary).

### C14. Zulu: ZulMorph (and the already known SADiLaR Nguni corpora)
- Maintainer: SADiLaR repository.
- Link: https://repo.sadilar.org/items/d2e523d3-18b7-410b-b237-694e1f94e535/full
- Contains: finite-state morphological analyser for Zulu.
- Licence: "Apache-2.0 license"; needs foma (Apache 2) or the Xerox toolkit ("single-machine non-commercial
  licence agreement") (verified).
- Status here: MAY BE INCLUDED as far as the record goes (Apache-2.0); run with foma. Whether the full lexicon
  is downloadable was not confirmed. No separate open isiXhosa analyser was found beyond the SADiLaR corpora
  already known.

### C15. Kinyarwanda: morphological analyser of the DeepKIN toolkit
- Maintainer: an individual researcher.
- Link: https://github.com/anzeyimana/DeepKIN
- Contains: analyser / generator for Kinyarwanda (binary, Linux only), plus a toolkit.
- Licence: toolkit "MIT license"; analyser: "The free license is only allowed for academic and non-commercial
  use", with a licence file on request (verified).
- Status here: KEY ONLY.

### C16. Shona: rule-based analyser
- Maintainer: an individual researcher.
- Link: https://github.com/HappymoreMasoka/shona-spacy ; paper https://arxiv.org/abs/2511.16680
- Contains: lexicon and rules for noun-class prefixes, subject concords, tense markers; a token list with
  noun-class labels.
- Licence: **none stated** in the repository (verified that no licence file is shown).
- Status here: READ ONLY / UNCLEAR (no licence = all rights reserved). Ask the author.

### C17. Dependency treebanks for African languages (2026)
- Maintainer: a community group of African NLP researchers.
- Link: https://arxiv.org/abs/2606.12708
- Contains: syntactically annotated treebanks for nine African languages in the surface-syntactic variant of
  UD; a search result names Swahili, Kinyarwanda and Xhosa among them (secondary).
- Licence: licence not verified (the paper is CC BY 4.0; the data's release place is not on the page).
- Status here: READ ONLY / UNCLEAR for now; a strong candidate key for word order and agreement.

### C18. Luganda, Chichewa, Kikuyu, Sesotho, Setswana
- Nothing with a verifiable open licence was found for morphological segmentation in Luganda, Chichewa, Kikuyu
  or Sesotho. Leads only: translation data in A20 (non-commercial); Lacuna-funded Kenyan and East African
  corpora (F3); an older nine-language segmentation set from a US data consortium (Swahili among them; licence
  not found). Setswana: the SADiLaR corpus already known.

---

## D. Typological and lexical databases

### D1. WALS
- Maintainer: Max Planck Institute for Evolutionary Anthropology (CLLD).
- Link: https://wals.info/
- Contains: structural features for about 2,600 languages (count from memory, not on the page read).
- Licence: "Creative Commons Attribution 4.0 International License" (verified).
- Status here: MAY BE INCLUDED.

### D2. AUTOTYP
- Maintainer: a Zurich-based typology group.
- Link: https://github.com/autotyp/autotyp-data
- Contains: v1.1.1; about 1,200 languages, 225 primary and 1,036 derived variables, modules on morphology,
  noun phrase, grammatical relations.
- Licence: "Creative Commons Attribution 4.0 International License" (verified).
- Status here: MAY BE INCLUDED.

### D3. PHOIBLE
- Maintainer: CLLD.
- Link: https://phoible.org/
- Contains: 3,020 sound inventories, 2,186 languages.
- Licence: "Creative Commons Attribution-ShareAlike 3.0 Unported License" (verified).
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA 3.0).

### D4. URIEL / lang2vec, and URIEL+
- Maintainer: a US university group (original); a Canadian university group (URIEL+).
- Links: https://github.com/antonisa/lang2vec ; paper https://arxiv.org/abs/2409.18472
- Contains: language vectors compiled from WALS, PHOIBLE, Glottolog and others; URIEL+ widens typological
  coverage to 2,898 languages.
- Licence: lang2vec repository "CC-BY-SA-4.0 license" (verified). URIEL+: licence not verified.
- Status here: INCLUDE ONLY WITH SHARE-ALIKE (CC BY-SA 4.0). Derived from the sources above: go to the sources
  for inclusion.

### D5. APiCS
- Maintainer: CLLD.
- Link: https://apics-online.info/
- Contains: 130 features of 76 pidgin and creole languages, with examples.
- Licence: "Creative Commons Attribution 4.0 International" (verified).
- Status here: MAY BE INCLUDED.

### D6. SAILS
- Maintainer: CLLD.
- Link: https://sails.clld.org/
- Contains: grammatical properties of South American languages.
- Licence: "Creative Commons Attribution-NonCommercial-NoDerivs 2.0 Germany" (verified).
- Status here: KEY ONLY.

### D7. Lexibank
- Maintainer: Max Planck Institute for Evolutionary Anthropology and collaborators.
- Link: https://github.com/lexibank/lexibank-analysed
- Contains: 5,501 varieties (3,120 Glottocodes), 1.74 million word forms, 3,205 concepts, from 134 sources.
- Licence: "This dataset is licensed under a CC-BY-4.0 license" (verified); the individual source datasets
  each have their own licence in their own repositories.
- Status here: MAY BE INCLUDED (check a source dataset's own licence before taking its forms).

### D8. Concepticon
- Maintainer: CLLD.
- Link: https://concepticon.clld.org/
- Contains: version 3.5.0; concept sets linking the concept lists used in linguistics.
- Licence: "Creative Commons Attribution 4.0 International License" (verified).
- Status here: MAY BE INCLUDED.

### D9. CLICS
- Maintainer: a German university chair with the Max Planck Institute.
- Link: https://clics.clld.org/
- Contains: version 4; words that share one form for two meanings, across 3,447 varieties.
- Licence: "Creative Commons Attribution 4.0 International License" (verified).
- Status here: MAY BE INCLUDED.

### D10. NorthEuraLex
- Maintainer: a Tübingen group; CLDF version by Lexibank.
- Link: https://github.com/lexibank/northeuralex
- Contains: 107 languages of northern Eurasia, 1,016 concepts, 121,611 forms.
- Licence: "This dataset is licensed under a CC-BY-4.0 license" (verified, CLDF version). The original site did
  not answer; older releases were reported as CC BY-SA: sources may disagree.
- Status here: MAY BE INCLUDED in the CLDF version (confirm on the original site).

### D11. PanLex
- Maintainer: PanLex (a project of a US foundation).
- Link: https://panlex.org/license/
- Contains: word-to-word translations for thousands of language varieties, compiled from dictionaries.
- Licence: "Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License"; "Commercial use
  of these materials is permitted only by obtaining written permission from PanLex" (verified).
  Note: older releases were described as CC0; the page read today says NC-SA.
- Status here: KEY ONLY.

### D12. Intercontinental Dictionary Series
- Maintainer: CLLD.
- Link: https://ids.clld.org/
- Contains: word lists of 1,310 entries per language in 22 chapters, several hundred languages.
- Licence: "Creative Commons Attribution 4.0 International License" (verified).
- Status here: MAY BE INCLUDED.

### D13. ASJP
- Maintainer: CLLD.
- Link: https://asjp.clld.org/
- Contains: 11,540 word lists of 40 items, 6,135 languages.
- Licence: "Creative Commons Attribution 4.0 International License" (verified).
- Status here: MAY BE INCLUDED. Forty words per language: useful as a sanity check on stems, little more.

Already known, one line each: Grambank (CC BY 4.0), Glottolog (CC BY 4.0), the Bantu morphosyntactic variation
database (licence already recorded by the project). Not re-checked here.

---

## E. Interlinear glossed text

### E1. ODIN
- Maintainer: a US university computational linguistics lab.
- Link: https://depts.washington.edu/uwcl/odin
- Contains: v2.1: "158,007 IGT instances from 2,027 documents covering 1,496 languages", harvested from
  linguistics papers; noisy.
- Licence: "Creative Commons Attribution 4.0 International (CC BY 4.0)" (verified).
- Status here: MAY BE INCLUDED.

### E2. IMTVault
- Maintainer: an open-access linguistics publisher's team.
- Link: https://github.com/cldf-datasets/imtvault
- Contains: glossed examples extracted from the publisher's open-access books (first release 40,000 examples,
  280 languages; later versions over 1,000 languages by one count), as CLDF tables.
- Licence: "CC-BY-4.0 license" (verified, repository).
- Status here: MAY BE INCLUDED.

### E3. GlossLM corpus
- Maintainer: a US university lab.
- Link: https://huggingface.co/datasets/lecslab/glosslm-corpus
- Contains: 451,108 glossed lines pooled from six sources (ODIN, IMTVault, the 2023 shared task and others),
  about 1,800 languages by the paper.
- Licence: card "apache-2.0" (verified); the paper says all sources are CC BY 4.0 (secondary). The shared-task
  part has per-language licences (C5), so the card's single label deserves a check.
- Status here: MAY BE INCLUDED for the ODIN and IMTVault parts; the rest per source.

### E4. Pangloss Collection
- Maintainer: a French national research laboratory.
- Link: https://pangloss.cnrs.fr/ (refused my request)
- Contains: recordings with transcriptions, many with glosses and translations, of several hundred rare
  languages.
- Licence: "largely under a Creative Commons licence", set per item (secondary; a project poster names CC
  BY-NC-SA). Licence not verified.
- Status here: KEY ONLY / UNCLEAR per item.

### E5. ELAR
- Maintainer: Endangered Languages Archive (Berlin).
- Link: https://www.elararchive.org/ (refused my request)
- Contains: documentation deposits for hundreds of endangered languages.
- Licence: no open licence; three access levels (open, registered user, restricted) after agreeing to the
  archive's terms (secondary). Licence not verified.
- Status here: READ ONLY / UNCLEAR.

### E6. PARADISEC
- Maintainer: an Australian university consortium.
- Link: https://www.paradisec.org.au/deposit/access-conditions/
- Contains: recordings and texts, mostly Pacific and South-East Asian languages.
- Licence: metadata "Creative Commons Attribution-NonCommercial-ShareAlike 4.0"; data for "private scholarly
  research ... not for profit"; "Distribution to third parties is prohibited"; "the data themselves cannot be
  included in models" (verified).
- Status here: READ ONLY (not even a publishable key).

---

## F. African-language hubs and communities

### F1. Masakhane
- Link: https://www.masakhane.io/
- What: a grassroots research community, "over 1,000 participants from 30 African countries"; projects on
  translation, named entities, word classes, question answering. Joining is open (chat group, mailing list);
  it asks outside groups for long-term relations and rejects "parachute research".
- Licence: none for the community as a whole; per dataset (its translation set is non-commercial, A20;
  MasakhaPOS and MasakhaNER 2.0 already known as non-commercial).
- Status here: a partner to approach; data per dataset, mostly KEY ONLY.

### F2. SADiLaR
- Link: https://repo.sadilar.org/
- What: South Africa's national language-resource centre; repository with licence fields per record (the Nguni
  and Setswana corpora already known; ZulMorph, C14).
- Status here: per record; several are CC BY or Apache: MAY BE INCLUDED where so.

### F3. Lacuna Fund language datasets
- Link: https://lacunafund.org/datasets/language/
- What: 31 funded language datasets, among them a Kenyan languages corpus, text and speech sets for East
  Africa, parallel corpora for Kenya's indigenous languages and Swahili, Portuguese-Emakhuwa, Mozambican
  languages, Bemba, word-class and named-entity sets for African languages.
- Licence: the page says "Access & licensing: Open" without naming a licence (verified); each dataset sets its
  own.
- Status here: per dataset; check each. A good hunting ground for Bantu text outside the Bible.

### F4. AfricaNLP workshop
- Link: https://africanlp.masakhane.io/
- What: the yearly workshop of the community; the page read lists editions up to 2023 (later editions exist but
  were not on that page).
- Status here: a venue for presenting the work and meeting data owners.

### F5. Lanfrica
- Link: https://lanfrica.com/
- What: a catalogue linking to African language datasets, models and papers hosted elsewhere; it does not set
  licences.
- Status here: a finding aid; licences on the linked resources. Its own terms not verified.

### F6. HausaNLP
- Link: https://github.com/hausanlp
- What: community for Hausa; a sentiment corpus for four Nigerian languages ("CC-BY-4.0"), resource lists,
  language identification for African languages.
- Status here: per repository; the sentiment set MAY BE INCLUDED but is of little use for structure.

### F7. Ghana NLP
- Link: https://ghananlp.org/
- What: open-source community for Ghanaian languages; translation tools, a 42-language speech set, benchmarks
  over 43 languages.
- Licence: none named on the page read.
- Status here: READ ONLY / UNCLEAR until a dataset's own page is checked.

### F8. Tokenizer and morphology work for African languages, 2024-2026
- Found: a comparison of subword tokenizers for Swati (2026,
  https://proceedings.mlr.press/v302/thandokuhle26a.html); a rule-based Shona analyser (C16); morpheme-aware
  tokenization with annotated data for Ge'ez-script languages (https://arxiv.org/abs/2509.08812); a study of
  what tokenizer comparisons measure, on Amharic and Hausa (https://arxiv.org/abs/2611.14818); a grammar-first
  tokenizer for agglutinative languages (https://arxiv.org/abs/2603.05883); the nine-language African treebank
  collection (C17).
- Licences: not verified for any of them (papers only).
- Status here: READ ONLY / UNCLEAR; people to write to. No shared, openly licensed Bantu segmentation
  benchmark was found: a gap this project could fill.

### F9. Already known, one line each
- FLORES-200 (CC BY-SA 4.0, see A4), MorphScore (CC BY-SA 4.0 as the project has recorded), MasakhaPOS and
  MasakhaNER 2.0 (non-commercial: keys only), SADiLaR Nguni and Setswana corpora (CC BY as recorded), GlotUDHR
  (collection CC0 as recorded). Not re-checked here.

---

## (a) Best candidates to include

| Resource | Licence | What it would give the project |
|---|---|---|
| eBible corpus, cleared translations only (B1) | per translation: public domain, CC0, CC BY, CC BY-SA | the base parallel text, with a licence per text and a default that leaves restricted ones out |
| SMOL + GATITOS (A5) | CC BY 4.0 | non-Bible parallel sentences and a 4,000-entry word list in about 239 languages |
| TICO-19 (A7) | CC0 | 3,071 sentences in 36 languages incl. Swahili, Zulu; no conditions at all |
| Tatoeba (A2) | CC BY 2.0 FR | short everyday sentences in hundreds of languages |
| African Storybook + StoryWeaver, CC BY stories (A15, A16) | CC BY 4.0 (per story) | simple narrative text in many African and Indian languages, translated story by story |
| ODIN + IMTVault (E1, E2) | CC BY 4.0 | glossed examples for over 1,000 languages: morpheme cuts with labels, straight from grammars |
| WALS, AUTOTYP, APiCS (D1, D2, D5) | CC BY 4.0 | expected word order, agreement and morphology type per language, to compare with what we learn |
| Lexibank, Concepticon, IDS, ASJP, CLICS (D7-D9, D12, D13) | CC BY 4.0 | stems per concept for thousands of varieties; a check on learned stems |
| UniSegments, CC BY / CC BY-SA parts (C6) | per resource | morpheme segmentation in up to 46 languages |
| UniMorph (C1) | CC BY-SA 3.0 (share-alike) | inflection tables for 169 languages |
| UD treebanks, CC BY / CC BY-SA ones (C3) | per treebank, mostly CC BY-SA 4.0 (share-alike) | word class, features, agreement and word order for 150+ languages |
| Wiktionary via Wiktextract (C9) | CC BY-SA 4.0 (share-alike) | forms, inflection tables and morpheme etymologies for thousands of languages |

Share-alike rows: keep them in a separately licensed part of the output, so the rest can stay CC BY or CC0.

## (b) Best answer keys

| Resource | Licence | What it scores |
|---|---|---|
| FLORES+ (A4) | CC BY-SA 4.0, "should not be used as training data" | how much of fresh running text our word lists and cuts cover, 231 varieties |
| SIGMORPHON 2022 segmentation (C4) | CC BY-SA 3.0 | morpheme cuts, nine languages |
| UniSegments, NC parts (C6) | CC BY-NC(-SA) | morpheme cuts |
| UD treebanks with NC licences (C3) | CC BY-NC-SA | word order, agreement |
| Helsinki Corpus of Swahili (C13) | academic, non-commercial | Swahili morphology (needs an academic login) |
| Kinyarwanda analyser (C15) | academic and non-commercial | Kinyarwanda cuts |
| PanLex (D11) | CC BY-NC-SA 4.0 | stem-to-meaning pairs in rare languages |
| MAFAND-MT and Bloom Library set (A20, A17) | CC BY-NC 4.0 / mixed, non-commercial | whether structure learned on the Bible holds on news and children's text |

## (c) Legally risky, avoid

| Resource | Reason |
|---|---|
| JW300 (A12) | built from a site whose terms bar text mining; permission was asked and denied; withdrawn; copies still circulate |
| Johns Hopkins Bible corpus, full Parallel Bible Corpus, 1000Langs crawler (B2, B3, B6) | scraped Bible text, many translations under copyright, no licence; the crawler may break site terms |
| sPBC and similar "research only" Bible slices (B4) | maintainers state they hold no rights and that parts may not be redistributed |
| "Bible in 100 languages" under its CC0 label (B5) | the label is the compiler's; rights of single translations not shown |
| Quran translations from Tanzil (A19) | non-commercial only, and redistribution of the set is barred |
| "The Little Prince" translation sets (A21) | each translation has its own, mostly live, copyright |
| CCMatrix, CCAligned, NLLB mined bitext, Lego-MT data (A8, A9, A11) | web-mined text of unknown owners; a collection licence does not clear it for republication |
| OpenSubtitles (in OPUS) | subtitles of films under copyright; terms not verified |
| PARADISEC, ELAR (E5, E6) | access agreements forbid passing data on; PARADISEC also bars inclusion in models |
| Tools or lexicons with no licence (Shona analyser, C16) | no licence means all rights reserved |

## (d) Could not verify

- OPUS per-corpus licence pages (the addresses tried returned errors): CCMatrix, OpenSubtitles, wikimedia,
  bible-uedin, JW300's own page; OPUS's legal page.
- JW300: no primary statement from OPUS or the rights holder was found; status rests on two secondary sources.
- Johns Hopkins Bible corpus: how it is shared (the paper's copyright passage could not be read).
- Parallel Bible Corpus: its repository and current access terms.
- UN Parallel Corpus: the disclaimer's full text (page refused).
- StoryWeaver's own terms page and bulk-download rules; the one report of CC BY-NC-ND titles.
- Global Digital Library and Bloom Library site-level terms (pages need a browser or returned errors).
- Apertium and GiellaLT licences (believed GPL / per repository; not seen on a page).
- kaikki.org: no licence statement on its pages; CC BY-SA is inherited from Wiktionary, not stated there.
- DErivBase (secondary only); UniSegments 1.5's licence list; the per-language licences of the 2023 glossing
  task.
- URIEL+ licence; the 2026 African treebank collection's data licence and language list.
- Pangloss and ELAR terms (pages refused).
- Lanfrica's and Ghana NLP's terms; licences of the individual Lacuna Fund datasets.
- Tatoeba: whether part of the sentences are CC0 (the terms page read names only CC BY 2.0 FR as default).
- NorthEuraLex's original site (no answer); PanLex's earlier CC0 releases.
- Open morphological resources for Luganda, Chichewa, Kikuyu, Sesotho: none found.
- A 2026 multilingual New Testament translation corpus seen in search results (https://arxiv.org/abs/2602.09724):
  not opened.
- WALS language count, and all "already known" items: not re-checked.
