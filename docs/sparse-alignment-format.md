# Unpacking a sparse edition, one verse at a time (formats part-alignments-sparse/0.3 and 0.4)

The Python program is `lashon/kitengine/sparse.py`, the one for the web `lashon/kitengine/web/unpack.mjs`; it was written from this page alone and gives the full files back
letter for letter. How the files are made: the kit engine's page, "The sparse alignment file".

**Files.** Kit side of the edition: `sparse.json` (settings), `forms.tsv`, `ties.tsv`, `places.tsv`, `parts.tsv` (only with a parts line). Per book: `<BOOK>_<fp8>.sparse.json`,
`<BOOK>_<fp8>.parts.sparse.json`. Beside the index, the same for all editions: `_index/<BOOK>.json`, `_index/<BOOK>_units.json`, `<BOOK>_tree.json`. Plus the verse's words and,
for the parts line, the cut (word -> the role of each piece).

**Rules for all steps.** Words are compared in small letters. Letters are counted as Unicode code points, not UTF-16 units. Division is ordinary floating point. Places (words) and
units count from 0.

**Two formats.** They differ only in where the kit's lines lie:

- **0.4, one kit per language.** The lines (`forms.tsv`, `ties.tsv`, `places.tsv`, `parts.tsv`) lie in a folder of the language, `<language>-<12 digits>/`, with `kit.json`
  (format `language-kit-lines/0.1`: `settings`, `kinds`, `relations`, and in `files` the SHA-256 of every line file). It is learned from all texts of the language that are given, and every
  edition of the language is read with it. The edition's folder holds its own entries only; its `sparse.json` names the kit: `"kit": {"name": ..., "sha256": ...}`, the SHA-256 of
  the bytes of `kit.json`. A reader must check it, and the line files against `kit.json`, and refuse any other kit. A kit is never changed once made: more texts give a new kit beside
  the old one, and an edition stays with the kit it names until it is packed again.
- **Every line of the kit speaks**, also one whose form this edition does not have (another text of the language brought it): its beginning or ending may match a word here.
  A reader sees one verse at a time and cannot know the edition's words, so the packer may not leave such lines out either.
- **0.3, the lines in the edition's own folder**, learned from that edition alone.

Everything below is the same for both; "the settings" are those of `kit.json` (0.4) or `sparse.json` (0.3).

## 0. The verse
- `W[j]` = word j in small letters; `nw` = their number. `U[u]` = unit u; its token `t = unit_token[u]`; token = [key, lexeme, content, carrier].
- `heb` = the key before any `+` is longer than 11 characters.
- `carrier(u)`: u equals its token's carrier. name(u) = (`H` if heb) + lexeme for a carrier; `~kind:letters` (letters small, from `_units.json`) for another unit.
- class(u): carrier: the token's class in `_tree.json`; else 900 + place of its kind in `sparse.json` "kinds". key word(u) for step 1: the name for a carrier, `~kind` for another unit.
- head(u): carrier: the carrier unit of the head's token (`_tree.json`, second number; -1 = none; a unit is never its own head). Another unit: the carrier of its own token.
  Where two tokens of a verse have one key, the later one's carrier counts for that key.
- entries: the sparse string's `u:places`; `7:_` = no place.

## 1. By the form (ties.tsv: form, cut, word, n, of)
`cut` 0: the line is for the form. `cut` > 0: for every form that begins with the first `cut` letters of the form named; `cut` < 0: that ends with its last |cut| letters.
For each word j, in order:
- lines of its own form whose `word` is the key word of some unit of the verse; if there are any, take the best one: highest n/of, then highest n, then highest number of the word (below);
- else its beginnings and endings, from length (letters - 1) down to `family.letters`, at each length the beginning before the ending: the first of them that has a line whose word is in
  the verse; of its lines the best one as above. depth = 1 (own form: depth = 0).
Now the claims of all words, sorted by: depth, n/of (high first), n (high first), j. Each claim takes a unit u of its key word: among the units of that key word not yet taken in this
step (if none is free, among all of them) the one nearest to `pos = j / max(1, nw-1) * max(1, units-1)`, the lower unit if two are equally near. first[u] gets j added.
Number of a word (only to break ties): lexeme digits * 100 + letter (a = 1 ...), Hebrew + 10,000,000; `~kind` = -(900 + place of the kind).

## 2. Correct
For every unit in `first`: known[u] = entry's places if there is an entry, else first[u]. used = all their places.

## 3. By the place (places.tsv: key, unit, head, beside, free, relation)
The other units, carriers first in order, then the rest in order. For unit u with head h, H = known[h] (none if h is not known yet or there is no head):
- relations (a relation that names a place outside 0..nw-1 does not exist): if H has places: same-head = H, before-head = min(H)-1, after-head = max(H)+1, first-head = min(H),
  last-head = max(H). p = places of the nearest unit before u with known places, q = of the nearest after; a = max(p) or -1, b = min(q) or nw: after-prev = a+1, before-next = b-1,
  same-prev = p, same-next = q (if they are there), gap = all of a+1..b-1 if they are 1 to 3, free-after-prev = the first place from a+1 to a+5 (below nw) not in used.
- beside(R) = `-` if relation R does not exist; else f = the word at its lowest place if that form is common (forms.tsv, column common = 1), else `0`; plus `*` if that place is in used.
- A = beside(after-head), B = beside(before-head), F = beside(free-after-prev); st = `-` if h is not known, `1` if H has places, `0` if it is known and empty; c = class(u), hc = class(h) or 0.
- the keys, the first that has a line in places.tsv speaks (columns key, unit, head, beside, free):
  1 (name,,A,F) 2 (name,,B,) 3 (name,,A,) 4 (name,,F,) 5 (c,hc,A,F) 6 (c,hc,B,) 7 (c,hc,A,) 8 (c,hc,F,) 9 (name,hc,st,) 10 (name,,st,) 11 (c,hc,st,) 12 (c,,st,)
- its relation gives the places; no line, `none`, or a relation that does not exist = no place. An entry overrules. known[u] = the result; add it to used.

## 4. The full string
Units in rising order that have a place, joined by one space. A unit with an entry: the entry as written. Else `u:` + one place `3`, a run without gaps `3-5`, or all places `3,5,6`.

## 5. The parts line (parts.tsv: key, unit, word, place, pieces)
On the finished full string: for each word j that has a link and whose cut has two or more pieces: pat = the roles joined by `+`; us = the units linked to j, rising. For the i-th of them (from 1):
keys 1 (name, form, ) 2 (name, pat, i/number of us) 3 (name, pat, ) 4 (c, pat, i/number) 5 (c, pat, ); the first with a line gives the pieces (`-` = the whole word).
A unit with a piece at any of its words gets the entry `u:` + for its words in rising order `word.piece` per piece, a bare `word` where it has none, joined by commas. Units without any piece get none.
The entries of the parts file overrule; `u:_` removes the unit. Rising order, one space.
