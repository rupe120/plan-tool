from __future__ import annotations

from argparse import Namespace
from json import dumps
from pathlib import Path

import pytest

from plan_tool.cli import authoring, completeness_cmd, reconcile, roadmap_cmd, run_cmd
from plan_tool.cli.app import _requires_repo_mutation_lock, main
from plan_tool.repo_lock import mutation_lock_path, repo_mutation_lock


def test_reconcile_mutating_aliases_require_repo_lock() -> None:
    for command in (
        "reconcile-plan",
        "reconcile",
        "review",
        "reconcile-plan-walk",
        "reconcile-walk",
        "review-walk",
    ):
        assert _requires_repo_mutation_lock(Namespace(command=command))


def test_read_only_aliases_do_not_require_repo_lock() -> None:
    for command in ("verify-all", "reconcile-all", "review-all", "verify"):
        assert not _requires_repo_mutation_lock(Namespace(command=command))


def test_scope_review_requires_repo_lock() -> None:
    assert _requires_repo_mutation_lock(Namespace(command="scope-review"))


@pytest.fixture
def checkouts(tmp_path, monkeypatch):
    checkout, target = (tmp_path.resolve() / name for name in ("cwd", "target"))
    for root in (checkout, target):
        (root / ".git").mkdir(parents=True)
    monkeypatch.chdir(checkout)
    for key in ("PLAN_TOOL_REPO_ROOT", "PLAN_TOOL_PLANS_DIR", "PLAN_TOOL_BACKEND"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(run_cmd, "_stdin_is_tty", lambda: False)
    return checkout, target


@pytest.mark.parametrize(
    "selector", ["flag", "env", "pinned", "pinned-non-git", "manifest", "cwd"],
)
def test_run_holds_locks_for_the_checkouts_it_resolves(
    checkouts, monkeypatch, capsys, selector,
):
    checkout, target = checkouts
    plans_dir = target / "docs" / "implementation-plans"
    plans_dir.mkdir(parents=True)
    options = ["--plans-dir", str(plans_dir)]
    expected_roots = {target}
    handler_root = target
    if selector == "env":
        monkeypatch.setenv("PLAN_TOOL_PLANS_DIR", str(plans_dir))
        options = []
    elif selector in ("pinned", "pinned-non-git"):
        if selector == "pinned-non-git":
            (target / ".git").rmdir()
        options += ["--repo-root", str(checkout)]
        expected_roots.add(checkout)
        handler_root = checkout
    elif selector == "manifest":
        # Run from a nested checkout with no plans. Its parent's manifest
        # wins because it resolves an entry.
        nested = target / "nested"
        (nested / ".git").mkdir(parents=True)
        monkeypatch.chdir(nested)
        checkout = nested
        plan = plans_dir / "existing.md"
        plan.write_text("A manifest candidate", encoding="utf-8")
        manifest = target / ".plan-tool" / "plans.json"
        manifest.parent.mkdir()
        manifest.write_text(
            dumps({"plans": [str(plan.relative_to(target))]}), encoding="utf-8",
        )
        options = []
    elif selector == "cwd":
        options = []
        expected_roots = {checkout}
        handler_root = checkout

    observed = []

    def load_prefs(root: Path) -> dict:
        observed.append(root)
        assert {
            candidate
            for candidate in (checkout, target)
            if mutation_lock_path(candidate).exists()
        } == expected_roots
        return {}

    monkeypatch.setattr(run_cmd, "_load_run_prefs", load_prefs)
    assert main([*options, "run", "missing"]) == 2
    assert "no plan matching" in capsys.readouterr().err
    assert observed == [handler_root]
    assert all(not mutation_lock_path(root).exists() for root in expected_roots)


@pytest.mark.parametrize("git_target", [True, False], ids=["git", "non-git"])
def test_run_rejects_busy_destination_before_reaching_the_plan(
    checkouts, monkeypatch, capsys, git_target,
):
    checkout, target = checkouts
    if git_target:
        plans_dir = target / "plans"
    else:
        (target / ".git").rmdir()
        plans_dir = target / "docs" / "implementation-plans"
    plans_dir.mkdir(parents=True)

    def unexpected_prefs(root: Path) -> dict:
        pytest.fail(f"run reached plan lookup while {root} was locked")

    monkeypatch.setattr(run_cmd, "_load_run_prefs", unexpected_prefs)
    argv = ["--repo-root", str(checkout), "--plans-dir", str(plans_dir), "run", "missing"]
    with repo_mutation_lock(target, command="detail"):
        assert main(argv) == 2
        assert "repository mutation lock already exists" in capsys.readouterr().err
        assert mutation_lock_path(target).is_file()
        assert not mutation_lock_path(checkout).exists()


def test_fresh_create_locks_the_seed_selected_checkout(
    checkouts, monkeypatch, capsys,
):
    checkout, target = checkouts
    monkeypatch.setattr(authoring, "find_umbrella_root", lambda *a, **kw: target)

    def unexpected_collision_gate(*args, **kwargs):
        pytest.fail("create reached the branch-changing gate while the target was locked")

    monkeypatch.setattr(authoring, "_create_branch_collision_gate", unexpected_collision_gate)
    with repo_mutation_lock(target, command="detail"):
        assert main(["create", "demo", "--from", "Update `src/feature.py`.", "-y"]) == 2
        assert "repository mutation lock already exists" in capsys.readouterr().err
        assert not mutation_lock_path(checkout).exists()


@pytest.mark.parametrize("git_target", [True, False], ids=["git", "non-git"])
def test_roadmap_locks_its_external_plans_checkout(
    checkouts, monkeypatch, capsys, git_target,
):
    checkout, target = checkouts
    if git_target:
        plans_dir = target / "plans"
    else:
        (target / ".git").rmdir()
        plans_dir = target / "docs" / "implementation-plans"
    plans_dir.mkdir(parents=True)

    def unexpected_roadmap_apply(*args, **kwargs):
        pytest.fail("roadmap reached apply while the target was locked")

    monkeypatch.setattr(roadmap_cmd, "_cmd_roadmap_apply", unexpected_roadmap_apply)
    with repo_mutation_lock(target, command="detail"):
        assert main(["--plans-dir", str(plans_dir), "roadmap", "demo", "--apply"]) == 2
        assert "repository mutation lock already exists" in capsys.readouterr().err
        assert not mutation_lock_path(checkout).exists()


def test_roadmap_default_alias_respects_the_destination_checkout_lock(
    checkouts, monkeypatch, capsys,
):
    checkout, target = checkouts
    plans_dir = target / "docs" / "implementation-plans"
    plans_dir.mkdir(parents=True)
    default = checkout / "docs" / "implementation-plans"
    default.parent.mkdir()
    default.symlink_to(plans_dir, target_is_directory=True)
    observed = []

    def apply(args, *, repo_root, plans_dir):
        observed.append((repo_root, plans_dir))
        assert mutation_lock_path(target).is_file()
        return 0

    monkeypatch.setattr(roadmap_cmd, "_cmd_roadmap_apply", apply)
    argv = ["--repo-root", str(checkout), "roadmap", "demo", "--apply"]
    with repo_mutation_lock(target, command="detail"):
        assert main(argv) == 2
        assert "repository mutation lock already exists" in capsys.readouterr().err
        assert observed == []

    assert main(argv) == 0
    assert observed == [(checkout, plans_dir)]


@pytest.mark.parametrize("command", ["run", "roadmap"])
@pytest.mark.parametrize("pin_root", [False, True], ids=["cwd", "pinned"])
def test_mutating_commands_refuse_an_unidentified_external_plans_checkout(
    checkouts, monkeypatch, capsys, command, pin_root,
):
    checkout, target = checkouts
    (target / ".git").rmdir()
    plans_dir = target / "custom"
    plans_dir.mkdir()

    def unexpected_dispatch(*args, **kwargs):
        pytest.fail("the command reached plan lookup or apply for an unguarded destination")

    monkeypatch.setattr(run_cmd, "_load_run_prefs", unexpected_dispatch)
    monkeypatch.setattr(roadmap_cmd, "_cmd_roadmap_apply", unexpected_dispatch)
    action = ["run", "missing"] if command == "run" else ["roadmap", "demo", "--apply"]
    options = ["--repo-root", str(checkout)] if pin_root else []
    args = [*options, "--plans-dir", str(plans_dir), *action]
    assert main(args) == 2
    err = capsys.readouterr().err
    assert "cannot determine a mutation lock root" in err
    assert str(plans_dir) in err
    assert not (target / ".plan-tool").exists()
    assert not mutation_lock_path(checkout).exists()


@pytest.mark.parametrize("pin_root", [False, True], ids=["cwd", "pinned"])
def test_run_guards_a_known_non_git_checkout_for_a_custom_plans_directory(
    checkouts, monkeypatch, capsys, pin_root,
):
    checkout, target = checkouts
    (target / ".git").rmdir()
    plans_dir = target / "custom"
    plans_dir.mkdir()
    observed = []

    def load_prefs(root: Path) -> dict:
        assert mutation_lock_path(target).is_file()
        observed.append(root)
        return {}

    monkeypatch.setattr(run_cmd, "_load_run_prefs", load_prefs)
    if not pin_root:
        monkeypatch.chdir(target)
    options = ["--repo-root", str(target)] if pin_root else []
    args = [*options, "--plans-dir", str(plans_dir), "run", "missing"]
    assert main(args) == 2
    assert "no plan matching" in capsys.readouterr().err
    assert observed == [target]
    assert not mutation_lock_path(target).exists()
    assert not mutation_lock_path(checkout).exists()


def test_list_can_read_an_unidentified_external_plans_checkout(checkouts):
    checkout, target = checkouts
    (target / ".git").rmdir()
    plans_dir = target / "custom"
    plans_dir.mkdir()

    assert main(["--repo-root", str(checkout), "--plans-dir", str(plans_dir), "list"]) == 0
    assert not (target / ".plan-tool").exists()


WRITER_ARGS = {
    "detail": ["--step", "1", "--yes"],
    "split": ["--step", "1", "--into", "First half", "--into", "Second half"],
    "merge": ["--steps", "1", "--steps", "2", "--yes"],
    "completeness-audit": [],
}
STRUCTURAL_COMMANDS = ("split", "merge")
PREVIEW_COMMANDS = ("detail", *STRUCTURAL_COMMANDS)


def _writer_args(command, *options):
    return [command, "demo", *WRITER_ARGS[command], *options]


def _write_manifest(root, path):
    import os

    manifest = root / ".plan-tool" / "plans.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(dumps({"plans": [os.path.relpath(path, root)]}), encoding="utf-8")
    return manifest


@pytest.fixture
def writer_plan(registered_plan, monkeypatch):
    import plan_tool.locator
    from plan_tool.create import PLAN_BODY_SECTIONS

    outer = registered_plan.root.resolve()
    nested = outer / "nested"
    plans = nested / "docs" / "implementation-plans"
    plans.mkdir(parents=True)
    path = plans / "1-demo.md"

    body = "\n".join(f"## {name}\n\nDescribe the parser contract.\n" for name in PLAN_BODY_SECTIONS)
    path.write_text(
        registered_plan.plans[0].read_text().replace("# Body\n", body).replace(
            "    title: Only step\n",
            "    title: First step\n  - id: 2\n    title: Second step\n    depends_on: [1]\n",
        ),
        encoding="utf-8",
    )
    _write_manifest(outer, path)
    _write_manifest(nested, path)
    monkeypatch.setattr(plan_tool.locator, "record_known_root", lambda *_: None)
    monkeypatch.delenv("PLAN_TOOL_BACKEND", raising=False)
    return outer, nested, path


@pytest.fixture
def writer_backends(monkeypatch):
    from functools import partial

    from plan_tool import review

    detail_response = """# Step 1 — Update the plan

## Summary
Update the parser.

## Table of Contents
- [Why](#why)
- [Files (creates vs edits)](#files-creates-vs-edits)
- [Implementation](#implementation)
- [Tests](#tests)
- [Acceptance criteria](#acceptance-criteria)
- [Deferred](#deferred)

## Why
Keep parsed values consistent.

## Files (creates vs edits)
- **New files:** none
- **Existing files (edits only):** `parser.py`

## Implementation
Normalize the parsed value.

## Tests
- Assert that parsing returns a normalized value.

## Acceptance criteria
- Parsing returns a normalized value.

## Deferred
- None.

<!-- plan-tool-detail-deferrals
{"deferrals":[]}
-->
"""

    def detail_invoker(prompt):
        if "You are reviewing" in prompt and "## Findings" in prompt:
            return "## Findings\n\nNo findings."
        return detail_response

    for name in ("generate_detail", "split_step", "merge_steps"):
        handler = getattr(authoring, name)
        stubs = {"invoker": detail_invoker}
        if name != "generate_detail":
            # The command passes its own intent invoker, so override the call.
            def handler(*args, _real=handler, **kwargs):
                return _real(*args, **{**kwargs, "intent_invoker": lambda _p: "[]"})
        monkeypatch.setattr(authoring, name, partial(handler, **stubs))
    monkeypatch.setattr(review, "audit_plan_until_stable", lambda *a, **kw: [])


def _files_under(root):
    return {
        p.relative_to(root): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file() and p.name != "mutation.lock" and ".git" not in p.parts
    }


def _observe_log_start(monkeypatch, observe):
    from plan_tool.run_log import RunLogWriter, read_in_flight

    start = RunLogWriter.start

    def checked_start(**kwargs):
        observe(kwargs)
        logger = start(**kwargs)
        assert read_in_flight(logger.in_flight_path)["run_id"] == logger.run_id
        return logger

    monkeypatch.setattr(RunLogWriter, "start", checked_start)


@pytest.mark.parametrize("command", WRITER_ARGS)
@pytest.mark.parametrize("holder_view", ["outer", "nested"])
def test_existing_plan_writers_contend_across_discovery_roots(
    writer_plan, writer_backends, monkeypatch, capsys, command, holder_view,
):
    from plan_tool import review

    outer, nested, path = writer_plan
    original = path.read_bytes()
    holder, contender = (outer, nested) if holder_view == "outer" else (nested, outer)
    marker = mutation_lock_path(outer)
    blocked_and_retried = []
    module, handler_name = {
        "detail": (authoring, "generate_detail"),
        "split": (authoring, "split_step"),
        "merge": (authoring, "merge_steps"),
        "completeness-audit": (review, "audit_plan_until_stable"),
    }[command]
    handler = getattr(module, handler_name)
    attempt = _writer_args(command)

    def check_contention(*args, **kwargs):
        assert marker.is_file()
        if not blocked_and_retried:
            blocked_and_retried.append(True)
            before = _files_under(outer)
            # Pin the other manifest while preserving the outer invocation's cwd.
            assert main(["--repo-root", str(contender), *attempt]) == 2
            assert "repository mutation lock already exists" in capsys.readouterr().err
            assert _files_under(outer) == before
        return handler(*args, **kwargs)

    monkeypatch.setattr(module, handler_name, check_contention)
    monkeypatch.chdir(holder)
    assert main(attempt) == 0
    assert blocked_and_retried == [True]
    assert not marker.exists()

    if command == "merge":
        # The second invocation needs both original merge members.
        path.write_bytes(original)
    before = _files_under(outer)
    monkeypatch.chdir(contender)
    retry = ["--force"] if command == "detail" else []
    assert main([*attempt, *retry]) == 0
    assert _files_under(outer) != before
    assert not marker.exists()


@pytest.mark.parametrize("command", STRUCTURAL_COMMANDS)
@pytest.mark.parametrize("options", [("--no-iterate",), ("--no-detail",)])
def test_split_and_merge_guard_one_shot_and_structural_only_writes(
    writer_plan, writer_backends, monkeypatch, command, options,
):
    from plan_tool import detail

    outer, nested, path = writer_plan
    marker = mutation_lock_path(outer)
    writes = []
    write_plan = detail.write_plan

    def checked_write(plan_path, *args, **kwargs):
        assert marker.is_file()
        writes.append(plan_path)
        return write_plan(plan_path, *args, **kwargs)

    def check_log(kwargs):
        assert kwargs["plan_path"] == path
        assert marker.is_file()

    _observe_log_start(monkeypatch, check_log)
    monkeypatch.setattr(detail, "write_plan", checked_write)
    monkeypatch.chdir(nested)
    assert main(_writer_args(command, *options)) == 0
    assert path in writes
    assert not marker.exists()


@pytest.mark.parametrize("command", PREVIEW_COMMANDS)
def test_contended_authoring_previews_preserve_active_snapshot(
    writer_plan, writer_backends, monkeypatch, capsys, command,
):
    from plan_tool.run_log import in_flight_path

    outer, nested, path = writer_plan
    monkeypatch.chdir(nested)
    snapshot = in_flight_path(nested, "demo")
    snapshot.parent.mkdir(parents=True)
    snapshot.write_bytes(b'{"run_id":"active-writer"}\n')
    detail_file = path.parent / "plan-details" / "demo" / "01-first.md"
    detail_file.parent.mkdir(parents=True)
    detail_file.write_text("Existing detail bytes", encoding="utf-8")
    original = path.read_bytes(), detail_file.read_bytes()

    def check_log(kwargs):
        assert kwargs["plan_path"] == path
        assert mutation_lock_path(outer).is_file()

    _observe_log_start(monkeypatch, check_log)
    argv = _writer_args(command, "--dry-run")
    with repo_mutation_lock(outer, command="active"):
        before = _files_under(outer)
        assert main(argv) == 2
        assert "repository mutation lock already exists" in capsys.readouterr().err
        assert _files_under(outer) == before
    assert main(argv) == 0
    assert list(snapshot.parent.glob("*.jsonl"))
    assert not snapshot.exists()
    assert (path.read_bytes(), detail_file.read_bytes()) == original


@pytest.mark.parametrize("command", STRUCTURAL_COMMANDS)
def test_split_and_merge_ignore_a_separate_busy_discovery_marker(
    writer_plan, writer_backends, monkeypatch, command,
):
    from plan_tool import review
    from plan_tool.review_persistence import plan_reports_dir

    outer, nested, path = writer_plan
    monkeypatch.chdir(nested)
    audits = []

    def audit(plan, selected, *, repo_root, **kwargs):
        audits.append((selected, repo_root))
        assert mutation_lock_path(outer).is_file()
        return []

    monkeypatch.setattr(review, "audit_plan_until_stable", audit)
    with repo_mutation_lock(nested, command="other") as discovery_lock:
        original_marker = discovery_lock.path.read_bytes()
        assert main(_writer_args(command, "--no-iterate")) == 0
        assert discovery_lock.path.read_bytes() == original_marker
        assert not mutation_lock_path(outer).exists()
    assert audits == [(path, nested)]
    assert list(plan_reports_dir(path).glob("*.json"))


@pytest.mark.parametrize("command", PREVIEW_COMMANDS)
def test_completeness_tail_uses_parent_selection_after_discovery_changes(
    writer_plan, writer_backends, monkeypatch, command,
):
    from plan_tool import review
    from plan_tool.cli import app
    from plan_tool.locator import build_plan_tool_context, resolve_plan_for_context
    from plan_tool.review_persistence import plan_reports_dir

    outer, nested, path = writer_plan
    alternate = nested / "alternate" / path.name
    alternate.parent.mkdir()
    alternate.write_bytes(path.read_bytes())
    original = path.read_bytes()
    monkeypatch.chdir(nested)
    real_completeness = app.cmd_completeness
    parent_context = authoring._load_context
    contexts = []

    def capture_context(*args, **kwargs):
        ctx = parent_context(*args, **kwargs)
        contexts.append(ctx)
        return ctx

    def change_discovery(args):
        _write_manifest(nested, alternate)
        assert resolve_plan_for_context(build_plan_tool_context(), "demo") == alternate
        return real_completeness(args)

    def unexpected_discovery(*args):
        pytest.fail("the tail repeated plan discovery or selection")

    audits = []

    def audit(plan, selected, *, repo_root, **kwargs):
        assert selected == path
        assert repo_root == contexts[0].repo_root == nested
        assert path.read_bytes() != original
        assert [step.title for step in plan.steps] == [
            step.title for step in completeness_cmd.parse_plan(path).steps
        ]
        assert mutation_lock_path(outer).is_file()
        assert mutation_lock_path(nested).exists() == (command == "detail")
        audits.append(selected)
        return []

    persist_report = completeness_cmd._persist_and_present_report

    def check_context(plan, selected, args, ctx, **kwargs):
        assert ctx is contexts[0]
        return persist_report(plan, selected, args, ctx, **kwargs)

    monkeypatch.setattr(completeness_cmd, "_persist_and_present_report", check_context)
    monkeypatch.setattr(authoring, "_load_context", capture_context)
    monkeypatch.setattr(app, "cmd_completeness", change_discovery)
    monkeypatch.setattr(completeness_cmd, "_load_context", unexpected_discovery)
    monkeypatch.setattr(completeness_cmd, "resolve_plan_for_context", unexpected_discovery)
    monkeypatch.setattr(review, "audit_plan_until_stable", audit)
    assert main(_writer_args(command, "--no-iterate")) == 0
    assert audits == [path]
    assert len(contexts) == 1
    assert list(plan_reports_dir(path).glob("*.json"))
    assert _files_under(alternate.parent) == {Path(alternate.name): original}
    assert not mutation_lock_path(outer).exists()
    assert not mutation_lock_path(nested).exists()


@pytest.mark.parametrize("command", STRUCTURAL_COMMANDS)
def test_standalone_non_git_structural_commands_complete_their_audits(
    writer_plan, writer_backends, tmp_path, monkeypatch, command,
):
    from plan_tool import review
    from plan_tool.review_persistence import plan_reports_dir
    from plan_tool.run_log import in_flight_path

    outer, _, source = writer_plan
    (outer / ".git").rmdir()
    standalone = tmp_path / "standalone"
    plans_dir = standalone / "docs" / "implementation-plans"
    plans_dir.mkdir(parents=True)
    path = plans_dir / source.name
    original = source.read_bytes()
    path.write_bytes(original)
    monkeypatch.chdir(standalone)
    audits = []

    def audit(plan, selected, *, repo_root, **kwargs):
        audits.append((selected, repo_root))
        assert path.read_bytes() != original
        # Outside Git the project root's marker covers the whole run, audit
        # tail included, so a stop request has one owner there too.
        assert mutation_lock_path(standalone).is_file()
        return []

    monkeypatch.setattr(review, "audit_plan_until_stable", audit)
    assert main(["--plans-dir", str(plans_dir), *_writer_args(command)]) == 0
    assert audits == [(path, standalone)]
    snapshot = in_flight_path(standalone, "demo")
    assert list(snapshot.parent.glob("*.jsonl"))
    assert not snapshot.exists()
    assert list(plan_reports_dir(path).glob("*.json"))
    assert not mutation_lock_path(standalone).exists()


@pytest.mark.parametrize("command", WRITER_ARGS)
def test_existing_plan_writers_use_independent_linked_worktree_markers(
    writer_plan, writer_backends, monkeypatch, command,
):
    from subprocess import run

    outer, _, path = writer_plan
    (outer / ".git").rmdir()
    run(["git", "init", "-q", str(outer)], check=True)
    run(["git", "-C", str(outer), "add", "."], check=True)
    run(
        ["git", "-C", str(outer), "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "commit", "-qm", "Initial plan"],
        check=True,
    )
    first, second = (outer / "linked" / name for name in ("first", "second"))
    first.parent.mkdir()
    for worktree in (first, second):
        run(
            ["git", "-C", str(outer), "worktree", "add", "-q", "--detach", str(worktree)],
            check=True,
        )

    def check_log(kwargs):
        assert kwargs["plan_path"] == second / path.relative_to(outer)
        assert mutation_lock_path(first).is_file()
        assert mutation_lock_path(second).is_file()
        assert not mutation_lock_path(outer).exists()

    _observe_log_start(monkeypatch, check_log)
    if command == "completeness-audit":
        from plan_tool import review

        def audit(plan, selected, **kwargs):
            check_log({"plan_path": selected})
            return []

        monkeypatch.setattr(review, "audit_plan_until_stable", audit)
    monkeypatch.chdir(second)
    before = _files_under(second)
    with repo_mutation_lock(first, command="other"):
        assert main(_writer_args(command, "--no-iterate")) == 0
        assert _files_under(second) != before
        assert not mutation_lock_path(second).exists()


@pytest.mark.parametrize("steps", [("--step", "1"), ("--all",)])
@pytest.mark.parametrize("reuse", [False, True])
def test_detail_reconciliation_locks_before_fresh_or_reused_writes(
    writer_plan, monkeypatch, capsys, steps, reuse,
):
    from datetime import datetime, timezone
    from types import SimpleNamespace

    from plan_tool.review_persistence import plan_reports_dir

    outer, nested, path = writer_plan
    monkeypatch.chdir(nested)
    marker = mutation_lock_path(outer)
    logs = []
    fresh = []
    applied = []

    def check_log(kwargs):
        assert marker.is_file()
        logs.append(kwargs["step_filter"])

    def audit(plan_path, *, step_id, **kwargs):
        assert marker.is_file()
        assert plan_path == path
        fresh.append(step_id)
        return SimpleNamespace(
            exit_code=0, step_id=step_id,
            stdout="## Findings\n\n- [WARN] Clarify the parser contract.\n",
        )

    def build_action(**kwargs):
        assert marker.is_file()

        def apply(rec):
            assert marker.is_file()
            applied.append(rec.step_id)
            return "Verified the proposed edit."

        return apply

    save_review = reconcile.save_review

    def checked_save(*, step_id, **kwargs):
        assert marker.is_file()
        return save_review(
            step_id=step_id, now=datetime(2026, 1, 1, second=step_id, tzinfo=timezone.utc),
            **kwargs,
        )

    _observe_log_start(monkeypatch, check_log)
    monkeypatch.setattr(reconcile, "save_review", checked_save)
    monkeypatch.setattr(reconcile, "run_step", audit)
    monkeypatch.setattr(reconcile, "_build_review_action_fn", build_action)
    argv = ["detail", "demo", "--reconcile", *steps]
    expected = [1, 2] if steps == ("--all",) else [1]
    if reuse:
        assert main([*argv, "--no-reuse"]) == 0
        assert fresh == expected
        fresh.clear()
        logs.clear()
        applied.clear()

    attempt = [*argv, "--yes", "--reuse" if reuse else "--no-reuse"]
    reports = plan_reports_dir(path)
    saved_before = {p.name: p.read_bytes() for p in reports.glob("*.json")}
    with repo_mutation_lock(outer, command="other"):
        before = _files_under(outer)
        assert main(attempt) == 2
        assert "repository mutation lock already exists" in capsys.readouterr().err
        assert _files_under(outer) == before
        assert logs == fresh == applied == []

    assert main(attempt) == 0
    assert logs == expected
    assert applied == expected
    assert fresh == ([] if reuse else expected)
    saved_after = {p.name: p.read_bytes() for p in reports.glob("*.json")}
    if reuse:
        assert saved_after.keys() == saved_before.keys()
    else:
        assert len(saved_after) == len(expected)
    assert not marker.exists()


@pytest.mark.parametrize("command", ["detail", "completeness-audit"])
@pytest.mark.parametrize("same_marker", [False, True])
def test_existing_plan_writer_keeps_discovery_and_checkout_markers_through_finalize(
    writer_plan, writer_backends, monkeypatch, capsys, command, same_marker,
):
    from plan_tool import review
    from plan_tool.cli.gitcommit import CommitOutcome
    from plan_tool.run_log import RunLogWriter

    outer, nested, path = writer_plan
    if same_marker:
        # Separate roots with equivalent marker paths, like aliases of one gitdir.
        (nested / ".git").write_text(f"gitdir: {outer / '.git'}\n", encoding="utf-8")
        checkout_plan = outer / "plans" / path.name
        path.replace(checkout_plan)
        _write_manifest(nested, checkout_plan)
    markers = {mutation_lock_path(root).resolve() for root in (outer, nested)}
    monkeypatch.chdir(nested)
    events = []

    def check(event):
        assert all(marker.is_file() for marker in markers)
        events.append(event)

    _observe_log_start(monkeypatch, lambda _: check("log start"))
    run_end = RunLogWriter.run_end

    def checked_run_end(self, **kwargs):
        check("log end")
        return run_end(self, **kwargs)

    def audit(*args, budget_report, **kwargs):
        check("audit")
        budget_report.update(
            budget_limited=False, passes_used=1, cap=1, confirmation_kind="confirmed-dry",
            conforming_pass_count=1, failed_or_malformed_pass_count=0,
        )
        return []

    persist_report = completeness_cmd._persist_and_present_report

    def checked_persist(*args, **kwargs):
        check("report")
        return persist_report(*args, **kwargs)

    def commit(*args):
        check("commit")
        return CommitOutcome(0, "", False)

    monkeypatch.setattr(RunLogWriter, "run_end", checked_run_end)
    monkeypatch.setattr(review, "audit_plan_until_stable", audit)
    monkeypatch.setattr(completeness_cmd, "_persist_and_present_report", checked_persist)
    monkeypatch.setattr(completeness_cmd, "commit_all", commit)
    monkeypatch.setattr(completeness_cmd, "working_tree_dirty", lambda _: False)
    monkeypatch.setattr(authoring, "_commit_all", commit)
    monkeypatch.setattr(authoring, "_working_tree_dirty", lambda _: False)

    argv = _writer_args(
        command, "--commit", *(["--iterate"] if command == "completeness-audit" else [])
    )
    with repo_mutation_lock(outer, command="other"):
        before = _files_under(outer)
        assert main(argv) == 2
        assert "repository mutation lock already exists" in capsys.readouterr().err
        assert _files_under(outer) == before
        assert events == []
        if not same_marker:
            assert not mutation_lock_path(nested).exists()
    assert main(argv) == 0
    assert {"log start", "audit", "report", "commit", "log end"} <= set(events)
    assert all(not marker.exists() for marker in markers)


@pytest.fixture
def fresh_create(monkeypatch):
    from plan_tool import create
    from plan_tool.branch_binding import set_binding
    from plan_tool.locator import _controlling_git_repo
    from plan_tool.run_log import RunLogWriter

    results = []
    run_end = RunLogWriter.run_end

    def end(self, **kwargs):
        results.append(kwargs["result"])
        return run_end(self, **kwargs)

    def gate(args, *, repo_root, slug, registered_slugs):
        if _controlling_git_repo(repo_root) is not None:
            set_binding(repo_root, slug, "plan/demo-2")
            args._branch_collision_rollback = (None, slug, "plan/demo-2")

    def stubbed_create(slug, **kwargs):
        return create.create_plan(
            slug, **kwargs,
            claude_invoker=lambda _prompt: dumps([
                {"description": "Build it", "intent": "Deliver behavior"}
            ]),
            allow_placeholder_body=True,
            offer_intents=False,
        )

    monkeypatch.setattr(RunLogWriter, "run_end", end)
    monkeypatch.setattr(authoring, "_create_branch_collision_gate", gate)
    monkeypatch.setattr(authoring, "create_plan", stubbed_create)

    def invoke(project, output, *, iterate=False):
        return main([
            "--repo-root", str(project), "create", "demo", "--from", "Build a thing",
            "--output-dir", str(output), "-y", "--no-distill", "--no-synthesize-body",
            "--no-fetch-docs", "--iterate" if iterate else "--no-iterate",
        ])

    return invoke, results


def _init_create_checkout(root):
    from subprocess import run

    run(["git", "init", "-q", str(root)], check=True)


def _add_create_worktree(root, linked):
    from subprocess import run

    run([
        "git", "-C", str(root), "-c", "user.name=Test", "-c",
        "user.email=test@example.com", "commit", "--allow-empty", "-qm", "Initial",
    ], check=True)
    run(["git", "-C", str(root), "worktree", "add", "-q", "--detach", str(linked)], check=True)


@pytest.mark.parametrize("manifest_only", [True, False])
def test_fresh_create_contends_across_discovery_roots_and_holds_marker_until_exit(
    tmp_path, monkeypatch, capsys, fresh_create, manifest_only,
):
    from plan_tool import create
    from plan_tool.branch_binding import get_binding
    from plan_tool.run_log import RunLogWriter

    invoke, results = fresh_create
    checkout = tmp_path.resolve()
    _init_create_checkout(checkout)
    project = checkout / "project" if manifest_only else checkout
    project.mkdir(exist_ok=True)
    if manifest_only:
        _write_manifest(project, project / "unrelated.md").write_text(dumps({"plans": []}))
    output = project / "new" / "plans"
    marker = mutation_lock_path(checkout)
    events = []
    ended = []
    run_end_busy = RunLogWriter.run_end

    def record_run_end(self, **kwargs):
        ended.append((kwargs.get("rc"), kwargs.get("outcome")))
        return run_end_busy(self, **kwargs)

    monkeypatch.setattr(RunLogWriter, "run_end", record_run_end)

    with repo_mutation_lock(checkout, command="detail"):
        assert invoke(project, output, iterate=True) == 2
        if manifest_only:
            # The late publication refusal logs the same rc as it exits with.
            assert ended[-1] == (2, "refused")
        assert "repository mutation lock already exists" in capsys.readouterr().err
        assert not output.exists()
        assert get_binding(project, "demo") is None
        if manifest_only:
            assert results[-1]["plan_path"] is None

    def observe(event, operation):
        def check(*args, **kwargs):
            assert marker.is_file()
            events.append(event)
            return operation(*args, **kwargs)
        return check

    def iteration(request):
        assert request.budget.enabled
        assert request.plan_path.is_file()

    monkeypatch.setattr(create, "write_new_plan", observe("write", create.write_new_plan))
    monkeypatch.setattr(create, "append_to_manifest", observe("register", create.append_to_manifest))
    monkeypatch.setattr(create, "_converge_create_plan", observe("iteration", iteration))
    monkeypatch.setattr(RunLogWriter, "run_end", observe("exit", RunLogWriter.run_end))
    assert invoke(project, output, iterate=True) == 0
    assert events == ["write", "register", "iteration", "exit"]
    assert (output / "2-demo.md").is_file()
    assert not marker.exists()


@pytest.mark.parametrize("kind", ["nested", "linked", "under-non-git"])
def test_fresh_create_refuses_other_owning_checkouts(tmp_path, capsys, fresh_create, kind):
    invoke, _ = fresh_create
    project = tmp_path.resolve()
    owner = project / "other"
    if kind != "under-non-git":
        _init_create_checkout(project)
    if kind == "linked":
        _add_create_worktree(project, owner)
    else:
        _init_create_checkout(owner)

    assert invoke(project, owner / "plans") == 1
    assert f"belongs to checkout {owner}; run create from there" in capsys.readouterr().err
    assert not (owner / "plans").exists()
    assert not (project / ".plan-tool" / "plans.json").exists()


@pytest.mark.parametrize("early_reuse", [True, False])
@pytest.mark.parametrize("unreadable", [True, False])
def test_fresh_create_verifies_the_actual_held_git_marker(
    tmp_path, monkeypatch, capsys, fresh_create, early_reuse, unreadable,
):
    from plan_tool import repo_lock
    from plan_tool.cli import app

    invoke, _ = fresh_create
    root = tmp_path.resolve()
    _init_create_checkout(root)
    checkout = root / "linked"
    _add_create_worktree(root, checkout)
    project = checkout if early_reuse else checkout / "project"
    project.mkdir(exist_ok=True)
    git_marker = mutation_lock_path(checkout)
    fallback = checkout / ".plan-tool" / "mutation.lock"
    if unreadable:
        read_text = Path.read_text

        def deny_git_pointer(path, *args, **kwargs):
            if path == checkout / ".git":
                raise PermissionError("unreadable git metadata")
            return read_text(path, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", deny_git_pointer)
    else:
        monkeypatch.setattr(
            repo_lock, "mutation_lock_path",
            lambda path: fallback if path == checkout else mutation_lock_path(path),
        )
        monkeypatch.setattr(
            app, "mutation_lock_path",
            lambda path: git_marker if path == checkout else mutation_lock_path(path),
        )

    assert invoke(project, project / "plans") == 1
    assert f"requires the Git worktree mutation marker for {checkout}" in capsys.readouterr().err
    assert not (project / "plans").exists()
    assert not (project / ".plan-tool" / "plans.json").exists()
    assert not fallback.exists()
    assert not git_marker.exists()


@pytest.mark.parametrize("kind", ["outside", "linked", "non-git"])
def test_fresh_create_preserves_output_validation_and_supported_destinations(
    tmp_path, capsys, fresh_create, kind,
):
    invoke, _ = fresh_create
    checkout = tmp_path.resolve()
    project = checkout / "project"
    if kind == "linked":
        _init_create_checkout(checkout)
        _add_create_worktree(checkout, project)
    else:
        project.mkdir()
    output = checkout / "plans" if kind == "outside" else project / "missing" / "plans"
    rc = invoke(project, output)
    if kind == "outside":
        assert rc == 1
        assert f"output dir {output} is not inside repo root {project}" in capsys.readouterr().err
        assert not output.exists()
    else:
        assert rc == 0
        assert (output / "2-demo.md").is_file()


@pytest.mark.parametrize("failure", ["scan", "path", "marker"])
def test_fresh_create_recovers_from_pre_claim_io_errors(
    tmp_path, monkeypatch, capsys, fresh_create, failure,
):
    from plan_tool import create, repo_lock
    from plan_tool.branch_binding import get_binding

    invoke, results = fresh_create
    checkout = tmp_path.resolve()
    _init_create_checkout(checkout)
    project = checkout / "project"
    project.mkdir()
    output = project / "plans"
    marker = mutation_lock_path(checkout)
    acquire = repo_lock.acquire_repo_mutation_lock
    collisions = create.find_collisions
    parent_snapshot = create._publication_parent

    def fail_acquire(root, **kwargs):
        if root == checkout:
            raise OSError("marker I/O failed")
        return acquire(root, **kwargs)

    def fail_scan(*args, **kwargs):
        if marker.exists():
            raise PermissionError("scan permission denied")
        return collisions(*args, **kwargs)

    def fail_path(parent):
        if marker.exists():
            raise PermissionError("path permission denied")
        return parent_snapshot(parent)

    target, name, replacement, diagnostic = {
        "scan": (create, "find_collisions", fail_scan, "scan permission denied"),
        "path": (create, "_publication_parent", fail_path, "path permission denied"),
        "marker": (repo_lock, "acquire_repo_mutation_lock", fail_acquire, "marker I/O failed"),
    }[failure]
    monkeypatch.setattr(target, name, replacement)

    assert invoke(project, output) == 1
    assert diagnostic in capsys.readouterr().err
    assert get_binding(project, "demo") is None
    assert results[-1]["plan_path"] is None
    assert not output.exists()
    assert not (project / ".plan-tool" / "plans.json").exists()
    assert not marker.exists()


@pytest.mark.parametrize("failure", ["lost-claim", "serialization", "detail-format"])
def test_fresh_create_recovers_according_to_exclusive_claim_ownership(
    tmp_path, monkeypatch, capsys, fresh_create, failure,
):
    from plan_tool import create
    from plan_tool.branch_binding import get_binding
    from plan_tool.detail_artifacts import DetailFormatError

    invoke, results = fresh_create
    project = tmp_path.resolve()
    _init_create_checkout(project)
    output = project / "plans"
    destination = output / "2-demo.md"
    write = create.write_new_plan

    def race(*args, **kwargs):
        output.mkdir()
        destination.write_text("competitor")
        return write(*args, **kwargs)

    def fail_serialization(*args, **kwargs):
        raise OSError("serialization failed")

    def fail_iteration(request):
        assert mutation_lock_path(project).is_file()
        raise DetailFormatError("detail declares an unsupported version")

    name, replacement, diagnostic, rc = {
        "lost-claim": ("write_new_plan", race, "File exists", 1),
        "serialization": ("write_plan", fail_serialization, "serialization failed", 1),
        "detail-format": ("_converge_create_plan", fail_iteration,
                          "detail declares an unsupported version", 1),
    }[failure]
    monkeypatch.setattr(create, name, replacement)

    assert invoke(project, output, iterate=True) == rc
    err = capsys.readouterr().err
    assert diagnostic in err
    # The operator is told the kept plan and binding were not rolled back.
    assert ("create retained" in err) == (failure == "detail-format")
    result = results[-1]
    if failure == "lost-claim":
        assert result["plan_path"] is None
        assert get_binding(project, "demo") is None
        assert destination.read_text() == "competitor"
    else:
        assert result["plan_path"] == "plans/2-demo.md"
        assert result["manifest_updated"] == (failure == "detail-format")
        assert get_binding(project, "demo") == "plan/demo-2"
        assert destination.is_file()
    assert not mutation_lock_path(project).exists()
