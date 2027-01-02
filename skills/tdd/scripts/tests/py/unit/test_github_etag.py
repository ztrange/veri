"""In-process cases for veri/github.py: gh_api_tagged, the conditional read that sends a kept ETag."""
import importlib
import importlib.util
import subprocess

import pytest
from github_support import fake_gh, inheriting

from process_fakes import HANGS


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_gh_api_tagged_reads_with_i_and_answers_ghs_exit_code_and_the_body_alone_6315(fake_processes, github):
    found, gone = "repos/o/r/pulls/1", "repos/o/r/pulls/2"
    body, refusal = '{\n  "number": 1\n}\n', '{"message":"Not Found"}'
    head = 'HTTP/2.0 %s\nContent-Type: application/json\nEtag: W/"abc"\n\n'
    fake_gh(fake_processes, {("gh", "api", "-i", found): (0, head % "200 OK" + body, ""),
                             ("gh", "api", "-i", gone): (1, head % "404 Not Found" + refusal, "gh: Not Found (HTTP 404)\n")})

    answers = [github.gh_api_tagged(path, stderr=subprocess.PIPE) for path in (found, gone)]

    assert all(isinstance(a, subprocess.CompletedProcess) for a in answers)
    assert [(a.returncode, a.stdout) for a in answers] == [(0, body), (1, refusal)]


def test_gh_api_tagged_second_read_sends_the_etag_and_answers_a_304_with_the_paths_first_answer_from_memory_6315(fake_processes, capsys, github):
    one, two = "repos/o/r/pulls/3", "repos/o/r/pulls/4"
    head = 'HTTP/2.0 %s\nContent-Type: application/json\nEtag: %s\n\n'
    plain = {path: ("gh", "api", "-i", path) for path in (one, two)}
    tagged = {path: ("gh", "api", "-i", "-H", "If-None-Match: " + tag, path)
              for path, tag in ((one, 'W/"three"'), (two, 'W/"four"'))}
    answers = {plain[one]: (0, head % ("200 OK", 'W/"three"') + '{"number":3}', ""),
               plain[two]: (0, head % ("200 OK", 'W/"four"') + '{"number":4}', ""),
               tagged[one]: (1, head % ("304 Not Modified", 'W/"three"'), "gh: HTTP 304\n"),
               tagged[two]: (1, head % ("304 Not Modified", 'W/"four"'), "gh: HTTP 304\n")}
    gh = inheriting(answers)
    fake = fake_processes.answers(dict.fromkeys((" ".join(argv) for argv in answers), gh), default=gh)
    for path in (one, two):
        github.gh_api_tagged(path)

    second = [github.gh_api_tagged(one), github.gh_api_tagged(two, stderr=subprocess.PIPE)]

    assert fake.argvs[2:] == [list(tagged[one]), list(tagged[two])]
    assert [(a.returncode, a.stdout, a.stderr or "") for a in second] == [(0, '{"number":3}', ""), (0, '{"number":4}', "")]
    assert capsys.readouterr().err == ""
    spec = importlib.util.spec_from_file_location("exp_new_process_github", github.__file__)
    new_process = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(new_process)
    new_process.gh_api_tagged(one)
    assert fake.argvs[-1] == list(plain[one])


def test_gh_api_tagged_keeps_a_second_reads_200_answer_and_sends_its_etag_on_the_third_6315(fake_processes, github):
    path = "repos/o/r/pulls/5"
    head = 'HTTP/2.0 %s\nContent-Type: application/json\nEtag: %s\n\n'
    plain = ("gh", "api", "-i", path)
    old_tagged, new_tagged = [("gh", "api", "-i", "-H", "If-None-Match: " + tag, path) for tag in ('W/"old"', 'W/"new"')]
    answers = {plain: (0, head % ("200 OK", 'W/"old"') + '{"state":"open"}', ""),
               old_tagged: (0, head % ("200 OK", 'W/"new"') + '{"state":"closed"}', ""),
               new_tagged: (1, head % ("304 Not Modified", 'W/"new"'), "gh: HTTP 304\n")}
    gh = inheriting(answers)
    fake = fake_processes.answers(dict.fromkeys((" ".join(argv) for argv in answers), gh), default=gh)

    reads = [github.gh_api_tagged(path) for _ in range(3)]

    assert fake.argvs == [list(plain), list(old_tagged), list(new_tagged)]
    assert [(a.returncode, a.stdout) for a in reads[1:]] == [(0, '{"state":"closed"}'), (0, '{"state":"closed"}')]


def test_gh_api_tagged_reads_a_path_plainly_once_its_last_answer_carried_no_etag_6315(fake_processes, github):
    path = "repos/o/r/pulls/6"
    head = 'HTTP/2.0 200 OK\nContent-Type: application/json\n%s\n'
    plain = ("gh", "api", "-i", path)
    old_tagged = ("gh", "api", "-i", "-H", 'If-None-Match: W/"old"', path)
    tagless_200 = (0, head % "" + '{"n":2}', "")
    answers = {plain: [(0, head % 'Etag: W/"old"\n' + '{"n":1}', ""), tagless_200], old_tagged: [tagless_200, tagless_200]}
    fake = fake_processes.answers({" ".join(argv): [inheriting({argv: reply}) for reply in replies]
                                   for argv, replies in answers.items()})

    for _ in range(3):
        github.gh_api_tagged(path)

    assert fake.argvs == [list(plain), list(old_tagged), list(plain)]


@pytest.mark.parametrize("kind, said", [
    ("rate-limit", "gh: API rate limit exceeded (HTTP 403)\n"),
    ("transient", "gh: Bad Gateway (HTTP 502)\n"),
    ("refused", "gh: Not Found (HTTP 404)\n"),
], ids=["rate-limit", "transient", "refused"])
def test_gh_api_tagged_reports_a_failure_on_a_path_with_a_kept_answer_as_gh_api_does_6315(fake_processes, capsys, github, kind, said):
    captured, uncaptured = "repos/o/r/pulls/7", "repos/o/r/pulls/8"
    head = 'HTTP/2.0 %s\nContent-Type: application/json\n%s\n'
    failure = '{"message":"no"}'
    answers = {}
    for path in (captured, uncaptured):
        answers[("gh", "api", "-i", path)] = (0, head % ("200 OK", 'Etag: W/"kept"\n') + '{"n":1}', "")
        answers[("gh", "api", "-i", "-H", 'If-None-Match: W/"kept"', path)] = (1, head % ("400 Failed", "") + failure, said)
    gh = inheriting(answers)
    fake_processes.answers(dict.fromkeys((" ".join(argv) for argv in answers), gh), default=gh)
    for path in (captured, uncaptured):
        github.gh_api_tagged(path)

    piped = github.gh_api_tagged(captured, stderr=subprocess.PIPE)
    piped_ours = capsys.readouterr().err
    plain = github.gh_api_tagged(uncaptured)
    plain_ours = capsys.readouterr().err

    assert [(a.returncode, a.stdout, a.stderr) for a in (piped, plain)] == [(1, failure, said), (1, failure, None)]
    assert (piped_ours, plain_ours) == ("", said)
    assert github.refusal_kind(piped.stderr) == kind


def test_gh_api_tagged_reports_a_read_killed_at_veri_gh_timeout_as_gh_api_does_naming_no_i_and_no_tag_6315(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_TIMEOUT", "5")
    fresh, captured, uncaptured = "repos/o/r/pulls/9", "repos/o/r/pulls/10", "repos/o/r/pulls/11"
    kept = (0, 'HTTP/2.0 200 OK\nContent-Type: application/json\nEtag: W/"kept"\n\n{"n":1}', "")
    table = {"gh api -i " + fresh: HANGS}
    for path in (captured, uncaptured):
        table["gh api -i " + path] = kept
        table['gh api -i -H If-None-Match: W/"kept" ' + path] = HANGS
    fake_processes.answers(table)
    for path in (captured, uncaptured):
        github.gh_api_tagged(path, stderr=subprocess.PIPE)

    reads, ours = [], []
    for path, stderr in ((fresh, subprocess.PIPE), (captured, subprocess.PIPE), (uncaptured, None)):
        read = github.gh_api_tagged(path, stderr=stderr)
        reads.append((read.returncode, read.stdout, read.stderr))
        ours.append(capsys.readouterr().err)

    said = "gh api %s: no answer after 5s (VERI_GH_TIMEOUT)\n"
    assert reads == [(124, "", said % fresh), (124, "", said % captured), (124, "", None)]
    assert ours == ["", "", said % uncaptured]


def test_fake_gh_answers_a_gh_api_i_call_its_table_spells_with_the_answer_as_written_6315(fake_processes):
    argv = ["gh", "api", "-i", "repos/o/r/pulls"]
    written = (0, 'HTTP/2.0 200 OK\r\nEtag: W/"abc"\r\n\r\n[{"number": 1}]', "")
    fake_gh(fake_processes, {tuple(argv): written})

    run = subprocess.run
    done = run(argv, capture_output=True, text=True)

    assert (done.returncode, done.stdout, done.stderr) == written
