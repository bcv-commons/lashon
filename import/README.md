# import/: translated texts, filed by licence

lashon learns from texts that exist in translation. Each text is a folder `import/<licence>/<language>/<text-id>/` with a
`text.yaml` and the text itself in `text/` (start from `_template/`). The layout follows make-tanakh's `import/`.

The licence folder decides whether the TEXT can be published with this repository. It never limits what is LEARNED from it:

| Folder | For | In git |
|---|---|---|
| `CC0/` | public domain and CC0 texts | yes, except a text that is fetched (below) |
| `CC-BY/` | CC BY texts | yes, except a text that is fetched |
| `CC-BY-SA/` | CC BY-SA texts | yes, except a text that is fetched |
| `CC-ND/` | any CC licence with ND | the text **no**; `text.yaml` and README yes |
| `CC-NC/` | CC licences with NC and without ND | the text **no**; `text.yaml` and README yes |
| `non-free/` | everything else: all rights reserved, unclear, permission for private use only | the text **no**; `text.yaml` and README yes |

- **What is kept local is the text, not what we learn from it.** Word cuts, word lists, grammar rules, profiles and statistics
  learned from any text, non-free ones included, are lashon's own (kits: CC BY 4.0). The text is never republished unless its
  folder allows it.
- **Two limits on what is published from a text outside the open folders** (carried over from the alignment project):
  a word list may name the verses or sentences a word occurs in, but nothing published gives the exact position of each word
  inside a unit for such a text, and nothing published lets the running text be rebuilt. Where a rights holder has agreed to more,
  `text.yaml` records it (`agreement:`).
- **A text that can be fetched from a URL is never in git**, in any folder: only its `text.yaml` (with the recipe), the lock
  file and the folder's `.gitignore`. Every clone fetches the same pinned text.
- **When in doubt, `non-free/`.** A text moves to an open folder only with its licence read on the source's own page and
  recorded in `text.yaml` (`source`, `licence`, and `attribution` for CC BY / CC BY-SA).
- **Language folders** are named by ISO 639-3 code. **Text ids are unique** across the folders; kits name a text by its id.
- **Answer keys are not texts.** Reference data used only to score results (treebanks, annotated corpora, typological
  databases) lives outside `import/` and follows `docs/scope.md`; keys under non-commercial licences never enter a kit.

## What counts as a text

One translation of one work: a Bible or part of it, a translated book, a set of translated sentences (FLORES-style), translated
stories, legal or organisational documents in several languages. `text.yaml` says which **work** it translates (`work:`), so that
texts of the same work in different languages can be read side by side, and how it divides into **units** (verses, sentences,
paragraphs) that carry the same ids across the languages.
