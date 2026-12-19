# SPDX-License-Identifier: MIT
"""Reads one feature file of a Text-Fabric / Context-Fabric dataset: lines "node(s) TAB value", a line without its node goes on from the one before."""
from pathlib import Path


def _body(path):
    with open(path, encoding="utf-8") as f:
        for line in f:                  # the head: lines with "@", then an empty one
            if line == "\n":
                break
        yield from (line.rstrip("\n") for line in f)


def _nodes(text: str):
    for part in text.split(","):
        a, _, b = part.partition("-")
        yield from range(int(a), int(b or a) + 1)


def _unescaped(v: str) -> str:
    return v.replace("\\t", "\t").replace("\\n", "\n").replace("\\\\", "\\")


def node_feature(folder, name: str, most: int | None = None) -> dict:
    """{node: value}; `most`: only nodes up to this number, where the file is in their order."""
    out, at = {}, 0
    for line in _body(Path(folder) / f"{name}.tf"):
        first, tab, value = line.partition("\t")
        if tab:
            nodes = _nodes(first)
        else:
            nodes, value = (at + 1,), first
        for at in nodes:
            if value:
                out[at] = _unescaped(value)
    return out if most is None else {k: v for k, v in out.items() if k <= most}


def edge_feature(folder, name: str, values: bool = False) -> list:
    """[(from, to, value)] ("" without values). A line: from TAB to TAB value; `from` may be missing as above."""
    out, at = [], 0
    for line in _body(Path(folder) / f"{name}.tf"):
        fields = line.split("\t")
        own = len(fields) == (3 if values else 2)
        if own:
            froms = tuple(_nodes(fields[0]))
            fields = fields[1:]
        else:
            froms = (at + 1,)
        if not fields[0]:
            at = froms[-1]
            continue
        for at in froms:
            out += [(at, to, fields[1] if values and len(fields) > 1 else "") for to in _nodes(fields[0])]
    return out


def slots(folder) -> dict:
    """{node: (its first word, its last word, how many)} of `oslots`."""
    out, at = {}, 0
    for line in _body(Path(folder) / "oslots.tf"):
        first, tab, value = line.partition("\t")
        at = int(first.split("-")[0]) if tab else at + 1
        words = list(_nodes(value if tab else first))
        if tab and "-" in first:
            raise ValueError("several nodes with one set of words")
        out[at] = words
    return out
