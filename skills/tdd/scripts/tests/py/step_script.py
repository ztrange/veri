"""The `run` script of a workflow step, run as Actions runs it: by `bash -e`."""
import subprocess


def run_script(script, cwd, env):
    """The finished process of `bash -e` running the text <script> in <cwd> with exactly <env>, its output captured as text."""
    return subprocess.run(["bash", "-e", "-c", script], cwd=cwd, env=env, capture_output=True, text=True)
