"""The scripts directory each module derives from __file__ stays the unresolved path."""
import importlib.util
import json
import os
import pathlib
import subprocess

SKILL = pathlib.Path(__file__).resolve().parents[4]


def test_each_module_keeps_the_symlinked_scripts_directory_it_was_reached_through(tmp_path):
    link = tmp_path / "skill-link"
    os.symlink(SKILL, link)
    held = {}
    for module, name in (("run_verdict", "SCRIPTS"),):
        path = link / "scripts" / "veri" / f"{module}.py"
        spec = importlib.util.spec_from_file_location(f"symlinked_{module}", path)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        held[module] = getattr(loaded, name)
    scripts = os.path.join(link, "scripts")
    assert held == {"run_verdict": scripts}


def test_three_more_modules_keep_the_symlinked_scripts_directory_they_were_reached_through(tmp_path, monkeypatch, run_cli):
    link = tmp_path / "skill-link"
    os.symlink(SKILL, link)
    held = {}
    for module in ("parallel_conductors", "push_branch"):
        path = link / "scripts" / "veri" / f"{module}.py"
        spec = importlib.util.spec_from_file_location(f"symlinked_{module}", path)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        held[module] = loaded.SCRIPTS
    scripts = os.path.join(link, "scripts")
    assert held == {"parallel_conductors": scripts, "push_branch": scripts}

    path = link / "scripts" / "veri" / "run_leaf.py"
    spec = importlib.util.spec_from_file_location("symlinked_run_leaf", path)
    run_leaf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_leaf)
    work = tmp_path / "work"
    work.mkdir()
    (work / "prompt.txt").write_text("the prompt")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    paths_seen = []

    class FakeLeaf:
        def __init__(self, argv, *args, **kwargs):
            paths_seen.append((kwargs.get("env") or os.environ)["PATH"])
            read_end, write_end = os.pipe()
            os.write(write_end, b'{"type":"result","subtype":"success","is_error":false,"result":"ok"}\n')
            os.close(write_end)
            self.stdin = None
            self.stdout = open(read_end, "rb", buffering=0)
            self.returncode = 0
            self.pid = 0

        def poll(self):
            return self.returncode

        def wait(self, timeout=None):
            return self.returncode

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.stdout.close()

    monkeypatch.setattr(subprocess, "Popen", FakeLeaf)
    run_cli(run_leaf, ["prompt.txt"], cwd=work)
    assert paths_seen and all(p.startswith(os.path.join(scripts, "leaf-guard") + os.pathsep) for p in paths_seen)


def test_run_conductor_and_solvable_issues_keep_the_symlinked_scripts_directory_they_derive(tmp_path, monkeypatch, fake_processes, capsys):
    farm = tmp_path.resolve() / "farm" / "scripts"
    (farm / "veri").mkdir(parents=True)
    loaded = {}
    for module in ("run_conductor", "solvable_issues"):
        os.symlink(SKILL / "scripts" / "veri" / f"{module}.py", farm / "veri" / f"{module}.py")
        spec = importlib.util.spec_from_file_location(f"symlinked_{module}", farm / "veri" / f"{module}.py")
        loaded[module] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded[module])

    class Stop(Exception):
        pass

    based = []

    def spy_git(base, *args, **kwargs):
        based.append(base)
        raise Stop

    conductor = loaded["run_conductor"]
    monkeypatch.setattr(conductor.launch_floor, "bash_refusal", lambda name: None)
    monkeypatch.setattr(conductor.launch_floor, "python_refusal", lambda name: None)
    monkeypatch.setattr(conductor, "git", spy_git)
    monkeypatch.setattr(conductor.run_records, "read", lambda issue, name, cwd, fetch=True: None)
    try:
        conductor.main(["1"])
    except Stop:
        pass

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[0] == "ps":
            return (0, f"1 {farm}/run-conductor.sh 7\n", "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({}, default=fake_run)
    issues = loaded["solvable_issues"]
    gh = tmp_path / "gh"
    gh.mkdir()
    record = {"title": "issue", "state": "OPEN", "author_association": "OWNER",
              "labels": [{"name": "ready-for-agent"}], "body": "## Blocked by\n\nNone.\n"}
    (gh / "issues.json").write_text(json.dumps([dict(record, number=7), dict(record, number=8)]))
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    monkeypatch.chdir(tmp_path)
    code = issues.main(["--not-running"])
    assert (based, code, capsys.readouterr().out) == ([str(farm.parent)], 0, "8\n")


def test_five_modules_resolve_the_symlinked_scripts_directory_to_its_target(tmp_path, monkeypatch):
    link = tmp_path / "skill-link"
    os.symlink(SKILL, link)
    real_scripts = str(SKILL / "scripts")
    monkeypatch.chdir(real_scripts)
    inside = {}
    for module in ("ensure_run_state_ignored", "issue_worktree", "leaf_timeout",
                   "preserve_attempt", "stop_run"):
        path = link / "scripts" / "veri" / f"{module}.py"
        spec = importlib.util.spec_from_file_location(f"symlinked_{module}", path)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        if module == "ensure_run_state_ignored":
            inside[module] = loaded.main([real_scripts]) == 2
        elif module == "issue_worktree":
            inside[module] = loaded.main(["7", "slug"]) == 2
        elif hasattr(loaded, "inside_own_scripts"):
            inside[module] = loaded.inside_own_scripts()
        else:
            inside[module] = loaded.paths.inside_scripts(loaded.__file__)
    assert inside == {"ensure_run_state_ignored": True, "issue_worktree": True,
                      "leaf_timeout": True, "preserve_attempt": True, "stop_run": True}


def test_launch_floor_and_suite_reported_derive_their_paths_under_the_symlinked_scripts_directory(tmp_path, run_cli):
    farm = tmp_path.resolve() / "farm"
    (farm / "scripts" / "veri").mkdir(parents=True)
    (farm / "scripts" / "lib").mkdir()
    (farm / "scripts" / "prompts").mkdir()
    (farm / "scripts" / "lib" / "venv-python.sh").write_text("VENV_FLOOR=9.9\n")
    (farm / "scripts" / "prompts" / "probe.md").write_text("REPORT-FORMAT probe | keys PROBE: | suite exempt: a probe\n")
    loaded = {}
    for module in ("launch_floor", "suite_reported"):
        os.symlink(SKILL / "scripts" / "veri" / f"{module}.py", farm / "scripts" / "veri" / f"{module}.py")
        spec = importlib.util.spec_from_file_location(f"symlinked_{module}", farm / "scripts" / "veri" / f"{module}.py")
        loaded[module] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded[module])
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    (work / ".tdd" / "probe.out").write_text("PROBE: ok\n")
    code, _, _ = run_cli(loaded["suite_reported"], ["probe"], cwd=work)
    assert (loaded["launch_floor"].python_floor(), code) == ("9.9", 0)
