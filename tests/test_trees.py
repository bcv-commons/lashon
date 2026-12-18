"""The numbered source trees: numbers, heads, relations, roles and the completeness check, on a small made-up book."""
import json
import subprocess
import sys

from lashon.trees import check, greek, numbers

BOOK = """<?xml version="1.0" encoding="UTF-8"?>
<book id="MAT">
 <sentence>
  <wg class="cl" rule="S-V-O">
   <wg class="np" rule="DetNP" role="s">
    <w xml:id="n40001001001" class="det" strong="3588" number="singular" case="nominative">the</w>
    <wg class="np" rule="NPofNP">
     <w xml:id="n40001001002" class="noun" strong="5207" number="singular" gender="masculine" case="nominative">son</w>
     <w xml:id="n40001001003" class="noun" type="proper" strong="1138" case="genitive">David</w>
    </wg>
   </wg>
   <w xml:id="n40001001004" class="verb" role="v" strong="2983" person="third" number="singular" tense="aorist" voice="active" mood="indicative">took</w>
   <wg class="np" rule="NumpNP" role="o">
    <w xml:id="n40001001005" class="num" strong="5140">three</w>
    <w xml:id="n40001001006" class="noun" strong="740" number="plural">loaves</w>
   </wg>
  </wg>
 </sentence>
 <sentence>
  <wg rule="Conj-CL">
   <w xml:id="n40001002001" class="conj" strong="2532">and</w>
   <wg class="cl" rule="V-ADV">
    <w xml:id="n40001002002" class="verb" role="v" strong="4198" voice="middlepassive" mood="indicative">went</w>
    <wg class="pp" rule="PrepNp" role="adv">
     <w xml:id="n40001002003" class="prep" strong="1519">into</w>
     <w xml:id="n40001002004" class="noun" strong="4172">city</w>
    </wg>
   </wg>
  </wg>
 </sentence>
</book>
"""


def built(tmp_path):
    (tmp_path / "01-matthew.xml").write_text(BOOK)
    return greek.build(tmp_path)


def test_words_get_their_numbers(tmp_path):
    t = built(tmp_path)
    w = {r["id"]: r for r in t.words}
    assert [w[40001001001 + k]["class"] for k in range(6)] == [40, 10, 11, 20, 13, 10]
    took = w[40001001004]
    assert (took["lexeme"], took["language"], took["person"], took["number"], took["tense"], took["voice"], took["mood"]) == (2983, 3, 3, 1, 4, 1, 1)
    assert w[40001002002]["voice"] == 4 and w[40001001003]["case"] == 2 and not t.unknown


def test_heads_relations_and_roles(tmp_path):
    t = built(tmp_path)
    w = {r["id"]: r for r in t.words}
    g = {r["id"]: r for r in t.nodes}
    of = lambda wid: g[w[wid]["parent"]]
    assert w[40001001001]["relation"] == 3 and w[40001001003]["relation"] == 1            # article; owner
    assert of(40001001002)["head"] == 40001001002 and of(40001001001)["head"] == 40001001002
    assert of(40001001005)["head"] == 40001001006 and w[40001001005]["relation"] == 2      # "three loaves": the noun is head
    assert of(40001001003)["role"] == 0 and g[of(40001001001)["id"]]["role"] == 2 and w[40001001004]["role"] == 1
    assert of(40001001005)["role"] == 3 and of(40001001005)["class"] == 110
    pp = of(40001002003)
    assert pp["class"] == 150 and pp["head"] == 40001002003 and pp["role"] == 7 and w[40001002004]["relation"] == 6
    assert w[40001002001]["relation"] == 7                                                 # "and" on what it joins
    clauses = [r for r in t.nodes if r["class"] == 200]
    assert len(clauses) == 2 and all(c["kind"] == 1 for c in clauses)


def test_the_check_finds_a_whole_tree_whole_and_a_broken_one_broken(tmp_path):
    t = built(tmp_path)
    r = check.report(t.words, t.nodes)
    assert r["whole"] and r["words inside a clause"] < 1 and r["group parts (not head) without a relation"][0] == 0
    t.nodes[1]["head"] = 40001002004                                                       # a head outside its group
    t.words[0]["parent"] = 999
    r = check.report(t.words, t.nodes)
    assert not r["whole"] and r["faults"]["word without its group"] == 1


def test_number_tables_are_unique_and_written_in_english():
    for name, table in numbers.TABLES.items():
        assert 0 not in table and len({n for n, _ in table.values()}) == len(table), name
    page = numbers.markdown()
    assert "| 150 | preposition group |" in page and "| 8 | set beside the clause" in page
    assert numbers.number(numbers.CASE, "genitive") == 2 and numbers.number(numbers.CASE, "") == 0


def test_the_command_writes_a_fresh_folder_and_refuses_an_old_one(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "01-matthew.xml").write_text(BOOK)
    out = tmp_path / "out"
    run = lambda: subprocess.run([sys.executable, "-m", "lashon.trees", "greek", str(src), str(out)], capture_output=True, text=True)
    first = run()
    assert first.returncode == 0 and json.loads((out / "build.json").read_text())["report"]["whole"]
    assert (out / "words.tsv").read_text().splitlines()[0].startswith("id\tsentence\tparent")
    assert run().returncode != 0


def test_the_loop_reads_the_numbered_tree(tmp_path):
    from lashon.loop import real
    from lashon.trees.__main__ import write
    src = tmp_path / "src"
    src.mkdir()
    (src / "01-matthew.xml").write_text(BOOK)
    write(greek.build(src), tmp_path / "out", src, greek.WORD_COLUMNS, greek.NODE_COLUMNS)
    rows = real.source_numbered({"numbered": tmp_path / "out"})
    one = rows["MAT 1:1"]
    assert [r[0] for r in one] == ["grc:3588", "grc:5207", "grc:1138", "grc:2983", "grc:5140", "grc:740"]
    assert [r[1] for r in one] == ["c", "S", "G", "V", "J", "O"]
    assert one[2][6] == 1 and one[1][5] == (2,) and one[3][2] == "3s"          # David owns son; the verb is third singular
    assert len({r[3] for r in one}) == 1 and one[1][4] == one[2][4] != one[5][4]  # one clause; son and David in one part
    two = rows["MAT 1:2"]
    assert two[0][3] == two[1][3] and [r[1] for r in two] == ["c", "V", "c", "A"]  # "and" goes with the clause it joins
