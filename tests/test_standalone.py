"""lashon stands alone: every module imports with anaf (lexeme_aligner) made unimportable."""
import importlib
import pkgutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PROBE = r'''
import importlib, pkgutil, sys
class Block:
    def find_spec(self, name, path=None, target=None):
        if name == "lexeme_aligner" or name.startswith("lexeme_aligner."):
            raise ImportError("anaf is blocked in this test")
sys.meta_path.insert(0, Block())
import lashon
bad = []
for m in pkgutil.walk_packages(lashon.__path__, "lashon."):
    if m.name.startswith("lashon.vendor.bibles.") or m.name.endswith(".__main__"):
        continue                      # bibles' files import each other by plain name (usj_source puts their folder on sys.path)
    try:
        importlib.import_module(m.name)
    except ModuleNotFoundError as e:
        if e.name and e.name.split(".")[0] in ("pyarrow", "numpy", "scipy", "lang2vec", "huggingface_hub", "pandas"):
            continue                  # optional outside libraries
        bad.append(f"{m.name}: {e!r}")
    except Exception as e:
        bad.append(f"{m.name}: {e!r}")
print("\n".join(bad))
sys.exit(1 if bad else 0)
'''


def test_every_module_imports_without_anaf():
    r = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr


def test_vendored_tokenizer_is_bibles_copy():
    import hashlib
    sums = {f: hashlib.sha256((ROOT / "lashon/vendor/bibles" / f).read_bytes()).hexdigest()[:12]
            for f in ("bcv_tokenize.py", "verse_text.py", "plain_text.py")}
    assert sums == {"bcv_tokenize.py": "81fb9775b489", "verse_text.py": "ee39e3bf75bf", "plain_text.py": "b576fdd29a0c"}


def test_splitter_code_id_unchanged():
    """The cut's delivery id hashes these files: they moved from anaf byte for byte (2026-12-11)."""
    import hashlib
    d = ROOT / "lashon/cuts/family_split"
    from lashon.cuts.family_split.spec import CODE
    assert hashlib.sha256(b"".join((d / f).read_bytes() for f in CODE)).hexdigest()[:12] == "1153fa810455"
