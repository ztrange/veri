"""A ratchet: test files defining their own throwaway-repository builder only shrink in number; new cases use repo_builder."""

# The test files (paths under tests/py, sorted, ONE per line) that still define a module-level new_repo, make_repo,
# fixture_repo or commit_all. Migrate a file to repo_builder's new_repo/commit_all and delete its line:
# unit/test_shared_test_file_rules.py fails on a listed file that no longer defines one. Entries may be removed, NEVER
# added; it also fails on a file not listed that defines one. One line per file keeps parallel migrations from conflicting.
# The files left build something repo_builder does not, said in each reason.
FILES_WITH_A_LOCAL_REPO_BUILDER = {
    "test_skill_preflight_process.py":"bare repository and configured identity for plain git commit",
}

LOCAL_BUILDERS = ("new_repo", "make_repo", "fixture_repo", "commit_all")


def _files_defining_a_local_repo_builder(entries):
    return sorted("/".join(entry.path.parts[entry.path.parts.index("py") + 1:]) for entry in entries
                  if any(definition.name in LOCAL_BUILDERS for definition in entry.walk.definitions))


def test_the_list_is_sorted():
    paths = list(FILES_WITH_A_LOCAL_REPO_BUILDER)

    assert paths == sorted(paths)
