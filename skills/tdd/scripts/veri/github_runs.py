"""The check run and workflow run reads of the GitHub port, github.py, which every call here goes through."""
import re
import subprocess

CHECK_RUN_PAGES = 10
_RUN_URL = re.compile(r"https://github\.com/[^/\s]+/[^/\s]+/actions/runs/\d+")
_CREATED = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")


def _attempt(value):
    """Whether <value> is a run attempt as GitHub states one: a whole number of at least 1, not a bool."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


class RunReads:
    def __init__(self, port):
        self.port = port

    def check_runs(self, sha):
        """The check runs of commit <sha>, read by sha, as [(status, conclusion)] (conclusion None until completed):
        GitHub's `filter=latest`, so a check re-run counts by its latest attempt only, an older one never listed. Read
        100 to a page until the answer's total_count is read, at most CHECK_RUN_PAGES pages. ValueError for a <sha> that
        is not 7 to 40 hex digits, before any read; NoAnswer, its detail naming why, for a failed read, an answer not of
        that shape, a page that ends short of the total, or a total past the bound."""
        if not re.fullmatch(r"[0-9a-f]{7,40}", sha or ""):
            raise ValueError("not a commit sha: %r" % (sha,))
        found, total = [], None
        for page in range(1, CHECK_RUN_PAGES + 1):
            path = "repos/{owner}/{repo}/commits/%s/check-runs?filter=latest&per_page=100&page=%d" % (sha, page)
            answer = self.port._json_answer(self.port.gh_api(path, stderr=subprocess.PIPE),
                                            "reading the check runs of %s" % sha)
            runs = answer.get("check_runs") if isinstance(answer, dict) else None
            count = answer.get("total_count") if isinstance(answer, dict) else None
            if not isinstance(runs, list) or not isinstance(count, int) or isinstance(count, bool) or count < 0:
                raise self.port.NoAnswer("", "the check runs of %s: the answer is not {total_count, check_runs}" % sha)
            if count > CHECK_RUN_PAGES * 100:
                raise self.port.NoAnswer("", "the check runs of %s: %d of them, past the %d this reads"
                                          % (sha, count, CHECK_RUN_PAGES * 100))
            total = count if total is None else total
            for raw in runs:
                status = raw.get("status") if isinstance(raw, dict) else None
                conclusion = raw.get("conclusion") if isinstance(raw, dict) else None
                if not isinstance(status, str) or not (conclusion is None or isinstance(conclusion, str)):
                    raise self.port.NoAnswer(
                        "", "the check runs of %s: a check run without a status or with a garbled conclusion" % sha)
                found.append((status, conclusion))
            if len(found) >= total:
                return found
            if not runs:
                break
        raise self.port.NoAnswer("", "the check runs of %s: the answer ended at %d of the %d it counts"
                                 % (sha, len(found), total))

    def workflow_runs(self, branch):
        """The newest 100 workflow runs GitHub lists for <branch>, one read, as [(head_sha, html_url, status,
        conclusion, created_at, run_attempt, workflow_id)] (conclusion None until completed; run_attempt 1, or more once
        re-run), kept only when the run's head repository is the repository it ran in: a fork's branch of the same name
        lists under it too. NoAnswer, its detail naming why, for a failed read or an answer not of the workflow-runs
        shape."""
        what = "the workflow runs of %s" % branch
        path = "repos/{owner}/{repo}/actions/runs?branch=%s&per_page=100" % branch
        answer = self.port._json_answer(self.port.gh_api(path, stderr=subprocess.PIPE), "reading " + what)
        runs = answer.get("workflow_runs") if isinstance(answer, dict) else None
        if not isinstance(runs, list) or not all(isinstance(raw, dict) for raw in runs):
            raise self.port.NoAnswer("", "%s: the answer is not {workflow_runs: [...]}" % what)
        found = []
        for raw in runs:
            head, url, status, conclusion, created, attempt, workflow = (raw.get(key) for key in (
                "head_sha", "html_url", "status", "conclusion", "created_at", "run_attempt", "workflow_id"))
            if not (isinstance(head, str) and re.fullmatch(r"[0-9a-f]{40}", head) and isinstance(url, str)
                    and _RUN_URL.fullmatch(url) and isinstance(status, str)
                    and (conclusion is None or isinstance(conclusion, str))
                    and isinstance(created, str) and _CREATED.fullmatch(created) and _attempt(attempt)
                    and isinstance(workflow, int) and not isinstance(workflow, bool)):
                raise self.port.NoAnswer("", "%s: a run without a head sha, url, status, creation time, attempt or "
                                         "workflow, or with a garbled one" % what)
            repos = [(raw.get(side) or {}).get("full_name") if isinstance(raw.get(side) or {}, dict) else None
                     for side in ("repository", "head_repository")]
            if repos[0] and repos[0] == repos[1]:
                found.append((head, url, status, conclusion, created, attempt, workflow))
        return found

    def run_attempt(self, run_id, attempt):
        """(status, conclusion) of attempt <attempt> of workflow run <run_id>
        (`repos/{owner}/{repo}/actions/runs/<run_id>/attempts/<attempt>`), conclusion None until completed. NoAnswer,
        its detail naming why, for a <run_id> not a whole number or an <attempt> below 1 (before any call), a failed
        read, or an answer that is not that attempt's record."""
        if not re.fullmatch(r"[0-9]+", str(run_id)) or not _attempt(attempt):
            raise self.port.NoAnswer("", "not a workflow run id and attempt: %r, %r" % (run_id, attempt))
        what = "attempt %d of run %s" % (attempt, run_id)
        path = "repos/{owner}/{repo}/actions/runs/%s/attempts/%d" % (run_id, attempt)
        answer = self.port._json_answer(self.port.gh_api(path, stderr=subprocess.PIPE), "reading " + what)
        status = answer.get("status") if isinstance(answer, dict) else None
        conclusion = answer.get("conclusion") if isinstance(answer, dict) else None
        if not (isinstance(status, str) and (conclusion is None or isinstance(conclusion, str))
                and answer.get("run_attempt") == attempt):
            raise self.port.NoAnswer("", "%s: the answer is not that attempt's record with a status" % what)
        return status, conclusion

    def run_failed_log(self, run_id, attempt=None):
        """The failed-job log of workflow run <run_id> (`gh run view <run_id> --log-failed`, of attempt <attempt> when
        given: `--attempt <n>`), as gh prints it. NoAnswer, its detail naming why, for a <run_id> that is not a whole
        number or an <attempt> below 1 (before any call) or a call that fails."""
        if not re.fullmatch(r"[0-9]+", str(run_id)) or not (attempt is None or _attempt(attempt)):
            raise self.port.NoAnswer("", "not a workflow run id and attempt: %r, %r" % (run_id, attempt))
        run = self.port.run_gh("run", "view", str(run_id), "--log-failed",
                               *(["--attempt", str(attempt)] if attempt else []), stderr=subprocess.PIPE)
        if run.returncode != 0:
            said = " ".join((run.stderr or "").split())[:200] or "exit %d" % run.returncode
            raise self.port.NoAnswer("", "the failed log of run %s: %s" % (run_id, said))
        return run.stdout or ""
