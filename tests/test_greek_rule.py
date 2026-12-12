"""Greek words have one place (docs/scope.md, principle 8): the shared files hold no Greek script and never load lashon.greek."""
import subprocess
import sys
from pathlib import Path

from lashon import greek_rule as R

ROOT = Path(__file__).resolve().parents[1]
THETA, BETA = chr(0x3B8), chr(0x3B2)          # written by number, so that this file holds no Greek script itself

PROBE = r'''
import importlib, pkgutil, sys
class Block:
    def find_spec(self, name, path=None, target=None):
        if name == "lashon.greek" or name.startswith("lashon.greek."):
            raise ImportError("lashon.greek is blocked in this test")
sys.meta_path.insert(0, Block())
import lashon
bad = []
for m in pkgutil.walk_packages(lashon.__path__, "lashon."):
    if m.name.startswith(("lashon.greek", "lashon.vendor.bibles.")) or m.name.endswith(".__main__"):
        continue
    try:
        importlib.import_module(m.name)
    except ModuleNotFoundError as e:
        if e.name and e.name.split(".")[0] in ("pyarrow", "numpy", "scipy", "lang2vec", "huggingface_hub", "pandas"):
            continue                  # optional outside libraries
        bad.append(f"{m.name}: {e!r}")
    except Exception as e:
        bad.append(f"{m.name}: {e!r}")
bad += [f"loaded: {n}" for n in sys.modules if n == "lashon.greek" or n.startswith("lashon.greek.")]
print("\n".join(bad))
sys.exit(1 if bad else 0)
'''


def test_shared_files_hold_no_greek_and_do_not_import_the_greek_part():
    found = [m for p in R.shared_files() for m in R.findings(p)]
    assert not found, "\n".join(found)


def test_shared_modules_import_with_the_greek_part_blocked():
    r = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr


def _tree(tmp_path, monkeypatch, files):
    monkeypatch.setattr(R, "ROOT", tmp_path)
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return {rel: R.findings(tmp_path / rel) for rel in files}


def test_the_check_finds_greek_script_only_in_shared_files(tmp_path, monkeypatch):
    got = _tree(tmp_path, monkeypatch, {
        "lashon/lists/a.py": f"X = '{THETA}'\n",                    # shared code
        "lashon/lists/data.tsv": f"id\tword\n1\t{THETA}\n",         # shared data
        "tests/test_a.py": f"# {THETA}\n",                          # a comment counts
        "kits/abc/lists/a.json": f'["{THETA}"]',                    # a kit section the builders read
        "lashon/greek/a.py": f"X = '{THETA}'\n",                    # the Greek part
        "tests/greek/test_a.py": f"X = '{THETA}'\n",
        "kits/abc/greek/names.tsv": f"{THETA}\n",                   # a kit's Greek section
        "docs/a.md": f"{THETA}\n",                                  # documents are not tools
        "lashon/lists/clean.py": "X = 'grc:2316'\n",
    })
    assert [k for k, v in got.items() if v] == ["lashon/lists/a.py", "lashon/lists/data.tsv", "tests/test_a.py", "kits/abc/lists/a.json"]


def test_the_check_finds_every_way_of_importing_the_greek_part(tmp_path, monkeypatch):
    got = _tree(tmp_path, monkeypatch, {
        "lashon/a.py": "import lashon.greek.names\n",
        "lashon/b.py": "from lashon.greek import names\n",
        "lashon/c.py": "from lashon import greek\n",
        "lashon/cuts/d.py": "def f():\n    from ..greek import names\n",
        "lashon/__init__.py": "from . import greek\n",
        "lashon/e.py": "import importlib\nM = importlib.import_module('lashon.greek.names')\n",
        "lashon/ok.py": "from lashon.base import refs\nNOTE = 'see lashon.greek for the words'\n",
        "lashon/greek/x.py": "from lashon.greek import names\n",
    })
    assert [k for k, v in got.items() if v] == ["lashon/a.py", "lashon/b.py", "lashon/c.py", "lashon/cuts/d.py", "lashon/__init__.py", "lashon/e.py"]


def test_exceptions_are_narrow(tmp_path, monkeypatch):
    line = f"NEG = {{'{THETA}'}}"
    monkeypatch.setattr(R, "PINNED_LINES", {"lashon/cuts/split_gen.py": {R._line_sum(line)}})
    monkeypatch.setattr(R, "LETTERS", {"lashon/cuts/number.py": {BETA}})
    got = _tree(tmp_path, monkeypatch, {
        "lashon/cuts/split_gen.py": line + "\n",                                    # the pinned line, unchanged
        "lashon/cuts/split_gen2.py": line + "\n",                                   # the same line in another file
        "lashon/cuts/number.py": f"PLAIN = {{'{BETA}': 'b'}}\n",                    # the phonetic letter
        "lashon/cuts/number2.py": f"PLAIN = {{'{BETA}': 'b', '{THETA}': 't'}}\n",
    })
    assert [k for k, v in got.items() if v] == ["lashon/cuts/split_gen2.py", "lashon/cuts/number2.py"]
    (tmp_path / "lashon/cuts/split_gen.py").write_text(line[:-2] + f", '{THETA}{THETA}'}}\n", encoding="utf-8")   # the pinned line grew
    assert R.findings(tmp_path / "lashon/cuts/split_gen.py")


def test_the_pinned_lines_are_still_the_two_of_2026_12_12():
    text = (ROOT / "lashon/cuts/split_gen.py").read_text(encoding="utf-8")
    assert {R._line_sum(l) for l in text.split("\n") if R.GREEK.search(l)} == R.PINNED_LINES["lashon/cuts/split_gen.py"]
