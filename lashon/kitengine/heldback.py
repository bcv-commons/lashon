"""The held-back tenth, rule v1: the verses a MEASURING kit (the twin) never sees, so that a kit can be measured on verses it did not learn from.

  key     the SOURCE verse, "BOOK C:V": the book's three capitals, one blank, no zeros in front, no ranges. The New Testament in the numbering of
          the Greek, the Tanakh in that of the Hebrew, as the source word ids say it.
  held    int(first 16 hex digits of sha256(key), 16) % 10 == 0
  a verse of a translation is held back when ANY source verse it renders is; a verse without a source verse goes by its own number.

The rule is the same for every language and edition and for whoever uses the kits, is never drawn again, and a changed rule would be v2 beside it.
The kit that is given out learns from every verse. Its twin (`language EDITION OUT --twin`) is made by the same steps from the text without
the held verses: they are taken out before the aligner runs. What is said of a kit's worth is measured with the twin, on the held verses."""
import hashlib

RULE = "heldback-v1"
def held(key): return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:16], 16) % 10 == 0

def key(book, chapter, verse): return f"{book} {int(chapter)}:{int(verse)}"
def key_of(word_id):
    """The verse a source word's id says: after the first digit two for the book, three for the chapter, three for the verse."""
    from .onboard import BOOKS
    s = str(word_id); return key(BOOKS[int(s[1:3]) - 1], s[3:6], s[6:9])

def without(V, J, keys):
    """The verses that may be learned from, numbered anew, and the joined words' places with them. keys(v): the source verses it renders."""
    out, n = [], {}
    for v in V:
        if any(held(k) for k in (keys(v) or [v["id"]])): continue
        n[v["n"]] = len(out); out.append({**v, "n": len(out)})
    return out, {(n[a], j): x for (a, j), x in J.items() if a in n}
