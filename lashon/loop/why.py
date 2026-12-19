# SPDX-License-Identifier: MIT
"""Why a piece that is another source word is in the kit, or is not. Letters can stand at the end of words clearly more often beside a source word
and still not pay, for different reasons in different languages and at different pieces; each is measured here, for every piece the loop looks at:

  beside, elsewhere   how often linked words have the letters where the source word is near by and free, and how often words of the same kinds have them at all;
  in stems            how many of the words with these letters have them in a stem the kit holds whole (they are paid for there already);
  alone, cut          the change of the whole number, in bits, when the piece is put in, and when the stems that hold its letters are cut as well, word by word
                      (run.cut_stems); counted only if the piece is still there in the end, for the other words of the kit are tidied on the way. For a piece of the kit: the change when it is taken out."""
from __future__ import annotations

from . import model as M, run as R

KEPT, STEMS, DIFFER, SELDOM, LITTLE, OPEN = "kept", "stems hold it already", "often not said with it", "too seldom", "gains too little", "would pay, not tried yet"
FIELDS = ("lexeme", "piece", "in the kit", "words", "beside", "elsewhere", "in stems", "alone", "cut", "bar", "reasons")      # bar: so many bits a change has to gain to be taken


def reasons(row: dict) -> list:
    """The reasons that hold, from the measured figures; more than one can."""
    if row["in the kit"]:
        return [KEPT]
    if row["cut"] < -row["bar"]:
        return [OPEN]
    out = [STEMS] if row["in stems"] >= .5 else []
    if row["beside"] < .5:
        out.append(DIFFER)
    if row["words"] < 20:
        out.append(SELDOM)
    return out or [LITTLE]


def pieces(reader, state, most: int = 12) -> list:
    """A row (FIELDS) for each piece of the kit and for the `most` surest ones that are not in it. `reader`: run.Reader with the setting `joined`."""
    now = reader.read(state)
    total, held, forms, rows = now["length"]["total"], now["held"], now["forms"], state["rows"]
    batch, out = R.propose_joined(reader, now), []
    new = [(x, p) for _, x, p, _ in batch if p][:most]
    for x, p in [*((x, p) for x, t in sorted(state.get("joined", {}).items()) for p in sorted(t) if p), *new]:
        side, letters = M.piece_of(p)
        row_bar = round(reader.set["least_gain"] * total, 1)
        kept, star, plain = (x, p) not in new, "*" if "*:" in p else "", f"{side}:{letters}"
        fams = [f for y, f, e in held if y == star + x and not e]
        beside, there = sum(held.get((star + x, f, plain), 0) for f in fams), sum(held[star + x, f, ""] for f in fams)
        whole, all_ = sum(held.get((f"~{f}", "", plain), 0) for f in fams), sum(held[f"~{f}", "", ""] for f in fams)
        ends = str.startswith if side == "front" else str.endswith
        words = {k: n for k, n in forms.items() if ends(k[1], letters)}
        stems = sum(n for (y, w, _), n in words.items() if any(ends(s, letters) and s in w for s in rows.get(y, {})))
        row = {"lexeme": x, "piece": p, "in the kit": kept, "words": beside, "beside": round(beside / max(1, there), 3), "elsewhere": round(whole / max(1, all_), 3), "in stems": round(stems / max(1, sum(words.values())), 3), "bar": row_bar}
        if kept:
            t = state["joined"][x]
            row |= {"words": t[p], "beside": round(t[p] / max(1, sum(t.values())), 3)}
            less = {**state, "joined": {y: {q: n for q, n in u.items() if (y, q) != (x, p)} for y, u in state["joined"].items() if y != x or any(q not in ("", p) for q in u)}}
            row["alone"] = row["cut"] = round(reader.settle(less, hot=False, want="state")["length"]["total"] - total, 1)
        else:
            got = R.cut_stems(reader, now, [op for op in batch if op[1] == x], x, p)
            row["alone"] = round(got["whole"] - total, 1)
            row["cut"] = round(min(t for t in (got["all"], got["each"], got["whole"]) if t is not None) - total, 1) if got["stays"] else max(0.0, row["alone"])
        out.append({**row, "reasons": reasons(row)})
    return out
