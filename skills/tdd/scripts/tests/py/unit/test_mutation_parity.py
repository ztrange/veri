"""In-process cases for veri/mutation_parity.py, the module mutation-parity.sh is a shim over."""
import importlib
import os
from types import SimpleNamespace


def test_a_row_whose_mutation_no_kept_case_catches_prints_an_unpinned_line_and_no_other_and_exits_1(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    suite_outputs = iter(["2 passed, 0 failed\n", "FAIL - old case\n1 passed, 1 failed\n"])

    def fake_run(command, **kwargs):
        stdout = next(suite_outputs) if command == ["./checks/gate.sh"] else ""
        return SimpleNamespace(stdout=stdout, stderr="", returncode=0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text("checks/gate.sh\told case\tredundant\tkept case\tgate.patch\n")

    code, _, err = run_cli(mutation_parity, [str(table)])

    assert (code, err) == (1, "UNPINNED: old case: no kept case fails when its mutation is applied\n")


def test_6410_a_covered_row_of_a_bash_suite_is_proven_when_the_old_case_and_the_kept_pytest_node_both_pass_unmutated_and_both_fail_under_the_patch(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    kept = "tests/test_gate.py::test_kept"
    patched = []

    def fake_run(command, **kwargs):
        stdout, returncode = "", 0
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
        elif command == ["./checks/gate.sh"]:
            stdout = "FAIL - old case\n1 passed, 1 failed\n" if patched else "2 passed, 0 failed\n"
        else:
            assert command[-1] == kept, command
            returncode = 1 if patched else 0
        return SimpleNamespace(stdout=stdout, stderr="", returncode=returncode)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"checks/gate.sh\told case\tcovered\t{kept}\tgate.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)])

    assert (code, out, err) == (0, f"old case\t{kept}\tgate.patch\tproven\n", "")


def test_6410_a_covered_row_of_a_pytest_suite_is_proven_by_running_only_the_old_and_kept_node_ids_unmutated_and_under_the_patch(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "tests/test_gate.py::test_old"
    kept = "tests/test_gate.py::test_kept"
    patched = []
    ran = set()
    refused = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        nodes = [arg for arg in command[command.index("no:cacheprovider") + 1:] if not arg.startswith("-")]
        if not nodes or not set(nodes) <= {old, kept}:
            refused.append(nodes)
            return SimpleNamespace(stdout="", stderr="", returncode=4)
        ran.update((node, bool(patched)) for node in nodes)
        word = "FAILED" if patched else "PASSED"
        stdout = "".join(f"{word} {node}\n" for node in nodes)
        return SimpleNamespace(stdout=stdout, stderr="", returncode=1 if patched else 0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"tests/test_gate.py\t{old}\tcovered\t{kept}\tgate.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)])

    assert refused == []
    assert (code, out, err) == (0, f"{old}\t{kept}\tgate.patch\tproven\n", "")
    assert ran == {(old, False), (kept, False), (old, True), (kept, True)}


def test_6903_a_covered_row_of_a_go_test_file_is_proven_by_running_each_case_alone_by_anchored_name_in_its_own_directory(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "pkg/sum/sum_test.go::TestSum"
    kept = "pkg/total/total_test.go::TestSumOfTwo"
    for node in (old, kept):
        test_file = tmp_path / node.split("::")[0]
        test_file.parent.mkdir(parents=True)
        test_file.write_text("package p\n")
    old_run = (("go", "test", "-run", "^TestSum$", "."), "pkg/sum")
    kept_run = (("go", "test", "-run", "^TestSumOfTwo$", "."), "pkg/total")
    patched = []
    ran = set()
    refused = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        directory = os.path.relpath(os.path.realpath(kwargs.get("cwd") or "."), os.path.realpath(tmp_path))
        call = (tuple(command), directory)
        if call not in (old_run, kept_run):
            refused.append(call)
            return SimpleNamespace(stdout="", stderr="", returncode=2)
        ran.add((call, bool(patched)))
        return SimpleNamespace(stdout="FAIL\n" if patched else "ok\n", stderr="", returncode=1 if patched else 0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"pkg/sum/sum_test.go\t{old}\tcovered\t{kept}\tsum.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert refused == []
    assert (code, out, err) == (0, f"{old}\t{kept}\tsum.patch\tproven\n", "")
    assert ran == {(old_run, False), (kept_run, False), (old_run, True), (kept_run, True)}


def test_6903_a_covered_row_of_a_go_test_file_at_the_repository_root_is_proven_by_running_each_case_alone_in_that_root(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "sum_test.go::TestSum"
    kept = "total_test.go::TestSumOfTwo"
    for node in (old, kept):
        (tmp_path / node.split("::")[0]).write_text("package p\n")
    old_run = ("go", "test", "-run", "^TestSum$", ".")
    kept_run = ("go", "test", "-run", "^TestSumOfTwo$", ".")
    patched = []
    ran = set()
    refused = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        cwd = kwargs.get("cwd")
        if cwd == "":
            raise FileNotFoundError(2, "No such file or directory", cwd)
        call = tuple(command)
        if call not in (old_run, kept_run) or os.path.realpath(cwd or ".") != os.path.realpath(tmp_path):
            refused.append((call, cwd))
            return SimpleNamespace(stdout="", stderr="", returncode=2)
        ran.add((call, bool(patched)))
        return SimpleNamespace(stdout="FAIL\n" if patched else "ok\n", stderr="", returncode=1 if patched else 0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"sum_test.go\t{old}\tcovered\t{kept}\tsum.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert refused == []
    assert (code, out, err) == (0, f"{old}\t{kept}\tsum.patch\tproven\n", "")
    assert ran == {(old_run, False), (kept_run, False), (old_run, True), (kept_run, True)}


def test_6903_a_covered_row_of_a_go_test_file_whose_patch_stops_the_package_building_is_unproven_saying_so_and_exits_1(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    markers = {"built": "[build failed]", "setup": "[setup failed]"}
    for marker_name in markers:
        for role in ("old", "kept"):
            directory = tmp_path / marker_name / role
            directory.mkdir(parents=True)
            (directory / "sum_test.go").write_text("package p\n")
    patched = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        if not patched:
            return SimpleNamespace(stdout="ok  \texample.com/p\t0.002s\n", stderr="", returncode=0)
        marker_name, role = os.path.relpath(os.path.realpath(kwargs["cwd"]), os.path.realpath(tmp_path)).split(os.sep)
        if role == "kept":
            return SimpleNamespace(stdout=f"FAIL\texample.com/p {markers[marker_name]}\nFAIL\n",
                                   stderr="# example.com/p\n./sum.go:3:9: undefined: x\n", returncode=1)
        return SimpleNamespace(stdout="--- FAIL: TestSum (0.00s)\nFAIL\nFAIL\texample.com/p\t0.002s\n",
                               stderr="", returncode=1)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    rows = [(f"{m}/old/sum_test.go", f"{m}/old/sum_test.go::TestSum", f"{m}/kept/sum_test.go::TestSumOfTwo",
             f"{m}.patch") for m in markers]
    table = tmp_path / "pairs.tsv"
    table.write_text("".join(f"{suite}\t{old}\tcovered\t{kept}\t{patch}\n" for suite, old, kept, patch in rows))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out) == (1, "".join(f"{old}\t{kept}\t{patch}\tunproven\n" for _, old, kept, patch in rows))
    lines = err.splitlines()
    assert len(lines) == len(rows), err
    for line, (_, old, kept, _patch) in zip(lines, rows, strict=True):
        assert "does not build under the patch" in line and kept in line and old not in line, err


def test_6903_a_covered_row_of_go_test_files_whose_patch_stops_only_the_old_cases_package_building_is_unproven_naming_the_old_case_and_exits_1(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    markers = {"built": "[build failed]", "setup": "[setup failed]"}
    for marker_name in markers:
        for role in ("old", "kept"):
            directory = tmp_path / marker_name / role
            directory.mkdir(parents=True)
            (directory / "sum_test.go").write_text("package p\n")
    patched = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        if not patched:
            return SimpleNamespace(stdout="ok  \texample.com/p\t0.002s\n", stderr="", returncode=0)
        marker_name, role = os.path.relpath(os.path.realpath(kwargs["cwd"]), os.path.realpath(tmp_path)).split(os.sep)
        if role == "old":
            return SimpleNamespace(stdout=f"FAIL\texample.com/p {markers[marker_name]}\nFAIL\n",
                                   stderr="# example.com/p\n./sum.go:3:9: undefined: x\n", returncode=1)
        return SimpleNamespace(stdout="--- FAIL: TestSumOfTwo (0.00s)\nFAIL\nFAIL\texample.com/p\t0.002s\n",
                               stderr="", returncode=1)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    rows = [(f"{m}/old/sum_test.go", f"{m}/old/sum_test.go::TestSum", f"{m}/kept/sum_test.go::TestSumOfTwo",
             f"{m}.patch") for m in markers]
    table = tmp_path / "pairs.tsv"
    table.write_text("".join(f"{suite}\t{old}\tcovered\t{kept}\t{patch}\n" for suite, old, kept, patch in rows))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out) == (1, "".join(f"{old}\t{kept}\t{patch}\tunproven\n" for _, old, kept, patch in rows))
    lines = err.splitlines()
    assert len(lines) == len(rows), err
    for line, (_, old, kept, _patch) in zip(lines, rows, strict=True):
        assert "does not build under the patch" in line and old in line and kept not in line, err


def test_6903_a_covered_row_of_a_go_test_file_whose_kept_case_still_passes_under_the_patch_prints_the_unpinned_line_and_exits_1(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "old/sum_test.go::TestSum"
    kept = "kept/sum_test.go::TestSumOfTwo"
    for role in ("old", "kept"):
        (tmp_path / role).mkdir()
        (tmp_path / role / "sum_test.go").write_text("package p\n")
    patched = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        if patched and os.path.basename(os.path.realpath(kwargs["cwd"])) == "old":
            return SimpleNamespace(stdout="--- FAIL: TestSum (0.00s)\nFAIL\nFAIL\texample.com/p/old\t0.002s\n",
                                   stderr="", returncode=1)
        return SimpleNamespace(stdout="ok  \texample.com/p\t0.002s\n", stderr="", returncode=0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"old/sum_test.go\t{old}\tcovered\t{kept}\tsum.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out, err) == (1, f"{old}\t{kept}\tsum.patch\tunproven\n",
                                f"UNPINNED: {old}: no kept case fails when its mutation is applied\n")


def test_6903_a_covered_row_of_a_go_test_file_whose_old_case_still_passes_under_the_patch_is_unproven_and_exits_1(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "old/sum_test.go::TestSum"
    kept = "kept/sum_test.go::TestSumOfTwo"
    for role in ("old", "kept"):
        (tmp_path / role).mkdir()
        (tmp_path / role / "sum_test.go").write_text("package p\n")
    patched = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        if patched and os.path.basename(os.path.realpath(kwargs["cwd"])) == "kept":
            return SimpleNamespace(stdout="--- FAIL: TestSumOfTwo (0.00s)\nFAIL\nFAIL\texample.com/p/kept\t0.002s\n",
                                   stderr="", returncode=1)
        return SimpleNamespace(stdout="ok  \texample.com/p\t0.002s\n", stderr="", returncode=0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"old/sum_test.go\t{old}\tcovered\t{kept}\tsum.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out) == (1, f"{old}\t{kept}\tsum.patch\tunproven\n"), err
    assert "UNPINNED:" not in err, err


def test_6903_a_covered_row_of_a_go_test_file_whose_old_case_fails_on_the_unmutated_tree_is_unproven_saying_already_failing_unmutated(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "old/sum_test.go::TestSum"
    kept = "kept/sum_test.go::TestSumOfTwo"
    for role in ("old", "kept"):
        (tmp_path / role).mkdir()
        (tmp_path / role / "sum_test.go").write_text("package p\n")
    patched = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        if patched or os.path.basename(os.path.realpath(kwargs["cwd"])) == "old":
            return SimpleNamespace(stdout="--- FAIL: TestSum (0.00s)\nFAIL\nFAIL\texample.com/p\t0.002s\n",
                                   stderr="", returncode=1)
        return SimpleNamespace(stdout="ok  \texample.com/p\t0.002s\n", stderr="", returncode=0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"old/sum_test.go\t{old}\tcovered\t{kept}\tsum.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out, err) == (1, f"{old}\t{kept}\tsum.patch\tunproven\n",
                                f"already failing unmutated: old case {old}\n")


def test_6903_a_covered_row_of_a_go_test_file_whose_kept_case_fails_on_the_unmutated_tree_is_unproven_saying_already_failing_unmutated(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "old/sum_test.go::TestSum"
    kept = "kept/sum_test.go::TestSumOfTwo"
    for role in ("old", "kept"):
        (tmp_path / role).mkdir()
        (tmp_path / role / "sum_test.go").write_text("package p\n")
    patched = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        if patched or os.path.basename(os.path.realpath(kwargs["cwd"])) == "kept":
            return SimpleNamespace(stdout="--- FAIL: TestSumOfTwo (0.00s)\nFAIL\nFAIL\texample.com/p\t0.002s\n",
                                   stderr="", returncode=1)
        return SimpleNamespace(stdout="ok  \texample.com/p\t0.002s\n", stderr="", returncode=0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"old/sum_test.go\t{old}\tcovered\t{kept}\tsum.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out, err) == (1, f"{old}\t{kept}\tsum.patch\tunproven\n",
                                f"already failing unmutated: replacement {kept}\n")


def test_6903_a_covered_row_of_a_go_test_file_whose_package_does_not_build_on_the_unmutated_tree_is_unproven_saying_already_failing_unmutated(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    markers = {"built": "[build failed]", "setup": "[setup failed]"}
    rows, want_err = [], []
    for marker_name in markers:
        for unbuilt_role, label in (("old", "old case"), ("kept", "replacement")):
            row_dir = f"{marker_name}_{unbuilt_role}"
            for role in ("old", "kept"):
                (tmp_path / row_dir / role).mkdir(parents=True)
                (tmp_path / row_dir / role / "sum_test.go").write_text("package p\n")
            old = f"{row_dir}/old/sum_test.go::TestSum"
            kept = f"{row_dir}/kept/sum_test.go::TestSumOfTwo"
            rows.append((f"{row_dir}/old/sum_test.go", old, kept, f"{row_dir}.patch"))
            want_err.append(f"already failing unmutated: {label} {old if unbuilt_role == 'old' else kept}\n")
    patched = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        row_dir, role = os.path.relpath(os.path.realpath(kwargs["cwd"]), os.path.realpath(tmp_path)).split(os.sep)
        marker_name, unbuilt_role = row_dir.split("_")
        if role == unbuilt_role:
            return SimpleNamespace(stdout=f"FAIL\texample.com/p {markers[marker_name]}\nFAIL\n",
                                   stderr="# example.com/p\n./sum.go:3:9: undefined: x\n", returncode=1)
        if patched:
            return SimpleNamespace(stdout="--- FAIL: TestSum (0.00s)\nFAIL\nFAIL\texample.com/p\t0.002s\n",
                                   stderr="", returncode=1)
        return SimpleNamespace(stdout="ok  \texample.com/p\t0.002s\n", stderr="", returncode=0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text("".join(f"{suite}\t{old}\tcovered\t{kept}\t{patch}\n" for suite, old, kept, patch in rows))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out, err) == (1, "".join(f"{old}\t{kept}\t{patch}\tunproven\n" for _, old, kept, patch in rows),
                                "".join(want_err))


def test_6903_each_go_test_run_of_a_covered_row_gets_the_environment_without_the_runs_veri_and_claude_variables(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "old/sum_test.go::TestSum"
    kept = "kept/sum_test.go::TestSumOfTwo"
    for role in ("old", "kept"):
        (tmp_path / role).mkdir()
        (tmp_path / role / "sum_test.go").write_text("package p\n")
    patched = []
    seen = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        env = os.environ if kwargs.get("env") is None else kwargs["env"]
        seen.append((os.path.basename(os.path.realpath(kwargs["cwd"])), bool(patched),
                     {name: value for name, value in env.items() if name.startswith(("VERI_", "CLAUDE_"))},
                     env.get("GOFLAGS"), env.get("PATH") == os.environ["PATH"]))
        return SimpleNamespace(stdout="FAIL\n" if patched else "ok\n", stderr="", returncode=1 if patched else 0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"old/sum_test.go\t{old}\tcovered\t{kept}\tsum.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path,
                             env={"VERI_VENV": "/exp-venv", "VERI_ISSUE": "6903", "CLAUDE_CODE_ENTRYPOINT": "cli",
                                  "GOFLAGS": "-mod=mod"})

    assert (code, out, err) == (0, f"{old}\t{kept}\tsum.patch\tproven\n", "")
    assert {run[:2] for run in seen} == {("old", False), ("kept", False), ("old", True), ("kept", True)}
    assert [run[2:] for run in seen] == [({"VERI_VENV": "/exp-venv"}, "-mod=mod", True)] * len(seen)


def test_6903_each_go_test_run_of_a_covered_row_gets_an_empty_standard_input(tmp_path, monkeypatch, run_cli):
    mutation_parity = importlib.import_module("veri.mutation_parity")
    old = "old/sum_test.go::TestSum"
    kept = "kept/sum_test.go::TestSumOfTwo"
    for role in ("old", "kept"):
        (tmp_path / role).mkdir()
        (tmp_path / role / "sum_test.go").write_text("package p\n")
    patched = []
    seen = []

    def fake_run(command, **kwargs):
        if command[:2] == ["git", "apply"]:
            patched[:] = [] if "-R" in command else [True]
            return SimpleNamespace(stdout="", stderr="", returncode=0)
        empty = kwargs.get("stdin") == -3 or kwargs.get("input") == ""
        seen.append((os.path.basename(os.path.realpath(kwargs["cwd"])), bool(patched), empty))
        return SimpleNamespace(stdout="FAIL\n" if patched else "ok\n", stderr="", returncode=1 if patched else 0)

    monkeypatch.setattr(mutation_parity, "subprocess", SimpleNamespace(run=fake_run, DEVNULL=-3))
    table = tmp_path / "pairs.tsv"
    table.write_text(f"old/sum_test.go\t{old}\tcovered\t{kept}\tsum.patch\n")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out, err) == (0, f"{old}\t{kept}\tsum.patch\tproven\n", "")
    assert set(seen) == {("old", False, True), ("kept", False, True), ("old", True, True), ("kept", True, True)}
