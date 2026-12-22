"""The pre-push hook runs the suite only for pushes no pull-request pipeline gates."""
from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[1] / "scripts" / "hooks" / "pre-push"
BITBUCKET = "git@ssh.bitbucket.org:protagona/plan-tool.git"
GITHUB = "git@github.com:rupe120/plan-tool.git"


@pytest.fixture
def sandbox(tmp_path: Path) -> dict:
    """A repo whose `uv` is a stub that records that the suite was started."""
    repo = tmp_path / "repo"
    repo.mkdir()
    env = {**os.environ, "HOME": str(tmp_path), "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    for key in [k for k in env if k.startswith("GIT_") and k not in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM")]:
        del env[key]
    subprocess.run(["git", "init", "-q"], cwd=repo, env=env, check=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    ran = tmp_path / "suite-ran"
    stub = bin_dir / "uv"
    stub.write_text(f"#!/bin/sh\ntouch {ran}\nexit 0\n")
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    sandbox = {"repo": repo, "env": env, "ran": ran}
    sandbox["head"] = _commit(sandbox, "start.txt", "start\n")
    return sandbox


def _commit(sandbox: dict, name: str, text: str) -> str:
    repo, env = sandbox["repo"], sandbox["env"]
    (repo / name).write_text(text)
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", "add", name], cwd=repo, env=env, check=True)
    subprocess.run(["git", *identity, "commit", "-qm", name], cwd=repo, env=env, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, env=env, capture_output=True, text=True, check=True).stdout.strip()


def _push(sandbox: dict, *, remote_urls: list[str], remote_ref: str, url: str | None = None) -> subprocess.CompletedProcess:
    repo, env = sandbox["repo"], sandbox["env"]
    subprocess.run(["git", "remote", "add", "origin", remote_urls[0]], cwd=repo, env=env, check=True)
    for extra in remote_urls[1:]:
        subprocess.run(["git", "remote", "set-url", "--add", "--push", "origin", extra], cwd=repo, env=env, check=True)
    stdin = f"refs/heads/topic {sandbox['head']} {remote_ref} {'0' * 40}\n"
    return subprocess.run([str(HOOK), "origin", url or remote_urls[0]], cwd=repo, env=env, input=stdin, capture_output=True, text=True)


def test_a_feature_branch_push_to_bitbucket_skips_the_suite_because_its_pull_request_pipeline_runs_it(sandbox) -> None:
    result = _push(sandbox, remote_urls=[BITBUCKET], remote_ref="refs/heads/feature")

    assert result.returncode == 0 and "skipped" in result.stderr
    assert not sandbox["ran"].exists()


def test_a_push_that_updates_main_runs_the_suite_even_to_bitbucket(sandbox) -> None:
    result = _push(sandbox, remote_urls=[BITBUCKET], remote_ref="refs/heads/main")

    assert result.returncode == 0
    assert sandbox["ran"].exists()


def test_a_push_to_a_github_remote_runs_the_suite_whatever_the_ref(sandbox) -> None:
    result = _push(sandbox, remote_urls=[GITHUB], remote_ref="refs/tags/v1.0.0")

    assert result.returncode == 0
    assert sandbox["ran"].exists()


def test_a_remote_with_a_second_github_push_url_counts_as_github(sandbox) -> None:
    """`origin` here has two push URLs, as this repo's does; the first being Bitbucket must not hide the GitHub one."""
    result = _push(sandbox, remote_urls=[BITBUCKET, GITHUB], remote_ref="refs/heads/feature")

    assert result.returncode == 0
    assert sandbox["ran"].exists()


def test_a_red_suite_still_blocks_a_gated_push(sandbox) -> None:
    stub = Path(sandbox["env"]["PATH"].split(os.pathsep)[0]) / "uv"
    stub.write_text("#!/bin/sh\necho 'FAILED tests/test_x.py'\nexit 1\n")

    result = _push(sandbox, remote_urls=[BITBUCKET], remote_ref="refs/heads/main")

    assert result.returncode == 1 and "push blocked" in result.stderr


# Assembled so this file does not itself trip the commit hook.
ACCOUNT_ARN = "arn:aws:organizations::" + "4" * 6 + "7" * 6 + ":policy/x"
ORG_ID = "o-" + "ab12cd34ef"


@pytest.mark.parametrize("leak", [ACCOUNT_ARN, ORG_ID])
def test_a_github_push_is_blocked_by_an_aws_id_even_when_a_later_commit_removed_it(sandbox, leak) -> None:
    _commit(sandbox, "result.json", f"denied by {leak}\n")
    sandbox["head"] = _commit(sandbox, "result.json", "clean\n")

    result = _push(sandbox, remote_urls=[GITHUB], remote_ref="refs/heads/feature")

    assert result.returncode == 1 and "push to GitHub blocked" in result.stderr
    assert not sandbox["ran"].exists()


def test_placeholder_account_ids_do_not_block_a_github_push(sandbox) -> None:
    text = "arn:aws:iam::123456789012:role/a\narn:aws:iam::000000000000:role/b\n"
    sandbox["head"] = _commit(sandbox, "doc.md", text)

    assert _push(sandbox, remote_urls=[GITHUB], remote_ref="refs/heads/feature").returncode == 0


def test_the_scan_follows_the_url_being_pushed_so_bitbucket_is_not_blocked(sandbox) -> None:
    sandbox["head"] = _commit(sandbox, "result.json", ACCOUNT_ARN + "\n")

    result = _push(sandbox, remote_urls=[BITBUCKET, GITHUB], remote_ref="refs/heads/feature", url=BITBUCKET)

    assert result.returncode == 0


def test_the_commit_hook_blocks_a_staged_account_id(sandbox) -> None:
    (sandbox["repo"] / "result.json").write_text(ACCOUNT_ARN + "\n")
    subprocess.run(["git", "add", "result.json"], cwd=sandbox["repo"], env=sandbox["env"], check=True)

    result = subprocess.run([str(HOOK.with_name("pre-commit"))], cwd=sandbox["repo"], env=sandbox["env"], capture_output=True, text=True)

    assert result.returncode == 1 and "AWS account ID" in result.stderr


@pytest.mark.parametrize("leak_is_published, blocked", [(True, False), (False, True)])
def test_a_push_by_url_scans_only_what_the_matching_remote_lacks(sandbox, leak_is_published, blocked) -> None:
    """release.py publishes a tag by URL; history GitHub already has must not block it."""
    repo, env = sandbox["repo"], sandbox["env"]
    leak = _commit(sandbox, "old.json", ACCOUNT_ARN + "\n")
    fetched = leak if leak_is_published else sandbox["head"]
    sandbox["head"] = _commit(sandbox, "new.txt", "clean\n")
    subprocess.run(["git", "remote", "add", "github", GITHUB], cwd=repo, env=env, check=True)
    subprocess.run(["git", "update-ref", "refs/remotes/github/main", fetched], cwd=repo, env=env, check=True)

    stdin = f"refs/tags/v1 {sandbox['head']} refs/tags/v1 {'0' * 40}\n"
    result = subprocess.run([str(HOOK), GITHUB, GITHUB], cwd=repo, env=env, input=stdin, capture_output=True, text=True)

    assert (result.returncode == 1) is blocked
