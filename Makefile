# veri — developer tasks.
#
# `make test` runs every pytest case that ships with the skill, `skills/tdd/`, in one pytest
# invocation. This is also the command veri's own conductor detects in preflight ("Makefile
# with a test target → make test"), so veri can be run against its own repository: the suite is
# green when this target exits 0. `make test TESTS="<pytest file or node id> …"` runs only those:
# each entry must name a pytest file or node id, and a directory, a missing file or any entry
# selecting no suite is refused with exit 2 naming the entry, rather than run.
.PHONY: test unit
TESTS :=
UNIT_TESTS :=
TESTS_NAMED := $(filter command line,$(origin TESTS))
UNIT_TESTS_NAMED := $(filter command line,$(origin UNIT_TESTS))
# The defaults are one directory each, not every test file in it: pytest 8.4 collects quadratically in
# the number of path arguments (235 files cost 16.5 s CPU per worker, the directory 4.4 s), and the
# directory selects the same cases, since pytest's own python_files (test_*.py) matches the files the
# old wildcard listed and no file in the tree is named otherwise.
PY_ALL := skills/tdd/scripts/tests/py
PY_UNIT := skills/tdd/scripts/tests/py/unit
sh_quoted = '$(subst ','\'',$(1))'
SOH := $(shell printf '\001')
define NL


endef
join_bracketed = $(shell printf '%s' $(call sh_quoted,$(subst $(NL), ,$(1))) | awk -v soh='$(SOH)' '{ while (match($$0, /\][^][]* ([^][]*\]|\[)/)) { t = substr($$0, RSTART, RLENGTH); gsub(/ /, soh, t); $$0 = substr($$0, 1, RSTART - 1) t substr($$0, RSTART + RLENGTH) } d = 0; for (i = 1; i <= length($$0); i++) { c = substr($$0, i, 1); if (c == "[") d++; if (c == "]") d--; if (c == " " && d > 0) { if (substr($$0, i - 1) ~ /^\](([^]]* )[^ []*\.py(::| |$$)|[^]]*$$)/) d = 0; else c = soh } printf "%s", c } }')
py_tests = $(if $(1),$(subst $(SOH), ,$(strip $(foreach t,$(call join_bracketed,$(2)),$(if $(findstring .py,$(t)),$(foreach f,$(or $(wildcard $(t)),$(t)),$(call sh_quoted,$(f))))))),$(3))
py_refused = $(if $(1),$(foreach t,$(call join_bracketed,$(2)),$(if $(findstring .py,$(t)),,$(subst $(SOH), ,$(call sh_quoted,$(t))))))
unit: PY_TESTS = $(call py_tests,$(UNIT_TESTS_NAMED),$(UNIT_TESTS),$(PY_UNIT))
PY_REFUSED = $(call py_refused,$(TESTS_NAMED),$(value TESTS))
PY_TESTS := $(call py_tests,$(TESTS_NAMED),$(value TESTS),$(PY_ALL))
unit: PY_SELECT = -m "not process and not tree_audit"
# The fast tier's worker cap: each xdist worker pays its own start-up and collection, so one per core is
# slower than 4 on `make unit` (16.1 s against 11.4 s on the 16-core development Mac, #2053). Both targets
# join the core budget in pytest_leg.py: a leg takes the cores other running legs leave free, read from the
# registry under ~/.veri-pytest-legs (VERI_PYTEST_LEGS; #2100), registers them there, and waits for a core
# when none is free (PRD 036.1); `make unit` passes --cap=4, so it takes min(4, the free cores) (PRD 036.3).
# VERI_PYTEST_WORKERS exported by the caller overrides both, used as given, never waiting or registering.
unit: PY_CAP = 4

# Every case runs offline. gh and curl are refused by the plugin pytest_leg.py loads; `git` on
# PATH is a plain symlink straight to the real binary (the recipe's git_bin directory), and
# git's own transport allowlist refuses a remote reach: protocol.allow=never with
# protocol.file.allow=always, set via GIT_CONFIG_COUNT/KEY/VALUE. A local remote — a bare path,
# or file:// — is untouched, since cases clone, fetch and push between scratch repos on disk.
#
# The proxies point at a port nothing listens on, for anything that gets past the plugin; loopback
# is exempt, because a suite that serves a page on 127.0.0.1 asks it there.
#
# Three more things are fixed for every suite rather than inherited from whoever typed `make test`
#. Each cost the development Mac time CI never paid:
#   - LC_ALL=C. macOS's BSD awk, tr, grep and sed run ~12x slower over text in a UTF-8 locale,
#     and the terminal a conductor runs in sets one: 121 s of a 440 s run, measured 2026-09-18.
#     Python still reads UTF-8 under it (PEP 538 coerces the C locale).
#   - stdin is /dev/null. A suite inherited make's, and under a leaf's backgrounded `make test`
#     that is a socket that never closes: a stub claude's `cat`
#     waited on it for 28 minutes.
#   - The real git. /usr/bin/git on macOS is xcrun's shim, ~21 ms a call on top of git's own,
#     over ~1,900 calls a run. `xcrun -f git` names the binary it forwards to; where there is
#     no xcrun (Linux, CI) the git on PATH is already the real one. A suite that runs this
#     recipe itself inherits the outer run's resolved OFFLINE_REAL_GIT rather than re-asking
#     xcrun, since xcrun's answer does not depend on PATH and a nested `command -v git` would
#     otherwise name the outer run's own symlink — harmless (a symlink to a symlink still
#     resolves to the real binary with no extra process), but pointless to redo.
OFFLINE_PROXY := http://127.0.0.1:1

# The two halves of that environment `test` and `profile` share, so a suite runs under the
# same one either way: OFFLINE_GIT resolves the real git and symlinks it into the recipe's
# $git_bin; OFFLINE_ENV is the assignments and the locale a suite is started under, and
# reads $git_bin, $real_git and $reach_log from the recipe that expands it.
OFFLINE_GIT := real_git="$${OFFLINE_REAL_GIT:-$$(xcrun -f git 2>/dev/null || command -v git)}"; \
	ln -sf "$$real_git" "$$git_bin/git"; \
	exec_path="$$("$$real_git" --exec-path)"; \
	if [ -d "$$(dirname "$$real_git")/../share/git-core/templates" ]; then \
	  export GIT_TEMPLATE_DIR="$$(dirname "$$real_git")/../share/git-core/templates"; \
	else unset GIT_TEMPLATE_DIR; fi
OFFLINE_SCRATCH := git_bin="$$(mktemp -d)"; \
	trap 'rm -rf "$$git_bin"' EXIT; \
	$(OFFLINE_GIT)
OFFLINE_ENV = PATH="$$git_bin:$$PATH" MAKEFLAGS= OFFLINE_REAL_GIT="$$real_git" GIT_EXEC_PATH="$$exec_path" \
	GIT_CONFIG_COUNT=4 GIT_CONFIG_KEY_0=http.proxy GIT_CONFIG_VALUE_0=$(OFFLINE_PROXY) \
	GIT_CONFIG_KEY_1=protocol.allow GIT_CONFIG_VALUE_1=never \
	GIT_CONFIG_KEY_2=protocol.file.allow GIT_CONFIG_VALUE_2=always \
	GIT_CONFIG_KEY_3=maintenance.auto GIT_CONFIG_VALUE_3=false \
	HTTP_PROXY=$(OFFLINE_PROXY) HTTPS_PROXY=$(OFFLINE_PROXY) NO_PROXY=127.0.0.1,localhost \
	LC_ALL=C
OFFLINE_SAFE := count=4; i=0; \
	while [ "$$i" -lt "$$((GIT_CONFIG_COUNT))" ]; do \
	  eval "key=\$$GIT_CONFIG_KEY_$$i value=\$$GIT_CONFIG_VALUE_$$i"; \
	  if [ "$$key" = safe.directory ]; then \
	    set -- "$$@" "GIT_CONFIG_KEY_$$count=$$key" "GIT_CONFIG_VALUE_$$count=$$value"; count=$$((count + 1)); \
	  fi; \
	  i=$$((i + 1)); \
	done

VENV_LIB := skills/tdd/scripts/lib/venv-python.sh
VENV_DIR := $$(bash -c '. $(VENV_LIB) && venv_dir')
VENV_PY := $$(bash -c '. $(VENV_LIB) && venv_python')

# veri needs bash 5 (since 2026-09-18). The suites are pytest files started by `pytest_leg.py`,
# but bash is still needed: the recipe sources `lib/venv-python.sh` through `bash -c` (VENV_DIR,
# VENV_PY, install-dev), and `launch_floor.py` guards the bash a launch hands its child. Nothing
# tests veri on the older bash macOS ships in /bin, so a stale PATH must not be left to fail
# however a bash-4-only construct happens to fail somewhere later: the recipe asks the bash on
# PATH its major version before any suite runs, and refuses naming what to install.
# VERI_BASH_MAJOR stands in for the answer, because CI's runner has no older bash to ask. An
# answer that is not a number (no bash on PATH at all) is refused too, rather than compared.
BASH_GUARD := bash_major="$${VERI_BASH_MAJOR:-$$(bash -c 'echo "$${BASH_VERSINFO[0]}"' 2>/dev/null)}"; \
	case "$$bash_major" in ''|*[!0-9]*) bash_major=0 ;; esac; \
	if [ "$$bash_major" -lt 5 ]; then \
	  printf 'veri needs bash 5 or newer; the bash on PATH is version %s. Install it with `brew install bash` (it lands ahead of /bin/bash on PATH), or your package manager on Linux.\n' "$${VERI_BASH_MAJOR:-$$(bash -c 'echo "$${BASH_VERSION}"' 2>/dev/null)}" >&2; \
	  exit 2; \
	fi

# The bytecode cache the leg is handed as PYTHONPYCACHEPREFIX, and the manifest that vouches for its
# .pyc files, must be this user's own (#3966): on a shared /tmp another user can create the path
# first. The leg's interpreter reads the prefix before any veri code runs, so the check is here.
PYCACHE_GUARD := why=; listing="$$(ls -nd "$$pycache" 2>/dev/null)"; \
	if [ -L "$$pycache" ]; then why="it is a symlink"; \
	elif [ ! -d "$$pycache" ]; then why="it is not a directory"; \
	elif [ "$$(printf '%s\n' "$$listing" | awk '{print $$3}')" != "$$(id -u)" ]; then why="it is owned by another user"; \
	else case "$$listing" in ?????w*) why="it is group-writable" ;; ????????w*) why="it is other-writable" ;; esac; \
	fi; \
	if [ -z "$$why" ]; then case "$$(ls -ldL "$$(dirname "$$pycache")" 2>/dev/null)" in \
	  ?????w???[!tT]*|????????w[!tT]*) why="its parent is group- or other-writable without the sticky bit" ;; esac; \
	fi; \
	if [ -n "$$why" ]; then \
	  printf 'veri: refusing the bytecode cache %s: %s; remove it, or set VERI_PYCACHE to a directory of your own\n' "$$pycache" "$$why" >&2; \
	  exit 2; \
	fi

MAX_MAKE_DEPTH := 4

test unit:
	@if [ "$(MAKELEVEL)" -gt $(MAX_MAKE_DEPTH) ]; then printf 'make: refusing a make %s nested at depth %s, deeper than %s\n' "$@" "$(MAKELEVEL)" "$(MAX_MAKE_DEPTH)" >&2; exit 2; fi
	@$(BASH_GUARD)
	@for e in $(PY_REFUSED); do printf 'refusing: %s selects no suite\n' "$$e" >&2; exit 2; done
	@unset BASH_ENV ENV PYTHONDONTWRITEBYTECODE; pycache="$${VERI_PYCACHE:-$${TMPDIR:-/tmp}/veri-pycache-$$(id -u)}"; \
	while case "$$pycache" in ?*/) true ;; *) false ;; esac; do pycache="$${pycache%/}"; done; \
	mkdir -p -m 0700 "$$pycache" 2>/dev/null; \
	$(PYCACHE_GUARD); \
	fail=0; git_bin="$$(mktemp -d)"; \
	trap 'rm -rf "$$git_bin"' EXIT; \
	$(OFFLINE_GIT); \
	$(OFFLINE_SAFE); \
	skills/tdd/scripts/prose-owed.sh . || fail=1; \
	if [ -n "$(if $(PY_TESTS),named)" ]; then \
	  py_bin="$(VENV_PY)" || exit 2; \
	  printf '== pytest\n'; \
	  PYTHONPYCACHEPREFIX="$$pycache" COLUMNS=200 $(OFFLINE_ENV) env "$$@" GIT_CONFIG_COUNT="$$count" "$$py_bin" skills/tdd/scripts/tests/leg/pytest_leg.py $(if $(TESTS_NAMED),--subset) $(if $(PY_CAP),--cap=$(PY_CAP)) --timeout="$${VERI_PYTEST_TIMEOUT:-30}" $(PY_SELECT) $(PY_TESTS) < /dev/null || { leg=$$?; [ $$leg -ne 2 ] || exit 2; fail=1; }; \
	fi; \
	echo "----"; \
	if [ $$fail -eq 0 ]; then echo "all suites green"; else echo "SUITES FAILED"; exit 1; fi

# install-dev installs the lock requirements-dev.txt with --require-hashes (#3967): pip refuses a
# package the lock does not name or whose file does not match its sha256. Edit requirements-dev.in and
# regenerate the lock with the command its header names. pip checks hashes only on what it installs:
# a package already in the venv at the locked version is left as it is.
.PHONY: install-dev
install-dev:
	@venv="$(VENV_DIR)"; \
	if [ ! -x "$$venv/bin/python3" ]; then \
	  builder="$$(bash -c '. $(VENV_LIB) && venv_builder')" || exit 2; \
	  "$$builder" -m venv "$$venv"; \
	else \
	  bash -c '. $(VENV_LIB) && venv_usable "$$1"' _ "$$venv" || exit 2; \
	fi; \
	"$$venv/bin/python3" -m pip install --require-hashes -r requirements-dev.txt && \
	printf '%s: export PATH="%s/bin:$$PATH"\n' "$$(bash -c '. $(VENV_LIB) && venv_path_advice "$$1"' _ "$$venv")" "$$venv"

# `make profile` runs the suites `test` runs, under the same offline environment, through
# profile.sh: one line per case at or above VERI_PROFILE_THRESHOLD seconds, slowest first
# (#329). A tool a human runs on demand — not part of `test`, and nothing gates on it.
.PHONY: profile
profile:
	@$(BASH_GUARD)
	@$(OFFLINE_SCRATCH); \
	if [ -n "$(if $(PY_TESTS),named)" ]; then \
	  py_bin="$(VENV_PY)"; \
	  $(OFFLINE_ENV) "$$py_bin" skills/tdd/scripts/tests/leg/pytest_leg.py -q --durations=0 --durations-min="$${VERI_PROFILE_THRESHOLD:-1}" $(PY_SELECT) $(PY_TESTS) < /dev/null | grep -E '^[0-9.]+s +call +' || true; \
	fi

# `make unreachable` lists the scripts no declared entry point reaches, through unreachable.sh.
.PHONY: unreachable
unreachable:
	@skills/tdd/scripts/unreachable.sh "$(CURDIR)"

# `make ceiling` ramps `make test`'s workers through test-ceiling.sh, one full suite per step at 2, 4, 6, … workers, and
# records the highest count with no case timeout in ~/.veri-test-ceiling (VERI_TEST_CEILING_FILE; #4418, PRD 036.2);
# with a cap on line 1 of ~/.veri-test-cap (VERI_TEST_CAP_FILE) the ramp stops at it (PRD 036.11).
# Hours of local machine time on a machine left idle for it: its one entry point, not part of `test` or `unit`, never
# run in CI, and nothing gates on it. `make ceiling MAX=<n>` ends the ramp at <n> instead of the logical cores.
.PHONY: ceiling
ceiling:
	@skills/tdd/scripts/test-ceiling.sh $(if $(MAX),--max "$(MAX)")

# `make report` prints the /vreport figures through report.sh.
.PHONY: report
report:
	@skills/tdd/scripts/report.sh --report

# `make watch` reruns `make unit` when a tracked file changes (#340). A developer
# convenience — not part of `test` or `unit`, and nothing gates on it.
#
# The loop names make through WATCH_MAKE, a `:=` copy of $(MAKE), because make runs any recipe
# line that mentions $(MAKE) itself even under `make -n` — which would start the loop for real.
WATCH_MAKE := $(MAKE)
# One poll pass is `watch_snapshot` from WATCH_LIB: one `watch_stat` call per pass, whatever the
# number of tracked files.
WATCH_LIB := skills/tdd/scripts/lib/watch.sh
.PHONY: watch
watch:
	@$(BASH_GUARD)
	@interval="$${VERI_WATCH_INTERVAL:-1}"; \
	case "$$interval" in ''|*[!0-9.]*|.*|*.|*.*.*) \
	  printf 'VERI_WATCH_INTERVAL must be a number of seconds, got %s\n' "$$interval" >&2; \
	  exit 2 ;; \
	esac; \
	. ./$(WATCH_LIB); \
	seen="$$(watch_snapshot)"; \
	while :; do \
	  sleep "$$interval"; \
	  now="$$(watch_snapshot)"; \
	  [ "$$now" = "$$seen" ] && continue; \
	  seen="$$now"; \
	  $(WATCH_MAKE) --no-print-directory unit || :; \
	done

# `make run-finished ISSUE=<n>` says whether run <n> is safe to merge, through run-finished.sh.
.PHONY: run-finished
run-finished:
	@skills/tdd/scripts/run-finished.sh "$(ISSUE)"

# `make ready-check` reports whether veri can run in this repository (ready-check.sh).
.PHONY: ready-check
ready-check:
	@skills/tdd/scripts/ready-check.sh
