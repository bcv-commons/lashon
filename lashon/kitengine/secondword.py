"""The second word of a neighbour's tie: one source word said with two words side by side (a preverb and its verb, a noun and its helper), of which only one is tied.

  secondword RUN OUT [--into-database]   ->  OUT/ties.tsv     word, source, per mille (the worth), other places, distance, sureness (2 | 1), held (0 | 1), kind (second | helper | left-over | preposition | pronoun | subject)
                                             OUT/report.json  counts

For a word without a sure tie and a source word surely tied to a word at most `within` places away:
  worth = 1 - (how often this form stands that near to words tied to OTHER dictionary words of the class) / (how often near words tied to this dictionary word)
counted over the verses read, the place itself left out; the held-back verses only get ties. From `worth` up the word is taken for a second word of that tie:
sure when its own likely tie already names the same source word, likely when it has no tie at all and stands right beside; if its likely tie names another
source word it gets none.

A second kind, `helper`: a small word that keeps company with a CLASS rather than with one dictionary word (a word of tense beside any verb, a word of
number beside any noun). Its form is hardly ever tied (open in at least `open` of its places), and at least `rate` of its open places have, on one and
the same side and in the same piece of text, a word surely tied to that class, `lift` times what open words in general have. There it shares the
neighbour's tie, surely; worth = that rate, unless a likely tie of its own names another source word. 

A third kind, `left-over`, shares nothing: the few dictionary words that are often left without a tie (the settings name them: 'be') and the text's
own words for them. A form is such a word when `share` or more of its ties, likely ones too, and at least `min_ties`, go to that dictionary word. In a
verse with such words and such source words both without a sure tie, the word gets the source word, as LIKELY: in order when they are equally many, the
nearest by relative place when there is one on either side. A word directly beside one tied to another verb is passed over: there it is a helper verb.

A fourth kind, `preposition`, comes before the others and shares nothing either: an open word whose form is a preposition word of the text (`share` or
more of its ties, likely ones too, and at least `min_ties`, go to source words of that class) and a noun's preposition that no word is tied to. The
word must stand within `within` places of a word surely tied to that noun, on the side where this form has its noun in `side` of its sure cases,
and be the only one there for that preposition, and that preposition the only one for it. Right beside the noun: sure; further off: likely.
The fifth, `pronoun`, is the same rule for the source's pronouns and the word each hangs on, but the form must be known for this very pronoun, and it
is sure only right beside and when the word's own likely tie already names the same pronoun; a word without any tie gets a likely one.

The sixth, `subject`, comes last: "we" where the source says it with the ending of its verb alone. The word's form goes (`share` or more of its sure ties,
at least `min_ties`) to source pronouns of one person and number, of the persons the settings name; no such pronoun of the verse is still free; the
nearest word surely tied to a verb of that person and number gives the verb. On the side where the form usually has its verb (`side` of its cases within
`near`): sure within `near` places, likely up to `far`; right beside on the other side: likely. The tie names the verb; what it answers is the ending.

The program knows no language. With --into-database the ties also become the table `tie_second` of the run's own database, apart from
all other ties: `second` and `helper` say that the word SHARES a neighbour's tie."""
import collections as C, json
from pathlib import Path
from .engine import SET
from .headpiece import held_verses, source_places
H = SET["secondword"]

def ties(verses, source, tied, likely, held=frozenset()):
    """verses: {verse: [(word id, letters)] in order}; source: {id: (dictionary word, class)}; tied / likely: {word id: {source id}}, of the source words of any class;
    held: the held-back verses. [(word id, source id, worth, other places, distance, sureness)]."""
    big = set(H["content"]); D = H["within"]; T = {w: sorted(s for s in S if s in source and source[s][1] in big) for w, S in tied.items()}
    near, base, uses, of_class = C.Counter(), C.Counter(), C.Counter(), C.Counter(); out = []
    around = lambda n, j: [k for k in range(max(0, j - D), min(n, j + D + 1)) if k != j]
    for v, ws in verses.items():
        if v in held: continue
        for j, (w, _) in enumerate(ws):
            for s in T.get(w, ()):
                lx, cl = source[s]; uses[lx] += 1; of_class[cl] += 1
                for u in {ws[k][1] for k in around(len(ws), j) if ws[k][0] not in tied}: near[u, lx] += 1; base[u, cl] += 1
    for v, ws in verses.items():
        own = 0 if v in held else 1                       # the place itself is no evidence for itself
        for j, (w, l) in enumerate(ws):
            if w in tied: continue
            b = None
            for k in sorted(around(len(ws), j), key=lambda k: (abs(k - j), k)):
                for s in T.get(ws[k][0], ()):
                    lx, cl = source[s]; a = near[l, lx] - own
                    if a < H["min_places"]: continue
                    here = a / max(1, uses[lx] - own); other = (base[l, cl] - near[l, lx] + 1) / (of_class[cl] - uses[lx] + 1); x = (1 - other / here, a, -abs(k - j))
                    if b is None or x > b[0]: b = (x, s)
            if b is None or b[0][0] < H["worth"]: continue
            (x, a, d), s = b; mine = likely.get(w)
            g = 2 if mine and s in mine else 1 if not mine and d == -1 else 0
            if g: out.append((w, s, x, a, -d, g))
    return sorted(out)

def helpers(verses, piece, source, tied, likely, held=frozenset()):
    """piece: {word id: number of its piece of text}; the rest and the result as for `ties`; places = open places of the form."""
    B = H["helper"]; big = set(H["content"]); T = {w: next((s for s in sorted(S) if s in source and source[s][1] in big), None) for w, S in tied.items()}; every, n, has, base, N = C.Counter(), C.Counter(), C.Counter(), C.Counter(), 0; seen = []
    for v, ws in verses.items():
        for j, (w, l) in enumerate(ws):
            if v not in held: every[l] += 1
            if w in tied: continue
            nb = {d: s for d in (-1, 1) if 0 <= j + d < len(ws) and piece.get(ws[j + d][0], -1) == piece.get(w, -2) and (s := T.get(ws[j + d][0]))}; seen.append((w, l, nb))
            if v in held: continue
            n[l] += 1; N += 1
            for d, s in nb.items(): has[l, d, source[s][1]] += 1; base[d, source[s][1]] += 1
    out = []
    for w, l, nb in seen:
        if n[l] < B["min_places"] or n[l] < B["open"] * every[l]: continue
        z = [(r * min(x, B["most_lift"]), d, r, x, s) for d, s in nb.items() if base[d, source[s][1]] for r in [has[l, d, source[s][1]] / n[l]] for x in [r * N / base[d, source[s][1]]]]
        if not z: continue
        _, d, r, x, s = max(z)
        if r >= B["rate"] and x >= B["lift"] and (w not in likely or s in likely[w]): out.append((w, s, r, n[l], 1, 2))
    return sorted(out)

def left_over(verses, source, tied, likely, places, held=frozenset()):
    """The rest and the result as for `ties`; places: {source word: (verse, place there)}; the fourth of a result = the form's ties to the dictionary word."""
    L = H["left_over"]; words = set(map(str, L["words"])); best = {w: max(S & source.keys()) for t in (likely, tied) for w, S in t.items() if S & source.keys()}
    goes, taken, free = C.defaultdict(C.Counter), {s for S in tied.values() for s in S}, C.defaultdict(list); out = []; last = {}
    for i in sorted(source):
        v, k = places[i]; last[v] = max(k, last.get(v, 0))
        if str(source[i][0]) in words and i not in taken: free[v].append(i)
    for v, ws in verses.items():
        if v not in held:
            for w, l in ws:
                if w in best: goes[l][str(source[best[w]][0])] += 1
    verb = {w for w in tied if w in best and source[best[w]][1] == L["verb"] and str(source[best[w]][0]) not in L["no_helper_beside"]}
    for x in sorted(words):
        own = {l for l, t in goes.items() if t[x] >= max(L["min_ties"], L["share"] * sum(t.values()))}
        for v, ws in verses.items():
            S = [i for i in free.get(v, ()) if str(source[i][0]) == x]
            if not S: continue
            W = [(j, w, l) for j, (w, l) in enumerate(ws) if l in own and w not in tied and not any(0 <= k < len(ws) and ws[k][0] in verb for k in (j - 1, j + 1))]
            if len(W) == len(S): pairs = list(zip(W, S))
            elif W and 1 in (len(W), len(S)): pairs = [min(((a, s) for a in W for s in S), key=lambda z: abs(z[0][0] / len(ws) - places[z[1]][1] / last[v]))]
            else: continue
            out += [(w, s, goes[l][x] / sum(goes[l].values()), goes[l][x], 0, 1) for (_, w, l), s in pairs]
    return sorted(out)

def beside_head(verses, source, hangs, tied, likely, R, taken=frozenset(), held=frozenset()):
    """R: the settings of the kind (preposition or pronoun); hangs: {source id of such a word: the source id it hangs on}; taken: source ids found in another way (inside their noun's word). The rest and
    the result as for `ties`; worth = the share of the form's ties that go to such words (to this very one, by = word), places = those ties."""
    prep = {p: n for p, n in hangs.items() if p in source and source[p][1] == R["class"]}; of, first, at = C.defaultdict(list), {}, {w: j for ws in verses.values() for j, (w, _) in enumerate(ws)}
    for p in sorted(prep): of[prep[p]].append(p)
    key = lambda l, s: (l, source[s][0] if R["by"] == "word" else None)
    for w in sorted(tied):
        for s in tied[w]: first.setdefault(s, w)
    ties_of, small, side = C.Counter(), C.Counter(), C.defaultdict(C.Counter)
    for v, ws in verses.items():
        if v in held: continue
        for j, (w, l) in enumerate(ws):
            S = (tied.get(w) or likely.get(w, set())) & source.keys()
            if not S: continue
            s = max(S); ties_of[l] += 1; small[key(l, s)] += s in prep; z = first.get(prep.get(s)) if w in tied else None
            if z and z != w and z // 100000 == v: side[l][1 if at[z] > j else -1] += 1
    own = {k for k in small if small[k] >= max(R["min_ties"], R["share"] * ties_of[k[0]])}; got = set(first) | set(taken); done, out = set(), []
    for D in range(1, R["within"] + 1):              # the nearest first; what a nearer place left undecided stays open
        near = [(w, p, l, d) for ws in verses.values() for j, (w, l) in enumerate(ws) if w not in tied and w not in done for d in (-D, D) if 0 <= j + d < len(ws)
                for s in sorted(tied.get(ws[j + d][0], ())) for p in of.get(s, ()) if p not in got and key(l, p) in own]
        words, preps = C.Counter(x[0] for x in near), C.Counter(x[1] for x in near)
        out += [(w, p, small[key(l, p)] / ties_of[l], small[key(l, p)], D, 2 if D == 1 and (R["sure"] == "beside" or p in likely.get(w, ())) else 1) for w, p, l, d in near if words[w] == preps[p] == 1 and side[l][1 if d > 0 else -1] >= R["side"] * max(1, sum(side[l].values()))]
        done |= set(words); got |= set(preps)
    return sorted(x for x in out if x[5] == 2 or R["sure"] == "beside" or not likely.get(x[0]))

def subject(verses, marks, tied, open_word, done, places, held=frozenset(), R=H["subject"]):
    """marks: {source id: (class, person, number)}; tied: {word: {source id}} the sure ties; open_word(word) -> True without any tie; done: the source words somebody answers; places as for `left_over`.
    -> [(word, verb, share of the form's ties, how many, distance, sureness)]"""
    n, by, free, side = C.Counter(), C.defaultdict(C.Counter), C.defaultdict(set), C.defaultdict(C.Counter)
    for v, ws in verses.items():
        for w, l in ws if v not in held else ():
            if not tied.get(w): continue
            n[l] += 1
            for x in {marks[s][1:] for s in tied[w] if s in marks and marks[s][0] == R["pronoun"] and marks[s][1] in R["persons"] + R.get("persons_likely", [])}: by[l][x] += 1
    know = {l: x for l, c in by.items() for x, k in c.most_common(1) if n[l] >= R["min_ties"] and k >= R["share"] * n[l]}
    for s, (c, p, g) in marks.items():
        if c == R["pronoun"] and s not in done: free[places[s][0]].add((p, g))
    found = []
    for v, ws in verses.items():
        for j, (w, l) in enumerate(ws):
            if l not in know or not open_word(w): continue
            near = [(abs(i - j), i > j, s) for i, (u, _) in enumerate(ws) for s in tied.get(u, ()) if s in marks and marks[s][0] == R["verb"] and marks[s][1:] == know[l]]
            if not near: continue
            d, after, s = min(near); found.append((v, w, l, d, after, s))
            if d <= R["near"] and v not in held: side[l][after] += 1
    out = []
    for v, w, l, d, after, s in found:
        if know[l] in free[v]: continue
        t = side[l]; usual = max(t, key=t.get) if t and max(t.values()) >= R["side"] * sum(t.values()) else None
        g = 2 if after == usual and d <= R["near"] else 1 if after == usual and d <= R["far"] or d == 1 else 0
        if know[l][0] in R.get("persons_likely", ()): g = 1 if g == 2 else 0      # a person that is right less often: the nearest ones, and as likely ties
        if g: out.append((w, s, by[l][know[l]] / n[l], n[l], d, g))
    return out

def joiners(verses, source, sure, likely, places, held=frozenset(), R=None):
    """The text's words for a source word that stands in nearly every verse ("and" of the Hebrew), where counting over verses says nothing: found by their place. A form counts when it has
    `min_ties` ties and `share` of them answer that word. For an open word of such a form the first word right of it with a sure tie (`right` at most) says where in the source we are; the
    nearest such source word before that place (`gap` at most) is its partner, unless somebody answers it. A sure tie on its left (`left` at most) must not lie behind it.
    A form keeps its ties only when `fill` of its open places find a partner: else these are odd remains, where the form mostly stands for something else.
    sure, likely: {word: {source id}}; places as for `left_over`. -> the rows of `ties`, all sure; worth = the share, places = the ties."""
    R = R or H["joiner"]; is_it = lambda s: s in source and str(source[s][0]) in R["words"] and source[s][1] == R["class"]; of = C.defaultdict(list); n, good = C.Counter(), C.Counter()
    for s in source:
        if is_it(s): of[places[s][0]].append((places[s][1], s))
    for v, ws in verses.items():
        if v in held: continue
        for w, l in ws:
            S = sure.get(w, set()) | likely.get(w, set()); n[l] += bool(S); good[l] += any(map(is_it, S))
    own = {l for l in good if good[l] >= max(R["min_ties"], R["share"] * n[l])}; got = {s for S in sure.values() for s in S}; out, open_, form = [], C.Counter(), {}
    for v, ws in verses.items():
        here = lambda w: [places[s][1] for s in sure.get(w, ()) if s in source and places[s][0] == v]; mine = sorted(of.get(v, ()))
        for j, (w, l) in enumerate(ws):
            if l not in own or sure.get(w) or likely.get(w): continue
            open_[l] += 1; form[w] = l
            right = next(((d, min(p)) for d in range(1, R["right"] + 1) if j + d < len(ws) if (p := here(ws[j + d][0]))), None); left = next((max(p) for d in range(1, R["left"] + 1) if j - d >= 0 if (p := here(ws[j - d][0]))), None)
            before = [x for x in mine if right and x[0] < right[1]]
            if not before or before[-1][1] in got or right[1] - before[-1][0] > R["gap"] or left is not None and left > before[-1][0]: continue
            got.add(before[-1][1]); out.append((w, before[-1][1], good[l] / n[l], good[l], right[0], 2))
    found = C.Counter(form[x[0]] for x in out)
    return sorted(x for x in out if found[form[x[0]]] >= R["fill"] * open_[form[x[0]]])

def forms(verses, source, sure, likely, places, held=frozenset(), R=None):
    """Changed forms of a tied word. A word without a sure tie; every beginning and end of its form (`letters` and more) that at least `min_ties` surely tied words share; a content word of the
    source that nobody surely answers: the largest share of such a piece's ties that go to its dictionary word. The best one counts, unless the second best is the same dictionary word.
    It agrees with the word's likely tie and has the share `sure`: sure. The word has no tie and it has the share `likely`: likely. sure, likely, places as for `joiners`. -> the rows of `ties`."""
    R = R or H["form"]; K = R["letters"]; big = set(R["classes"]); cut = lambda l: [("b", l[:k]) for k in range(K, len(l) + 1)] + [("e", l[-k:]) for k in range(K, len(l))]
    n, to = C.Counter(), C.defaultdict(C.Counter); t, of = C.Counter(), C.defaultdict(C.Counter)
    for v, ws in verses.items():
        for w, l in ws if v not in held else ():
            if sure.get(w):
                n[l] += 1
                for x in {source[s][0] for s in sure[w] if s in source and source[s][1] in big}: to[l][x] += 1
    for l, k in n.items():
        for p in cut(l):
            t[p] += k
            for x, a in to[l].items(): of[p][x] += a
    taken = {s for S in sure.values() for s in S}; free = C.defaultdict(list); best, out = {}, []
    for s, (_, c) in source.items():
        if c in big and s not in taken: free[places[s][0]].append(s)
    for v, ws in verses.items():
        for w, l in ws if free.get(v) else ():
            if sure.get(w): continue
            if l not in best:
                best[l] = b = {}
                for p in cut(l):
                    if t[p] >= R["min_ties"]:
                        for x, a in of[p].items():
                            if a >= R["min_ties"]: b[x] = max(b.get(x, (0, 0)), (a / t[p], a))
            z = sorted(((*best[l][source[s][0]], s) for s in free[v] if source[s][0] in best[l]), reverse=True)
            if not z or len(z) > 1 and source[z[1][2]][0] == source[z[0][2]][0]: continue
            r, a, s = z[0]; mine = likely.get(w); g = 2 if mine and s in mine and r >= R["sure"] else 1 if not mine and r >= R["likely"] else 0
            if g: out.append((w, s, r, a, 0, g))
    return sorted(out)

def runs(verses, sure, likely, held=frozenset(), R=None):
    """An open word whose form hardly ever stands without the neighbour form it has here ("Gie" of a name written in four words) shares the neighbour's tie: at least `share` of its `min_places` or
    more places in the text. Repeated `rounds` times, so that a run fills up. sure, likely as for `joiners`. -> the rows of `ties`, all likely; worth = the share, places = its places."""
    R = R or H["runs"]; n = C.Counter(l for v, ws in verses.items() if v not in held for _, l in ws); two = C.Counter((x[1], y[1]) for v, ws in verses.items() if v not in held for x, y in zip(ws, ws[1:]))
    has = {w: S for w, S in sure.items() if S}; out = []
    for _ in range(R["rounds"]):
        new = {}
        for ws in verses.values():
            for j, (w, l) in enumerate(ws):
                if w in has or likely.get(w) or n[l] < R["min_places"]: continue
                z = [(two[(l, ws[k][1]) if d == 1 else (ws[k][1], l)] / n[l], d, ws[k][0]) for d in (1, -1) for k in (j + d,) if 0 <= k < len(ws) and ws[k][0] in has]
                if z and max(z)[0] >= R["share"]: new[w] = (max(z)[0], n[l], has[max(z)[2]])
        if not new: break
        for w, (x, a, S) in new.items(): has[w] = {max(S)}; out.append((w, max(S), x, a, 1, 1))
    return sorted(out)

def pairs(cands, has_word, has_source, source, R=None):
    """Each other's best: an open word and a free source word of the classes R["classes"], each the other's best candidate among the open and free ones, at a chance of
    R["chance"] thousandths or more. cands: [(word, source id, chance)]; has_word, has_source: who is tied already (sure or likely). -> the rows of `ties`, all likely; worth = the chance."""
    R = R or H["pairs"]; bw, bs = {}, {}
    for w, s, x in cands:
        if x is None or w in has_word or s in has_source or s not in source: continue
        if w not in bw or (x, -s) > (bw[w][0], -bw[w][1]): bw[w] = (x, s)
        if s not in bs or (x, -w) > (bs[s][0], -bs[s][1]): bs[s] = (x, w)
    return sorted((w, s, x / 1000, 1, 1, 1) for w, (x, s) in bw.items() if bs[s][1] == w and x >= R["chance"] and source[s][1] in R["classes"])

def main(run, out, into=False):
    import duckdb
    run, out = Path(run), Path(out)
    if out.exists(): raise SystemExit(f"exists: {out}")
    con = duckdb.connect(str(run / "language.duckdb"), read_only=not into); q = lambda s, *a: con.execute(s, a).fetchall()
    if into and q("select count(*) from information_schema.tables where table_name = 'tie_second'")[0][0]: raise SystemExit("the database has a table tie_second already")
    source = {i: (lx, cl) for i, lx, cl in q("select f1, f6, f8 from s_word where ed = ?", SET["answers"]["source_edition"])}; at, tied, likely, verses = source_places(q), C.defaultdict(set), C.defaultdict(set), C.defaultdict(list)
    for w, s, g in q("select word_id, source_id, sure from tie where sure >= 1 union select word_id, source_id, sure from tie_whole where sure >= 1"): (tied if g >= 2 else likely)[w].add(s)
    for w, l in q("select word_id, letters from word order by word_id"): verses[w // 100000].append((w, l))
    held = held_verses(run); T = [(*x, "second") for x in ties(verses, source, tied, likely, held)]; got = {x[0] for x in T if x[5] == 2}
    P = {w: k for w, k in q("select word_id, piece from frame")} if q("select count(*) from information_schema.tables where table_name = 'frame'")[0][0] else {}
    hangs = dict(q("select f1, f76 from s_word where ed = ? and f76 is not null", SET["answers"]["source_edition"])); inside = {s for s, in q("select source_id from tie_head")} if q("select count(*) from information_schema.tables where table_name = 'tie_head'")[0][0] else set()
    first = []
    for k, R in H["beside_head"].items():
        if k != "about": first += [(*x, k) for x in beside_head(verses, source, hangs, tied, likely, R, inside, held) if x[0] not in {y[0] for y in first}]
    sure = {x[0] for x in first if x[5] == 2}; T = [x for x in T if x[0] not in sure]
    more = [(*x, "helper") for x in helpers(verses, P, source, tied, likely, held) if x[0] not in got | sure]; mine = {x[0] for x in more}; T = sorted([x for x in T if x[0] not in mine] + more)
    T += [x for x in first if x[5] == 2]; T += [x for x in first if x[0] not in {y[0] for y in T}]; have = {x[0] for x in T}; T = sorted(T + [(*x, "left-over") for x in left_over(verses, source, tied, likely, at, held) if x[0] not in have])
    marks = {i: (c, p, g) for i, c, p, g in q("select f1, f8, f11, f12 from s_word where ed = ?", SET["answers"]["source_edition"])}; now = {w: set(s) for w, s in tied.items()}; mine = {x[0] for x in T}
    for x in T:
        if x[5] == 2: now.setdefault(x[0], set()).add(x[1])
    T = sorted(T + [(*x, "subject") for x in subject(verses, marks, now, lambda w: not (now.get(w) or likely.get(w) or w in mine), inside.union(*now.values()), at, held)])
    if "joiner" in H:
        for x in T: (now if x[5] == 2 else likely).setdefault(x[0], set()).add(x[1])
        T = sorted(T + [(*x, "joiner") for x in joiners(verses, source, now, likely, at, held)])
    for x in T: (now if x[5] == 2 else likely).setdefault(x[0], set()).add(x[1])
    if "form" in H:
        F = forms(verses, source, now, likely, at, held); had = {x[:2] for x in F}; T = sorted([x for x in T if x[:2] not in had] + [(*x, "form") for x in F])      # a tie made sure here replaces its likely row
        for x in F: (now if x[5] == 2 else likely).setdefault(x[0], set()).add(x[1])
    T = sorted(T + [(*x, "run") for x in runs(verses, now, likely, held)])
    if "pairs" in H and q("select count(*) from information_schema.tables where table_name = 'tie_why'")[0][0]:
        hw = {w for w, S in now.items() if S} | {w for w, S in likely.items() if S} | {x[0] for x in T}; hs = inside.union(*now.values(), *likely.values(), {x[1] for x in T})
        T = sorted(T + [(*x, "pair") for x in pairs(q("select word_id, source_id, max(chance) from tie_why group by 1, 2"), hw, hs, source) if x[0] // 100000 not in held])
    out.mkdir(parents=True)
    with open(out / "ties.tsv", "w", encoding="utf-8") as f:
        f.write("word\tsource\tworth\tplaces\tdistance\tsureness\theld\tkind\n"); f.writelines(f"{w}\t{s}\t{round(1000 * x)}\t{a}\t{d}\t{g}\t{int(w // 100000 in held)}\t{k}\n" for w, s, x, a, d, g, k in T)
    if into: con.execute("create table tie_second (word_id bigint, source_id bigint, worth integer, places integer, distance integer, sure integer, held integer, kind varchar)"); con.execute(f"insert into tie_second select * from read_csv('{out / 'ties.tsv'}', delim='\t', header=true)")
    con.close(); n = C.Counter(x[5:] for x in T); rep = {"words": sum(map(len, verses.values())), "second words, sure": n[2, "second"], "second words, likely": n[1, "second"], "helper words": n[2, "helper"], "left-over words, likely": n[1, "left-over"], "joining words, sure": n[2, "joiner"], "changed forms, sure": n[2, "form"], "changed forms, likely": n[1, "form"], "words of a fixed run, likely": n[1, "run"], "each other's best, likely": n[1, "pair"], "subject words, sure": n[2, "subject"], "subject words, likely": n[1, "subject"], "preposition words, sure": n[2, "preposition"], "preposition words, likely": n[1, "preposition"], "pronoun words, sure": n[2, "pronoun"], "pronoun words, likely": n[1, "pronoun"]}
    json.dump(rep, open(out / "report.json", "w"), indent=1); return rep
