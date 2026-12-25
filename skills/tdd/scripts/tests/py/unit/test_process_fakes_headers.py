import subprocess

TAGGED = 'HTTP/2.0 200 OK\r\nEtag: W/"abc"\r\nContent-Type: application/json\r\n\r\n[{"number": 1}]'
NOT_MODIFIED = 'HTTP/2.0 304 Not Modified\r\nEtag: W/"abc"\r\n\r\n'


def test_a_gh_api_i_key_answers_headers_and_exit_code_as_written_and_records_each_line_with_its_tag_6315(fake_processes):
    fake = fake_processes.answers({"gh api -i repos/o/r/pulls": [(0, TAGGED, ""), (1, NOT_MODIFIED, "gh: HTTP 304\n")]})
    plain = ["gh", "api", "-i", "repos/o/r/pulls"]
    tagged = plain + ["-H", 'If-None-Match: W/"abc"']

    answers = [subprocess.run(argv, capture_output=True, text=True) for argv in (plain, tagged)]

    assert [(a.returncode, a.stdout, a.stderr) for a in answers] == [(0, TAGGED, ""), (1, NOT_MODIFIED, "gh: HTTP 304\n")]
    assert fake.calls == ["gh api -i repos/o/r/pulls", 'gh api -i repos/o/r/pulls -H If-None-Match: W/"abc"']
