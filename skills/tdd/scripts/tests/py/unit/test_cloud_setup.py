"""In-process cases for veri/cloud_setup.py, the module cloud-setup.sh is a shim over."""
import hashlib
import importlib
import os
import pathlib
import shlex

import pytest


@pytest.fixture
def cloud_setup():
    return importlib.import_module("veri.cloud_setup")


def test_outside_a_cloud_session_it_exits_0_doing_nothing(tmp_path, run_cli, cloud_setup):
    env_file = tmp_path / "claude-env"
    venv = tmp_path / "venv"

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "false", "CLAUDE_ENV_FILE": str(env_file),
                                                   "VERI_VENV": str(venv)})

    assert (code, out, err) == (0, "", "")
    assert not env_file.exists() and not venv.exists()


class Boundary:
    """cloud_setup's process boundary: shutil.which finds only the names given, and fake_processes answers each
    subprocess call by its argv prefix, (returncode, stdout); calls lists each as (argv, env)."""

    def __init__(self, fake):
        self.fake = fake

    @property
    def calls(self):
        return [(list(argv), kwargs.get("env")) for argv, kwargs in self.fake.seen]


@pytest.fixture
def boundary(monkeypatch, cloud_setup, fake_processes):
    def install(on_path, answers):
        monkeypatch.setattr(cloud_setup.shutil, "which", lambda name: "/fake/" + name if name in on_path else None)
        table = {" ".join([os.path.basename(argv[0])] + argv[1:]): (code, out, "") for argv, (code, out) in answers}
        table["git symbolic-ref --quiet --short refs/remotes/origin/HEAD"] = (0, "origin/main\n", "")
        return Boundary(fake_processes.answers(table, default=(0, "", "")))
    return install


def without_veri_venv_export(text):
    return "".join(line for line in text.splitlines(keepends=True) if not line.startswith("export VERI_VENV="))


def not_git(calls):
    return [args for args, env in calls if os.path.basename(args[0]) != "git"]


def probe(name):
    return ["/fake/" + name, "-c", "import platform; print(platform.python_version())"]


def test_in_a_cloud_session_it_installs_with_the_first_interpreter_at_or_above_the_floor_and_writes_the_path_line(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    env_file = tmp_path / "claude-env"
    env_file.write_text("export FOO=1\n")
    venv = tmp_path / "venv"
    processes = boundary({"python3", "python3.13", "python3.12"}, [
        (probe("python3"), (0, "3.11.9\n")), (probe("python3.13"), (0, "3.13.1\n")),
        (probe("python3.12"), (0, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "CLAUDE_ENV_FILE": str(env_file),
                                                   "VERI_VENV": str(venv)})

    assert (code, err) == (0, "")
    assert ["python3.13", "-m", "venv", str(venv)] in [args for args, env in processes.calls]
    assert without_veri_venv_export(env_file.read_text()) == 'export FOO=1\nexport PATH="' + str(venv) + '/bin:$PATH"\n'


def test_called_again_with_the_same_venv_lock_it_runs_no_install_and_leaves_one_path_line(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    env_file = tmp_path / "claude-env"
    venv = tmp_path / "venv"
    processes = boundary({"python3"}, [(probe("python3"), (0, "3.12.7\n"))])
    env = {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_ENV_FILE": str(env_file), "VERI_VENV": str(venv)}
    run_cli(cloud_setup, [], env=env)
    first = len(not_git(processes.calls))

    code, out, err = run_cli(cloud_setup, [], env=env)

    assert (code, err) == (0, "")
    assert len(not_git(processes.calls)) == first
    assert [args[0] for args, env in processes.calls].count("make") == 1
    assert without_veri_venv_export(env_file.read_text()) == 'export PATH="' + str(venv) + '/bin:$PATH"\n'


def test_6004_in_a_cloud_session_run_twice_it_leaves_one_veri_venv_export_naming_the_venv_it_set_up(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    env_file = tmp_path / "claude-env"
    venv = tmp_path / "venv"
    boundary({"python3"}, [(probe("python3"), (0, "3.12.7\n"))])
    env = {"CLAUDE_CODE_REMOTE": "true", "CLAUDE_ENV_FILE": str(env_file), "VERI_VENV": str(venv)}
    run_cli(cloud_setup, [], env=env)

    code, out, err = run_cli(cloud_setup, [], env=env)

    assert (code, err) == (0, "")
    exports = [shlex.split(line) for line in env_file.read_text().splitlines() if line.startswith("export VERI_VENV=")]
    assert exports == [["export", "VERI_VENV=" + str(venv)]]


def test_with_no_interpreter_at_or_above_the_floor_and_no_uv_it_exits_2_naming_each_interpreter_tried_and_its_version(
        tmp_path, run_cli, cloud_setup, boundary):
    venv = tmp_path / "venv"
    processes = boundary({"python3"}, [(probe("python3"), (0, "3.11.9\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)})

    assert (code, out) == (2, "")
    assert [args[0] for args, env in processes.calls if args[0] == "/fake/python3"] == ["/fake/python3"]
    assert "make" not in [args[0] for args, env in processes.calls]
    assert err == ("cloud-setup: veri needs Python 3.12 or newer; python3 is version 3.11.9.\n"
                   "cloud-setup: veri needs Python 3.12 or newer; no python3.13 on PATH.\n"
                   "cloud-setup: veri needs Python 3.12 or newer; no python3.12 on PATH.\n")


def test_with_no_interpreter_at_or_above_the_floor_but_uv_it_installs_one_with_uv_and_uses_it(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    venv = tmp_path / "venv"
    found = "/root/.local/share/uv/python/cpython-3.12.7/bin/python3.12"
    processes = boundary({"python3", "uv"}, [
        (probe("python3"), (0, "3.11.9\n")), (["uv", "python", "install", "3.12"], (0, "")),
        (["uv", "python", "find", "3.12"], (0, found + "\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)})

    assert (code, err) == (0, "")
    assert [found, "-m", "venv", str(venv)] in [args for args, env in processes.calls]
    assert in_order(processes.calls, [
        ["/fake/uv", "python", "install", "3.12"], ["/fake/uv", "python", "find", "3.12"]])


def in_order(calls, wanted):
    remaining = iter([args for args, env in calls])
    return all(any(call == want for call in remaining) for want in wanted)


PROBE = ["/fake/python3", "-c", "import platform; print(platform.python_version())"]


def test_with_no_venv_it_creates_one_with_the_interpreter_found_and_runs_make_install_dev_into_it(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    venv = tmp_path / "venv"
    repo_root = pathlib.Path(__file__).resolve().parents[6]
    processes = boundary({"python3"}, [(PROBE, (0, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)})

    assert (code, err) == (0, "")
    assert in_order(processes.calls, [
        PROBE, ["python3", "-m", "venv", str(venv)], ["make", "-C", str(repo_root), "install-dev"]])
    [make_env] = [env for args, env in processes.calls if args[0] == "make"]
    assert make_env["VERI_VENV"] == str(venv)
    lock = (repo_root / "requirements-dev.txt").read_bytes()
    assert (venv / ".veri-lock-sha256").read_text() == hashlib.sha256(lock).hexdigest()


def test_with_a_venv_holding_bin_python3_but_no_stamp_it_runs_make_install_dev_without_creating_the_venv_again(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python3").write_text("")
    processes = boundary({"python3"}, [(PROBE, (0, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)})

    assert (code, err) == (0, "")
    assert in_order(processes.calls, [
        PROBE, ["make", "-C", str(pathlib.Path(__file__).resolve().parents[6]), "install-dev"]])
    assert ["python3", "-m", "venv", str(venv)] not in [args for args, env in processes.calls]


def test_when_make_install_dev_fails_it_exits_2_writing_no_stamp_and_no_path_line(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    venv = tmp_path / "venv"
    env_file = tmp_path / "claude-env"
    boundary({"python3"}, [(PROBE, (0, "3.12.7\n")), (["make"], (2, ""))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv),
                                                   "CLAUDE_ENV_FILE": str(env_file)})

    assert code == 2
    assert not (venv / ".veri-lock-sha256").exists() and not env_file.exists()


def test_an_interpreter_whose_version_probe_fails_counts_as_none_even_when_it_printed_a_version(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    venv = tmp_path / "venv"
    processes = boundary({"python3"}, [(PROBE, (1, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)})

    assert code == 2
    assert PROBE in [args for args, env in processes.calls]
    assert "make" not in [args[0] for args, env in processes.calls]
    assert not venv.exists()


def test_given_an_argument_it_exits_2_naming_it_and_runs_nothing(tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    venv = tmp_path / "venv"
    processes = boundary({"python3"}, [(PROBE, (0, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, ["extra"], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)})

    assert (code, out) == (2, "")
    assert err == "cloud-setup.sh: unexpected argument 'extra'\nusage: cloud-setup.sh\n"
    assert PROBE not in [args for args, env in processes.calls] and not venv.exists()


def test_with_veri_venv_unset_it_hands_make_the_default_venv_as_veri_venv(tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.delenv("VERI_VENV", raising=False)
    home = tmp_path / "home"
    processes = boundary({"python3"}, [(PROBE, (0, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "HOME": str(home)})

    assert (code, err) == (0, "")
    make = [env for args, env in processes.calls if args[0] == "make"]
    assert [env.get("VERI_VENV") for env in make] == [str(home / ".veri-tools" / "venv")]


def test_5866_in_a_cloud_session_run_as_root_it_creates_the_uid_1000_user_with_a_home_directory(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    import pwd
    monkeypatch.setattr(os, "geteuid", lambda: 0)

    def no_such_account(name):
        raise KeyError(name)

    monkeypatch.setattr(pwd, "getpwnam", no_such_account)
    processes = boundary({"python3", "useradd"}, [(PROBE, (0, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(tmp_path / "venv")})

    assert (code, err) == (0, "")
    useradds = [args for args, env in processes.calls if os.path.basename(args[0]) == "useradd"]
    assert len(useradds) == 1
    assert "1000" in useradds[0] and ({"-m", "--create-home"} & set(useradds[0]))


def test_5995_the_account_it_creates_leaves_veris_own_name_refs_and_knobs_unredacted(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    import getpass
    import platform
    import pwd
    import socket
    redaction = importlib.import_module("veri.redaction")
    monkeypatch.setattr(os, "geteuid", lambda: 0)

    def no_such_account(name):
        raise KeyError(name)

    monkeypatch.setattr(pwd, "getpwnam", no_such_account)
    processes = boundary({"python3", "useradd"}, [(PROBE, (0, "3.12.7\n"))])
    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(tmp_path / "venv")})
    assert (code, err) == (0, "")
    [account] = [args[-1] for args, env in processes.calls if os.path.basename(args[0]) == "useradd"]
    monkeypatch.setenv("HOME", "/home/" + account)
    monkeypatch.setattr(getpass, "getuser", lambda: account)
    monkeypatch.setattr(socket, "gethostname", lambda: "faked-host")
    monkeypatch.setattr(platform, "node", lambda: "faked-host")
    monkeypatch.setattr(redaction, "PREFERENCES", str(tmp_path / "no-preferences.plist"))
    text = "veri refs/veri/runs/7 VERI_TIMEOUT"

    assert redaction.redact_local(text, str(tmp_path)) == text


def test_5995_the_case_that_root_creates_the_uid_1000_user_passes_with_the_cloud_account_already_existing(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    import pwd
    monkeypatch.setattr(os, "chown", lambda *args, **kwargs: None)
    monkeypatch.setenv("HOME", str(tmp_path / "roothome"))
    user_home = tmp_path / "userhome"
    user_home.mkdir()
    monkeypatch.setattr(pwd, "getpwnam", lambda name: pwd.struct_passwd(
        (name, "x", 1000, 1000, "", str(user_home), "/bin/sh")))

    test_5866_in_a_cloud_session_run_as_root_it_creates_the_uid_1000_user_with_a_home_directory(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary)


def test_5866_in_a_cloud_session_run_as_root_it_writes_the_user_a_git_config_with_signing_off_and_no_signing_helper(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    import configparser
    import pwd
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda *args, **kwargs: None)
    user_home = tmp_path / "userhome"
    user_home.mkdir()
    monkeypatch.setattr(pwd, "getpwnam", lambda name: pwd.struct_passwd(
        (name, "x", 1000, 1000, "", str(user_home), "/bin/sh")))
    root_home = tmp_path / "roothome"
    root_home.mkdir()
    (root_home / ".gitconfig").write_text(
        "[gpg]\n\tformat = ssh\n[gpg \"ssh\"]\n\tprogram = /bin/signer\n[user]\n\tsigningkey = key\n"
        "[commit]\n\tgpgsign = true\n")
    boundary({"python3", "useradd"}, [(PROBE, (0, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(tmp_path / "venv"),
                                                   "HOME": str(root_home)})

    assert (code, err) == (0, "")
    config = configparser.ConfigParser(strict=False)
    config.read(user_home / ".gitconfig")
    assert config.get("commit", "gpgsign", fallback=None) == "false"
    assert not config.has_option("gpg", "format")
    assert not config.has_section('gpg "ssh"') and not config.has_option('gpg "ssh"', "program")
    assert not config.has_option("user", "signingkey")


def test_5866_in_a_cloud_session_run_as_root_it_leaves_the_session_git_and_gh_credentials_readable_by_the_user(
        tmp_path, run_cli, cloud_setup, monkeypatch, boundary):
    import pwd
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    chowned = {}
    monkeypatch.setattr(os, "chown", lambda path, uid, gid, **kwargs: chowned.__setitem__(str(path), (uid, gid)))
    user_home = tmp_path / "userhome"
    user_home.mkdir()
    monkeypatch.setattr(pwd, "getpwnam", lambda name: pwd.struct_passwd(
        (name, "x", 1000, 1000, "", str(user_home), "/bin/sh")))
    root_home = tmp_path / "roothome"
    (root_home / ".config" / "gh").mkdir(parents=True)
    (root_home / ".git-credentials").write_text("https://x:tok@github.com\n")
    (root_home / ".config" / "gh" / "hosts.yml").write_text("github.com:\n  oauth_token: tok\n")
    boundary({"python3", "useradd"}, [(PROBE, (0, "3.12.7\n"))])

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(tmp_path / "venv"),
                                                   "HOME": str(root_home)})

    assert (code, err) == (0, "")
    git_credentials = user_home / ".git-credentials"
    gh_hosts = user_home / ".config" / "gh" / "hosts.yml"
    assert git_credentials.read_text() == "https://x:tok@github.com\n"
    assert gh_hosts.read_text() == "github.com:\n  oauth_token: tok\n"
    assert chowned.get(str(git_credentials)) == (1000, 1000)
    assert chowned.get(str(gh_hosts)) == (1000, 1000)


def test_5923_with_uid_1000_taken_it_still_exits_0_writing_the_user_git_config_and_sharing_the_credentials(
        tmp_path, run_cli, cloud_setup, monkeypatch, fake_processes):
    import pwd
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda *args, **kwargs: None)
    monkeypatch.setattr(cloud_setup.shutil, "which", lambda name: "/fake/" + name if name in {"python3", "useradd"} else None)
    user_home = tmp_path / "userhome"
    user_home.mkdir()
    created = []

    def getpwnam(name):
        if not created:
            raise KeyError(name)
        return pwd.struct_passwd((name, "x", 1000, 1000, "", str(user_home), "/bin/sh"))

    monkeypatch.setattr(pwd, "getpwnam", getpwnam)
    root_home = tmp_path / "roothome"
    root_home.mkdir()
    (root_home / ".git-credentials").write_text("https://x:tok@github.com\n")

    def useradd(line, **kwargs):
        words = line.split()
        if "-o" in words or "--non-unique" in words:
            created.append(line)
            return (0, "", "")
        return (4, "", "useradd: UID 1000 is not unique\n")

    fake_processes.answers({"useradd": useradd}, default=(0, "3.12.7\n", ""))

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(tmp_path / "venv"),
                                                   "HOME": str(root_home)})

    assert code == 0
    assert len(created) == 1
    assert (user_home / ".gitconfig").read_text() == "[commit]\n\tgpgsign = false\n"
    assert (user_home / ".git-credentials").read_text() == "https://x:tok@github.com\n"


def test_5923_with_the_veri_user_already_existing_it_exits_0_calling_no_useradd_and_still_writes_its_git_config_and_shares_the_credentials(
        tmp_path, run_cli, cloud_setup, monkeypatch, fake_processes):
    import pwd
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda *args, **kwargs: None)
    monkeypatch.setattr(cloud_setup.shutil, "which", lambda name: "/fake/" + name if name in {"python3", "useradd"} else None)
    user_home = tmp_path / "userhome"
    user_home.mkdir()
    monkeypatch.setattr(pwd, "getpwnam", lambda name: pwd.struct_passwd(
        (name, "x", 1000, 1000, "", str(user_home), "/bin/sh")))
    root_home = tmp_path / "roothome"
    root_home.mkdir()
    (root_home / ".git-credentials").write_text("https://x:tok@github.com\n")
    processes = fake_processes.answers({"useradd": (9, "", "useradd: user 'veri' already exists\n")},
                                       default=(0, "3.12.7\n", ""))

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(tmp_path / "venv"),
                                                   "HOME": str(root_home)})

    assert code == 0
    assert [argv for argv, kwargs in processes.seen if os.path.basename(argv[0]) == "useradd"] == []
    assert (user_home / ".gitconfig").read_text() == "[commit]\n\tgpgsign = false\n"
    assert (user_home / ".git-credentials").read_text() == "https://x:tok@github.com\n"


def test_6495_in_a_cloud_session_with_no_origin_head_and_an_origin_naming_no_default_branch_it_exits_2_naming_the_ref(
        tmp_path, run_cli, cloud_setup, monkeypatch, fake_processes):
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.setattr(cloud_setup.shutil, "which", lambda name: "/fake/" + name if name == "python3" else None)
    fake_processes.answers({
        "git symbolic-ref": (1, "", ""),
        "git remote set-head origin --auto": (1, "", "error: Cannot determine remote HEAD\n"),
    }, default=(0, "3.12.7\n", ""))

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(tmp_path / "venv")})

    assert (code, out) == (2, "")
    assert "refs/remotes/origin/HEAD" in err
