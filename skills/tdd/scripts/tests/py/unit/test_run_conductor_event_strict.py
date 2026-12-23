"""A run's conductor never runs under VERI_EVENT_STRICT, so a logging mistake never bails a run (PRD 030.1, ET8)."""
import pytest
from veri import conductor_launch, run_conductor


def test_the_conductors_environment_drops_veri_event_strict_set_by_the_launching_environment(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    monkeypatch.setenv("CLAUDE_BIN", str(tmp_path / "claude"))
    fake = fake_processes.answers({"claude": (0, "", ""),
                                   "git -C": (1, "", ""),
                                   "git for-each-ref": (0, "refs/heads/tdd/8-slug\n", "")})

    conductor_launch.conduct("", "8", dict(conductor_launch.os.environ))

    assert [kwargs["env"].get("VERI_EVENT_STRICT") for argv, kwargs in fake.seen
            if argv[0].endswith("claude")] == [None]


def test_run_conductor_writes_its_own_marks_unchecked_when_the_launching_shell_exports_veri_event_strict(
        tmp_path, monkeypatch, fake_processes):
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    marked = []

    def first_process_writes_the_unknown_mark_and_the_next_ends_the_run(line, **kwargs):
        if marked:
            raise KeyboardInterrupt
        marked.append(run_conductor.event.mark_at(run_conductor.event.RunPlace(str(tmp_path), {}), "no-such-event"))
        return (1, "", "")

    fake_processes.answers({}, default=first_process_writes_the_unknown_mark_and_the_next_ends_the_run)

    with pytest.raises(KeyboardInterrupt):
        run_conductor.main(["8"])

    assert marked == [0]
