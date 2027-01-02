"""In-process cases for owed-ops.sh's drain: replays an owed tag."""
import fnmatch

from owed_ops_support import _owed


def test_drain_replays_an_unanswered_owed_tag_as_an_annotated_tag_with_the_comments_message_pushes_it_answers_it_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s\nRelease v1.2\n\nfixes the thing\n" % sha])
    tagged = []

    def tag(line, **kwargs):
        argv = fake.argvs[-1]
        if "-m" in argv:
            message = argv[argv.index("-m") + 1]
        elif "-F" in argv and argv[argv.index("-F") + 1] != "-":
            message = open(argv[argv.index("-F") + 1]).read()
        else:
            message = kwargs.get("input") or ""
        tagged.append((argv[argv.index("tag") + 1:], message.strip()))
        return (0, "", "")

    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": tag,
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, [(args[-2:], message) for args, message in tagged],
            [call.endswith(" refs/tags/v1.2") for call in pushes], seen["writes"]) == (
        0, [(["v1.2", sha], "Release v1.2\n\nfixes the thing")], [True],
        [("comment", 77, "veri-owed-done: tag v1.2 %s" % sha), ("unlabel", 77, "veri-owed")])


def test_drain_counts_an_owed_tag_origin_already_holds_on_the_same_sha_as_done_pushing_nothing(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin refs/tags/v1.2 refs/tags/v1.2^{}": (
            0, "%s\trefs/tags/v1.2\n%s\trefs/tags/v1.2^{}\n" % ("b" * 40, sha), ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (
        0, [], [("comment", 77, "veri-owed-done: tag v1.2 %s" % sha), ("unlabel", 77, "veri-owed")])


def test_drain_treats_an_owed_tag_origin_holds_on_another_sha_as_a_failed_replay_naming_issue_and_operation(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag nightly %s\nRelease nightly\n" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "%s\trefs/tags/nightly\n%s\trefs/tags/nightly^{}\n" % ("c" * 40, "b" * 40), ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"], "#77" in err, "tag nightly %s" % sha in err) == (1, [], [], True, True)


def test_drain_counts_an_owed_lightweight_tag_origin_already_holds_on_the_same_sha_as_done_pushing_nothing(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "%s\trefs/tags/v1.2\n" % sha, ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (
        0, [], [("comment", 77, "veri-owed-done: tag v1.2 %s" % sha), ("unlabel", 77, "veri-owed")])


def _owed_tag(monkeypatch, fake_processes, tmp_path, answers):
    """_owed over one owed tag v1.2 on a...a, with git answering <answers> over a remote that holds no such tag."""
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s\nRelease v1.2\n" % ("a" * 40)])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
        **answers,
    })
    return module, seen, fake


def test_drain_whose_tag_push_origin_refuses_posts_no_answer_keeps_the_label_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen, fake = _owed_tag(monkeypatch, fake_processes, tmp_path, {
        "git push origin": (1, "", "remote: Permission to r.git denied\n")})

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], "#77" in err, "tag v1.2 " + "a" * 40 in err) == (1, [], True, True)


def test_drain_whose_tag_ls_remote_fails_tags_and_pushes_nothing_posts_no_answer_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen, fake = _owed_tag(monkeypatch, fake_processes, tmp_path, {
        "git ls-remote": (128, "", "fatal: unable to access: Could not resolve host\n")})

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], [c for c in fake.calls if c.startswith(("git tag", "git push"))]) == (1, [], [])


def test_drain_never_pushes_a_local_tag_of_the_owed_name_on_another_commit_and_leaves_it_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen, fake = _owed_tag(monkeypatch, fake_processes, tmp_path, {
        "git tag": (128, "", "fatal: tag 'v1.2' already exists\n"),
        "git rev-parse": (0, "b" * 40 + "\n", "")})

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], [c for c in fake.calls if c.startswith("git push")]) == (1, [], [])


def test_drain_pushes_a_local_tag_of_the_owed_name_already_on_the_owed_commit_and_answers_it(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen, fake = _owed_tag(monkeypatch, fake_processes, tmp_path, {
        "git tag": (128, "", "fatal: tag 'v1.2' already exists\n"),
        "git rev-parse": (0, "a" * 40 + "\n", "")})

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in fake.calls if c.startswith("git push")], seen["writes"]) == (
        0, ["git push origin refs/tags/v1.2"],
        [("comment", 77, "veri-owed-done: tag v1.2 %s" % ("a" * 40)), ("unlabel", 77, "veri-owed")])


def test_drain_5553_replays_nothing_for_an_owed_tag_a_trusted_done_answer_follows_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha, "veri-owed-done: tag v1.2 %s" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    replayed = [call for call in fake.calls if call.startswith(("git ls-remote", "git tag", "git push"))]
    assert (code, replayed, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5571_replays_an_owed_tag_whose_done_answer_an_untrusted_non_bot_author_posted(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha,
        {"body": "veri-owed-done: tag v1.2 %s" % sha, "user": {"login": "stranger"}, "author_association": "NONE"}])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, [call.endswith(" refs/tags/v1.2") for call in pushes], seen["writes"]) == (
        0, [True], [("comment", 77, "veri-owed-done: tag v1.2 %s" % sha), ("unlabel", 77, "veri-owed")])


def test_drain_5553_replays_an_owed_tag_line_with_no_message_lines_with_the_issues_title_and_number_and_answers_it(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    footer = "---\n_Generated by [Claude Code](https://claude.ai/code)_"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: tag v1.2 %s" % sha,
        "veri-owed: tag v1.3 %s\n\n\n" % sha,
        "veri-owed: tag v1.4 %s\n\n\n%s" % (sha, footer)])
    monkeypatch.setattr(module.github, "gh_issue_view",
                        lambda number, field: {(77, "title"): "Release tags carry a description\n"}[int(number), field])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    tagged = [argv[-4:] for argv in fake.argvs if "tag" in argv[:2]]
    message = "Release tags carry a description (#77)"
    assert (code, tagged, seen["writes"]) == (
        0, [["-m", message, name, sha] for name in ("v1.2", "v1.3", "v1.4")],
        [("comment", 77, "veri-owed-done: tag %s %s" % (name, sha)) for name in ("v1.2", "v1.3", "v1.4")]
        + [("unlabel", 77, "veri-owed")])


def test_drain_6229_replays_an_owed_tag_whose_description_is_followed_by_the_generated_footer_with_the_description_alone(
        run_cli, monkeypatch, fake_processes, tmp_path):
    comment = ("veri-owed: tag v1.2 %s\nRelease v1.2\n\nfixes the thing\n\n\n---\n"
               "_Generated by [Claude Code](https://claude.ai/code)_" % ("a" * 40))
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [comment])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    messages = [argv[argv.index("-m") + 1].strip() for argv in fake.argvs if "tag" in argv[:2]]
    assert (code, messages) == (0, ["Release v1.2\n\nfixes the thing"])


def test_drain_6229_leaves_out_a_generated_footer_followed_by_a_trailing_blank_line_or_whitespace(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    footer = "---\n_Generated by [Claude Code](https://claude.ai/code)_"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: tag v1.2 %s\n\n\n%s\n\n" % (sha, footer),
        "veri-owed: tag v1.3 %s\nRelease v1.3\n\n%s  \n \t\n" % (sha, footer)])
    monkeypatch.setattr(module.github, "gh_issue_view",
                        lambda number, field: {(77, "title"): "Release tags carry a description\n"}[int(number), field])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    messages = [argv[argv.index("-m") + 1].strip() for argv in fake.argvs if "tag" in argv[:2]]
    assert (code, messages) == (0, ["Release tags carry a description (#77)", "Release v1.3"])


def test_drain_6229_leaves_owed_and_names_a_tag_needing_the_issues_title_github_gives_no_answer_for_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s" % sha])

    def no_answer(number, field):
        raise module.github.NoAnswer("", "HTTP 502")

    monkeypatch.setattr(module.github, "gh_issue_view", no_answer)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    made = [call for call in fake.calls if call.startswith(("git tag", "git push"))]
    assert (code, made, seen["writes"], "#77" in err, "tag v1.2 %s" % sha in err) == (1, [], [], True, True)


def _tag_origin(fake_processes, held):
    """git faked over an origin holding the tags <held>, {name: (commit, message)}, and a clone holding none; answers
    ls-remote, fetch, and `git tag` creating or listing, and push, which moves a held tag only when forced and drops
    one when told to delete. Returns origin's tags."""
    origin, local = dict(held), {}

    def ls_remote(line, **kwargs):
        args = fake.argvs[-1][2:]
        patterns = [arg for arg in args[args.index("origin") + 1:] if not arg.startswith("-")]
        listed = []
        for name, (commit, _) in origin.items():
            refs = [("e" * 40, "refs/tags/" + name)]
            if "--refs" not in args:
                refs.append((commit, "refs/tags/%s^{}" % name))
            listed += ["%s\t%s\n" % (sha, ref) for sha, ref in refs
                       if not patterns or any(fnmatch.fnmatch(ref, p) or fnmatch.fnmatch(ref, "*/" + p)
                                              for p in patterns)]
        return 0, "".join(listed), ""

    def tag(line, **kwargs):
        args = fake.argvs[-1][2:]
        if "-m" in args:
            at = args.index("-m")
            message, (name, commit) = args[at + 1], [a for a in args[:at] + args[at + 2:] if not a.startswith("-")]
            if name in local and not {"-f", "--force"} & set(args):
                return 128, "", "fatal: tag '%s' already exists\n" % name
            local[name] = (commit, message)
            return 0, "", ""
        points = [a.partition("=")[2] or args[args.index(a) + 1] for a in args if a.startswith("--points-at")]
        return 0, "".join(name + "\n" for name, (commit, _) in local.items() if not points or commit == points[0]), ""

    def fetch(line, **kwargs):
        local.update(origin)
        return 0, "", ""

    def push(line, **kwargs):
        args = fake.argvs[-1][2:]
        flags = [arg for arg in args if arg.startswith("-")]
        code = 0
        for refspec in [arg for arg in args if arg not in flags][1:]:
            source, _, target = refspec.lstrip("+").replace("refs/tags/", "").partition(":")
            name = target or source
            if not source or {"-d", "--delete"} & set(flags):
                origin.pop(name, None)
            elif name in origin and not (refspec.startswith("+") or "-f" in flags
                                         or any(flag.startswith("--force") for flag in flags)):
                code = 1
            else:
                origin[name] = local.get(source, (source, ""))
        return code, "", " ! [rejected] (already exists)\n" if code else ""

    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": ls_remote,
        "git fetch": fetch,
        "git tag": tag,
        "git push": push,
    })
    return origin


def test_drain_6506_replays_an_owed_tag_whose_name_is_taken_under_the_next_free_name_and_names_it_in_the_answer(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path,
                         ["veri-owed: tag v9.1 %s\nRelease v9.1\n\nfixes the thing\n" % sha])
    held = {"v9.1": ("b" * 40, "other"), "v9.9": ("c" * 40, "nine"), "v9.10": ("d" * 40, "ten"),
            "nightly": (sha, "nightly")}
    origin = _tag_origin(fake_processes, held)

    code, out, err = run_cli(module, ["drain"])

    tags = {name: (commit, message.strip()) for name, (commit, message) in origin.items()}
    answers = [body.partition("\n") for kind, *_, body in seen["writes"] if kind == "comment"]
    assert (tags, [(first, "v9.11" in rest) for first, _, rest in answers]) == (
        {**held, "v9.11": (sha, "Release v9.1\n\nfixes the thing")}, [("veri-owed-done: tag v9.1 %s" % sha, True)])


def test_drain_6506_pushes_no_tag_for_a_taken_name_when_origin_already_holds_another_version_tag_on_the_commit(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path,
                         ["veri-owed: tag v9.1 %s\nRelease v9.1\n" % sha])
    held = {"v9.1": ("b" * 40, "other"), "v9.9": (sha, "Release v9.1"), "v9.10": ("d" * 40, "ten")}
    origin = _tag_origin(fake_processes, held)

    code, out, err = run_cli(module, ["drain"])

    answers = [body.partition("\n") for kind, *_, body in seen["writes"] if kind == "comment"]
    assert (origin, [(first, "v9.9" in rest) for first, _, rest in answers]) == (
        held, [("veri-owed-done: tag v9.1 %s" % sha, True)])


def test_drain_6506_whose_push_of_the_next_free_name_fails_posts_no_answer_and_leaves_the_tag_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v9.1 %s\nRelease v9.1\n" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "%s\trefs/tags/v9.1\n" % ("b" * 40), ""),
        "git tag": (0, "", ""),
        "git push origin": (1, "", "remote: Permission to r.git denied\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in fake.calls if c.startswith("git push")], seen["writes"]) == (
        1, ["git push origin refs/tags/v9.2"], [])


def test_drain_6506_does_not_count_a_v_tag_not_of_the_version_form_on_the_commit_as_the_replacement(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path,
                         ["veri-owed: tag v9.1 %s\nRelease v9.1\n" % sha])
    held = {"v9.1": ("b" * 40, "other"), "v9.5-rc1": (sha, "candidate")}
    origin = _tag_origin(fake_processes, held)

    code, out, err = run_cli(module, ["drain"])

    tags = {name: commit for name, (commit, _) in origin.items()}
    answers = [body.partition("\n") for kind, *_, body in seen["writes"] if kind == "comment"]
    assert (tags, [(first, "v9.2" in rest) for first, _, rest in answers]) == (
        {"v9.1": "b" * 40, "v9.5-rc1": sha, "v9.2": sha}, [("veri-owed-done: tag v9.1 %s" % sha, True)])


def test_drain_6506_whose_listing_of_version_tags_fails_pushes_nothing_posts_no_answer_and_leaves_the_tag_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v9.1 %s\nRelease v9.1\n" % ("a" * 40)])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin refs/tags/v9.1 refs/tags/v9.1^{}": (0, "%s\trefs/tags/v9.1\n" % ("b" * 40), ""),
        "git ls-remote origin refs/tags/v*": (128, "", "fatal: unable to access: Could not resolve host\n"),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in fake.calls if c.startswith(("git tag", "git push"))], seen["writes"]) == (1, [], [])


def test_drain_6506_gives_no_version_tag_to_a_taken_name_not_of_the_version_form_though_origin_holds_version_tags(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path,
                         ["veri-owed: tag nightly %s\nRelease nightly\n" % sha])
    held = {"nightly": ("b" * 40, "other"), "v9.1": ("c" * 40, "one"), "v9.2": (sha, "two")}
    origin = _tag_origin(fake_processes, held)

    code, out, err = run_cli(module, ["drain"])

    assert (code, origin, seen["writes"]) == (1, held, [])
