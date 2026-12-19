"""The mended heads of the numbered tree, on a small made-up book in both of the source's forms."""
import csv
import subprocess
import sys

from lashon.trees import check, greek, greek_heads as H, greek_nodes as S

w = lambda i, c, role="": f'<w xml:id="n4000100{i}" class="{c}"{role and f" role={chr(34)}{role}{chr(34)}"} strong="1">x</w>'
n = lambda i, c: f'<Node xml:id="n4000100{i}" Cat="{c}"/>'
# 1: not X but Y (not=1, prep 2 noun 3, but=4, prep 5 noun 6); 2: "those in heaven" (article 1, prep 2, noun 3); 3: "is good" (verb 1, adj 2)
FLAT = f"""<book><sentence><wg rule="notPPbutPP">{w(1001, "adv")}<wg class="pp" rule="PrepNp">{w(1002, "prep")}{w(1003, "noun")}</wg>{w(1004, "conj")}
<wg class="pp" rule="PrepNp">{w(1005, "prep")}{w(1006, "noun")}</wg></wg></sentence>
<sentence><wg class="np" rule="NpPp">{w(2001, "det")}<wg class="pp" rule="PrepNp">{w(2002, "prep")}{w(2003, "noun")}</wg></wg></sentence>
<sentence><wg class="cl" rule="VC-P">{w(3001, "verb", "vc")}{w(3002, "adj", "p")}</wg></sentence></book>"""
pp = lambda a, b: f'<Node Cat="pp" Rule="PrepNp" Head="1">{n(a, "prep")}{n(b, "noun")}</Node>'
tree = lambda x: f"<Sentence><Trees><Tree>{x}</Tree></Trees></Sentence>"
FULL = "<Sentences>" + tree(f'<Node Cat="pp" Rule="notPPbutPP" Head="3">{n(1001, "adv")}{pp(1002, 1003)}{n(1004, "conj")}{pp(1005, 1006)}</Node>') \
    + tree(f'<Node Cat="np" Rule="NpPp" Head="0" HasDet="True">{n(2001, "det")}{pp(2002, 2003)}</Node>') \
    + tree(f'<Node Cat="CL" Rule="VC-P" Head="1" ClType="Minor"><Node Cat="VC" Head="0">{n(3001, "verb")}</Node>{n(3002, "adj")}</Node>') + "</Sentences>"
ID = lambda i: 40001000000 + i


def folders(tmp_path):
    for name, text in (("flat", FLAT), ("full", FULL)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "01-x.xml").write_text(text, encoding="utf-8")
    return tmp_path / "flat", tmp_path / "full"


def mended(tmp_path):
    flat, full = folders(tmp_path)
    t = greek.build(flat)
    changes = H.mend(t, S.sentences(full))
    return t, {r["id"] - 40001000000: r for r in t.words}, {g["id"]: g for g in t.nodes}, changes


def test_not_hangs_on_what_it_denies_and_the_head_is_what_holds(tmp_path):
    t, words, groups, _ = mended(tmp_path)
    denied = groups[words[1001]["parent"]]
    whole = groups[denied["parent"]]
    assert denied["head"] == ID(1002) and denied["relation"] == 4 and words[1001]["relation"] == 2
    assert whole["head"] == ID(1005) and whole["content"] == ID(1006) and words[1004]["relation"] == 7
    assert check.report(t.words, t.nodes)["whole"]


def test_an_article_can_stand_for_a_noun_and_habits_stay(tmp_path):
    _, words, groups, _ = mended(tmp_path)
    those, inside, clause = groups[words[2001]["parent"]], groups[words[2002]["parent"]], groups[words[3001]["parent"]]
    assert (those["head"], those["class"], those["article"], those["content"]) == (ID(2001), 140, 1, ID(2001)) and inside["relation"] == 2
    assert (inside["head"], inside["content"]) == (ID(2002), ID(2003))                 # the preposition stays head
    assert (clause["head"], clause["content"], clause["clause"]) == (ID(3001), ID(3002), 3)   # so does "is"


def test_every_change_is_listed_and_can_be_taken_back(tmp_path):
    t, _, _, changes = mended(tmp_path)
    words, groups = {r["id"]: dict(r) for r in t.words}, {g["id"]: dict(g) for g in t.nodes}
    for c in reversed(changes):
        rows = words if c["what"] == "word" else groups
        if c["column"] == "id":
            del rows[c["id"]]
        else:
            assert rows[c["id"]][c["column"]] == c["new"] and c["why"]
            rows[c["id"]][c["column"]] = c["old"]
    before = greek.build(tmp_path / "flat")
    assert list(words.values()) == before.words
    assert [{k: g[k] for k in greek.NODE_COLUMNS} for g in groups.values()] == before.nodes


def test_the_command_builds_the_same_twice_and_refuses_an_old_folder(tmp_path):
    flat, full = folders(tmp_path)
    run = lambda out: subprocess.run([sys.executable, "-m", "lashon.trees", "greek", str(flat), str(tmp_path / out), str(full)], capture_output=True, text=True)
    assert run("a").returncode == run("b").returncode == 0 and run("a").returncode != 0
    for f in ("words.tsv", "groups.tsv", "rules.tsv", "changes.tsv", "build.json"):
        assert (tmp_path / "a" / f).read_bytes() == (tmp_path / "b" / f).read_bytes()
    assert all(r["why"] for r in csv.DictReader(open(tmp_path / "a" / "changes.tsv"), delimiter="\t"))


def test_an_article_again_beside_its_noun_is_not_the_head(tmp_path):
    """"the Father, the in heaven": in heaven describes the Father; "James, the of Zebedee": Zebedee is the owner. Alone ("those in heaven") the article stays."""
    two = lambda rule, inner: f'<sentence><wg class="np" rule="Np-Appos"><w xml:id="n40001004001" class="noun" strong="1">x</w><wg class="np" rule="{rule}">{w(4002, "det")}{inner}</wg></wg></sentence>'
    for rule, inner, relation in (("NpPp", f'<wg class="pp" rule="PrepNp">{w(4003, "prep")}{w(4004, "noun")}</wg>', 2), ("NPofNP", w(4003, "noun"), 1)):
        flat, full = tmp_path / rule / "flat", tmp_path / rule / "full"
        for folder, text in ((flat, f"<book>{two(rule, inner)}</book>"), (full, "<Sentences></Sentences>")):
            folder.mkdir(parents=True)
            (folder / "01-x.xml").write_text(text, encoding="utf-8")
        t = greek.build(flat)
        article = next(r for r in t.words if r["id"] == ID(4002))
        mine = next(g for g in t.nodes if g["id"] == article["parent"])
        mine["relation"], mine["head"] = 5, ID(4002)         # as the source has it
        changes = H.mend(t, S.sentences(full))
        assert (mine["head"], mine["relation"], article["relation"]) == (ID(4003), relation, 3)
        assert all(c["why"] for c in changes)
