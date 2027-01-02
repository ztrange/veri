"""What the test_codebase_health*.py files share: the faked git answers and the inputs each language's figures read."""


SHA = "0123456789abcdef0123456789abcdef01234567"


def answer_git(fake_processes, tracked, sha=SHA):
    fake_processes.answers({"git rev-parse HEAD": (0, sha + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in tracked), "")},
                           default=(1, "", ""))


PYTHON_INPUTS = {"app.py": "def main():\n    return 0\n", "test_app.py": "def test_main():\n    pass\n",
                 "requirements.in": "alpha\n", "requirements.txt": "alpha==1.0\n", "skills/guide.md": "guide\n",
                 "CLAUDE.md": "veri: fast tests: `./check.sh`\nveri: shipped folder: skills\n"}
