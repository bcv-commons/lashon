"""Feature files of a Text-Fabric dataset, and the source's rule names for runs of joined parts."""
from lashon.trees import hebrew, tf


def write(folder, name, body):
    (folder / f"{name}.tf").write_text(f"@node\n@valueType=str\n\n{body}\n", encoding="utf-8")


def test_lines_without_a_node_go_on_from_the_one_before(tmp_path):
    write(tmp_path, "a", "noun\nverb\n5\tart\nprep\n8-9\tcj\nx")
    assert tf.node_feature(tmp_path, "a") == {1: "noun", 2: "verb", 5: "art", 6: "prep", 8: "cj", 9: "cj", 10: "x"}
    write(tmp_path, "b", "4\t2\n2\n7\t1,3")
    assert [e[:2] for e in tf.edge_feature(tmp_path, "b")] == [(4, 2), (5, 2), (7, 1), (7, 3)]
    write(tmp_path, "c", "10\tsure\n3\t11\torder\n12\tsure")
    assert tf.edge_feature(tmp_path, "c", values=True) == [(1, 10, "sure"), (3, 11, "order"), (4, 12, "sure")]
    write(tmp_path, "oslots", "20\t1-3\n5,7")
    assert tf.slots(tmp_path) == {20: [1, 2, 3], 21: [5, 7]}


def test_joined_parts_are_told_by_the_rule():
    assert all(hebrew.JOINED.fullmatch(r) for r in ("NpaNp", "CLaCL", "ClCl", "ClCl2", "Conj3Np", "PPandPP", "CLandCL2", "NpNpNp", "2Np", "VPandVP"))
    assert not any(hebrew.JOINED.fullmatch(r) for r in ("PrepNp", "DetNP", "OmpNP", "NPofNP", "Np-Appos", "NpAdjp", "QuanNP", "V2CL", "Np2CL", "relCL", "V-S-O"))
