# SPDX-License-Identifier: MIT
"""The Hebrew Bible (with its Aramaic) as a numbered tree, from the dataset hebrew-greek-cf (MACULA Hebrew's trees; CC BY-SA 4.0, and so is what is built here).

The same tables as the Greek tree (greek.py), so that a reader of one reads the other. A word is a word part as MACULA cuts it: a preposition, an
article and a joined pronoun are words of their own. Words keep MACULA's id as a number. Heads are decided by the rules of greek.py; where the source
names a head itself, `against_source` counts how often the two agree."""
import collections
import re
from pathlib import Path

from . import greek, numbers as N, tf

WORD = {"noun": 10, "verb": 20, "pron": 12, "num": 13, "adj": 30, "adv": 31, "art": 40, "prep": 50, "cj": 51, "rel": 51, "om": 52, "ptcl": 52, "ij": 53, "x": 90}
CAT = {"art": "det", "cj": "conj", "rel": "conj", "om": "ptcl", "ij": "intj", "x": "ptcl"}          # the words as greek._decide calls them
GROUP = {"relp": "cl", "cjp": "conj", "ijp": "np"}
ROLE = {"v": 1, "s": 2, "o": 3, "o2": 4, "p": 6, "pp": 7, "adv": 7}
IN_RULE = {"V": "v", "S": "s", "O": "o", "O2": "o2", "P": "p", "PP": "pp", "ADV": "adv"}
_ONE = r"(?:CL|Cl|cl|NP|Np|np|PP|Pp|pp|VP|Relp|Adjp|AdjP|Advp|Nump|V)"
JOINED = re.compile(rf"(?:\d?a?and)?(?:Conj\d{_ONE}x?|a?\d?{_ONE}(?:(?:and|a)\d?{_ONE}\d?)+|(?P<same>{_ONE})\d+(?P=same)|2(?:Np|Pp)|(?:Np|Relp){{3,}}|RelpRelp|(?:Cl|CL){{2,}}\d?)")      # the source's rules for runs of joined parts
LANGUAGE = {"hbo": 1, "arc": 2}
MARKS = {"person": N.PERSON, "number": N.NUMBER, "gender": N.GENDER, "state": N.STATE, "stem": N.STEM}
NAMES = {"both": "common"}
NONE = ("unknown: x", "unknown: v")
WORD_COLUMNS = greek.WORD_COLUMNS[:10] + tuple(MARKS) + ("force",)
NODE_COLUMNS = greek.NODE_COLUMNS


def build(folder) -> greek.Tree:
    folder, t = Path(folder), greek.Tree()
    ends = {int(line.split("\t")[0].split("-")[-1]): line.split("\t")[1] for line in tf._body(folder / "otype.tf") if "\t" in line}
    kind_of, low = {}, 1
    for high, kind in sorted(ends.items()):
        kind_of[kind] = (low, high)
        low = high + 1
    f = lambda name: tf.node_feature(folder, name)
    spans = tf.slots(folder)
    texts = {n: spans[n] for n in range(kind_of["text"][0], kind_of["text"][1] + 1)}
    name = f("name")
    mine = next(texts[n] for n in texts if name.get(n) == "tanakh")
    first, last = mine[0], mine[-1]
    lang, pos, mid, strong, proper = f("lang"), f("pos"), f("mid"), f("strong"), f("wp_part_features")
    marks = {m: f(m) for m in MARKS}
    cls, role, rule, named = f("tr_cls"), f("tr_role"), f("tr_rule"), f("tr_head")         # tr_head: 1 at a group that leads the one above it
    up = {a: b for a, b, _ in tf.edge_feature(folder, "tr_parent")}
    inside = lambda what: [n for n in range(kind_of[what][0], kind_of[what][1] + 1) if n in spans and first <= spans[n][0] and spans[n][-1] <= last]
    groups = inside("wordgroup")
    tops = inside("sentence")
    order = f("tr_ord")
    depth: dict = {}

    def deep(n):
        chain = []
        while n not in depth and n in up:
            chain.append(n)
            n = up[n]
        depth.setdefault(n, 0)
        for m in reversed(chain):
            depth[m] = depth[up[m]] + 1
    holds: dict = {}                    # each word: the deepest group that has it
    for n in (*tops, *groups):
        deep(n)
        for w in spans[n]:
            if w not in holds or depth[n] > depth[holds[w]]:
                holds[w] = n
    kids = collections.defaultdict(list)
    for n in groups:
        kids[up[n]].append((spans[n][0], order.get(n, "0").zfill(3), n, False))
    for w, n in holds.items():
        kids[n].append((w, "", w, True))
    t.agree = collections.Counter()

    def word(w, parent, sentence, r):
        c = WORD.get(pos.get(w, ""), 90)
        if c == 10 and re.match(r"\|?Np", proper.get(w, "")):
            c = 11
        m = re.fullmatch(r"(\d+)([a-z]?)", strong.get(w, ""))
        own = {}
        for a, table in MARKS.items():
            v = marks[a].get(w, "")
            own[a] = N.number(table, NAMES.get(v, v))
            t._note(a, v if v and v not in NONE and not own[a] else None)
        t.words.append(dict(id=int(mid[w]), sentence=sentence, parent=parent, position=w - first + 1, language=LANGUAGE[lang[w]], lexeme=int(m[1]) if m else 0,
                            sub=ord(m[2]) - 96 if m and m[2] else 0, **{"class": c}, role=ROLE.get(r, 0), relation=0, **own, force=0))
        t.by_id[int(mid[w])] = t.words[-1]
        return {"word": len(t.words) - 1, "cat": CAT.get(pos.get(w, ""), pos.get(w, "ptcl")), "hc": c, "head": int(mid[w]), "first": w, "last": w, "role": r}

    def group(n, parent, sentence, r):
        nid = len(t.nodes) + 1
        row = dict(id=nid, sentence=sentence, parent=parent, **{"class": 0}, role=ROLE.get(r, 0), relation=0, head=0, first=0, last=0, kind=0, rule=t._rule(rule.get(n)))
        t.nodes.append(row)
        own, c = sorted(kids[n]), GROUP.get(cls.get(n), cls.get(n))
        said = [IN_RULE.get(x.upper(), "") for x in re.sub(r"2(CL|Cl|cl)$", "", rule.get(n, "")).split("-")]
        told = said if c == "cl" and len(said) == len(own) and all(said) else [""] * len(own)
        parts = [(word if is_word else group)(k, nid, sentence, role.get(k, "") or r2) for (_, _, k, is_word), r2 in zip(own, told)]
        if c == "cl" and not any(told):
            for p in parts:
                if p["cat"] == "verb" and "word" in p and not any(q["role"] == "v" for q in parts):
                    p["role"], t.words[p["word"]]["role"] = "v", 1
        head, relations, cat, joined = greek._decide(None if c == "conj" or JOINED.fullmatch(rule.get(n, "")) and len(parts) > 1 else c, rule.get(n, ""), parts)
        if rule.get(n) == "QuanNP" and len(parts) == 2:          # "all the land": the noun leads, as the source has it and as with a number
            head, relations, cat, joined = 1, [2, 0], c, False
        relations = [8 if r and "word" in p and t.words[p["word"]]["class"] == 52 and pos.get(k[2]) == "om" else r for k, p, r in zip(own, parts, relations)]
        for p, rel in zip(parts, relations):
            (t.words[p["word"]] if "word" in p else t.nodes[p["node"] - 1])["relation"] = rel
        hw = parts[head]["head"]
        led = [i for i, (_, _, k, is_word) in enumerate(own) if not is_word and named.get(k) == "1"]
        if len(led) == 1 and len(own) > 1:
            t.agree[rule.get(n), led[0] == head] += 1
        k = 210 if joined else 200 if c == "cl" else 100 + t.by_id[hw]["class"]
        row.update(**{"class": k}, head=hw, first=min(p["first"] for p in parts), last=max(p["last"] for p in parts),
                   kind=0 if k != 200 else 1 if any(p["role"] == "v" or p.get("kind") == 1 and len(parts) == 1 for p in parts) else 2)
        return {"node": nid, "cat": cat, "hc": t.by_id[hw]["class"], "head": hw, "first": row["first"], "last": row["last"], "role": r, "kind": row["kind"]}

    for s in tops:
        sid = len(t.nodes) + 1
        t.nodes.append(dict(id=sid, sentence=sid, parent=0, **{"class": 300}, role=0, relation=0, head=0, first=0, last=0, kind=0, rule=0))
        parts = [(word if is_word else group)(k, sid, sid, role.get(k, "")) for _, _, k, is_word in sorted(kids[s])]
        if parts:
            t.nodes[sid - 1].update(head=parts[0]["head"], first=min(p["first"] for p in parts), last=max(p["last"] for p in parts))
    for row in t.nodes:                 # first and last as the words' own ids
        if row["first"]:
            row["first"], row["last"] = int(mid[row["first"]]), int(mid[row["last"]])
    t.words.sort(key=lambda w: w["position"])
    t.missing = [w for w in range(first, last + 1) if w not in holds]
    return t


def against_source(t) -> dict:
    """{rule of the source: (heads that agree, heads the source names)}."""
    return {c: (t.agree[c, True], t.agree[c, True] + t.agree[c, False]) for c in sorted({c for c, _ in t.agree}, key=str)}
