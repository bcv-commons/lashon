"""Numbers printed in digits, and references printed inside the text: what a text holds that is no word, or no word of the source.

A text may print "130" where the source writes "thirty and a hundred". The tokenizer of the alignment format gives digits no place, so nothing can be linked to them; but the value says
exactly which source words they answer. data/number_values.tsv has the value of each number word of a source; no number word of the text's language is used, and nothing is learned."""
import re, functools
from .engine import DATA

DIGITS = re.compile(r"\d+(?:[.,\u00a0\u202f']\d{3})*(?![\d:])"); NOTE = re.compile(r"\([^()]*\d+\s*[:.]\s*\d+[^()]*\)"); APART = re.compile(r"\d+\s*:\s*\d+(?:\s*[-,]\s*\d+)*")

@functools.lru_cache(None)
def values(source):
    """{dictionary word: value} of a source ("grc" or "hbo")."""
    return {int(w): int(v) for s, w, v in (l.rstrip("\n").split("\t")[:3] for l in list(open(DATA / "number_values.tsv", encoding="utf-8"))[1:]) if s == source}

def notes(text, tokenize):
    """The places of the words that belong to a printed reference: "(Heb. 1:10)"."""
    out = set()
    for m in NOTE.finditer(text): a = len(tokenize(text[:m.start()])); out |= set(range(a, a + len(tokenize(m.group()))))
    return out

def printed(text):
    """The numbers printed in digits, in order, those of references left out."""
    return [int(re.sub(r"\D", "", m.group())) for m in DIGITS.finditer(APART.sub(" ", NOTE.sub(" ", text)))]

def readings(run):
    """Every value a run of number words can have: each word is added, or a hundred or a thousand multiplies what stands before it ("five hundred" / "five and a hundred")."""
    S = {(0, 0, 0)}         # full thousands, the rest, the last word of the rest
    for x in run:
        new = set()
        for t, c, last in S:
            new.add((t, c + x, x))
            if x >= 1000 and c: new.add((t + c * x, 0, 0))
            elif x == 100 and last and last < 100: new.add((t, c - last + last * 100, 0))
        S = new
    return {t + c for t, c, _ in S}

def answered(numbers, words, gap=4, longest=8):
    """numbers: the printed ones; words: [(place in the verse, value, name)] of the source's number words in order. -> [(number, [names])]: the longest run of them, none used twice, that can be read
    as the number; between two words of a run at most `gap` places. Larger numbers first: they leave less to chance."""
    out, used = [], set()
    for i, n in sorted(enumerate(numbers), key=lambda x: (-x[1], x[0])):
        best = None
        for a in range(len(words)):
            for b in range(a + 1, min(len(words), a + longest) + 1):
                r = words[a:b]
                if r[-1][2] in used or len(r) > 1 and r[-1][0] - r[-2][0] > gap: break
                if (best is None or len(r) > len(best)) and n in readings([v for _, v, _ in r]): best = r
        if best: used |= {x[2] for x in best}; out.append((i, n, [x[2] for x in best]))
    return [(n, names) for _, n, names in sorted(out)]
