"""Only paths.py spells the pytest suites' directory."""
import re
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[3]
SPELLING = re.compile(r'scripts/tests/py|"/tests/py')
DEFINITION = ("veri/paths.py", 'PY_TESTS = "skills/tdd/scripts/tests/py"')
FILES = ("veri/paths.py", "veri/unreplaced_cases.py", "veri/case_reader.py", "veri/run_line.py",
         "veri/scope_check.py", "veri/affected_suites.py", "veri/github.py", "tests/leg/pytest_leg.py")


def test_4943_only_paths_py_spells_the_py_tests_path():
    spelling = [f"{name}:{number}: {line.strip()}"
                for name in FILES
                for number, line in enumerate((SCRIPTS / name).read_text().splitlines(), 1)
                if SPELLING.search(line) and (name, line.strip()) != DEFINITION]

    assert spelling == []
