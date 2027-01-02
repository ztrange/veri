"""tick_ledger.main when the ledger's write fails or the ledger is a symlink: the ledger is left whole and nothing beside it."""
import errno
import importlib
import os
import resource

import pytest


@pytest.fixture
def tick_ledger():
    return importlib.import_module("veri.tick_ledger")


def test_main_leaves_the_ledger_byte_identical_and_returns_2_when_writing_the_ticked_ledger_fails_817(
        tmp_path, capsysbinary, tick_ledger):
    seed = "".join(f"- [ ] step {n} of a ledger long enough to outgrow the file size limit\n" for n in range(8)).encode()
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)
    soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (64, hard))
    try:
        code = tick_ledger.main([str(ledger), "step 3"])
    except OSError as error:
        code = type(error).__name__
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))
    capsysbinary.readouterr()

    assert (code, ledger.read_bytes()) == (2, seed)


def test_main_keeps_the_ledger_file_permissions_when_it_ticks_a_step_817(tmp_path, capsysbinary, tick_ledger):
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(b"- [ ] alpha\n")
    ledger.chmod(0o640)

    code = tick_ledger.main([str(ledger), "alpha"])
    capsysbinary.readouterr()

    assert (code, oct(ledger.stat().st_mode & 0o777)) == (0, oct(0o640))


def test_main_leaves_no_file_but_the_ledger_beside_it_when_writing_the_ticked_ledger_fails_817(
        tmp_path, capsysbinary, tick_ledger):
    seed = "".join(f"- [ ] step {n} of a ledger long enough to outgrow the file size limit\n" for n in range(8)).encode()
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)
    soft, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (64, hard))
    try:
        code = tick_ledger.main([str(ledger), "step 3"])
    except OSError as error:
        code = type(error).__name__
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, (soft, hard))
    capsysbinary.readouterr()

    assert (code, sorted(path.name for path in tmp_path.iterdir())) == (2, ["ledger.md"])


def test_main_leaves_the_ledger_byte_identical_and_returns_2_when_the_temporary_file_beside_it_cannot_be_created_817(
        tmp_path, capsysbinary, tick_ledger, monkeypatch):
    seed = b"- [ ] alpha\n- [ ] beta\n"
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)
    real_open = os.open

    def refusing_open(path, *args, **kwargs):
        if os.path.dirname(os.path.abspath(path)) == str(tmp_path) and os.path.abspath(path) != str(ledger):
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC), path)
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr(os, "open", refusing_open)
    try:
        code = tick_ledger.main([str(ledger), "beta"])
    except OSError as error:
        code = type(error).__name__
    monkeypatch.undo()
    capsysbinary.readouterr()

    assert (code, ledger.read_bytes()) == (2, seed)


def test_main_returns_2_without_raising_leaving_the_ledger_byte_identical_and_nothing_beside_it_when_putting_the_ticked_ledger_in_place_and_removing_its_temporary_file_both_fail_1110(
        tmp_path, monkeypatch, capsysbinary, tick_ledger):
    seed = b"- [ ] alpha\n- [ ] beta\n"
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)
    real_replace = os.replace
    real_unlink = os.unlink

    def refusing_replace(src, dst, *args, **kwargs):
        if os.path.abspath(dst) == str(ledger):
            raise OSError(errno.EIO, os.strerror(errno.EIO), dst)
        return real_replace(src, dst, *args, **kwargs)

    def failing_unlink(path, *args, **kwargs):
        real_unlink(path, *args, **kwargs)
        if os.path.dirname(os.path.abspath(path)) == str(tmp_path):
            raise OSError(errno.EIO, os.strerror(errno.EIO), path)

    monkeypatch.setattr(os, "replace", refusing_replace)
    monkeypatch.setattr(os, "unlink", failing_unlink)
    try:
        code = tick_ledger.main([str(ledger), "beta"])
    except OSError as error:
        code = type(error).__name__
    monkeypatch.undo()
    err = capsysbinary.readouterr().err

    assert (code, b"Traceback" in err, ledger.read_bytes(), sorted(p.name for p in tmp_path.iterdir())) == (
        2, False, seed, ["ledger.md"])


def test_main_ticks_the_target_of_a_symlinked_ledger_leaving_the_link_a_link_and_nothing_beside_either_1110(
        tmp_path, capsysbinary, tick_ledger):
    (tmp_path / "real").mkdir()
    (tmp_path / "link").mkdir()
    target = tmp_path / "real" / "ledger.md"
    target.write_bytes(b"- [ ] alpha\n- [ ] beta\n")
    link = tmp_path / "link" / "ledger.md"
    link.symlink_to(target)

    code = tick_ledger.main([str(link), "beta"])
    capsysbinary.readouterr()

    assert (code, link.is_symlink(), target.read_bytes(),
            sorted(p.name for p in target.parent.iterdir()), sorted(p.name for p in link.parent.iterdir())) == (
        0, True, b"- [ ] alpha\n- [x] beta\n", ["ledger.md"], ["ledger.md"])


def test_main_returns_2_without_raising_on_a_dangling_symlinked_ledger_leaving_the_link_a_link_and_nothing_beside_it_1110(
        tmp_path, capsysbinary, tick_ledger):
    link = tmp_path / "ledger.md"
    link.symlink_to(tmp_path / "gone" / "ledger.md")

    try:
        code = tick_ledger.main([str(link), "beta"])
    except OSError as error:
        code = type(error).__name__
    err = capsysbinary.readouterr().err

    assert (code, b"Traceback" in err, link.is_symlink(), sorted(p.name for p in tmp_path.iterdir())) == (
        2, False, True, ["ledger.md"])


def test_main_returns_2_without_raising_leaving_the_ledger_byte_identical_and_names_the_leftover_temporary_file_in_one_stderr_line_when_putting_it_in_place_fails_and_removing_it_raises_without_deleting_it_1125(
        tmp_path, monkeypatch, capsysbinary, tick_ledger):
    seed = b"- [ ] alpha\n- [ ] beta\n"
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)
    real_replace = os.replace

    def refusing_replace(src, dst, *args, **kwargs):
        if os.path.abspath(dst) == str(ledger):
            raise OSError(errno.EIO, os.strerror(errno.EIO), dst)
        return real_replace(src, dst, *args, **kwargs)

    def refusing_unlink(path, *args, **kwargs):
        raise OSError(errno.EIO, os.strerror(errno.EIO), path)

    monkeypatch.setattr(os, "replace", refusing_replace)
    monkeypatch.setattr(os, "unlink", refusing_unlink)
    try:
        code = tick_ledger.main([str(ledger), "beta"])
    except OSError as error:
        code = type(error).__name__
    monkeypatch.undo()
    err = capsysbinary.readouterr().err
    beside = [p for p in tmp_path.iterdir() if p.name != "ledger.md"]

    assert (code, b"Traceback" in err, ledger.read_bytes(), len(beside)) == (2, False, seed, 1)
    lines = err.decode().splitlines()
    assert (len(lines), all(line.startswith("tick-ledger.sh: ") and str(beside[0]) in line
                            for line in lines)) == (1, True)
