"""install-links.sh is the canonical /bin/sh shim over a veri/ module and holds no Python source."""
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from shim_audit import shim_problems

SCRIPTS = Path(__file__).resolve().parents[3]


def test_install_links_sh_is_a_bin_sh_shim_over_a_veri_module_and_holds_no_python_source(tmp_path):
    shutil.copy(SCRIPTS / "install-links.sh", tmp_path)
    (tmp_path / "veri").mkdir()
    shutil.copy(SCRIPTS / "veri" / "install_links.py", tmp_path / "veri")

    assert shim_problems(tmp_path) == []


def test_tdd_on_demand_marker_names_tdd_and_no_vfile_path():
    text = (SCRIPTS.parent / ".on-demand").read_text()

    link_paths = [
        line.split()[2] for line in text.splitlines() if line.strip().startswith("ln -s")
    ]
    assert "vfile" not in text
    assert link_paths and all(path.endswith("skills/tdd") for path in link_paths)


def test_common_dir_of_an_exit_0_answer_is_the_path_git_printed_without_its_newline():
    from veri import link_exclude
    answer = SimpleNamespace(returncode=0, stdout="/srv/my repo/.git\n")

    assert link_exclude.common_dir(answer, "/srv/linked worktree") == "/srv/my repo/.git"


def test_common_dir_of_a_non_zero_answer_says_the_root_is_no_git_repository_and_exits_2(capsys):
    from veri import link_exclude

    for returncode in (128, 1):
        answer = SimpleNamespace(returncode=returncode, stdout="")

        with pytest.raises(SystemExit) as refused:
            link_exclude.common_dir(answer, "/srv/no repo")

        assert refused.value.code == 2
        assert capsys.readouterr() == ("", "install-links: not a git repository: /srv/no repo\n")


def test_list_entries_appends_each_wanted_line_onto_the_bytes_already_there(tmp_path):
    from veri import link_exclude
    exclude = tmp_path / "info" / "exclude"
    exclude.parent.mkdir()
    exclude.write_bytes(b"*.log ")

    link_exclude.list_entries(str(tmp_path), ["/z/second-by-name", "/a/first-by-name"])

    assert exclude.read_bytes() == b"*.log /z/second-by-name\n/a/first-by-name\n"


def test_list_entries_does_not_add_again_an_entry_already_listed_as_a_whole_line(tmp_path):
    from veri import link_exclude
    exclude = tmp_path / "info" / "exclude"
    exclude.parent.mkdir()
    listed = b"*.log\n/a/listed\n/b/longer-entry\n# /c/commented\n"
    exclude.write_bytes(listed)

    link_exclude.list_entries(str(tmp_path), ["/a/listed", "/b/longer", "/c/commented"])

    assert exclude.read_bytes() == listed + b"/b/longer\n/c/commented\n"


def test_list_entries_creates_a_missing_info_directory_with_an_exclude_file_of_the_wanted_lines(tmp_path):
    from veri import link_exclude

    link_exclude.list_entries(str(tmp_path), ["/z/second-by-name", "/a/first-by-name"])

    assert (tmp_path / "info" / "exclude").read_bytes() == b"/z/second-by-name\n/a/first-by-name\n"


def test_list_entries_takes_the_dropped_lines_out_and_keeps_the_others_in_order_before_the_wanted(tmp_path):
    from veri import link_exclude
    exclude = tmp_path / "info" / "exclude"
    exclude.parent.mkdir()
    exclude.write_bytes(b"*.log\n/a/retired\n/a/retired-longer\n/b/retired\n# /a/retired\nbuild/\n")

    link_exclude.list_entries(str(tmp_path), ["/c/wanted"], ["/b/retired", "/a/retired"])

    assert exclude.read_bytes() == b"*.log\n/a/retired-longer\n# /a/retired\nbuild/\n/c/wanted\n"


def test_list_entries_given_dropped_entries_that_are_not_listed_leaves_the_text_byte_for_byte(tmp_path):
    from veri import link_exclude
    exclude = tmp_path / "info" / "exclude"
    exclude.parent.mkdir()
    listed = b"*.log\r\n/a/listed\r\n# /b/retired\r\n/b/retired-longer"
    exclude.write_bytes(listed)

    link_exclude.list_entries(str(tmp_path), ["/a/listed"], ["/b/retired"])

    assert exclude.read_bytes() == listed


def test_list_entries_ends_an_unterminated_last_kept_line_before_the_wanted_when_it_drops(tmp_path):
    from veri import link_exclude
    exclude = tmp_path / "info" / "exclude"
    exclude.parent.mkdir()
    exclude.write_bytes(b"/a/retired\n*.log\nbuild/")

    link_exclude.list_entries(str(tmp_path), ["/c/wanted"], ["/a/retired"])

    assert exclude.read_bytes() == b"*.log\nbuild/\n/c/wanted\n"
