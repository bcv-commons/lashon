# SPDX-License-Identifier: MIT
import pytest
from lashon.loop import rules as R

BOOK = '''
# an invented language
language xx order=svo
table link by group = 1:wa 2:ya 3:"l a"
fact group moto = 2
[of] add link : group? => link[group]
[of-names] add link : class=name group? => wa 0.9 | ya 0.1
[person] form verb.front : subject.group=1|2 number!=p => a
word : lexeme=xyz:12 => -
word : lemma=ab* count>=3 => "two words" 0.7 | na 0.3
order : class=adj => after head
order : class=adv => last
sound : n => m / _ b|p
'''


def test_every_line_comes_back():
    said, rules = R.read(BOOK)
    assert len(said) == 3 and len(rules) == 8
    for x in said + rules:
        assert R.read_line(R.write(x)) == x


def test_sentences():
    _, rules = R.read(BOOK)
    by = {r["id"]: R.say(r) for r in rules if r["id"]}
    assert by["of"] == "If the group of the word is known, between the word and the one it belongs to comes the entry of the table link for the group of the word."
    assert by["person"] == 'If the number of the word is not p and the group of its subject is 1 or 2, the verb has at its front "a".'
    assert R.say(rules[-1]) == "n becomes m before b|p."


def test_which_rule_wins():
    said, rules = R.read(BOOK)
    tables = {d["name"]: d for d in said if d["declares"] == "table"}
    links = [r for r in rules if r["kind"] == "add"]
    assert R.decide(links, {"class": "noun", "group": "2"}, tables)[1] == "ya"
    assert R.decide(links, {"class": "noun", "group": "9"}, tables) is None        # no entry for it
    assert R.decide(links, {"class": "noun"}, tables) is None
    assert R.decide(links, {"class": "name", "group": "2"}, tables)[1] == "ya"     # the surer one
    _, two = R.read("word : a=1 => x\nword : a=1 b=2 => y\nword : a=1 => z")
    assert R.decide(two, {"a": "1", "b": "2"})[1] == "y" and R.decide(two, {"a": "1"})[1] == "z"
    verb = [r for r in rules if r["kind"] == "form"]
    assert R.decide(verb, {"number": "s", "subject": {"group": "1"}})[1] == "a"
    assert R.decide(verb, {"number": "s", "subject": None}) is None and R.decide(verb, {"number": "p", "subject": {"group": "1"}}) is None


@pytest.mark.parametrize("line", ["verb : a=1 => x", "word a=1 => x", "word : a=1", "word : A => x", "add beside : a=1 => x", "form verb : => x", "add link : => nowhere[group]",
                                  "word : uncle.group=1 => x", "order : => near head", 'word : a="1 => x', "word : a=b*|c => x", "table t by group = 1"])
def test_faults_are_told(line):
    with pytest.raises(R.RuleError):
        R.read(line)
