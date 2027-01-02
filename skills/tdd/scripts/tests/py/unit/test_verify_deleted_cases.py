"""In-process cases for veri/verify.py: deleted_cases and its git reads."""
import importlib

from verify_support import no_ambient_leaf_args  # noqa: F401


def test_deleted_cases_reads_one_listing_per_commit_and_each_distinct_test_blob_once_in_one_batched_read_6399(fake_processes):
    a_base = "def test_keeps():\n    pass\n"
    a_step = a_base + "\n\ndef test_dropped_6399():\n    assert 3 == 3\n"
    b = "def test_other():\n    assert 1 == 1\n"
    blobs = {"a1" * 20: a_base, "a2" * 20: a_step, "b1" * 20: b, "d1" * 20: "no cases here\n"}
    trees = {
        "ba5e001": {"README.md": "d1" * 20, "tests/test_a.py": "a1" * 20, "tests/test_b.py": "b1" * 20},
        "57e9002": {"README.md": "d1" * 20, "tests/test_a.py": "a2" * 20, "tests/test_b.py": "b1" * 20,
                    "tests/test_c.py": "b1" * 20},
        "71b0003": {"README.md": "d1" * 20, "tests/test_a.py": "a1" * 20, "tests/test_b.py": "b1" * 20,
                    "tests/test_c.py": "b1" * 20},
    }
    asked = []

    def listing(line, **_):
        words = line.split()
        tree = trees[words[-1]]
        if "--name-only" in words:
            return 0, "".join(path + "\0" for path in tree), ""
        return 0, "".join("100644 blob %s\t%s\0" % (oid, path) for path, oid in tree.items()), ""

    def batch(line, input=b"", **_):
        out = b""
        for wanted in input.decode().splitlines():
            commit, colon, path = wanted.partition(":")
            oid = trees[commit][path] if colon else wanted
            asked.append(oid)
            content = blobs[oid].encode()
            out += b"%s blob %d\n%s\n" % (oid.encode(), len(content), content)
        return 0, out, ""

    calls = fake_processes.answers({"git ls-tree": listing, "git cat-file --batch": batch})
    verify = importlib.import_module("veri.verify")

    deleted = verify.case_deletions.deleted_cases("ba5e001", "57e9002", "71b0003")

    assert deleted == [("tests/test_a.py", "test_dropped_6399")]
    assert sorted((argv[1], argv[-1]) for argv in calls.argvs if argv[1] == "ls-tree") == [
        ("ls-tree", "57e9002"), ("ls-tree", "71b0003"), ("ls-tree", "ba5e001")]
    assert [argv[1] for argv in calls.argvs if argv[1] != "ls-tree"] == ["cat-file"]
    assert sorted(asked) == ["a1" * 20, "a2" * 20, "b1" * 20]


def test_deleted_cases_answers_over_a_listing_holding_a_file_name_that_is_not_utf8_6399(fake_processes):
    kept = "def test_keeps():\n    pass\n"
    blobs = {"a1" * 20: kept, "a2" * 20: kept + "\n\ndef test_dropped_6399():\n    assert 3 == 3\n"}
    trees = {"ba5e001": "a1" * 20, "57e9002": "a2" * 20, "71b0003": "a1" * 20, "71b0004": "a2" * 20}

    def listing(line, **_):
        oid = trees[line.split()[-1]].encode()
        return 0, (b"100644 blob " + b"d1" * 20 + b"\ttests/caf\351.txt\0"
                   + b"100644 blob " + oid + b"\ttests/test_a.py\0"), ""

    def batch(line, input=b"", **_):
        out = b""
        for oid in input.decode().splitlines():
            content = blobs[oid].encode()
            out += b"%s blob %d\n%s\n" % (oid.encode(), len(content), content)
        return 0, out, ""

    fake_processes.answers({"git ls-tree": listing, "git cat-file --batch": batch})
    verify = importlib.import_module("veri.verify")

    none_deleted = verify.case_deletions.deleted_cases("ba5e001", "57e9002", "71b0004")
    one_deleted = verify.case_deletions.deleted_cases("ba5e001", "57e9002", "71b0003")

    assert (none_deleted, one_deleted) == ([], [("tests/test_a.py", "test_dropped_6399")])
