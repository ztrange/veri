# Plan for #5089 — requirements-preflight refuses a resume once the run creates a `### <path> (new)` unit

- [x] requirements_preflight exits 0 with no `no ### heading for unit` line on stderr for an issue body whose `## Requirements` heads `### <path> (new)` and whose criterion names `<path>`, in a tree where `<path>` exists and is listed in a `REQUIREMENTS.md` (a small case under unit/test_requirements_preflight.py, no git or subprocess) ⟦criterion 1⟧ ⟂ refactor pending
