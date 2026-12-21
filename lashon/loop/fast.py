# SPDX-License-Identifier: MIT
"""The Rust process (rust/src/main.rs) that tries out states and finds new rows. model.py and run.py hold the same in Python, as the reference.

Build:  cargo build --release --manifest-path lashon/loop/rust/Cargo.toml     (no packages are fetched: it has none)
The program is looked for in rust/target/release, or where LASHON_LOOP_PROGRAM says.
"""
from __future__ import annotations

import collections
import os
import subprocess
from pathlib import Path

from . import model as M

Counter = collections.Counter


def program() -> Path | None:
    path = Path(os.environ.get("LASHON_LOOP_PROGRAM") or Path(__file__).parent / "rust/target/release/lashon-loop")
    return path if path.exists() else None


class Process:
    def __init__(self, verses, base, beam: int, parts: int, joined: bool = False):
        self.joined = bool(joined)
        self.run = subprocess.Popen([str(program()), str(beam), str(parts), str(int(joined))], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        rows = [str(len(verses))]
        for v in verses:
            rows.append(f"{len(v['src'])}\t{len(v['tgt'])}")
            rows += ["\t".join((w[M.X], w[M.CAT], w[M.CELL], str(w[M.CLAUSE]), str(w[M.PART]), ",".join(map(str, w[M.OWNERS])), str(w[M.OWNED]), ",".join(f"{i}:{name}" for i, name in w[M.NAMED]) if len(w) > M.NAMED else "", w[M.TOLD] if len(w) > M.TOLD else "")) for w in v["src"]]
            rows += [f"{w}\t{base.price(w)!r}" for w in v["tgt"]]
        near = [f"{x}\t{w}\t{b!r}" for x, t in base.near.items() for w, b in t.items()]
        habits = [line for name in ("events", "hows") for line in self._table(base.habits[name])]
        alike = ["\t".join((x, *ys)) for x, ys in base.alike.items()]
        self._send([*rows, str(len(near)), *near, *habits, str(len(alike)), *alike])
        if next(self._lines()) != ["ready", str(len(verses))]:
            raise RuntimeError("the Rust reader did not take the text")

    def _send(self, rows) -> None:
        self.run.stdin.write("\n".join(rows) + "\n")
        self.run.stdin.flush()

    def _lines(self):
        while True:
            line = self.run.stdout.readline()
            if not line:
                raise RuntimeError(f"the Rust reader ended: {self.run.wait()}")
            row = line.rstrip("\n").split("\t")
            if row == ["end"]:
                return
            yield row

    @staticmethod
    def _table(t: dict) -> list:
        lines = [f"{a}\t{b}\t{n}" for a, own in t.items() for b, n in own.items()] + [a for a, own in t.items() if not own]
        return [str(len(lines)), *lines]

    def _state(self, s: dict) -> list:
        rows = []
        for name in ("rows", "events", "hows", "edges", "mids", "company", "joined", "told"):
            rows += self._table(s.get(name) or {})
        return [*rows, str(len(s["linkers"])), *(f"{w}\t{n}" for w, n in s["linkers"].items()), str(len(s["given"])), *(f"{k}\t{w}" for k, w in s["given"].items())]

    def trial(self, state: dict, soft) -> dict:
        self._send([f"trial\t{soft if soft == 'rows' else 'strict' if soft == 0 else repr(soft)}", *self._state(state)])
        return self._answer()["state"]

    def read(self, state: dict) -> dict:
        self._send(["read", *self._state(state)])
        return self._answer()

    def worth(self, state: dict) -> dict:
        """The uses and the savings of the rows, as `read` counts them."""
        self._send(["worth", *self._state(state)])
        return self._answer()["counts"]

    def links(self, state: dict, seen=None) -> list:
        """For each verse what `encode` of model.py gives as its links. `seen`: how often each source word stands in the text the kit was learned from, where that is another one."""
        seen = [f"{x}\t{n}" for x, n in (seen or {}).items()]
        self._send(["links", *self._state(state), str(len(seen)), *seen])
        out = []
        for kind, *f in self._lines():
            if kind == "verse":
                out.append([])
            elif not f:
                out[-1].append(None if kind == "-" else int(kind[1:]) if kind[0] == "<" else kind)
            else:
                stem, how, rest = f[0], f[1], f[2:]
                marks, got = [tuple(rest[k + 1:k + 3]) for k in range(0, len(rest), 3) if rest[k] == "m"], tuple((int(rest[k + 1]), rest[k + 2]) for k in range(0, len(rest), 3) if rest[k] == "g")
                edge, mid = ("", "") if not marks else marks[0] if len(marks) == 1 else tuple(zip(*marks))
                out[-1].append((int(kind), stem, how, edge, mid, *((got,) if got else ())))
        return out

    def settle(self, state: dict, hot: bool, want: str = "all", below: float | None = None) -> dict:
        """want "state": state and length only. below: where the total is not under it, the length only (the state is empty then)."""
        self._send([f"settle\t{'hot' if hot else 'cool'}\t{want}\t{'-' if below is None else repr(below)}", *self._state(state)])
        return self._answer()

    def _answer(self) -> dict:
        """As Reader.read of run.py gives it."""
        state, c, left, length = M.empty(), M.fresh(), [], {}
        more = {"between": Counter(), "forms": Counter(), "beside": Counter(), "after": Counter(), **({"held": Counter()} if self.joined else {})}
        places = lambda s: [int(k) for k in s.split(",")] if s else []
        for kind, *f in self._lines():
            if kind == "state":
                if f[0] in ("linkers", "given"):
                    state[f[0]][f[1]] = int(f[2])
                else:
                    state[f[0]].setdefault(f[1], {})[f[2]] = int(f[3])
            elif kind == "count":
                c[f[0]][f[1] if f[0] == "linkers" else (f[1], f[2])] = int(f[-1])
            elif kind in ("saved", "open"):
                c[kind][f[0], f[1]] = float(f[2])
            elif kind == "bits":
                names = (*M.KIT, *M.TEXT, "total")
                if len(names) != len(f):
                    raise RuntimeError("the Rust reader is of another version: build it again")
                length = dict(zip(names, map(float, f)))
            elif kind == "left":
                left.append((int(f[0]), places(f[1]), places(f[2])))
            else:
                more[kind][f[0] if kind == "between" else tuple(f[:-1])] = int(f[-1])
        return {"counts": c, "state": state, "length": length, "left": left, **more}

    def rows(self, state: dict, left, least: int, salt: int) -> list:
        have = [f"{x}\t{s}" for x, t in state["rows"].items() for s in t]
        text = lambda k: "*" if isinstance(k, range) else ",".join(map(str, k))         # a range: every word of the verse
        self._send([f"rows\t{salt}\t{least}", str(len(have)), *have, *(f"{text(u)}\t{text(used)}" for _, u, used in left)])
        return [("row", x, p, max(1, int(n) // 2)) for _, x, p, n in self._lines()]

    def close(self) -> None:
        self.run.stdin.close()
        self.run.wait(timeout=10)
        self.run.stdout.close()
