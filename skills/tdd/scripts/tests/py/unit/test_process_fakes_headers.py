import re
import subprocess

TAGGED = 'HTTP/2.0 200 OK\r\nEtag: W/"abc"\r\nContent-Type: application/json\r\n\r\n[{"number": 1}]'
NOT_MODIFIED = 'HTTP/2.0 304 Not Modified\r\nEtag: W/"abc"\r\n\r\n'


def test_a_gh_api_i_key_answers_headers_and_exit_code_as_written_and_records_each_line_with_its_tag_6315(fake_processes):
    fake = fake_processes.answers({"gh api -i repos/o/r/pulls": [(0, TAGGED, ""), (1, NOT_MODIFIED, "gh: HTTP 304\n")]})
    plain = ["gh", "api", "-i", "repos/o/r/pulls"]
    tagged = plain + ["-H", 'If-None-Match: W/"abc"']

    run = subprocess.run
    answers = [run(argv, capture_output=True, text=True) for argv in (plain, tagged)]

    assert [(a.returncode, a.stdout, a.stderr) for a in answers] == [(0, TAGGED, ""), (1, NOT_MODIFIED, "gh: HTTP 304\n")]
    assert fake.calls == ["gh api -i repos/o/r/pulls", 'gh api -i repos/o/r/pulls -H If-None-Match: W/"abc"']


def test_a_gh_api_i_call_no_key_spells_is_answered_and_recorded_as_the_plain_read_with_untagged_headers_6315(fake_processes):
    path, body = "repos/o/r/pulls", '[{"number": 1}]'
    plain_line, plain_argv = "gh api " + path, ["gh", "api", path]
    asked = [["gh", "api", "-i", path], ["gh", "api", "-i", "-H", 'If-None-Match: W/"abc"', path]]
    failed = (1, "", "gh: Not Found (HTTP 404)\n")

    def read():
        run = subprocess.run
        answers = [run(argv, capture_output=True, text=True) for argv in asked]
        return [(a.returncode, a.stdout, a.stderr) for a in answers]

    def assert_headed(answer):
        code, out, err = answer
        head, _, rest = out.partition("\r\n\r\n")
        status, *headers = head.split("\r\n")
        assert (code, rest, err) == (0, body, "")
        assert re.fullmatch(r"HTTP/\S+ 200( OK)?", status)
        assert headers and all(":" in h and not h.lower().startswith("etag:") for h in headers)

    fake = fake_processes.answers({plain_line: [(0, body, ""), failed]})
    first, second = read()
    assert_headed(first)
    assert second == failed
    assert (fake.calls, fake.argvs) == ([plain_line] * 2, [plain_argv] * 2)

    handed = []
    calls = fake_processes(lambda line, **kwargs: handed.append(line) or (failed if len(handed) > 1 else (0, body, "")))
    first, second = read()
    assert_headed(first)
    assert second == failed
    assert handed == calls == [plain_line] * 2
