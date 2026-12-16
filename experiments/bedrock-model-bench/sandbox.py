"""Run model-written code with no network and no access to the home directory."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HOME = os.path.expanduser("~")


def run(command: str, cwd: str, timeout: int = 60) -> tuple[int, str]:
    work = os.path.realpath(cwd)
    # temp files go outside the workspace, so tests that expect a folder outside any git repo behave normally
    scratch = os.path.realpath(tempfile.mkdtemp(prefix="mb-sandbox-", dir="/tmp"))
    venv = os.path.realpath(sys.prefix)
    interpreter = os.path.realpath(sys.base_prefix)
    profile = f"""(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "{work}") (subpath "{scratch}") (literal "/dev/null"))
(deny file-read* (subpath "{HOME}"))
(allow file-read* (subpath "{work}") (subpath "{venv}") (subpath "{interpreter}"))
(allow file-read-metadata)
"""
    env = {"PATH": f"{venv}/bin:/usr/bin:/bin", "HOME": work, "TMPDIR": scratch,
           "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run(["sandbox-exec", "-p", profile, "/bin/sh", "-c", command],
                              cwd=work, env=env, capture_output=True, text=True,
                              errors="replace", timeout=timeout, start_new_session=True)
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return done.returncode, (done.stdout + done.stderr)[-6000:]
