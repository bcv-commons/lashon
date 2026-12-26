"""Is a piece worth cutting off? The whole text's answer, in bits, for every outermost piece of a language's words.

Over the surely tied content words that carry the piece outermost, two ways to write them down are compared:
  whole   the form as it stands, given its dictionary word of the source (a form that word has had is cheap, a new one costs its letters)
  cut     the stem given its dictionary word, the same way, and the piece given the class of the source word
A real ending leaves stems the dictionary word has elsewhere too, and saves bits; the last letters of stems leave nothing that comes again."""
import math, collections as C
LETTER = 4.75                                # bits a letter

def bag(cnt):
    """Bits of a bag of forms, each new one paying its letters."""
    n = sum(cnt.values()); return sum(LETTER * (len(k) + 1) - math.lgamma(c) / math.log(2) for k, c in cnt.items()) + math.lgamma(n + 1) / math.log(2)

def worth(con, content, held=lambda w: False):
    """{(side, piece): (surely tied content words that carry it outermost, bits saved a word)}. held: words never learned from."""
    P = C.defaultdict(list)
    for w, l, kind in con.execute("select word_id, letters, kind from part order by word_id, k").fetchall(): P[w].append((l, kind))
    T = [r for r in con.execute(f"select t.word_id, min(s.f6), min(s.f8) from {ties(con)} t join s_word s on s.f1 = t.source_id where t.sure >= 2 and s.f8 in ({', '.join(map(str, content))}) group by 1 having count(distinct s.f6) = 1 order by 1").fetchall() if not held(r[0])]
    use = C.defaultdict(list); stems = C.defaultdict(C.Counter); ends = C.defaultdict(C.Counter); of = C.Counter()
    for w, lex, cl in T:
        p = P[w]; f = "".join(x for x, _ in p); of[cl] += 1; key = None
        if len(p) > 1: key = ("after", p[-1][0]) if p[-1][1] == "after the stem" else ("before", p[0][0]) if p[0][1] == "before the stem" else None
        st = f if key is None else f[:len(f) - len(key[1])] if key[0] == "after" else f[len(key[1]):]; stems[lex][st] += 1
        if key: use[key].append((lex, cl, st, f)); ends[cl][key] += 1
    out = {}
    for key, U in use.items():
        by = C.defaultdict(list); d = -LETTER * (len(key[1]) + 1)
        for lex, cl, st, f in U: by[lex].append((st, f)); d += math.log2((ends[cl][key] + .5) / (of[cl] + 1)) - math.log2(max(.02, 1 - sum(ends[cl].values()) / (of[cl] + 1)))
        for lex, L in by.items():
            whole = C.Counter(stems[lex])
            for st, f in L: whole[st] -= 1; whole[f] += 1
            d += bag(+whole) - bag(stems[lex])
        out[key] = (len(U), d / len(U))
    return out

def ties(con):
    """The ties a question is asked with: the tree's and, where the run has them, those the whole text added (wholetext.py)."""
    has = con.execute("select count(*) from information_schema.tables where table_name = 'tie_whole'").fetchone()[0]
    return "(select word_id, source_id, sure from tie union all select word_id, source_id, sure from tie_whole)" if has else "tie"
