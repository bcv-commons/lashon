# Methods and prior work: learning language structure from parallel text

Compiled 2026-12-11 by web search and by opening the pages named.

How entries were checked:

- **Links**: every paper link below was opened and its page title matched the title given here, unless the entry says otherwise.
- **Code licences**: read from the repository (GitHub's licence field, the LICENSE file or the README). "No licence stated" means the repository was opened and GitHub reports no licence and the README names none: legally that means all rights reserved until the authors say otherwise.
- **Summaries**: taken from abstracts and search excerpts; full papers were mostly not read. Figures are quoted only where an abstract or excerpt gave them.
- **Use here** is one of: METHOD TO ADOPT, BASELINE TO COMPARE AGAINST, EVALUATION REFERENCE, BACKGROUND ONLY.

---

## 1. Unsupervised / minimally supervised morphological segmentation

**1.1 Morfessor 2.0 (Morfessor Baseline)** — Virpioja, Smit, Grönroos, Kurimo (Aalto University), 2013.
Code: https://github.com/aalto-speech/morfessor (paper link not checked).
Minimum-description-length segmentation of a word list into morphs, unsupervised or with a few annotated words. The standard classic baseline.
Code licence: BSD-2-Clause. Data: none.
Use here: BASELINE TO COMPARE AGAINST

**1.2 Morfessor FlatCat** — Grönroos, Virpioja, Smit, Kurimo, 2014.
Paper: https://aclanthology.org/C14-1111/ · Code: https://github.com/aalto-speech/flatcat
Hidden-Markov-model variant that labels morphs as prefix / stem / suffix and supports semi-supervised training. The closest Morfessor variant to a labelled prefix / stem / suffix cut.
Code licence: BSD-2-Clause.
Use here: BASELINE TO COMPARE AGAINST

**1.3 Morfessor EM+Prune** — Grönroos, Virpioja, Kurimo, 2020.
Paper: https://aclanthology.org/2020.lrec-1.486/ · Code: https://github.com/Waino/morfessor-emprune
Expectation-maximisation plus pruning training for a unigram subword model with the Morfessor cost function.
Code licence: BSD-2-Clause.
Use here: BASELINE TO COMPARE AGAINST

**1.4 MorphAGram** — Eskander, Callejas, Nichols, Klavans, Muresan (Columbia University), 2020.
Paper: https://aclanthology.org/2020.lrec-1.879/ · Code: https://github.com/rnd2110/MorphAGram
Framework for unsupervised and minimally supervised segmentation built on Adaptor Grammars (the classic Bayesian baseline of Johnson, Griffiths and Goldwater, 2007); linguistic knowledge can be seeded as grammar rules or affix lists.
Code licence: no licence stated in the repository.
Use here: BASELINE TO COMPARE AGAINST (the seeded-knowledge idea is close to a per-family configuration)

**1.5 SIGMORPHON 2022 Shared Task on Morpheme Segmentation** — Batsuren et al., 2022.
Paper: https://aclanthology.org/2022.sigmorphon-1.11/ · Data and scorer: https://github.com/sigmorphon/2022SegmentationST
Word-level segmentation in 9 languages (5 million words) and sentence-level segmentation in 3; best word-level system averaged 97.29 % F1; best sentence-level systems beat BPE, unigram LM and Morfessor2 baselines by about 30 points. Gold data, predictions and the evaluation script are released.
Data licence: CC BY-SA 3.0 (stated in the README, inherited from Wiktionary). Code licence: none stated.
Use here: EVALUATION REFERENCE (scorer and canonical-segmentation format; none of the 9 languages is Bantu)

**1.6 Neural Morphological Analysis: Encoding-Decoding Canonical Segments** — Kann, Cotterell, Schütze, 2016.
Paper: https://aclanthology.org/D16-1097/
Encoder-decoder model for canonical segmentation (segments restored to their underlying form, not just cut points in the surface string). Supervised.
Use here: BACKGROUND ONLY (defines the canonical vs. surface distinction a kit has to choose between)

**1.7 A Joint Model of Orthography and Morphological Segmentation** — Cotterell, Vieira, Schütze, 2016.
Paper: https://aclanthology.org/N16-1080/
Introduces canonical segmentation as a task and models spelling changes at morpheme boundaries jointly with the cut.
Use here: BACKGROUND ONLY

**1.8 Byte Pair Encoding is Suboptimal for Language Model Pretraining** — Bostrom, Durrett, 2020.
Paper: https://aclanthology.org/2020.findings-emnlp.414/
Compares BPE and unigram-LM tokenisation; unigram LM recovers units closer to morphology and gives equal or better downstream results.
Use here: BACKGROUND ONLY

**1.9 Superbizarre Is Not Superb: Derivational Morphology Improves BERT's Interpretation of Complex Words** — Hofmann, Pierrehumbert, Schütze, 2021.
Paper: https://aclanthology.org/2021.acl-long.279/
Shows that morphologically correct segmentation of derived words helps a pretrained model more than its own WordPiece cut.
Use here: BACKGROUND ONLY

**1.10 MorphScore** — Arnett and Bergen 2025; Arnett et al. 2025.
Papers: https://aclanthology.org/2025.coling-main.441/ ("Why do language models perform worse for morphologically complex languages?") and https://arxiv.org/abs/2507.06378 ("Evaluating Morphological Alignment of Tokenizers in 70 Languages") · Code: https://github.com/catherinearnett/morphscore · Data: https://huggingface.co/datasets/catherinearnett/morphscore
Scores how often a tokenizer's boundaries fall on morpheme boundaries, with treebank-derived items for about 70 languages.
Code licence: no licence stated in the GitHub repository. Data licence: CC BY-SA 4.0 (Hugging Face dataset tag).
Use here: EVALUATION REFERENCE

---

## 2. Morphology or grammar learned from parallel text or word alignments

**2.1 Inducing Multilingual Text Analysis Tools via Robust Projection across Aligned Corpora** — Yarowsky, Ngai, Wicentowski, 2001.
Paper: https://aclanthology.org/H01-1035/
The founding annotation-projection paper: taggers, chunkers and morphological analysers for a new language induced by projecting English annotation through word alignments, with noise-robust training. Includes Bible-based experiments.
Use here: METHOD TO ADOPT (the general scheme: analysed source, alignment, robust projection)

**2.2 If all you have is a bit of the Bible: Learning POS taggers for truly low-resource languages** — Agić, Hovy, Søgaard, 2015.
Paper: https://aclanthology.org/P15-2044/
Part-of-speech taggers for about 100 languages by projection from many source languages over Bible text.
Use here: BASELINE TO COMPARE AGAINST

**2.3 Cross-Lingual Morphological Tagging for Low-Resource Languages** — Buys, Botha, 2016.
Paper: https://aclanthology.org/P16-1184/
Projects fine-grained morphological tags across word alignments and trains a tagger on the projected tags.
Use here: BASELINE TO COMPARE AGAINST

**2.4 Word Order Typology through Multilingual Word Alignment** — Östling, 2015.
Paper: https://aclanthology.org/P15-2034/
Word-order features read off New Testament translations (986 languages in the related 2014 abstract) through alignment and projected annotation; agreement with WALS reported at roughly 85-95 % depending on the feature.
Use here: METHOD TO ADOPT (direct precedent for a word-order layer; WALS agreement is the comparison figure)

**2.5 Creating a massively parallel Bible corpus (Parallel Bible Corpus, PBC)** — Mayer, Cysouw, 2014.
Paper: https://aclanthology.org/L14-1215/
The verse-aligned Bible corpus behind most "massively parallel" typology work. Texts keep their publishers' copyright; the corpus is shared on request, not openly redistributed (data licence not verified on a project page).
Use here: BACKGROUND ONLY

**2.6 Past, Present, Future: A Computational Investigation of the Typology of Tense in 1000 Languages (SuperPivot)** — Asgari, Schütze, 2017.
Paper: https://aclanthology.org/D17-1011/
Finds surface markers of tense in 1,000+ languages by projecting from a few "pivot" languages with overt marking, through the parallel Bible corpus, without target-language annotation.
Code/data licence: not verified.
Use here: METHOD TO ADOPT (feature discovery through an overtly marked source; here the analysed Hebrew / Greek plays the pivot)

**2.7 Learning Morphosyntactic Analyzers from the Bible via Iterative Annotation Projection across 26 Languages** — Nicolai, Yarowsky, 2019.
Paper: https://aclanthology.org/P19-1172/
Projects English morphosyntactic information onto 26 Bible translations and builds inflectional lexica by an iterative discover / constrain / train loop; covers number, tense and case for nouns and verbs; double-digit relative error reductions over the initial system.
Use here: METHOD TO ADOPT (the loop between alignment and analysis) and BASELINE TO COMPARE AGAINST

**2.8 Fine-grained Morphosyntactic Analysis and Generation Tools for More Than One Thousand Languages** — Nicolai et al., 2020.
Paper: https://aclanthology.org/2020.lrec-1.488/
Scales the 2.7 approach to 1,000+ Bible languages and releases analysers / generators. Release location and licence: not verified.
Use here: BASELINE TO COMPARE AGAINST (the nearest published thing to per-language tools from the Bible)

**2.9 The Johns Hopkins University Bible Corpus: 1600+ Tongues for Typological Exploration** — McCarthy et al., 2020.
Paper: https://aclanthology.org/2020.lrec-1.352/
Verse-aligned Bible corpus in 1,600+ languages built for typological study. Data distribution terms: not verified (copyrighted texts; not openly redistributed as far as the search showed).
Use here: BACKGROUND ONLY

**2.10 Unsupervised Multilingual Learning for Morphological Segmentation** — Snyder, Barzilay, 2008.
Paper: https://aclanthology.org/P08-1084/
Bayesian model that segments two languages jointly from short parallel phrases (Hebrew, Arabic, Aramaic, English Bible phrases), using shared "abstract morphemes" across the pair.
Use here: BACKGROUND ONLY (earliest proof that a parallel text improves a cut)

**2.11 Unsupervised Bilingual Morpheme Segmentation and Alignment with Context-rich Hidden Semi-Markov Models** — Naradowsky, Toutanova, 2011.
Paper: https://aclanthology.org/P11-1090/
Learns the segmentation of one side and its morpheme-level alignment to the other side jointly.
Use here: BASELINE TO COMPARE AGAINST (part-to-part alignment learned with the cut)

**2.12 Unsupervised Stem-based Cross-lingual Part-of-Speech Tagging for Morphologically Rich Low-Resource Languages** — Eskander et al., 2022.
Paper: https://aclanthology.org/2022.naacl-main.298/
Aligns and projects on stems (from unsupervised segmentation) in place of whole words. Supports stems-only alignment for morphologically rich targets.
Use here: METHOD TO ADOPT (independent support for stem-level alignment)

**2.13 SIGMORPHON 2020 Task 2 (Unsupervised Morphological Paradigm Completion) and 2021 Task 2 (Unsupervised Morphological Paradigm Clustering)** — Kann et al. 2020; Wiemerslage et al. 2021.
Papers: https://aclanthology.org/2020.sigmorphon-1.3/ and https://aclanthology.org/2021.sigmorphon-1.8/
Paradigms induced from raw Bible text (2020: plus a lemma list; 2021: cluster the forms of one lexeme). Data licences: not verified.
Use here: EVALUATION REFERENCE (task definitions and scoring for "which forms belong to one stem")

**2.14 The taggedPBC: Annotating a massive parallel corpus for crosslinguistic investigations** — Ring, 2025.
Paper: https://arxiv.org/abs/2505.12560 · Code and data: https://github.com/lingdoc/taggedPBC
Part-of-speech tags projected through word alignment onto Bible verses in more than 1,940 languages, with code to extract measures; extracted features reported to agree with word-order classes in typological databases.
Licence: CC BY-NC-SA 4.0, research use only (README); verse texts stay with their copyright holders.
Use here: BASELINE TO COMPARE AGAINST (non-commercial: compare, do not build on)

**2.15 A Crosslingual Investigation of Conceptualization in 1335 Languages (Conceptualizer)** — Liu et al., 2023.
Paper: https://aclanthology.org/2023.acl-long.726/
Aligns concepts across 1,335 languages through the parallel Bible corpus by forward / backward association statistics on character n-grams, with no word alignment or segmentation of the target.
Code/data licence: not verified.
Use here: METHOD TO ADOPT (translation-equivalent discovery of stems without a prior cut)

---

## 3. Automatic typology and grammar description

**3.1 Automatic Extraction of Rules Governing Morphological Agreement** — Chaudhary et al., 2020.
Paper: https://aclanthology.org/2020.emnlp-main.422/ · Code: https://github.com/Aditi138/LASE-Agreement
Learns decision trees over dependency-parsed text that state when two words must agree in gender, number, person or case; readable rules, evaluated against expert rules; also tried with projected annotation for low-resource languages.
Code licence: no licence stated.
Use here: METHOD TO ADOPT (rule form and the way of scoring extracted agreement rules)

**3.2 AutoLEX: An Automatic Framework for Linguistic Exploration** — Chaudhary, Sheikh, Mortensen, Anastasopoulos, Neubig, 2022.
Paper: https://arxiv.org/abs/2203.13901 · Code: https://github.com/neulab/autolex
Generalises 3.1: a linguistic question (word order, agreement, case marking) is posed as a classification task over analysed text and answered by an interpretable model whose rules are shown with examples; checked with language experts.
Code licence: no licence stated.
Use here: METHOD TO ADOPT (closest published design for "rules as readable, evidence-linked output")

**3.3 Grambank** — Skirgård et al., 2023.
Data: https://github.com/grambank/grambank · Site: https://grambank.clld.org (paper: Science Advances, DOI 10.1126/sciadv.adg6175; the publisher page blocked automated reading).
195 grammatical features coded by hand for more than 2,400 languages, in CLDF form.
Data licence: CC BY 4.0.
Use here: EVALUATION REFERENCE (answer key for induced features; also a ready feature list)

**3.4 WALS (World Atlas of Language Structures), CLDF edition** — Dryer, Haspelmath (eds.).
Data: https://github.com/cldf-datasets/wals
The classic typological database; word-order chapters are the usual answer key for induced word order.
Data licence: CC BY 4.0.
Use here: EVALUATION REFERENCE

**3.5 SIGTYP 2020 Shared Task: Prediction of Typological Features** — Bjerva et al., 2020.
Paper: https://aclanthology.org/2020.sigtyp-1.1/ · Data: https://github.com/sigtyp/ST2020
Predict missing WALS features of a language from its other features and metadata.
Licence: none stated in the repository.
Use here: BACKGROUND ONLY (predicts from other features, not from text; shows how strong such priors are)

**3.6 URIEL and lang2vec; URIEL+** — Littell et al. 2017; Khan et al. 2024.
Papers: https://aclanthology.org/E17-2002/ and https://arxiv.org/abs/2409.18472 · Code: https://github.com/antonisa/lang2vec
Languages as typological, geographic and phylogenetic vectors, compiled from WALS and other databases; URIEL+ widens coverage.
Licence: CC BY-SA 4.0 (lang2vec repository).
Use here: EVALUATION REFERENCE (neighbour lookup and a prior for languages without evidence)

**3.7 Learning Language Representations for Typology Prediction** — Malaviya, Neubig, Littell, 2017.
Paper: https://aclanthology.org/D17-1268/
Trains one translation system from 1,017 Bible languages into English and predicts missing typological features from the learned language vectors.
Use here: BASELINE TO COMPARE AGAINST

**3.8 Language Embeddings Sometimes Contain Typological Generalizations** — Östling, Kurfalı, 2023.
Paper: https://arxiv.org/abs/2301.08115
Tests on a Bible corpus of 1,000+ languages whether learned language representations hold typological facts; finds they do for some features (notably word order) when evaluation controls for related languages.
Use here: EVALUATION REFERENCE (the evaluation discipline: hold out whole families)

**3.9 A Benchmark for Learning to Translate a New Language from One Grammar Book (MTOB)** — Tanzer et al., 2023 (ICLR 2024).
Paper: https://arxiv.org/abs/2309.16575 · Code: https://github.com/lukemelas/mtob
Kalamang-English translation from one grammar book, a word list and a small parallel set.
Code licence: MIT. Data: distributed in protected form inside the repository; terms for the grammar book not verified.
Use here: EVALUATION REFERENCE

**3.10 Can LLMs Really Learn to Translate a Low-Resource Language from One Grammar Book?** — Aycock et al., 2024.
Paper: https://arxiv.org/abs/2409.19151
Finds that most of the MTOB gain comes from the book's parallel examples, not its grammatical explanations; typological feature summaries help on linguistic tasks.
Use here: BACKGROUND ONLY (a caution: structured facts and examples carry more than prose)

**3.11 Hire a Linguist!: Learning Endangered Languages in LLMs with In-Context Linguistic Descriptions (LingoLLM)** — Zhang et al., 2024.
Paper: https://arxiv.org/abs/2402.18025
Feeds an LLM a dictionary, a morphological analyser's output and a grammar description to translate and process endangered languages.
Use here: BACKGROUND ONLY (shows the consumer of a per-language kit: analyser + lexicon + grammar in a prompt)

**3.12 From MTEB to MTOB: Retrieval-Augmented Classification for Descriptive Grammars** — Kornilov, Shavrina, 2024.
Paper: https://arxiv.org/abs/2411.15577
LLMs answer WALS / Grambank-style feature questions by retrieving passages from descriptive grammars.
Use here: BACKGROUND ONLY

**3.13 Can LLMs Help Create Grammar?: Automating Grammar Creation for Endangered Languages with In-Context Learning** — Spencer, Kongborrirak, 2025.
Paper: https://aclanthology.org/2025.coling-main.681/
An LLM writes grammar rules and lexical entries (a formal XLE grammar) for Moklen from a bilingual dictionary and a few parallel sentences.
Use here: BACKGROUND ONLY

**3.14 LingGym: How Far Are LLMs from Thinking Like Field Linguists?** — 2025 (authors: see paper).
Paper: https://arxiv.org/abs/2511.00343
Benchmark built from glossed examples and descriptions in 18 reference grammars, testing whether LLMs can reason about unseen languages' structure.
Use here: EVALUATION REFERENCE

**3.15 AGGREGATION project: grammar inference from interlinear glossed text** — Howell, Bender, 2022 (and University of Washington theses).
Paper: https://aclanthology.org/2022.nejlt-1.3/ · Project: https://depts.washington.edu/uwcl/aggregation · Grammar Matrix: https://github.com/delph-in/matrix
Infers word order, case system, agreement and morphotactics from glossed text and emits a machine-readable grammar specification, from which an implemented grammar is generated.
Licence: Grammar Matrix repository carries a licence GitHub does not classify (not read); inference code licence not verified.
Use here: METHOD TO ADOPT (the idea of a per-language specification file inferred from data, then checked by running it)

**3.16 Modeling Language Variation and Universals: A Survey on Typological Linguistics for NLP** — Ponti et al., 2019.
Paper: https://aclanthology.org/J19-3005/
Survey of typological databases, automatic feature induction (including from parallel text) and their use.
Use here: BACKGROUND ONLY

---

## 4. Bantu

**4.1 KinyaBERT: a Morphology-aware Kinyarwanda Language Model** — Nzeyimana, Niyongabo Rubungo, 2022.
Paper: https://aclanthology.org/2022.acl-long.367/ · Code: https://github.com/anzeyimana/kinyabert-acl2022
Two-tier model that encodes a word from its analysed morphemes (stem, affixes, tags) rather than from BPE pieces. The analyser was not part of this release.
Code licence: MIT.
Use here: BACKGROUND ONLY (evidence that a correct Bantu cut pays off downstream)

**4.2 MorphoKIN: Kinyarwanda morphological analyzer and synthesizer** — Nzeyimana.
Code: https://github.com/anzeyimana/morphokin
The rule-based analyser / generator behind 4.1, distributed as a container.
Licence: GitHub marks the repository MIT, but the README says the analyser needs a free licence key that is "only allowed for academic and non-commercial use". Treat as non-commercial until the terms are read.
Use here: EVALUATION REFERENCE (a full verb-slot analysis of one Bantu language; answer key only)

**4.3 Canonical and Surface Morphological Segmentation for Nguni Languages** — Moeng et al., 2021.
Paper: https://arxiv.org/abs/2104.00767 · Code: https://github.com/TumiMoeng/MORPH_SEGMENT
Supervised (sequence-to-sequence, CRF) and unsupervised segmenters for isiNdebele, isiXhosa, isiZulu, siSwati on the corpus of 4.6.
Code licence: MIT.
Use here: BASELINE TO COMPARE AGAINST

**4.4 Subword Segmental Language Modelling for Nguni Languages** — Meyer, Buys, 2022.
Paper: https://aclanthology.org/2022.findings-emnlp.494/
A language model that learns its own subword segmentation during training; the learned units are compared with morphemes.
Code licence: not verified.
Use here: BASELINE TO COMPARE AGAINST

**4.5 Ukwabelana - An open-source morphological Zulu corpus** — Spiegler, van der Spuy, Flach, 2010.
Paper: https://aclanthology.org/C10-1115/
Zulu word list with labelled morphological analyses plus a small tagged corpus. Download location and licence: not verified.
Use here: EVALUATION REFERENCE

**4.6 Linguistically enriched corpora for conjunctively written South African languages (isiNdebele, isiXhosa, isiZulu, Siswati)** — Gaustad, Puttkammer (CTexT / SADiLaR), 2022.
Data: https://hdl.handle.net/20.500.12185/546 (data paper DOI 10.1016/j.dib.2022.107994, not opened).
Hand-corrected morpheme segmentation with labels, part of speech and lemma for four Nguni languages; parallel government text.
Data licence: CC BY 4.0 (stated on the repository record).
Use here: EVALUATION REFERENCE (best open labelled-morpheme answer key in the family)

**4.7 ZulMorph** — Bosch, Pretorius.
Demo and documentation: https://portal.sadilar.org/FiniteState/demo/zulmorph/doc.html
Finite-state analyser for Zulu (lexc / xfst, compiles with Foma) with tags for verb slots (subject concord, object concord, root, extensions, final vowel) and noun classes.
Licence: not verified.
Use here: EVALUATION REFERENCE (slot inventory and tag set for a Bantu verb template)

**4.8 Morphological parsing of Swahili using crowdsourced lexical resources** — Littell et al., 2014.
Paper: https://aclanthology.org/L14-1686/
Finite-state Swahili parser whose lexicon comes from a crowdsourced dictionary. Code availability and licence: not verified.
Use here: BACKGROUND ONLY

**4.9 Shona spaCy: A Morphological Analyzer for an Under-Resourced Bantu Language** — 2025 (authors: see paper).
Paper: https://arxiv.org/abs/2511.16680
Rule-based Shona pipeline (noun classes, verb morphology) inside a common NLP framework, presented as a blueprint for related languages. Licence: not verified.
Use here: BACKGROUND ONLY

**4.10 Zero-Shot Morphological Discovery in Low-Resource Bantu Languages via Cross-Lingual Transfer and Unsupervised Clustering** — Mutisya, Mugane, 2026 (preprint).
Paper: https://arxiv.org/abs/2604.22723
Noun classes found in Giriama and 15 other Bantu languages by transfer from Swahili plus clustering of embeddings, with clusters named by their dominant prefix against a Bantu prefix inventory.
Use here: BASELINE TO COMPARE AGAINST (the nearest published noun-class induction)

**4.11 Nominal Class Assignment in Swahili: A Computational Account** — Palmieri, Kogkalidis, 2024.
Paper: https://aclanthology.org/2024.clicit-1.79/
Clusters Swahili nouns by meaning and form to ask how far class membership is predictable; prefix features help moderately.
Use here: BACKGROUND ONLY

**4.12 IsiZulu noun classification based on replicating the ensemble approach for Runyankore** — 2025 (authors: see paper).
Paper: https://aclanthology.org/2025.loreslm-1.35/
Noun-class assignment for isiZulu by combining form (prefix) and meaning signals, after an earlier Runyankore system.
Use here: BASELINE TO COMPARE AGAINST

**4.13 MasakhaPOS: Part-of-Speech Tagging for Typologically Diverse African languages** — Dione et al., 2023.
Paper: https://aclanthology.org/2023.acl-long.609/
Hand-tagged part-of-speech data for 20 African languages, several of them Bantu. Data licence: not verified here.
Use here: EVALUATION REFERENCE

Not found: an open Luganda morphological analyser or segmenter, and an open multi-language resource of Bantu verb templates (see "Could not verify").

---

## 5. Word alignment tools, evaluation, confidence

**5.1 eflomal** — Östling, Tiedemann, 2016.
Code: https://github.com/robertostling/eflomal (paper "Efficient word alignment with Markov Chain Monte Carlo": link not checked).
Bayesian IBM-style aligner with Gibbs sampling; fast, low memory, strong on small parallel texts.
Code licence: GPL-3.0 (matters if code is linked rather than called as a program).
Use here: BASELINE TO COMPARE AGAINST (and the usual workhorse for Bible-sized data)

**5.2 fast_align** — Dyer, Chahuneau, Smith, 2013.
Paper: https://aclanthology.org/N13-1073/ · Code: https://github.com/clab/fast_align
Reparameterised IBM Model 2; the standard fast statistical baseline.
Code licence: Apache-2.0.
Use here: BASELINE TO COMPARE AGAINST

**5.3 SimAlign** — Jalili Sabet, Dufter, Yvon, Schütze, 2020.
Paper: https://aclanthology.org/2020.findings-emnlp.147/ · Code: https://github.com/cisnlp/simalign
Alignments from multilingual embeddings without parallel training data. Depends on the language being covered by the pretrained model.
Code licence: MIT.
Use here: BASELINE TO COMPARE AGAINST

**5.4 AWESOME-align** — Dou, Neubig, 2021.
Paper: https://aclanthology.org/2021.eacl-main.181/ · Code: https://github.com/neulab/awesome-align
Fine-tunes multilingual BERT on parallel text for alignment.
Code licence: BSD-3-Clause.
Use here: BASELINE TO COMPARE AGAINST

**5.5 WSPAlign** — Wu et al., 2023.
Paper: https://aclanthology.org/2023.acl-long.621/ · Code: https://github.com/qiyuw/WSPAlign
Alignment as span prediction, pre-trained on weakly supervised data.
Licence: CC BY-NC-SA 4.0 (LICENSE file): non-commercial.
Use here: BASELINE TO COMPARE AGAINST

**5.6 BinaryAlign: Word Alignment as Binary Sequence Labeling** — Latouche et al., 2024.
Paper: https://arxiv.org/abs/2407.12881
Supervised aligner that classifies, for each source word, every target token as aligned or not. Code licence: not verified.
Use here: BACKGROUND ONLY

**5.7 TransAlign: Machine Translation Encoders are Strong Word Aligners, Too** — 2025 (authors: see paper).
Paper: https://arxiv.org/abs/2510.27337
Uses a translation model's encoder as the aligner, evaluated on alignment and on label projection for lower-resource languages. Code licence: not verified.
Use here: BACKGROUND ONLY

**5.8 Meeting the Needs of Low-Resource Languages: The Value of Automatic Alignments via Pretrained Models** — Ebrahimi et al., 2023.
Paper: https://aclanthology.org/2023.eacl-main.280/
Hand-aligned evaluation data for low-resource languages; finds embedding-based aligners useful but statistical aligners still a strong option there.
Data licence: not verified.
Use here: EVALUATION REFERENCE

**5.9 Graph Algorithms for Multiparallel Word Alignment** — Imani et al., 2021.
Paper: https://aclanthology.org/2021.emnlp-main.665/
Improves pairwise alignments by using the other translations of the same verse: alignments across many languages form a graph, and missing or wrong edges are predicted from it.
Code licence: not verified.
Use here: METHOD TO ADOPT (alignment repair and a link-trust signal from agreement across editions, with no gold data)

**5.10 Confidence Measure for Word Alignment** — Huang, 2009.
Paper: https://aclanthology.org/P09-1105/
Link-level and sentence-level confidence from alignment posterior probabilities; used to pick reliable links from several aligners' outputs.
Use here: METHOD TO ADOPT (classic baseline for a per-link trust value)

**5.11 SilverAlign: MT-Based Silver Data Algorithm For Evaluating Word Alignment** — 2022 (authors: see paper).
Paper: https://arxiv.org/abs/2210.06207
Builds silver evaluation data from machine translation and minimal pairs; scores on it correlate with gold benchmarks in 9 language pairs.
Use here: METHOD TO ADOPT (evaluation without a hand-made reference; related to planted-error checks)

**5.12 Evaluating large language models with a word-level translation alignment task between Ancient Greek and English** — Nadel, Crane, 2025.
Paper: https://www.cambridge.org/core/product/4DABC9D5270B5662552B5BD8D8EC527D/core-reader (link from search results; page not opened).
Tests four LLMs as word aligners for Ancient Greek-English and fine-tunes open models on LLM-made alignments.
Use here: BACKGROUND ONLY (the one LLM-as-aligner study found; close to the source side used here)

---

## 6. Interlinear glossed text and glossing models

**6.1 ODIN (Online Database of Interlinear Text)** — Lewis, Xia 2010; Xia et al. 2014 ("Enriching ODIN", https://aclanthology.org/L14-1055/).
Data: https://depts.washington.edu/uwcl/odin
158,007 glossed examples from 2,027 documents covering 1,496 languages (v2.1), harvested from linguistics papers; plain text and Xigt form.
Data licence: CC BY 4.0 (stated on the project page).
Use here: EVALUATION REFERENCE (small per-language samples of linguists' own morpheme cuts and labels)

**6.2 Xigt (eXtensible Interlinear Glossed Text)** — Goodman et al.
Code: https://github.com/xigt/xigt
Data model and library for glossed text; ODIN's format.
Code licence: MIT.
Use here: BACKGROUND ONLY

**6.3 IMTVault** — Nordhoff, Krämer, 2022.
Paper: https://aclanthology.org/2022.ldl-1.3/ · Data: https://github.com/cldf-datasets/imtvault (also https://github.com/langsci/imtvault)
About 40,000 glossed examples in 280 languages extracted from open-access linguistics books, as CLDF and linked data.
Data licence: CC BY 4.0.
Use here: EVALUATION REFERENCE

**6.4 GlossLM** — Ginn et al., 2024.
Paper: https://aclanthology.org/2024.emnlp-main.683/ (arXiv https://arxiv.org/abs/2403.06399) · Corpus: https://huggingface.co/datasets/lecslab/glosslm-corpus
The largest compiled glossed-text corpus (ODIN, IMTVault, shared-task data and more) and a pretrained glossing model.
Corpus licence tag on Hugging Face: Apache-2.0 (component datasets keep their own terms). Code: see 6.5.
Use here: EVALUATION REFERENCE

**6.5 PolyGloss: Massively Multilingual Joint Segmentation and Glossing** — Ginn et al., 2026.
Paper: https://arxiv.org/abs/2601.10925 (link taken from the repository README; page not opened) · Code: https://github.com/lecs-lab/polygloss
Successor of GlossLM that segments and glosses in one model.
Code licence: no licence stated (the README's licence section is empty).
Use here: BASELINE TO COMPARE AGAINST (a pretrained segmenter for unseen languages)

**6.6 SIGMORPHON 2023 Shared Task on Interlinear Glossing** — Ginn et al., 2023.
Paper: https://aclanthology.org/2023.sigmorphon-1.20/ · Data and code: https://github.com/sigmorphon/2023glossingST
Glossing with and without given segmentation in seven low-resource languages; metrics at morpheme and word level.
Code licence: Apache 2.0; data: a separate licence per language in the repository.
Use here: EVALUATION REFERENCE (metrics for labelled-morpheme output)

**6.7 Can we teach language models to gloss endangered languages?** — Ginn, Hulden, Palmer, 2024.
Paper: https://arxiv.org/abs/2406.18895
LLMs gloss from in-context examples without training; example selection matters most; still below trained models.
Use here: BACKGROUND ONLY

---

## 7. Tokenizer fairness and morphology-aware tokenization

**7.1 Language Model Tokenizers Introduce Unfairness Between Languages** — Petrov, La Malfa, Torr, Bibi, 2023.
Paper: https://arxiv.org/abs/2305.15425 · Code: https://github.com/AleksandarPetrov/tokenization-fairness
The same content costs very different token counts across languages, which becomes a difference in price, latency and context.
Code licence: MIT.
Use here: EVALUATION REFERENCE (the token-premium measure)

**7.2 Do All Languages Cost the Same? Tokenization in the Era of Commercial Language Models** — Ahia et al., 2023.
Paper: https://arxiv.org/abs/2305.13707
Cost and utility differences of commercial models across languages traced to tokenisation.
Use here: BACKGROUND ONLY

**7.3 A Bit of a Problem: Measurement Disparities in Dataset Sizes Across Languages** — Arnett, Chang, Bergen, 2024.
Paper: https://arxiv.org/abs/2403.00686
"Byte premium": the same content takes different numbers of bytes by language; gives a tool to normalise. Code licence: not verified.
Use here: BACKGROUND ONLY

**7.4 MAGNET** — Ahia et al., 2024.
Paper: https://arxiv.org/abs/2407.08818
Learns segment boundaries inside a byte-level model with per-script predictors so that languages get comparable compression.
Use here: BACKGROUND ONLY

**7.5 MYTE: Morphology-Driven Byte Encoding** — Limisiewicz et al., 2024.
Paper: https://arxiv.org/abs/2403.10691
A byte encoding built from unsupervised (Morfessor) morpheme inventories in 99 languages, giving more even sequence lengths across languages. Code licence: not verified.
Use here: BACKGROUND ONLY (a consumer of per-language morpheme inventories: what a kit could feed)

**7.6 MorphBPE** — 2025 (authors: see paper).
Paper: https://arxiv.org/abs/2502.00894
BPE constrained not to merge across morpheme boundaries, with morphology-aware evaluation measures. Code licence: not verified.
Use here: BACKGROUND ONLY

**7.7 The Token Tax: Systematic Bias in Multilingual Tokenization** — Lundin et al., 2025 / AfricaNLP 2026.
Paper: https://aclanthology.org/2026.africanlp-main.10/ (arXiv https://arxiv.org/abs/2509.05486)
Ten LLMs on 16 African languages: tokens per word predicts accuracy; argues for morphology-aware tokenisation.
Use here: BACKGROUND ONLY

**7.8 Parity-Aware Byte-Pair Encoding** — Foroutan et al., 2025.
Paper: https://arxiv.org/abs/2508.04796
BPE variant whose merges favour the currently worst-compressed language; large drop in inequality with unchanged downstream results in the authors' setup.
Use here: BACKGROUND ONLY

**7.9 Tokenization Is More Than Compression** — Schmidt et al., 2024.
Paper: https://aclanthology.org/2024.emnlp-main.40/
Shows that fewer tokens does not by itself mean a better tokenizer. Useful against judging a morphological cut by unit count.
Use here: BACKGROUND ONLY

**7.10 The African Language Tax: Quantifying the Cost, Latency, and Context Penalty of Tokenizing African Languages in Frontier LLMs** — 2026 (authors: see paper).
Paper: https://arxiv.org/abs/2606.24460 (title checked; content not read).
Use here: BACKGROUND ONLY

MorphScore (1.10) is the evaluation tool of this area.

---

## 8. Existing projects close to "a per-language structured kit learned from parallel text"

**Plainly: no open project was found that publishes, per language and versioned, a learned kit combining morpheme cut with labels, noun classes, typological features, agreement and alignment-repair rules, derived from parallel text.** The pieces exist separately:

- Tools per language from the Bible: 2.7 / 2.8 (analysers and generators for 1,000+ languages; inflection only, projected from English, no versioned kit, release terms not verified).
- Annotation per language from the Bible: 2.14 taggedPBC (tags and word-order measures for 1,940+ languages; non-commercial).
- Readable rules per language: 3.2 AutoLEX (needs a parsed corpus; no parallel-text learning).
- A specification file per language inferred from data: 3.15 AGGREGATION (from glossed text, not from parallel text).

Further related resources and infrastructure:

**8.1 UniMorph 4.0** — Batsuren et al., 2022.
Paper: https://aclanthology.org/2022.lrec-1.89/ · Site: https://unimorph.github.io/ · Repository: https://github.com/unimorph/unimorph
Inflection tables in one feature schema for 180+ languages, with morpheme segmentation for some.
Licence: none stated in the master repository; per-language repositories not checked.
Use here: EVALUATION REFERENCE (and a ready feature schema for labels)

**8.2 CLDF (Cross-Linguistic Data Formats)** — CLLD / Max Planck Institute for Evolutionary Anthropology.
Specification: https://github.com/cldf/cldf
The table-based standard in which Grambank, WALS and IMTVault are published (languages, parameters, values, examples, with Glottolog codes).
Licence: Apache-2.0.
Use here: METHOD TO ADOPT (publishing the kit's feature tables in this form makes them directly comparable with Grambank / WALS)

**8.3 ParCourE: A Parallel Corpus Explorer for a Massively Multilingual Corpus** — Imani et al., 2021.
Paper: https://aclanthology.org/2021.acl-demo.8/ · Code: https://github.com/cisnlp/parcoure
Browser over word-aligned Bible translations in 1,334 languages with alignment statistics and induced lexicons.
Code licence: MIT.
Use here: BACKGROUND ONLY

**8.4 SIL NLP tooling (silnlp, machine.py)** — SIL International.
Code: https://github.com/sillsdev/silnlp and https://github.com/sillsdev/machine.py
Pipelines for Bible-translation experiments (alignment, translation models, scripture formats); machine.py is a library of text processing and alignment for low-resource languages.
Code licence: MIT (both).
Use here: BACKGROUND ONLY (scripture-format handling and aligner wrappers to reuse)

**8.5 The eBible Corpus** — Akerman et al., 2023.
Paper: https://arxiv.org/abs/2304.09919 · Data: https://github.com/BibleNLP/ebible
Verse-aligned Bible text in 1,000+ translations collected from one public source, with benchmarks.
Licence: a compilation; each translation keeps its own licence, listed per file in the repository.
Use here: BACKGROUND ONLY (an openly redistributable text base with per-edition licences recorded)

**8.6 Multilingual Bible parallel corpus** — Christodoulopoulos, Steedman.
Data: https://github.com/christos-c/bible-corpus
About 100 languages in one XML form.
Licence: CC0-1.0 (repository).
Use here: BACKGROUND ONLY

---

## (a) Closest existing work

1. Nicolai and Yarowsky 2019 and Nicolai et al. 2020 (2.7, 2.8): morphosyntactic analysers from the Bible by iterative projection, up to 1,000+ languages. Closest in aim; differs by projecting from English, covering inflection only and leaving out segmentation labels, noun classes and alignment repair.
2. Östling 2015 (2.4) and taggedPBC 2025 (2.14): word-order typology read off aligned Bible text at the scale of 1,000-2,000 languages.
3. Asgari and Schütze 2017 (2.6): discovery of grammatical markers in 1,000 languages through overtly marked pivot languages.
4. AutoLEX (3.2) and the agreement-rule extraction before it (3.1): readable, evidence-linked rules per language, but from parsed monolingual text.
5. AGGREGATION (3.15): a per-language machine-readable grammar specification inferred from data, but from glossed text.
6. No project found joins these into one versioned per-language kit; that combination appears to be new.

## (b) Most useful to adopt first

1. **Grambank and WALS as answer keys, CLDF as the publishing form** (3.3, 3.4, 8.2): CC BY 4.0 and Apache-2.0; gives every induced typological feature an external check and a standard format at once.
2. **The SADiLaR Nguni corpus** (4.6): CC BY 4.0, hand-corrected labelled morphemes for four Bantu languages; the best open check for a Bantu cut and its labels.
3. **MorphScore and the SIGMORPHON 2022 scorer** (1.10, 1.5): ready boundary measures over about 70 and 9 languages (data CC BY-SA), so segmentation outside Bantu can be scored the way others score it.
4. **Morfessor FlatCat and MorphAGram as fixed baselines** (1.2, 1.4): every cut the kit ships should be shown against them on the same words (FlatCat is BSD; MorphAGram has no licence stated, so run it, do not copy from it).
5. **Multiparallel graph repair and posterior link confidence** (5.9, 5.10): two published ways to get a trust value per link without gold data, using agreement across editions and aligner posteriors.
6. **AutoLEX's rule form** (3.1, 3.2): decision-tree rules with examples and an automatic score; a tested shape for agreement and word-order rules that people can read.
7. **The iterative projection loop of Nicolai and Yarowsky** (2.7): a published design for "alignment improves analysis improves alignment", and the figures to compare against.
8. **ODIN / IMTVault / GlossLM corpus** (6.1, 6.3, 6.4): CC BY 4.0 / Apache-tagged glossed examples for hundreds of languages; small but independent samples of linguists' cuts and labels, where no treebank exists.

## (c) Could not verify

- A 2026 tokenizer-fairness paper for African languages titled "Every Language Counts": a title search did not find it (the nearest hits were 7.7 and 7.10).
- An open-source Luganda morphological analyser or segmenter: none found.
- An open multi-language resource of Bantu verb templates (slot order per language): none found; only per-language finite-state analysers (4.7 and others for Runyakitara, Kinyarwanda, Setswana, Bemba named in search results, not opened).
- Release location and licence of the tools of Nicolai et al. 2020 (2.8) and of the Johns Hopkins Bible corpus (2.9).
- Distribution terms of the Parallel Bible Corpus (2.5).
- Paper links not opened: Morfessor 2.0 report (1.1), the eflomal paper (5.1), the Grambank paper page (3.3, blocked), PolyGloss (6.5), the Ancient Greek LLM alignment paper (5.12), the SADiLaR data paper (4.6).
- Licences not verified: SuperPivot (2.6), Conceptualizer (2.15), Meyer and Buys (4.4), Ukwabelana (4.5), ZulMorph (4.7), Shona spaCy (4.9), MasakhaPOS (4.13), BinaryAlign (5.6), TransAlign (5.7), Ebrahimi et al. data (5.8), the multiparallel graph code (5.9), MYTE (7.5), MorphBPE (7.6), the AGGREGATION inference code and the Grammar Matrix licence text (3.15), UniMorph per-language data (8.1), the SIGMORPHON 2020 / 2021 task data (2.13).
- MorphoKIN (4.2): repository tagged MIT but README restricts the analyser to academic and non-commercial use; the terms document was not read.
- No study was found that prompts a general LLM for word alignment on low-resource languages with a gold evaluation (only 5.12, on Ancient Greek).
- Authors are given as "see paper" where the search results did not name them (3.14, 4.9, 4.12, 5.7, 5.11, 7.6, 7.10); author lists given from memory for older well-known papers were not re-checked against the pages.
- Summaries rest on abstracts and search excerpts; the classic word-order typology studies of Wälchli and Cysouw on parallel texts were not looked up and are left out.
