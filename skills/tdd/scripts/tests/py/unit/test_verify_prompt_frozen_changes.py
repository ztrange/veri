"""In-process cases for veri/verify_prompt_frozen_changes.py over a fake history: subprocess is faked through
fake_processes, so case_history's own readers run."""
import importlib

frozen_changes = importlib.import_module("veri.verify_prompt_frozen_changes")
case_identity = importlib.import_module("veri.case_identity")
frozen_record = importlib.import_module("veri.frozen_record")

REV = "a" * 40
EARLIER, CURRENT = "step one adds a case", "step two changes its helper"
SUITE, HELPER = "tests/test_suite.py", "tests/helper_6466.py"
SUITE_TEXT = ("from helper_6466 import scaled_6466\n\n# import return else\n\n\n"
              "def test_pinned_6466():\n    assert scaled_6466([]) == []\n")
HELPER_TEXT = "def scaled_6466(rows):\n    factor = 10\n    return [row * factor for row in rows]\n"


def _fake_history(held, missing):
    """A fake git over `held` ({path: text}), the files of the one commit REV. A question for the text of a file
    REV does not hold fails as git fails it, and its path is appended to `missing`."""
    def text_of(spec):
        path = spec.split(":", 1)[1]
        if path not in held:
            missing.append(path)
        return held.get(path)

    def listed(args):
        spec = args[-1] if "--" in args else "."
        folder = "" if spec == "." else spec
        return [path for path in held
                if path == spec or (folder == "" or folder.endswith("/")) and path.startswith(folder)
                and ("-r" in args or "/" not in path[len(folder):])]

    def answer(line, **kwargs):
        args = line.split()[1:]
        if args[0] == "rev-parse":
            return 0, REV + "\n", ""
        if args[0] == "log":
            return 0, REV + "\n", ""
        if args[0] == "show":
            text = text_of(args[-1])
            return (128, "", "fatal: path does not exist\n") if text is None else (0, text, "")
        if args[0] == "ls-tree":
            end = "\0" if "-z" in args else "\n"
            return 0, "".join(path + end for path in listed(args)), ""
        if args[:2] == ["cat-file", "--batch"]:
            out = b""
            for spec in kwargs["input"].decode().replace("\0", "\n").splitlines():
                text = text_of(spec)
                out += (("%s missing\n" % spec).encode() if text is None else
                        b"%s blob %d\n%s\n" % (REV.encode(), len(text.encode()), text.encode()))
            return 0, out, ""
        raise AssertionError("unexpected process: %s" % line)
    return answer


def test_6466_the_section_never_asks_git_for_the_text_of_a_helper_file_the_frozen_commit_does_not_hold(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / SUITE).write_text(SUITE_TEXT)
    (tmp_path / HELPER).write_text(HELPER_TEXT.replace("factor = 10", "factor = 0"))
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    (body,) = case_identity.bodies_of(SUITE_TEXT, "test_pinned_6466")
    (tmp_path / frozen_record.record_path(EARLIER)).write_text(
        "".join(frozen_record.case_lines(SUITE, "test_pinned_6466", body)))
    missing = []
    fake_processes.answers({"git": _fake_history({SUITE: SUITE_TEXT, HELPER: HELPER_TEXT}, missing)})

    section = frozen_changes.section(CURRENT, "green").decode()

    assert (missing, "+    factor = 0" in section) == ([], True)


def _fake_commits(commits):
    """A fake git over `commits` ([(sha, {path: text})], newest first), read anew at each question."""
    def answer(line, **kwargs):
        args = line.split()[1:]
        files = dict(commits)
        if args[0] == "log":
            return 0, "".join(rev + "\n" for rev, _ in commits), ""
        if args[0] == "rev-parse":
            rev = args[-1].removesuffix("^{commit}")
            return 0, (commits[0][0] if rev == "HEAD" else rev) + "\n", ""
        if args[:2] == ["cat-file", "--batch"]:
            specs = kwargs["input"].decode().replace("\0", "\n").splitlines()
            return 0, b"".join(_fake_history(files[s.split(":")[0]], [])(line, input=s.encode())[1]
                               for s in specs), ""
        rev = next(part for part in (a.split(":")[0] for a in args[1:]) if part in files)
        return _fake_history(files[rev], [])(line, **kwargs)
    return answer


def test_6466_a_commit_made_between_two_builds_of_the_section_shows_in_the_second(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / SUITE).write_text(SUITE_TEXT)
    (tmp_path / HELPER).write_text(HELPER_TEXT.replace("factor = 10", "factor = 0"))
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    (body,) = case_identity.bodies_of(SUITE_TEXT, "test_pinned_6466")
    (tmp_path / frozen_record.record_path(EARLIER)).write_text(
        "".join(frozen_record.case_lines(SUITE, "test_pinned_6466", body)))
    before = SUITE_TEXT.replace("== []", "== [0]")
    commits = [(REV, {SUITE: before, HELPER: HELPER_TEXT})]
    fake_processes.answers({"git": _fake_commits(commits)})

    first = frozen_changes.section(CURRENT, "green")
    commits.insert(0, ("b" * 40, {SUITE: SUITE_TEXT, HELPER: HELPER_TEXT}))
    second = frozen_changes.section(CURRENT, "green").decode()

    assert (first, "+    factor = 0" in second) == (b"", True)


def _asked_once(fake, repeated):
    """`fake`, appending to `repeated` each question about the history it has been asked before."""
    asked = set()

    def answer(line, **kwargs):
        args = line.split()[1:]
        if args[:2] == ["cat-file", "--batch"]:
            questions = ["show " + spec for spec in kwargs["input"].decode().replace("\0", "\n").splitlines()]
        else:
            questions = [" ".join(args)] if args[0] in ("log", "ls-tree", "show") else []
        for question in questions:
            if question in asked:
                repeated.append(question)
            asked.add(question)
        return fake(line, **kwargs)
    return answer


def test_6466_the_section_asks_each_question_about_the_history_once_though_two_frozen_cases_share_the_file(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / ".tdd").mkdir()
    suite = SUITE_TEXT + "\n\ndef test_second_6466():\n    assert scaled_6466([0]) == [0]\n"
    (tmp_path / SUITE).write_text(suite)
    (tmp_path / HELPER).write_text(HELPER_TEXT.replace("factor = 10", "factor = 0"))
    (tmp_path / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    records = []
    for case in ("test_pinned_6466", "test_second_6466"):
        (body,) = case_identity.bodies_of(suite, case)
        records += frozen_record.case_lines(SUITE, case, body)
    (tmp_path / frozen_record.record_path(EARLIER)).write_text("".join(records))
    repeated = []
    fake_processes.answers({"git": _asked_once(_fake_history({SUITE: suite, HELPER: HELPER_TEXT}, []), repeated)})

    section = frozen_changes.section(CURRENT, "green").decode()

    assert (repeated, section.count("+    factor = 0")) == ([], 2)
