import importlib
import json
import subprocess


def new_process():
    return importlib.reload(importlib.import_module("veri.author_trust"))


def answer_user(monkeypatch, login="veri-bot", returncode=0, stderr=""):
    github = importlib.import_module("veri.github")
    in_place = github.gh_api
    asked = []

    def gh_api(path, stderr=None):
        if path != "user":
            return in_place(path, stderr=stderr)
        asked.append(path)
        stdout = json.dumps({"login": login}) if returncode == 0 else ""
        return subprocess.CompletedProcess(["gh", "api", path], returncode, stdout, failure)

    failure = stderr
    monkeypatch.setattr(github, "gh_api", gh_api)
    return asked
