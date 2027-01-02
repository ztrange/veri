"""Helpers shared by the process cases of rebasing onto the default branch."""


def _4922_table(unit, rows):
    return f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n" + "".join(
        f"| {i} | {text} | because |\n" for i, text in rows) + "\n"
