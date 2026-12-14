"""The verse-numbering tables are read from the working folder; a folder without them is refused, not passed over."""
import pytest

from lashon.base import versification as V


def test_reading_a_table_from_a_folder_without_them_is_refused(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    V.nt_variant_table.cache_clear()
    V.ot_variant_table.cache_clear()
    for read in (V.nt_variant_table, V.ot_variant_table, lambda: V.load_forward("hebrew"), lambda: V._load_vrs("eng"),
                 lambda: V.multiverse_pairs("hebrew")):
        with pytest.raises(FileNotFoundError, match="versification tables not found"):
            read()


def test_the_two_local_files_stay_optional(tmp_path, monkeypatch):
    (tmp_path / "pipeline" / "vendor" / "versification").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    V.nt_variant_table.cache_clear()
    V.ot_variant_table.cache_clear()
    V.ot_own_rows.cache_clear()
    assert V.nt_variant_table() == {} and V.ot_variant_table() == {} and V.ot_own_rows() == {}
    assert V.load_forward("hebrew") == {} and V._load_vrs("eng") == {}
    V.nt_variant_table.cache_clear()
    V.ot_variant_table.cache_clear()
    V.ot_own_rows.cache_clear()


def test_importing_needs_no_table():
    assert callable(V._need_tables)
