"""The Rust program (rust/src/main.rs) that answers the learner's bodies. engine.py (Run.solve) holds the same in Python, as the reference:
the program gives the same bindings in the same order for the bodies it knows and leaves the others to Python. Speed only.

Build:  cargo build --release --manifest-path lashon/kitengine/rust/Cargo.toml     (no packages are fetched: it has none)
The program is looked for in rust/target/release, or where LASHON_KITSOLVER says. settings.json "solver": "rust" uses it when it is
there (else Python, silently: the answers are the same); "python" never uses it."""
import os, subprocess, tempfile
from pathlib import Path
from . import sexp
from .engine import SET

def program():
    p = Path(os.environ.get("LASHON_KITSOLVER") or Path(__file__).parent / "rust/target/release/lashon-kitsolver")
    return p if SET.get("solver", "rust") == "rust" and p.exists() else None

class Fast:
    """One process for one learning: the text and the source words once, the ties whenever the learner builds a new run."""
    def __init__(self, t, src, run):
        self.dir = tempfile.TemporaryDirectory(prefix="lashon-kitsolver-"); self.n = 0; d = Path(self.dir.name)
        self.p = subprocess.Popen([str(program())], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        with open(d / "text.tsv", "w", encoding="utf-8") as f:
            f.write(f"S\t{run.min_stem}\t{SET['written_often']}\t{SET['evidence_link_sureness']}\n")
            for u in t.units: f.write(f"U\t{u[1]}\t{u[2][0]}\t{u[2][1]}\t{u[2][2]}\n")
            if src:
                for g, w in src.w.items(): f.write("G\t" + g + "\t" + "\t".join(f"{k}={v}" for k, v in w.items()) + "\n")
                for v, gs in src.byverse.items(): f.write("V\t" + "\t".join(v) + "\t" + "\t".join(gs) + "\n")
        self.ask(f"TEXT\t{d / 'text.tsv'}"); self.state(run)

    def ask(self, line):
        self.p.stdin.write(line + "\n"); self.p.stdin.flush(); a = self.p.stdout.readline().strip()
        if not a.startswith("ok"): raise RuntimeError(f"the solver program: {a or 'no answer'} ({line})")
        return a

    def state(self, run):
        """The ties as this run has them (the input's, and those the lines found so far made)."""
        self.run = run; self.n += 1; p = Path(self.dir.name) / f"state-{self.n}.tsv"
        with open(p, "w", encoding="utf-8") as f:
            for i in sorted(run.ties):
                for g in run.ties[i]: f.write(f"T\t{i}\t{g}\n")
            for (i, g), s in run.tsure.items(): f.write(f"Z\t{i}\t{g}\t{s}\n")
            for g, l in run.trev.items():
                if l: f.write("R\t" + g + "\t" + "\t".join(map(str, l)) + "\n")
        self.ask(f"STATE\t{p}")

    def solve(self, bodies):
        """The bindings of each body, in the order of the bodies: per body a list of environments, or None for a body the program does not know."""
        d = Path(self.dir.name); self.n += 1; q, a = d / f"q-{self.n}.tsv", d / f"a-{self.n}.tsv"
        holes = ";".join(f"{v} {lo} {hi}" for v, (lo, hi) in self.run.hole_len.items())
        with open(q, "w", encoding="utf-8") as f:
            for k, b in enumerate(bodies): f.write(f"{k}\t{holes}\t" + " ".join(sexp.dump(b).split()) + "\n")
        self.ask(f"SOLVE\t{q}\t{a}"); out = [None] * len(bodies); cur = None; cols = None
        with open(a, encoding="utf-8") as f:
            for l in f:
                z = l.rstrip("\n").split("\t")
                if cur is None:
                    if z[0] == "Q": cur = int(z[1]); cols = z[2:]; out[cur] = []
                    continue                 # "X": left to Python
                if z[0] == "E" and len(z) == 3 and z[1] == str(cur) and z[2] == str(len(out[cur])): cur = None; continue
                out[cur].append({c: (int(v[1:]) if v[:1] == "#" else v) for c, v in zip(cols, z)} if cols else {})
        assert cur is None, "the solver program's answer broke off"
        os.remove(q); os.remove(a); return out

    def close(self):
        try: self.p.stdin.close(); self.p.wait(timeout=10)
        except Exception: self.p.kill()
        self.dir.cleanup()
