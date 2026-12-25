"""Characterization tests for the read-only audit verbs' argument gates.

``review`` / ``review-all`` / ``review-walk`` / ``verify`` are all marked
``directly covered`` in ``COVERAGE_BASELINE.md``, and ``_review_walk_
environment_allows`` is pinned as a full truth table in
``tests/test_review.py``. Per the cli-package-split plan's no-duplication
rule those keep their inventory pointers rather than getting copied here:

  - ``_review_walk_environment_allows`` truth table (each opt-out, ``-y``,
    TTY)                          → ``tests/test_review.py``
    ``test_review_walk_environment_allows_predicate``
  - ``review`` reuse / save / walk-gate paths
                                  → ``tests/test_review.py``
  - ``review-all`` ``--fail-on-findings`` / ``--mode reconcile`` end-to-end,
    ``verify`` rollup + ``--deep`` + ``nothing to verify``
                                  → ``tests/test_launcher.py``
  - ``review-walk`` no-saved-review (rc 2) and unknown ``--id`` (rc 2)
                                  → ``tests/test_review_walk.py``

What's pinned *here* is the small set of gates those suites don't cover
without patching a ``plan_tool.cli`` module global — the ones reachable
split-proof because they decide before any claude call. ``review-all``'s
audit-only mode exclusion is a parser contract (``build_parser``); the
no-done-steps and ``--mode reconcile`` routing notice are driven through
``main(argv)`` on the package's temp-repo fixtures (see ``conftest.py``).

``TestReconcilePlanCmdRunLogReceipts`` pins redacted ``model_failure_receipt``
rows on the real ``reconcile-plan`` CLI path (stub ``shell_review_invoker``,
JSONL under ``.plan-tool/runs/<slug>/``).
``TestReconcilePlanRefreshCmdRunLogReceipts`` does the same for logged
``--refresh`` ``detail-reconcile`` (stub ``launcher.run_step`` invoker).
``TestReconcilePlanWalkCmdRunLogReceipts`` pins the same receipt shape on
logged standalone ``reconcile-plan-walk`` follow-on ``detail-reconcile``.
``TestVerifyAllCmdRunLogReceipts``
does the same for logged ``verify-all`` ``--mode`` / ``--rollup`` and
``--rollup --deep`` bullet calls (injected invoker on the
``run_all_done_steps`` / ``verify_plan`` seam). For run-log
read helpers and ordering patterns see ``tests/test_launcher.py`` and
``tests/cli/test_annotate_cmd.py``.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import pytest

import plan_tool.review as review
from plan_tool.cli import build_parser, main
from plan_tool.review import review_plan_full as _REAL_REVIEW_PLAN_FULL
from plan_tool.run_log import RunLogWriter, read_run_events
from plan_tool.review import Recommendation
from plan_tool.review_persistence import plan_reports_dir, save_review


def _direct_walk_recommendation(rec_id: str) -> Recommendation:
    return Recommendation(
        id=rec_id,
        source="reconcile",
        severity="high",
        step_id=1,
        title=f"Finding {rec_id}",
        body="body",
        suggested_action=None,
    )


def _save_direct_walk_sidecar(
    repo,
    *,
    timestamp: datetime,
    rec_id: str,
    kind: str = "review",
    is_pre_apply_checkpoint: bool = False,
) -> Path:
    save_kwargs = dict(
        plan_slug="demo",
        plan_path=str(repo.plans[0].relative_to(repo.root)),
        repo_root=repo.root,
        report_md="# Saved review",
        recommendations=[_direct_walk_recommendation(rec_id)],
        now=timestamp,
        kind=kind,
        is_pre_apply_checkpoint=is_pre_apply_checkpoint,
    )
    if kind == "completeness" and not is_pre_apply_checkpoint:
        from plan_tool.review_persistence import AuditInputSnapshot

        snapshot = AuditInputSnapshot.capture(repo.plans[0], repo.root)
        save_kwargs["qualified_result"] = {
            "headline": "awaiting-human-action",
            "stage": "detail",
            "coverage": "confirmed",
            "revision_status": "current",
            "audit_revision": snapshot.revision,
        }
    elif kind == "completeness":
        save_kwargs["qualified_result"] = None
    return save_review(**save_kwargs)


def _mark_sidecar_role_unknown(path: Path) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["version"] = 3
    payload.pop("is_pre_apply_checkpoint", None)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_fresh_reconcile_unmatched_fence_opens_no_run_log(registered_plan) -> None:
    plan_path = registered_plan.plans[0]
    plan_path.write_text(
        plan_path.read_text(encoding="utf-8") + "\n```\n",
        encoding="utf-8",
    )

    assert main(registered_plan.argv("reconcile-plan", "demo", "--no-walk")) == 2
    assert not (registered_plan.root / ".plan-tool" / "runs").exists()
    assert not plan_reports_dir(plan_path).exists()


class TestRenderSavedReviewFindings:
    """``_render_saved_review_findings`` is the restricted remote flow's
    preview of every saved finding before that walk begins -- previously
    untested. ``restated_property`` must reach it for the same reason it
    must reach the interactive walk's ``_format_recommendation``."""

    def _saved(self, rec: Recommendation):
        from plan_tool.review_persistence import SavedReview

        return SavedReview(
            plan_slug="x", plan_path="plans/x.md",
            created_at="2026-01-01T00:00:00Z", report_md="report",
            recommendations=[rec],
        )

    def test_restatement_prints_labelled_as_evidence(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        from plan_tool.cli.review_cmd import _render_saved_review_findings

        rec = Recommendation(
            id="bare-gap", source="plan-correctness", severity="high",
            step_id=None, title="title", body="body",
            restated_property="the safety net has no route for this case",
        )
        _render_saved_review_findings(self._saved(rec))
        out = capsys.readouterr().out
        assert "the safety net has no route for this case" in out
        assert "evidence" in out.lower()

    def test_no_restatement_line_when_absent(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        from plan_tool.cli.review_cmd import _render_saved_review_findings

        rec = Recommendation(
            id="no-restated", source="plan-correctness", severity="high",
            step_id=None, title="title", body="body",
        )
        _render_saved_review_findings(self._saved(rec))
        assert "restatement" not in capsys.readouterr().out.lower()

    def test_no_restatement_line_when_whitespace_only(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        from plan_tool.cli.review_cmd import _render_saved_review_findings

        rec = Recommendation(
            id="whitespace-restated", source="plan-correctness", severity="high",
            step_id=None, title="title", body="body", restated_property="  ",
        )
        _render_saved_review_findings(self._saved(rec))
        assert "restatement" not in capsys.readouterr().out.lower()


class TestDirectWalkSavedReviewSelection:
    def test_default_selection_skips_unreadable_and_nonfinal_candidates(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        final_path = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            rec_id="final",
        )
        _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 2, 1, tzinfo=timezone.utc),
            rec_id="checkpoint",
            kind="completeness",
            is_pre_apply_checkpoint=True,
        )
        unknown_path = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 3, 1, tzinfo=timezone.utc),
            rec_id="unknown",
        )
        _mark_sidecar_role_unknown(unknown_path)
        reports_dir = plan_reports_dir(registered_plan.plans[0])
        (reports_dir / "20260401-000000.json").write_text(
            "not valid json", encoding="utf-8"
        )

        captured = {}
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.walk_recommendations",
            lambda saved, **kwargs: captured.setdefault("path", saved.path),
        )

        assert main(registered_plan.argv("reconcile-plan-walk", "demo")) == 0
        assert captured["path"] == final_path

    def test_default_selection_reports_no_eligible_candidate_without_mutation(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        checkpoint = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            rec_id="checkpoint",
            kind="completeness",
            is_pre_apply_checkpoint=True,
        )
        original_checkpoint = checkpoint.read_text(encoding="utf-8")
        unknown_path = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 2, 1, tzinfo=timezone.utc),
            rec_id="unknown",
        )
        _mark_sidecar_role_unknown(unknown_path)
        reports_dir = plan_reports_dir(registered_plan.plans[0])
        (reports_dir / "20260301-000000.json").write_text(
            "not valid json", encoding="utf-8"
        )

        registered_plan.add_plan("2-foreign")
        registered_plan.write_manifest()
        foreign_path = save_review(
            plan_slug="foreign",
            plan_path="plans/2-foreign.md",
            repo_root=registered_plan.root,
            report_md="# Foreign review",
            recommendations=[_direct_walk_recommendation("foreign")],
            now=datetime(2026, 4, 1, tzinfo=timezone.utc),
        )
        (reports_dir / "20260501-000000.json").symlink_to(foreign_path)

        def fail_before_walk(*args, **kwargs):
            raise AssertionError("ineligible saves must not reach walk setup")

        monkeypatch.setattr(
            "plan_tool.cli.review_cmd._build_review_action_fn", fail_before_walk
        )
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.walk_recommendations", fail_before_walk
        )

        assert main(registered_plan.argv("reconcile-plan-walk", "demo")) == 2
        assert "no eligible saved review" in capsys.readouterr().err.lower()
        assert checkpoint.read_text(encoding="utf-8") == original_checkpoint

    def test_symlinked_reports_root_rejects_foreign_candidates(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Containment must not trust a reports root redirected to another plan."""
        reports_dir = plan_reports_dir(registered_plan.plans[0])
        registered_plan.add_plan("2-foreign")
        registered_plan.write_manifest()
        foreign_path = save_review(
            plan_slug="foreign",
            plan_path="plans/2-foreign.md",
            repo_root=registered_plan.root,
            report_md="# Foreign review",
            recommendations=[_direct_walk_recommendation("foreign")],
            now=datetime(2026, 4, 1, tzinfo=timezone.utc),
        )
        reports_dir.parent.mkdir(parents=True)
        reports_dir.symlink_to(foreign_path.parent, target_is_directory=True)

        def fail_before_walk(*args, **kwargs):
            raise AssertionError("a redirected reports root must not start a walk")

        monkeypatch.setattr(
            "plan_tool.cli.review_cmd._build_review_action_fn", fail_before_walk
        )
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.walk_recommendations", fail_before_walk
        )

        assert main(registered_plan.argv("reconcile-plan-walk", "demo")) == 2
        assert "no eligible saved review" in capsys.readouterr().err.lower()
        assert (
            main(
                registered_plan.argv(
                    "reconcile-plan-walk", "demo", "--id", foreign_path.stem
                )
            )
            == 2
        )
        assert "outside this plan's reports directory" in capsys.readouterr().err.lower()

    def test_explicit_id_rejects_each_ineligible_state_without_fallback(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        fallback_final = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            rec_id="fallback",
        )
        original_fallback = fallback_final.read_text(encoding="utf-8")
        reports_dir = plan_reports_dir(registered_plan.plans[0])
        (reports_dir / "ambiguous.json").write_text("{}", encoding="utf-8")
        (reports_dir / "ambiguous.json.json").write_text("{}", encoding="utf-8")
        (reports_dir / "malformed.json").write_text("not valid json", encoding="utf-8")
        checkpoint = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 2, 1, tzinfo=timezone.utc),
            rec_id="checkpoint",
            kind="completeness",
            is_pre_apply_checkpoint=True,
        )
        unknown_path = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 3, 1, tzinfo=timezone.utc),
            rec_id="unknown",
        )
        _mark_sidecar_role_unknown(unknown_path)

        registered_plan.add_plan("2-foreign")
        registered_plan.write_manifest()
        foreign_path = save_review(
            plan_slug="foreign",
            plan_path="plans/2-foreign.md",
            repo_root=registered_plan.root,
            report_md="# Foreign review",
            recommendations=[_direct_walk_recommendation("foreign")],
            now=datetime(2026, 4, 1, tzinfo=timezone.utc),
        )
        foreign_link = reports_dir / "foreign-link.json"
        foreign_link.symlink_to(foreign_path)

        def fail_before_walk(*args, **kwargs):
            raise AssertionError("an ineligible pin must not fall back to a final save")

        monkeypatch.setattr(
            "plan_tool.cli.review_cmd._build_review_action_fn", fail_before_walk
        )
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.walk_recommendations", fail_before_walk
        )

        expected_refusals = [
            ("missing", "no saved review matched"),
            ("ambiguous.json", "ambiguous --id"),
            ("malformed", "could not be read"),
            (checkpoint.stem, "pre-apply checkpoint"),
            (unknown_path.stem, "unknown checkpoint role"),
            (foreign_link.stem, "outside this plan's reports directory"),
            ("..", "invalid --id"),
            (
                f"../plan-details/foreign/reports/{foreign_path.stem}",
                "invalid --id",
            ),
        ]
        for review_id, refusal in expected_refusals:
            assert (
                main(
                    registered_plan.argv(
                        "reconcile-plan-walk", "demo", "--id", review_id
                    )
                )
                == 2
            )
            assert refusal in capsys.readouterr().err.lower()
        assert fallback_final.read_text(encoding="utf-8") == original_fallback

    def test_final_non_review_kind_is_eligible_for_direct_walk(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        final_path = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            rec_id="detail-final",
            kind="detail-reconcile",
        )
        captured = {}
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.walk_recommendations",
            lambda saved, **kwargs: captured.update(
                path=saved.path, kind=saved.kind
            ),
        )

        assert main(registered_plan.argv("reconcile-plan-walk", "demo")) == 0
        assert captured == {"path": final_path, "kind": "detail-reconcile"}


@pytest.mark.parametrize("answer", ["a", "aa"])
def test_a_reconcile_code_finding_the_walk_cannot_apply_is_never_marked_applied(
    registered_plan, monkeypatch: pytest.MonkeyPatch, capsys, answer
) -> None:
    """The walk edits nothing, so ``applied`` would hide a possibly open gap."""
    from plan_tool.review_persistence import load_review

    plan_path = registered_plan.plans[0]
    rec = Recommendation(
        id="code-1", severity="medium", step_id=1, title="missing guard",
        body="add the guard", source="run-reconcile",
        suggested_action="edit the module",
    )
    saved = save_review(
        plan_slug="demo",
        plan_path=str(plan_path.relative_to(registered_plan.root)),
        repo_root=registered_plan.root,
        report_md="# Saved review",
        recommendations=[rec, replace(rec, id="code-2", title="second gap")],
        kind="run-reconcile",
    )
    before = plan_path.read_text(encoding="utf-8")
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    # A second prompt is expected even after "aa": apply-all must stay off.
    _bind_walk_recommendations_input_fn(monkeypatch, [answer, "s"])

    assert main(registered_plan.argv("reconcile-plan-walk", "demo")) == 0

    assert plan_path.read_text(encoding="utf-8") == before
    assert "re-run `reconcile-code` to act on it" in capsys.readouterr().out
    annotations = load_review(saved).annotations
    assert (annotations["code-1"].status, annotations["code-1"].halt_reason) == (
        "skip", "not-applied",
    )
    assert annotations["code-2"].halt_reason == ""


def test_apply_all_never_marks_an_unactionable_code_finding_applied(
    registered_plan, capsys
) -> None:
    """The auto-apply path is separate from the prompt; a redirect finding is
    reported with its reason, not sent back to the code audit."""
    from plan_tool.review import Redirect
    from plan_tool.review_persistence import load_review
    from plan_tool.review_walk import WalkState, walk_recommendations

    rec = Recommendation(
        id="code-1", severity="medium", step_id=1, title="stale criterion",
        body="the plan is wrong", source="run-reconcile",
        redirect=Redirect(reason="criterion names a removed flag"),
    )
    path = save_review(
        plan_slug="demo",
        plan_path=str(registered_plan.plans[0].relative_to(registered_plan.root)),
        repo_root=registered_plan.root,
        report_md="# Saved review",
        recommendations=[rec],
        kind="run-reconcile",
    )

    walk_recommendations(
        load_review(path),
        action_fn=lambda _rec: pytest.fail("must not dispatch"),
        state=WalkState(yes_to_all=True),
    )

    (note,) = load_review(path).annotations.values()
    assert (note.status, note.halt_reason) == ("skip", "not-applied")
    out = capsys.readouterr().out
    assert "criterion names a removed flag" in out
    assert "re-run `reconcile-code`" not in out


class TestVerifyAllAuditOnlyGate:
    """``verify-all`` is audit-only: the mutating ``run`` mode isn't offered."""

    def test_run_mode_is_not_a_valid_choice(self) -> None:
        parser = build_parser()
        # ``--mode`` choices exclude every MUTATING_MODES entry, so ``run``
        # is rejected at parse time (exit 2) rather than reaching the handler.
        with pytest.raises(SystemExit) as exc:
            parser.parse_args(["verify-all", "demo", "--mode", "run"])
        assert exc.value.code == 2

    def test_requires_mode_or_rollup(self, registered_plan) -> None:
        # --mode is no longer required at parse time (it's an alternative to
        # --rollup); the handler rejects an invocation that picks neither.
        rc = main(registered_plan.argv("verify-all", "demo"))
        assert rc == 2

    def test_mode_and_rollup_are_mutually_exclusive(self, registered_plan) -> None:
        rc = main(
            registered_plan.argv("verify-all", "demo", "--mode", "check", "--rollup")
        )
        assert rc == 2

    def test_legacy_review_all_alias_still_parses(self) -> None:
        # The deprecated ``review-all`` / ``reconcile-all`` aliases route to
        # the same ``verify-all`` subparser, so the same audit-only gate applies.
        parser = build_parser()
        for alias in ("review-all", "reconcile-all"):
            with pytest.raises(SystemExit) as exc:
                parser.parse_args([alias, "demo", "--mode", "run"])
            assert exc.value.code == 2


class TestVerifyAllRunLog:
    """``verify-all`` spent one claude call per done step with no run log at
    all until this was wired. See BUG_BACKLOG."""

    def _events(self, root) -> list[dict]:
        import json

        out: list[dict] = []
        for log in sorted((root / ".plan-tool" / "runs").rglob("*.jsonl")):
            for line in log.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    out.append(json.loads(line))
        return out

    def test_rollup_opens_a_run_log(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # An empty verdict list is the "nothing to verify" path: rc 0 with no
        # claude call, which still has to open and close the log.
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.verify_plan", lambda *a, **k: []
        )
        rc = main(registered_plan.argv("verify-all", "demo", "--rollup"))
        assert rc == 0
        events = self._events(registered_plan.root)
        starts = [e for e in events if e.get("event") == "run_start"]
        ends = [e for e in events if e.get("event") == "run_end"]
        assert [e["command"] for e in starts] == ["verify-all"]
        assert len(ends) == 1 and ends[0]["rc"] == 0

    def test_mode_sweep_opens_a_run_log(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.run_all_done_steps", lambda *a, **k: []
        )
        rc = main(registered_plan.argv("verify-all", "demo", "--mode", "check"))
        assert rc == 0
        starts = [
            e for e in self._events(registered_plan.root)
            if e.get("event") == "run_start"
        ]
        assert [e["command"] for e in starts] == ["verify-all"]

    def test_dry_run_opens_no_run_log(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.run_all_done_steps", lambda *a, **k: []
        )
        rc = main(
            registered_plan.argv(
                "verify-all", "demo", "--mode", "check", "--dry-run"
            )
        )
        assert rc == 0
        assert not (registered_plan.root / ".plan-tool" / "runs").exists()


class TestReviewAllNoDoneSteps:
    """With no done steps there's nothing to audit — exit 0, no claude call."""

    def test_reports_and_exits_zero(
        self, registered_plan, capsys: pytest.CaptureFixture[str]
    ) -> None:
        # ``1-demo`` has a single pending step → zero done steps, so the
        # run-all loop body (and its claude calls) is never entered.
        rc = main(registered_plan.argv("reconcile-all", "demo", "--mode", "check"))
        assert rc == 0
        assert "no done steps in 'demo' to review." in capsys.readouterr().out


# --------------------------------------------------------------------------
# reconcile-plan --reuse / --no-reuse / --reuse-id — parse contract
# --------------------------------------------------------------------------


class TestReconcilePlanReuseFlags:
    def test_reconcile_plan_reuse_default_is_none(self) -> None:
        args = build_parser().parse_args(["reconcile-plan", "demo"])
        assert args.reuse is None
        assert args.reuse_id is None

    def test_reconcile_plan_reuse_flags_parse(self) -> None:
        parser = build_parser()
        assert parser.parse_args(["reconcile-plan", "demo", "--reuse"]).reuse is True
        assert (
            parser.parse_args(["reconcile-plan", "demo", "--no-reuse"]).reuse is False
        )
        pinned = parser.parse_args(
            ["reconcile-plan", "demo", "--reuse-id", "20260612-120000"]
        )
        assert pinned.reuse_id == "20260612-120000"


# --------------------------------------------------------------------------
# _prompt_reuse_saved_review — tri-state consumption (review kind)
# --------------------------------------------------------------------------
#
# The plan-wide ``review`` kind has no ``resolve_reusable_*`` sibling, so
# ``_prompt_reuse_saved_review`` gates the reuse flags inline. These drive it
# directly with a constructed namespace + a seeded fresh ``review`` save.

import argparse
from typing import Optional

from plan_tool.cli import _prompt_reuse_saved_review
from plan_tool.fingerprint import compute_code_fingerprint
from plan_tool.locator import PlanToolContext
from plan_tool.parser import parse_plan
from plan_tool.review_persistence import (
    compute_plan_fingerprint,
    list_saved_reviews,
)


def _review_ctx(repo_root: Path) -> PlanToolContext:
    return PlanToolContext(repo_root=repo_root, plans_dir=None, entries=[])


def _review_args(**overrides) -> argparse.Namespace:
    base = dict(dry_run=False, no_walk=False, no_save=False, step=None, yes=False)
    base.update(overrides)
    return argparse.Namespace(**base)


def _write_review_plan(repo_root: Path) -> Path:
    plan_path = repo_root / "1-fingerprint.md"
    plan_path.write_text(
        "---\n"
        "title: Fingerprint Plan\n"
        "status: in-progress\n"
        "priority: medium\n"
        "steps:\n"
        "  - id: 1\n"
        "    title: Build the widget\n"
        "    files:\n"
        "      - widget.py\n"
        "    status: pending\n"
        "---\n\n# Fingerprint Plan\n",
        encoding="utf-8",
    )
    (repo_root / "widget.py").write_text(
        "def widget():\n    return 1\n", encoding="utf-8"
    )
    return plan_path


def _seed_review(
    repo_root: Path,
    plan_path: Path,
    *,
    now: datetime,
    kind: str = "review",
    is_pre_apply_checkpoint: bool = False,
    plan_fingerprint: Optional[str] = None,
) -> Path:
    """Persist one saved sidecar carrying both fingerprints.

    Defaults to the only reusable shape — an ordinary-final ``kind="review"``
    save, fresh against disk. ``kind`` / ``is_pre_apply_checkpoint`` build the
    ineligible variants; ``plan_fingerprint`` builds the stale one.
    """
    plan = parse_plan(plan_path)
    rec = Recommendation(
        id="step1-review-0",
        source="review",
        severity="medium",
        step_id=1,
        title="t",
        body="b",
    )
    return save_review(
        plan_slug="fingerprint",
        plan_path=plan_path.relative_to(repo_root).as_posix(),
        repo_root=repo_root,
        report_md="prior audit",
        recommendations=[rec],
        kind=kind,
        step_id=1,
        plan_fingerprint=(
            compute_plan_fingerprint(plan_path)
            if plan_fingerprint is None
            else plan_fingerprint
        ),
        code_fingerprint=compute_code_fingerprint(plan, plan_path, repo_root),
        is_pre_apply_checkpoint=is_pre_apply_checkpoint,
        now=now,
    )


def _seed_fresh_review(repo_root: Path, plan_path: Path) -> Path:
    """The eligible ordinary-final ``review`` save the unsafe seeds sit above."""
    return _seed_review(repo_root, plan_path, now=datetime(2999, 1, 1, 0, 0, 0))


def _seed_unsafe_candidates_above(
    repo_root: Path, plan_path: Path
) -> dict[str, Path]:
    """Seed one of every ineligible sidecar, all newer than the eligible save.

    Newest-first by filename: unreadable, checkpoint, unknown-role review,
    ordinary-final completeness. Each loadable one carries fresh fingerprints
    and a plausible name, so only the payload's kind/role can reject it.
    """
    non_review = _seed_review(
        repo_root, plan_path, now=datetime(2999, 1, 2), kind="completeness"
    )
    unknown_role = _seed_review(repo_root, plan_path, now=datetime(2999, 1, 3))
    payload = json.loads(unknown_role.read_text(encoding="utf-8"))
    # The role-aware schema version on a non-completeness kind is a
    # role/version mismatch → the unknown role no reader may trust as final.
    payload["version"] = 3
    unknown_role.write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    checkpoint = _seed_review(
        repo_root,
        plan_path,
        now=datetime(2999, 1, 4),
        kind="completeness",
        is_pre_apply_checkpoint=True,
    )
    unreadable = plan_reports_dir(plan_path) / "29990105-000000.json"
    unreadable.write_text("{ not json", encoding="utf-8")
    return {
        "unreadable": unreadable,
        "checkpoint": checkpoint,
        "unknown-role": unknown_role,
        "non-review": non_review,
    }


def _register_review_plan(repo_root: Path) -> Path:
    """``_write_review_plan`` plus the repo marker + manifest ``main`` needs."""
    plan_path = _write_review_plan(repo_root)
    (repo_root / ".git").mkdir(exist_ok=True)
    (repo_root / "structured_plans.json").write_text(
        json.dumps({"plans": [plan_path.name]}), encoding="utf-8"
    )
    return plan_path


def _review_argv(repo_root: Path, *args: str) -> list[str]:
    return [
        "--repo-root",
        str(repo_root),
        "--manifest",
        str(repo_root / "structured_plans.json"),
        *args,
    ]


class TestPromptReuseSavedReviewFlags:
    def test_review_no_reuse_skips_lookup(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        repo = tmp_path.resolve()
        plan_path = _write_review_plan(repo)
        _seed_fresh_review(repo, plan_path)

        import plan_tool.review_persistence as rp

        def _boom(*a, **k):  # pragma: no cover - must not be called
            raise AssertionError("list_saved_reviews must not run under --no-reuse")

        monkeypatch.setattr(rp, "list_saved_reviews", _boom)
        result = _prompt_reuse_saved_review(
            _review_ctx(repo), "fingerprint", _review_args(reuse=False),
            plan_path=plan_path,
        )
        assert result is None

    def test_review_reuse_id_miss_warns_runs_fresh(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo = tmp_path.resolve()
        plan_path = _write_review_plan(repo)
        _seed_fresh_review(repo, plan_path)
        result = _prompt_reuse_saved_review(
            _review_ctx(repo), "fingerprint",
            _review_args(reuse_id="nonexistent-stem"),
            plan_path=plan_path,
        )
        assert result is None
        assert "no saved review matched --reuse-id" in capsys.readouterr().err

    def test_review_reuse_true_accepts_eligible_final_without_prompt(
        self, tmp_path: Path
    ) -> None:
        repo = tmp_path.resolve()
        plan_path = _write_review_plan(repo)
        saved_path = _seed_fresh_review(repo, plan_path)

        def _no_prompt(_prompt):  # pragma: no cover - must not be called
            raise AssertionError("--reuse over a fresh save must not prompt")

        result = _prompt_reuse_saved_review(
            _review_ctx(repo), "fingerprint", _review_args(reuse=True),
            plan_path=plan_path, input_fn=_no_prompt,
        )
        assert result == saved_path

    def test_review_unpinned_reuse_skips_unsafe_candidates(
        self, tmp_path: Path
    ) -> None:
        """The newest *eligible* save wins, not the newest file on disk."""
        repo = tmp_path.resolve()
        plan_path = _write_review_plan(repo)
        eligible = _seed_fresh_review(repo, plan_path)
        unsafe = _seed_unsafe_candidates_above(repo, plan_path)

        # Guard the fixture: every unsafe seed really does sort above the
        # eligible one, so the scan has to walk past all four to reach it.
        ordered = list_saved_reviews("fingerprint", repo, plan_path=plan_path)
        assert ordered == [
            unsafe["unreadable"],
            unsafe["checkpoint"],
            unsafe["unknown-role"],
            unsafe["non-review"],
            eligible,
        ]

        result = _prompt_reuse_saved_review(
            _review_ctx(repo), "fingerprint", _review_args(reuse=True),
            plan_path=plan_path,
        )
        assert result == eligible

    @pytest.mark.parametrize(
        "candidate, expected_reason",
        [
            ("unreadable", "could not be read"),
            ("checkpoint", "is a pre-apply audit checkpoint"),
            ("unknown-role", "carries an unknown checkpoint role"),
            ("non-review", "is a completeness sidecar"),
        ],
    )
    def test_review_reuse_id_declines_unsafe_or_unreadable_candidate(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        candidate: str,
        expected_reason: str,
    ) -> None:
        """An exact pin is exact: it declines with its own reason and runs
        fresh rather than falling back to the older eligible save."""
        repo = tmp_path.resolve()
        plan_path = _write_review_plan(repo)
        _seed_fresh_review(repo, plan_path)
        pinned = _seed_unsafe_candidates_above(repo, plan_path)[candidate]

        result = _prompt_reuse_saved_review(
            _review_ctx(repo), "fingerprint",
            _review_args(reuse_id=pinned.stem),
            plan_path=plan_path,
        )
        err = capsys.readouterr().err
        assert result is None
        assert expected_reason in err
        assert "running a fresh review" in err
        # Distinct from the stem-matched-nothing message.
        assert "no saved review matched" not in err

    def test_review_reuse_stops_at_newest_eligible_stale_candidate(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Freshness runs once, on the newest eligible save. A stale one
        starts a fresh review instead of widening the scan to older saves."""
        repo = tmp_path.resolve()
        plan_path = _write_review_plan(repo)
        _seed_fresh_review(repo, plan_path)  # older, eligible AND fresh
        _seed_review(
            repo,
            plan_path,
            now=datetime(2999, 1, 2),
            plan_fingerprint="stale-plan-digest",
        )

        result = _prompt_reuse_saved_review(
            _review_ctx(repo), "fingerprint", _review_args(reuse=True),
            plan_path=plan_path,
        )
        assert result is None
        assert "saved review is stale" in capsys.readouterr().err

    @pytest.mark.parametrize(
        "flags, tty, answer, walks",
        [
            ([], True, "y", True),  # interactive acceptance
            (["--reuse"], True, None, True),
            (["--yes"], True, None, True),
            ([], False, None, False),  # non-TTY: selects, reports, no walk
        ],
    )
    def test_review_safe_reuse_dispatch_modes(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        flags: list[str],
        tty: bool,
        answer: Optional[str],
        walks: bool,
    ) -> None:
        """Every entry path applies the same eligibility rule; only a TTY
        goes on to the per-finding walk."""
        import sys

        from plan_tool.cli import review_cmd as review_cmd_module
        from plan_tool.review_walk import WalkResult

        # ``--manifest`` is only honored when neither override is set.
        monkeypatch.delenv("PLAN_TOOL_PLANS_DIR", raising=False)
        monkeypatch.delenv("PLAN_TOOL_REPO_ROOT", raising=False)
        repo = tmp_path.resolve()
        plan_path = _register_review_plan(repo)
        eligible = _seed_fresh_review(repo, plan_path)
        _seed_unsafe_candidates_above(repo, plan_path)
        monkeypatch.setattr(sys.stdin, "isatty", lambda: tty)

        def _no_audit(*a, **k):  # pragma: no cover - must not be called
            raise AssertionError("an accepted reuse must not spend a fresh audit")

        monkeypatch.setattr(review_cmd_module, "review_plan_full", _no_audit)

        walked: list[Optional[Path]] = []

        def _fake_walk(saved, **kwargs):
            walked.append(saved.path)
            return WalkResult(answered=0, quit_early=False)

        monkeypatch.setattr(review_cmd_module, "walk_recommendations", _fake_walk)

        def _input(_prompt):
            if answer is None:  # pragma: no cover - must not be called
                raise AssertionError("this dispatch mode must not prompt")
            return answer

        monkeypatch.setattr("builtins.input", _input)

        rc = main(_review_argv(repo, "reconcile-plan", "fingerprint", *flags))
        assert rc == 0
        assert walked == ([eligible] if walks else [])
        if not walks:
            # The findings are still reported, so a CI reader sees them.
            captured = capsys.readouterr()
            assert "(reuse) reusing saved review" in captured.out
            assert "skipping the walk" in captured.err
            assert f"--id {eligible.stem}" in captured.err
            assert "review/medium: t" in captured.out
            assert "confidence: limited" in captured.out

    def test_review_reuse_prompt_starts_and_closes_a_run_lifecycle(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A blocking reuse prompt remains visible and exits cleanly on Ctrl-C."""
        import sys

        repo = tmp_path.resolve()
        plan_path = _register_review_plan(repo)
        _seed_fresh_review(repo, plan_path)
        monkeypatch.setattr(sys.stdin, "isatty", lambda: True)

        seen_in_flight: list[Path] = []

        def _interrupt(_prompt: str) -> str:
            snapshots = list(
                (repo / ".plan-tool" / "runs").rglob("in-flight.json")
            )
            assert len(snapshots) == 1
            snapshot = json.loads(snapshots[0].read_text(encoding="utf-8"))
            assert snapshot["command"] == "reconcile-plan"
            seen_in_flight.extend(snapshots)
            raise KeyboardInterrupt

        monkeypatch.setattr("builtins.input", _interrupt)

        with pytest.raises(SystemExit) as exc_info:
            main(_review_argv(repo, "reconcile-plan", "fingerprint"))
        assert exc_info.value.code == 130
        assert seen_in_flight
        assert not list((repo / ".plan-tool" / "runs").rglob("in-flight.json"))

        events = [
            json.loads(line)
            for log in (repo / ".plan-tool" / "runs").rglob("*.jsonl")
            for line in log.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        endings = [event for event in events if event.get("event") == "run_end"]
        assert len(endings) == 1
        assert endings[0]["rc"] == 130
        assert endings[0]["error"] == "interrupted"


# --------------------------------------------------------------------------
# reconcile-plan --refresh — parse contract + cmd_review branch
# --------------------------------------------------------------------------
#
# ``--refresh`` short-circuits the audit to the step-3 ``refresh_plan`` entry
# point: a drift-gate (no claude) that reconciles only the changed files. The
# parse-contract cases drive ``build_parser()``; the branch cases drive
# ``main()`` on the ``registered_plan`` fixture while patching the module
# global ``plan_tool.cli.review_cmd.refresh_plan`` so no real reconcile or
# claude seam runs.

import plan_tool.cli.review_cmd as review_cmd
from plan_tool.refresh import RefreshOutcome


class TestReconcilePlanCommitFlag:
    """``reconcile-plan --commit`` lands one scoped post-verb commit."""

    @staticmethod
    def _git(repo, *args: str) -> str:
        import subprocess

        return subprocess.run(
            ["git", *args],
            cwd=repo.root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    @staticmethod
    def _head_count(repo) -> int:
        return int(
            TestReconcilePlanCommitFlag._git(
                repo, "rev-list", "--count", "HEAD"
            )
        )

    def _setup_git_plan(self, repo) -> Path:
        import shutil
        import subprocess

        from plan_tool.cli.commit_footprint import ensure_state_ignore

        shutil.rmtree(repo.root / ".git")
        for command in (
            ["git", "init", "-q"],
            ["git", "config", "user.email", "t@example.com"],
            ["git", "config", "user.name", "Test"],
        ):
            subprocess.run(command, cwd=repo.root, check=True, capture_output=True)
        plan_path = repo.add_plan("1-demo", title="Demo Plan")
        repo.write_manifest()
        ensure_state_ignore(repo.root)
        self._git(repo, "add", "-A")
        self._git(repo, "commit", "-q", "-m", "init")
        return plan_path

    @staticmethod
    def _review_result(*, dry_run: bool = False, recommendations=None):
        from plan_tool.review import ReviewResult

        return ReviewResult(
            report="# reconcile report",
            recommendations=recommendations or [],
            dry_run=dry_run,
        )

    def _stub_review(
        self,
        monkeypatch: pytest.MonkeyPatch,
        *,
        result=None,
        on_call=None,
    ) -> None:
        monkeypatch.setattr(
            review_cmd, "_prompt_reuse_saved_review", lambda *a, **k: None
        )

        def _fake_review(path, **kwargs):
            if on_call is not None:
                on_call(path, **kwargs)
            return result if result is not None else self._review_result()

        monkeypatch.setattr(review_cmd, "review_plan_full", _fake_review)

    def _bind_review_invoker(
        self, monkeypatch: pytest.MonkeyPatch, *, on_call=None
    ) -> list[str]:
        prompts: list[str] = []

        def invoker(prompt: str) -> tuple[int, str]:
            if on_call is not None:
                on_call()
            prompts.append(prompt)
            return (0, _SEMANTIC_FINDING_STDOUT)

        _bind_shell_review_invoker_stub(monkeypatch, invoker)
        monkeypatch.setattr(
            review_cmd, "_prompt_reuse_saved_review", lambda *a, **k: None
        )
        return prompts

    def test_reconcile_plan_commit_flag_absent_defaults_false(self) -> None:
        from argparse import Namespace

        args = build_parser().parse_args(["reconcile-plan", "demo"])
        assert args.commit is False
        assert getattr(Namespace(name="x"), "commit", False) is False

    def test_reconcile_plan_commit_flag_parses_to_true(self) -> None:
        args = build_parser().parse_args(
            ["reconcile-plan", "demo", "--commit"]
        )
        assert args.commit is True

    def test_reconcile_plan_commit_dirty_tree_refuses_rc2(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        self._setup_git_plan(tmp_repo)
        (tmp_repo.root / "stray.txt").write_text("dirty\n", encoding="utf-8")
        before = self._head_count(tmp_repo)
        prompts = self._bind_review_invoker(monkeypatch)
        rc = main(
            tmp_repo.argv(
                "reconcile-plan", "demo", "--commit", "--no-walk"
            )
        )

        assert rc == 2
        assert prompts == []
        assert "clean working tree" in capsys.readouterr().err
        assert self._head_count(tmp_repo) == before

    def test_refresh_dirty_tree_refused_before_refresh(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        (tmp_repo.root / "stray.txt").write_text("dirty\n", encoding="utf-8")

        def _boom(*_args, **_kwargs):  # pragma: no cover - must not be called
            raise AssertionError("refresh must not start on a dirty --commit tree")

        monkeypatch.setattr(review_cmd, "refresh_plan", _boom)
        assert main(
            tmp_repo.argv("reconcile-plan", "demo", "--refresh", "--commit")
        ) == 2

    def test_reconcile_plan_commit_dry_run_skips_gate_and_commit(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        (tmp_repo.root / "stray.txt").write_text("dirty\n", encoding="utf-8")
        self._bind_review_invoker(monkeypatch)
        before = self._head_count(tmp_repo)

        assert main(
            tmp_repo.argv(
                "reconcile-plan", "demo", "--commit", "--dry-run", "--no-walk"
            )
        ) == 0
        assert self._head_count(tmp_repo) == before

    def test_reconcile_plan_commit_clean_tree_commits_footprint(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        self._bind_review_invoker(monkeypatch)
        before = self._head_count(tmp_repo)

        assert main(
            tmp_repo.argv(
                "reconcile-plan", "demo", "--commit", "--no-walk"
            )
        ) == 0

        assert self._head_count(tmp_repo) == before + 1
        subject = self._git(tmp_repo, "log", "-1", "--pretty=%s")
        assert subject == "plan(demo): reconcile-plan — reconcile edits and saved report"
        assert self._git(tmp_repo, "status", "--porcelain") == ""

    def test_commit_lands_after_walk_on_clean_tree(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        recommendation = _direct_walk_recommendation("rec-1")
        self._stub_review(
            monkeypatch,
            result=self._review_result(recommendations=[recommendation]),
        )
        walked: list[bool] = []
        monkeypatch.setattr(
            review_cmd, "_review_walk_environment_allows", lambda _args: True
        )
        monkeypatch.setattr(
            review_cmd, "_build_review_action_fn", lambda **_kwargs: object()
        )
        monkeypatch.setattr(
            review_cmd,
            "walk_recommendations",
            lambda *a, **k: walked.append(True),
        )
        before = self._git(tmp_repo, "rev-parse", "HEAD")

        assert main(tmp_repo.argv("reconcile-plan", "demo", "--commit")) == 0

        assert walked == [True]
        assert self._git(tmp_repo, "rev-parse", "HEAD") != before
        subject = self._git(tmp_repo, "log", "-1", "--pretty=%s")
        assert subject == "plan(demo): reconcile-plan — reconcile edits and saved report"
        assert self._git(tmp_repo, "status", "--porcelain") == ""

    def test_reconcile_plan_no_commit_flag_does_not_commit(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        self._bind_review_invoker(monkeypatch)

        def _boom(*_args, **_kwargs):  # pragma: no cover - must not be called
            raise AssertionError("no --commit flag must not invoke commit_all")

        monkeypatch.setattr(review_cmd, "commit_all", _boom)
        before = self._head_count(tmp_repo)

        assert main(
            tmp_repo.argv("reconcile-plan", "demo", "--no-walk")
        ) == 0

        assert self._head_count(tmp_repo) == before

    def test_reconcile_plan_commit_subject_does_not_contain_reconcile_code(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        self._bind_review_invoker(monkeypatch)

        assert main(
            tmp_repo.argv(
                "reconcile-plan", "demo", "--commit", "--no-walk"
            )
        ) == 0

        subject = self._git(tmp_repo, "log", "-1", "--pretty=%s")
        assert "reconcile-plan" in subject
        assert "reconcile-code" not in subject

    def test_reconcile_plan_no_save_commit_skips_commit(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        self._bind_review_invoker(monkeypatch)

        def _boom(*_args, **_kwargs):  # pragma: no cover - must not be called
            raise AssertionError("--no-save must not invoke commit_all")

        monkeypatch.setattr(review_cmd, "commit_all", _boom)
        before = self._git(tmp_repo, "rev-parse", "HEAD")

        assert main(
            tmp_repo.argv(
                "reconcile-plan", "demo", "--commit", "--no-save", "--no-walk"
            )
        ) == 0

        assert self._git(tmp_repo, "rev-parse", "HEAD") == before

    def test_commit_does_not_fire_under_dry_run(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        self._bind_review_invoker(monkeypatch)

        def _boom(*_args, **_kwargs):  # pragma: no cover - must not be called
            raise AssertionError("--dry-run must not invoke commit_all")

        monkeypatch.setattr(review_cmd, "commit_all", _boom)
        before = self._git(tmp_repo, "rev-parse", "HEAD")

        assert main(
            tmp_repo.argv(
                "reconcile-plan", "demo", "--commit", "--dry-run", "--no-walk"
            )
        ) == 0

        assert self._git(tmp_repo, "rev-parse", "HEAD") == before

    def test_reconcile_plan_refresh_commit_commits_footprint(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        plan_path = self._setup_git_plan(tmp_repo)

        def _fake_refresh(path, _repo_root, **_kwargs):
            reports = plan_reports_dir(path)
            reports.mkdir(parents=True, exist_ok=True)
            (reports / "refresh.md").write_text("refresh\n", encoding="utf-8")
            return RefreshOutcome(
                plan_slug="demo",
                drifted=True,
                drifted_files=[plan_path],
                findings=1,
                reconciled=True,
            )

        monkeypatch.setattr(review_cmd, "refresh_plan", _fake_refresh)
        before = self._head_count(tmp_repo)

        assert main(
            tmp_repo.argv("reconcile-plan", "demo", "--refresh", "--commit")
        ) == 0

        assert self._head_count(tmp_repo) == before + 1
        subject = self._git(tmp_repo, "log", "-1", "--pretty=%s")
        assert subject == (
            "plan(demo): reconcile-plan --refresh — "
            "reconcile edits and saved report"
        )
        assert self._git(tmp_repo, "status", "--porcelain") == ""

    def test_refresh_commit_skipped_on_nonzero_rc(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        monkeypatch.setattr(
            review_cmd,
            "refresh_plan",
            lambda *a, **k: RefreshOutcome(plan_slug="demo"),
        )
        monkeypatch.setattr(review_cmd, "_render_refresh", lambda *a: 1)

        def _boom(*_args, **_kwargs):  # pragma: no cover - must not be called
            raise AssertionError("a failed refresh must not invoke commit_all")

        monkeypatch.setattr(review_cmd, "commit_all", _boom)
        before = self._git(tmp_repo, "rev-parse", "HEAD")

        assert main(
            tmp_repo.argv("reconcile-plan", "demo", "--refresh", "--commit")
        ) == 1

        assert self._git(tmp_repo, "rev-parse", "HEAD") == before

    def test_refresh_commit_skipped_under_dry_run(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        monkeypatch.setattr(
            review_cmd,
            "refresh_plan",
            lambda *a, **k: RefreshOutcome(plan_slug="demo"),
        )

        def _boom(*_args, **_kwargs):  # pragma: no cover - must not be called
            raise AssertionError("--dry-run must not invoke commit_all")

        monkeypatch.setattr(review_cmd, "commit_all", _boom)
        before = self._git(tmp_repo, "rev-parse", "HEAD")

        assert main(
            tmp_repo.argv(
                "reconcile-plan",
                "demo",
                "--refresh",
                "--commit",
                "--dry-run",
            )
        ) == 0

        assert self._git(tmp_repo, "rev-parse", "HEAD") == before

    def test_refresh_commit_skipped_when_no_save(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        plan_path = self._setup_git_plan(tmp_repo)

        def _fake_refresh(path, _repo_root, **_kwargs):
            reports = plan_reports_dir(path)
            reports.mkdir(parents=True, exist_ok=True)
            (reports / "refresh.md").write_text("refresh\n", encoding="utf-8")
            return RefreshOutcome(
                plan_slug="demo",
                drifted=True,
                drifted_files=[plan_path],
                findings=1,
                reconciled=True,
            )

        monkeypatch.setattr(review_cmd, "refresh_plan", _fake_refresh)
        before = self._git(tmp_repo, "rev-parse", "HEAD")

        assert main(
            tmp_repo.argv(
                "reconcile-plan",
                "demo",
                "--refresh",
                "--commit",
                "--no-save",
            )
        ) == 0

        assert self._git(tmp_repo, "rev-parse", "HEAD") == before

    def test_commit_lands_after_walking_a_reused_review(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Catches the reuse branch returning before the commit.
        from types import SimpleNamespace

        plan_path = self._setup_git_plan(tmp_repo)
        monkeypatch.setattr(
            review_cmd, "_prompt_reuse_saved_review",
            lambda *a, **k: tmp_repo.root / "saved.json",
        )
        monkeypatch.setattr(
            review_cmd, "load_review",
            lambda _p: SimpleNamespace(recommendations=[object()], plan_fingerprint=""),
        )
        monkeypatch.setattr(review_cmd, "_review_walk_environment_allows", lambda _a: True)
        monkeypatch.setattr(review_cmd, "_remote_non_tty_review_walk_allowed", lambda _a: False)
        monkeypatch.setattr(review_cmd, "_build_review_action_fn", lambda **_k: None)
        monkeypatch.setattr(
            review_cmd, "walk_recommendations",
            lambda *a, **k: plan_path.write_text(
                plan_path.read_text(encoding="utf-8") + "applied\n", encoding="utf-8"
            ),
        )
        before = self._head_count(tmp_repo)

        assert main(tmp_repo.argv("reconcile-plan", "demo", "--commit")) == 0

        assert self._head_count(tmp_repo) == before + 1
        assert self._git(tmp_repo, "status", "--porcelain") == ""

    @pytest.mark.parametrize("reused", [False, True])
    def test_commit_includes_the_reground_seed_the_walk_wrote(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch, reused
    ) -> None:
        # Catches a walk-written seed left outside the plan footprint.
        from types import SimpleNamespace

        from plan_tool.review import (
            MERGE_ACTION_REGROUND, Recommendation, render_merge_action,
        )

        self._setup_git_plan(tmp_repo)
        rec = Recommendation(
            id="granularity-merge-reground-abc",
            source="granularity-merge",
            severity="info",
            step_id=None,
            title="already built",
            body="",
            suggested_action="mark done. "
            + render_merge_action(MERGE_ACTION_REGROUND, [1]),
        )
        self._stub_review(monkeypatch, result=self._review_result(recommendations=[rec]))
        if reused:
            monkeypatch.setattr(
                review_cmd, "_prompt_reuse_saved_review",
                lambda *a, **k: tmp_repo.root / "saved.json",
            )
            monkeypatch.setattr(
                review_cmd, "load_review",
                lambda _p: SimpleNamespace(recommendations=[rec], plan_fingerprint=""),
            )
        monkeypatch.setattr(review_cmd, "_review_walk_environment_allows", lambda _a: True)
        monkeypatch.setattr(review_cmd, "_remote_non_tty_review_walk_allowed", lambda _a: False)
        monkeypatch.setattr(
            review_cmd, "walk_recommendations",
            lambda _loaded, action_fn, **_k: action_fn(rec),
        )
        monkeypatch.setattr("plan_tool.reground._confirm_reground", lambda *a, **k: True)

        assert main(tmp_repo.argv(
            "reconcile-plan", "demo", "--commit", "--apply-structural",
            "--reground-rebaseline", "--include-info",
        )) == 0

        committed = self._git(tmp_repo, "show", "--name-only", "--pretty=format:", "HEAD")
        assert "demo-reground-" in committed
        assert self._git(tmp_repo, "status", "--porcelain") == ""

    def test_commit_includes_detail_moves_outside_the_plan_directory(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Catches a footprint read only after the walk: the old pointer and
        # the archive copy beside it stay uncommitted after a split or merge.
        from plan_tool.detail import _archive_orphan_file

        plan_path = self._setup_git_plan(tmp_repo)
        notes = tmp_repo.root / "notes"
        notes.mkdir()
        (notes / "01-old.md").write_text("old\n", encoding="utf-8")
        (notes / "02-folded.md").write_text("folded\n", encoding="utf-8")
        text = plan_path.read_text(encoding="utf-8")
        plan_path.write_text(
            text.replace(
                "    title: Only step\n",
                "    title: Only step\n    detail: notes/01-old.md\n"
                "  - id: 2\n    title: Second\n    detail: notes/02-folded.md\n",
            ),
            encoding="utf-8",
        )
        self._git(tmp_repo, "add", "-A")
        self._git(tmp_repo, "commit", "-q", "-m", "external details")
        self._stub_review(monkeypatch, result=self._review_result(recommendations=[]))

        def _renumber(*_a, **_k):
            (notes / "01-old.md").rename(notes / "01-new.md")
            _archive_orphan_file(notes / "02-folded.md")
            plan_path.write_text(
                text.replace(
                    "    title: Only step\n",
                    "    title: Only step\n    detail: notes/01-new.md\n",
                ),
                encoding="utf-8",
            )

        from types import SimpleNamespace

        rec = SimpleNamespace(recommendations=[object()], plan_fingerprint="")
        monkeypatch.setattr(
            review_cmd, "_prompt_reuse_saved_review",
            lambda *a, **k: tmp_repo.root / "saved.json",
        )
        monkeypatch.setattr(review_cmd, "load_review", lambda _p: rec)
        monkeypatch.setattr(review_cmd, "_review_walk_environment_allows", lambda _a: True)
        monkeypatch.setattr(review_cmd, "_remote_non_tty_review_walk_allowed", lambda _a: False)
        monkeypatch.setattr(review_cmd, "_build_review_action_fn", lambda **_k: None)
        monkeypatch.setattr(review_cmd, "walk_recommendations", _renumber)

        assert main(tmp_repo.argv("reconcile-plan", "demo", "--commit")) == 0

        assert self._git(tmp_repo, "status", "--porcelain") == ""

    @pytest.mark.parametrize("extra", [("--no-walk",), ("--refresh",)])
    def test_no_save_says_that_commit_is_ignored(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch, capsys, extra
    ) -> None:
        # Catches --commit dropped silently; --refresh still writes files.
        self._setup_git_plan(tmp_repo)
        self._bind_review_invoker(monkeypatch)
        monkeypatch.setattr(
            review_cmd, "refresh_plan",
            lambda *a, **k: RefreshOutcome(plan_slug="demo"),
        )

        assert main(tmp_repo.argv(
            "reconcile-plan", "demo", "--commit", "--no-save", *extra
        )) == 0

        assert "--commit is ignored with --no-save" in capsys.readouterr().err

    @pytest.mark.parametrize("extra", [("--no-walk",), ("--refresh",)])
    def test_rejected_commit_is_reported_and_fails(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch, capsys, extra
    ) -> None:
        # Catches a discarded CommitOutcome: exit 0 with nothing committed.
        plan_path = self._setup_git_plan(tmp_repo)
        self._bind_review_invoker(monkeypatch)

        def _fake_refresh(path, _repo_root, **_kwargs):
            reports = plan_reports_dir(path)
            reports.mkdir(parents=True, exist_ok=True)
            (reports / "refresh.md").write_text("refresh\n", encoding="utf-8")
            return RefreshOutcome(
                plan_slug="demo", drifted=True, drifted_files=[plan_path],
                findings=1, reconciled=True,
            )

        monkeypatch.setattr(review_cmd, "refresh_plan", _fake_refresh)
        hook = tmp_repo.root / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\necho rejected-by-hook >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)

        assert main(tmp_repo.argv("reconcile-plan", "demo", "--commit", *extra)) == 1

        err = capsys.readouterr().err
        assert "not committed" in err and "rejected-by-hook" in err

    def test_commit_with_no_save_ignores_a_dirty_tree(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Catches the clean-tree gate running when --commit is documented as ignored.
        self._setup_git_plan(tmp_repo)
        self._bind_review_invoker(monkeypatch)
        (tmp_repo.root / "stray.txt").write_text("dirty\n", encoding="utf-8")

        assert main(
            tmp_repo.argv("reconcile-plan", "demo", "--commit", "--no-save", "--no-walk")
        ) == 0

    def test_commit_is_noop_when_nothing_changed(
        self, tmp_repo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._setup_git_plan(tmp_repo)
        self._stub_review(monkeypatch)
        monkeypatch.setattr(
            review_cmd,
            "save_review",
            lambda **_kwargs: tmp_repo.root / "unwritten-report.json",
        )
        before = self._git(tmp_repo, "rev-parse", "HEAD")

        assert main(
            tmp_repo.argv(
                "reconcile-plan", "demo", "--commit", "--no-walk"
            )
        ) == 0

        assert self._git(tmp_repo, "rev-parse", "HEAD") == before


class TestReconcilePlanRefreshFlag:
    def test_reconcile_plan_refresh_default_is_false(self) -> None:
        args = build_parser().parse_args(["reconcile-plan", "demo"])
        assert args.refresh is False

    def test_reconcile_plan_refresh_flag_parses(self) -> None:
        args = build_parser().parse_args(["reconcile-plan", "demo", "--refresh"])
        assert args.refresh is True

    def test_reconcile_alias_inherits_refresh(self) -> None:
        parser = build_parser()
        assert parser.parse_args(["reconcile", "demo", "--refresh"]).refresh is True
        assert parser.parse_args(["review", "demo", "--refresh"]).refresh is True


class TestReconcilePlanAllScope:
    """``--all`` names reconcile-plan's existing plan-wide scope."""

    def test_all_flag_parses_for_every_alias(self) -> None:
        parser = build_parser()
        for command in ("reconcile-plan", "reconcile", "review"):
            args = parser.parse_args([command, "demo", "--all"])
            assert args.all is True
            assert args.step is None

    def test_all_and_step_are_mutually_exclusive(self) -> None:
        parser = build_parser()
        with pytest.raises(SystemExit) as exc_info:
            parser.parse_args(["reconcile-plan", "demo", "--all", "--step", "1"])
        assert exc_info.value.code == 2

    def test_all_keeps_the_plan_wide_review_scope(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """``--all`` names an already-default scope (no ``step_id`` narrowing) —
        distinct from checking that ``--all`` merely *parses*, which
        ``test_all_flag_parses_for_every_alias`` already covers. The run-log
        assertion below is what actually proves this call consumed
        ``args.all`` (rather than the flag being silently unwired): without
        it, this test would pass identically whether or not ``--all`` were
        ever read."""
        import json

        from plan_tool.review import ReviewResult

        captured: dict[str, object] = {}

        def _capture(path, **kwargs):
            captured.update(kwargs)
            return ReviewResult(report="ok", recommendations=[], dry_run=False)

        monkeypatch.setattr(review_cmd, "review_plan_full", _capture)
        monkeypatch.setattr(
            review_cmd, "_prompt_reuse_saved_review", lambda *a, **k: None
        )

        rc = main(
            registered_plan.argv(
                "reconcile-plan", "demo", "--all", "--no-save", "--no-walk"
            )
        )
        assert rc == 0
        assert captured["step_id"] is None

        starts = []
        for log in sorted((registered_plan.root / ".plan-tool" / "runs").rglob("*.jsonl")):
            for line in log.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    event = json.loads(line)
                    if event.get("event") == "run_start":
                        starts.append(event)
        assert len(starts) == 1
        assert starts[0]["flags"]["all"] is True

    def test_reconcile_plan_interrupt_exits_130(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(
            review_cmd,
            "review_plan_full",
            lambda *_args, **_kwargs: (_ for _ in ()).throw(KeyboardInterrupt()),
        )
        monkeypatch.setattr(
            review_cmd, "_prompt_reuse_saved_review", lambda *_args, **_kwargs: None
        )

        with pytest.raises(SystemExit) as exc_info:
            main(registered_plan.argv("reconcile-plan", "demo", "--no-save", "--no-walk"))
        assert exc_info.value.code == 130


class TestReconcilePlanLessonsFlag:
    """Lesson capture is opt-in: default off, ``--lessons`` turns it on."""

    def test_reconcile_plan_lessons_default_is_false(self) -> None:
        args = build_parser().parse_args(["reconcile-plan", "demo"])
        assert args.lessons is False

    def test_reconcile_plan_lessons_flags_parse(self) -> None:
        parser = build_parser()
        assert parser.parse_args(["reconcile-plan", "demo", "--lessons"]).lessons is True
        # ``--no-lessons`` stays accepted — scripts pass it habitually.
        assert (
            parser.parse_args(["reconcile-plan", "demo", "--no-lessons"]).lessons
            is False
        )

    def test_reconcile_alias_inherits_lessons(self) -> None:
        parser = build_parser()
        assert parser.parse_args(["reconcile", "demo", "--lessons"]).lessons is True
        assert parser.parse_args(["review", "demo", "--lessons"]).lessons is True

    @pytest.mark.parametrize(
        "extra_argv, expected",
        [([], False), (["--lessons"], True), (["--no-lessons"], False)],
    )
    def test_flag_plumbs_into_review_plan_full(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        extra_argv: list[str],
        expected: bool,
    ) -> None:
        from plan_tool.review import ReviewResult

        captured: dict[str, object] = {}

        def _capture(path, **kwargs):
            captured.update(kwargs)
            return ReviewResult(report="ok", recommendations=[], dry_run=False)

        monkeypatch.setattr(review_cmd, "review_plan_full", _capture)
        monkeypatch.setattr(
            review_cmd, "_prompt_reuse_saved_review", lambda *a, **k: None
        )

        rc = main(
            registered_plan.argv(
                "reconcile-plan", "demo", "--no-save", "--no-walk", *extra_argv
            )
        )
        assert rc == 0
        assert captured.get("extract_lessons") is expected


# --------------------------------------------------------------------------
# reconcile-plan — run-log model_failure_receipt (CLI wiring)
# --------------------------------------------------------------------------
#
# annotate command run-log failure receipts
#   _reconcile_run_log_paths / _read_reconcile_cmd_events mirror
#   tests/cli/test_annotate_cmd.py; ordering asserts mirror
#   tests/test_launcher.py::TestRunStepReconcileFailureReceipts.


_SEMANTIC_FINDING_STDOUT = "## Findings\n\n- LOW: gap to distill\n"
_LESSONS_JSON_OK = '{"general": [], "project": []}'


def _reconcile_run_log_paths(repo_root: Path, slug: str) -> list[Path]:
    runs_dir = repo_root / ".plan-tool" / "runs" / slug
    if not runs_dir.exists():
        return []
    return sorted(runs_dir.glob("*.jsonl"))


def _read_reconcile_cmd_events(
    repo_root: Path, slug: str, *, latest: bool = False
) -> list[dict]:
    logs = _reconcile_run_log_paths(repo_root, slug)
    assert logs, "expected at least one reconcile-plan JSONL"
    if not latest:
        assert len(logs) == 1, f"expected one reconcile-plan JSONL, found {logs}"
        path = logs[0]
    else:
        path = max(logs, key=lambda p: p.stat().st_mtime)
    return read_run_events(path)


def _receipts(events: list[dict]) -> list[dict]:
    return [event for event in events if event.get("event") == "model_failure_receipt"]


def _all_cmd_receipts(repo_root: Path, slug: str) -> list[dict]:
    rows: list[dict] = []
    for log in _reconcile_run_log_paths(repo_root, slug):
        rows.extend(_receipts(read_run_events(log)))
    return rows


def _assert_no_rejected_text_in_jsonl(events: list[dict], sentinel: str) -> None:
    assert sentinel not in json.dumps(events)


def _sidecar_files(repo_root: Path) -> list[Path]:
    root = repo_root / ".plan-tool" / "parse-failures"
    if not root.exists():
        return []
    return list(root.rglob("*.txt"))


def _tuple_invoker(rc: int, stdout: str):
    return lambda _prompt: (rc, stdout)


def _bind_shell_review_invoker_stub(
    monkeypatch: pytest.MonkeyPatch, invoker
) -> None:
    """Stub the reconcile semantic/lessons invoker on the real CLI path.

    ``review_plan_full`` binds ``shell_review_invoker`` at definition time,
    so patching the module attribute alone is not enough for ``main()``.
    """
    import plan_tool.cli.review_cmd as review_cmd

    monkeypatch.setattr(review, "shell_review_invoker", invoker)

    def _forwarding_review_plan_full(path, /, **kwargs):
        kwargs["invoker"] = invoker
        return _REAL_REVIEW_PLAN_FULL(path, **kwargs)

    monkeypatch.setattr(review_cmd, "review_plan_full", _forwarding_review_plan_full)


def _two_call_invoker(
    first: tuple[int, str], second: tuple[int, str]
):
    calls = [0]

    def invoker(_prompt: str) -> tuple[int, str]:
        calls[0] += 1
        return first if calls[0] == 1 else second

    return invoker


_USABLE_FINDINGS_STDOUT = "## Findings\n- HIGH: drift in foo.py\n"
_NONE_FINDINGS_STDOUT = "## Findings\n\n_(none)_\n"

_ONE_DONE_SWEEP_PLAN = """---
title: Sweep plan
status: in-progress
priority: medium
steps:
  - id: 1
    title: Done step
    status: done
---
# Sweep
"""

_TWO_DONE_SWEEP_PLAN = """---
title: Two-step sweep
status: in-progress
priority: medium
steps:
  - id: 1
    title: First done
    status: done
  - id: 2
    title: Second done
    depends_on: [1]
    status: done
---
# Sweep
"""

_DEEP_SWEEP_PLAN = """---
title: Deep sweep
status: in-progress
priority: medium
steps:
  - id: 1
    title: Done deep
    files:
      - foo.py
    detail: details/01.md
    status: done
---
# Deep sweep
"""

_DEEP_SWEEP_DETAIL = """# Step 1

## Why

reason

## Files

- `foo.py`

## Implementation

do thing

## Tests

test thing

## Acceptance criteria

- bullet one delivered
- bullet two delivered
- bullet three delivered
"""

_DEEP_SWEEP_DETAIL_TWO_BULLETS = """# Step 1

## Why

reason

## Files

- `foo.py`

## Implementation

do thing

## Tests

test thing

## Acceptance criteria

- bullet one delivered
- bullet two delivered
"""


class _IdentityOverrideLogger:
    """Delegates to a real writer but reports one identity field as missing."""

    def __init__(self, writer, missing: str) -> None:
        self._writer = writer
        setattr(self, missing, None)

    def __getattr__(self, name: str):
        return getattr(self._writer, name)


def _register_sweep_plan(
    repo,
    *,
    two_done_steps: bool = False,
    deep: bool = False,
    two_bullets: bool = False,
) -> str:
    """Add ``2-sweep.md`` with done step(s); manifest slug argv name is ``sweep``."""
    if deep:
        text = _DEEP_SWEEP_PLAN
    elif two_done_steps:
        text = _TWO_DONE_SWEEP_PLAN
    else:
        text = _ONE_DONE_SWEEP_PLAN
    path = repo.plans_dir / "2-sweep.md"
    path.write_text(text, encoding="utf-8")
    if deep:
        (repo.root / "foo.py").write_text("x = 1\n", encoding="utf-8")
        details = repo.root / "details"
        details.mkdir(exist_ok=True)
        detail = (
            _DEEP_SWEEP_DETAIL_TWO_BULLETS
            if two_bullets
            else _DEEP_SWEEP_DETAIL
        )
        (details / "01.md").write_text(detail, encoding="utf-8")
    if path not in repo.plans:
        repo.plans.append(path)
    repo.write_manifest()
    return "sweep"


def _bind_launcher_invoker_stub(
    monkeypatch: pytest.MonkeyPatch,
    invoker,
    *,
    logger_wrapper=None,
) -> None:
    """Inject ``invoker`` for logged ``verify-all`` without skipping CLI bodies."""
    import plan_tool.cli.review_cmd as review_cmd
    import plan_tool.launcher as launcher

    # Bind orchestrators from ``launcher``, not ``review_cmd``'s current
    # attributes — a second stub must not chain through an earlier wrapper.
    real_run = launcher.run_all_done_steps
    real_verify = launcher.verify_plan

    def _run_with_invoker(plan_path, /, **kwargs):
        kwargs["invoker"] = invoker
        return real_run(plan_path, **kwargs)

    def _verify_with_invoker(plan_path, /, **kwargs):
        kwargs["invoker"] = invoker
        if logger_wrapper is not None and kwargs.get("run_logger") is not None:
            kwargs["run_logger"] = logger_wrapper(kwargs["run_logger"])
        return real_verify(plan_path, **kwargs)

    monkeypatch.setattr(review_cmd, "run_all_done_steps", _run_with_invoker)
    monkeypatch.setattr(review_cmd, "verify_plan", _verify_with_invoker)


def _stub_verify_all_mode_cli(
    repo,
    monkeypatch: pytest.MonkeyPatch,
    invoker,
    *,
    command: str = "verify-all",
    extra_argv: list[str] | None = None,
) -> int:
    _register_sweep_plan(repo)
    _bind_launcher_invoker_stub(monkeypatch, invoker)
    argv = [command, "sweep", "--mode", "check"]
    if extra_argv:
        argv.extend(extra_argv)
    return main(repo.argv(*argv))


def _stub_verify_all_rollup_cli(
    repo,
    monkeypatch: pytest.MonkeyPatch,
    invoker,
    *,
    command: str = "verify-all",
    extra_argv: list[str] | None = None,
) -> int:
    _register_sweep_plan(repo, deep=True)
    _bind_launcher_invoker_stub(monkeypatch, invoker)
    argv = [command, "sweep", "--rollup"]
    if extra_argv:
        argv.extend(extra_argv)
    return main(repo.argv(*argv))


class _SequenceInvoker:
    """Counting invoker returning scripted ``(rc, stdout)`` pairs in order."""

    def __init__(self, responses: list[tuple[int, str]]) -> None:
        self._responses = iter(responses)
        self.call_count = 0

    def __call__(self, _prompt: str) -> tuple[int, str]:
        self.call_count += 1
        return next(self._responses)


def _stub_reconcile_cli(
    registered_plan,
    monkeypatch: pytest.MonkeyPatch,
    invoker,
    *,
    extra_argv: list[str] | None = None,
) -> int:
    _bind_shell_review_invoker_stub(monkeypatch, invoker)
    monkeypatch.setattr(
        "plan_tool.cli.review_cmd._prompt_reuse_saved_review", lambda *a, **k: None
    )
    argv = ["reconcile-plan", "demo", "--no-walk", "--no-save"]
    if extra_argv:
        argv.extend(extra_argv)
    return main(registered_plan.argv(*argv))


_REFRESH_DRIFT_PLAN = (
    "---\n"
    "title: Demo Plan\n"
    "status: planning\n"
    "priority: medium\n"
    "steps:\n"
    "  - id: 1\n"
    "    title: First step\n"
    "    files:\n"
    "      - src/foo.py\n"
    "      - src/bar.py\n"
    "---\n"
    "# Demo Plan\n"
)

_REFRESH_ZERO_SPEND_PLAN = (
    "---\n"
    "title: No Files Plan\n"
    "status: planning\n"
    "priority: medium\n"
    "steps:\n"
    "  - id: 1\n"
    "    title: Doc-only step\n"
    "    detail: docs/details/step-1.md\n"
    "---\n"
    "# No Files Plan\n"
)

_MALFORMED_RECONCILE_REPLY = "no heading here\n"


def _ground_refresh_demo(registered_plan) -> None:
    from plan_tool.grounding import write_grounding

    plan_path = registered_plan.plans[0]
    plan = parse_plan(plan_path)
    write_grounding(
        plan_path,
        plan_fingerprint=compute_plan_fingerprint(plan_path),
        code_fingerprint=compute_code_fingerprint(
            plan, plan_path, registered_plan.root
        ),
    )


def _prepare_refresh_drift_demo(
    registered_plan,
    *,
    ground: bool = True,
    content_drift: bool = False,
    footprint_only: bool = False,
    zero_spend: bool = False,
) -> None:
    """Registered ``demo`` plan with refresh drift fixtures (see ``test_refresh``)."""
    root = registered_plan.root
    plan_path = registered_plan.plans[0]
    if zero_spend:
        # No declared ``files:`` → reconcile tail runs with empty buckets (no ``run_step``).
        plan_path.write_text(_REFRESH_ZERO_SPEND_PLAN, encoding="utf-8")
        detail = root / "docs" / "details" / "step-1.md"
        detail.parent.mkdir(parents=True, exist_ok=True)
        detail.write_text("# detail\n", encoding="utf-8")
        return
    plan_path.write_text(_REFRESH_DRIFT_PLAN, encoding="utf-8")
    src = root / "src"
    src.mkdir(parents=True, exist_ok=True)
    (src / "foo.py").write_text("foo = 1\n", encoding="utf-8")
    (src / "bar.py").write_text("bar = 2\n", encoding="utf-8")
    if footprint_only:
        text = plan_path.read_text(encoding="utf-8").replace(
            "      - src/bar.py\n",
            "",
        )
        plan_path.write_text(text, encoding="utf-8")
        if ground:
            _ground_refresh_demo(registered_plan)
        return
    if ground:
        _ground_refresh_demo(registered_plan)
    if content_drift:
        (src / "foo.py").write_text("foo = 99\n", encoding="utf-8")


def _bind_run_step_invoker_stub(
    monkeypatch: pytest.MonkeyPatch,
    invoker,
    *,
    logger_wrapper=None,
) -> None:
    """Inject ``invoker`` for logged ``--refresh`` ``detail-reconcile`` calls."""
    import plan_tool.launcher as launcher

    real_run_step = launcher.run_step

    def _run_with_invoker(plan_path, /, **kwargs):
        kwargs["invoker"] = invoker
        if logger_wrapper is not None and kwargs.get("run_logger") is not None:
            kwargs["run_logger"] = logger_wrapper(kwargs["run_logger"])
        return real_run_step(plan_path, **kwargs)

    monkeypatch.setattr(launcher, "run_step", _run_with_invoker)


def _stub_refresh_cli(
    registered_plan,
    monkeypatch: pytest.MonkeyPatch,
    invoker,
    *,
    command: str = "reconcile-plan",
    extra_argv: list[str] | None = None,
    prepare_drift: bool = True,
    name: str = "demo",
) -> int:
    if prepare_drift:
        _prepare_refresh_drift_demo(registered_plan, content_drift=True)
    _bind_run_step_invoker_stub(monkeypatch, invoker)
    argv = [command, name, "--refresh"]
    if extra_argv:
        argv.extend(extra_argv)
    return main(registered_plan.argv(*argv))


def _detail_reconcile_dispatch_recommendation(
    rec_id: str = "step1-heuristic",
) -> Recommendation:
    return Recommendation(
        id=rec_id,
        source="heuristic",
        severity="medium",
        step_id=1,
        title="Step 1 looks done",
        body="body",
        suggested_action=(
            "run `plan-tool detail demo --reconcile --step 1` to confirm"
        ),
    )


def _save_walk_with_detail_reconcile_rec(registered_plan, *, rec_id: str = "step1-heuristic") -> Path:
    return save_review(
        plan_slug="demo",
        plan_path=str(registered_plan.plans[0].relative_to(registered_plan.root)),
        repo_root=registered_plan.root,
        report_md="# Saved review",
        recommendations=[_detail_reconcile_dispatch_recommendation(rec_id)],
        now=datetime(2026, 1, 1, tzinfo=timezone.utc),
        kind="review",
    )


def _queue_walk_inputs(
    monkeypatch: pytest.MonkeyPatch, responses: list[str]
) -> None:
    it = iter(responses)

    def input_fn(prompt: str = "") -> str:
        try:
            return next(it)
        except StopIteration as exc:
            raise AssertionError(f"unexpected input prompt: {prompt!r}") from exc

    monkeypatch.setattr("builtins.input", input_fn)


def _bind_walk_recommendations_input_fn(
    monkeypatch: pytest.MonkeyPatch, responses: list[str]
) -> None:
    """Drive the TTY walk loop without reading pytest-captured stdin."""
    import plan_tool.cli.review_cmd as review_cmd_mod
    from plan_tool.review_walk import walk_recommendations as _real_walk

    it = iter(responses)

    def walk_input_fn(prompt: str = "") -> str:
        try:
            return next(it)
        except StopIteration as exc:
            raise AssertionError(f"unexpected walk prompt: {prompt!r}") from exc

    def _walk_with_input(saved, **kwargs):
        kwargs["input_fn"] = walk_input_fn
        return _real_walk(saved, **kwargs)

    monkeypatch.setattr(review_cmd_mod, "walk_recommendations", _walk_with_input)


def _read_reconcile_plan_walk_events(
    repo_root: Path, slug: str, *, latest: bool = False
) -> list[dict]:
    walk_logs: list[tuple[Path, list[dict]]] = []
    for path in _reconcile_run_log_paths(repo_root, slug):
        events = read_run_events(path)
        starts = [e for e in events if e.get("event") == "run_start"]
        if starts and starts[0].get("command") == "reconcile-plan-walk":
            walk_logs.append((path, events))
    assert walk_logs, "expected at least one reconcile-plan-walk JSONL"
    if not latest:
        assert len(walk_logs) == 1, (
            f"expected one reconcile-plan-walk JSONL, found {walk_logs!r}"
        )
        return walk_logs[0][1]
    _path, events = max(walk_logs, key=lambda pair: pair[0].stat().st_mtime)
    return events


def _stub_walk_detail_reconcile_cli(
    registered_plan,
    monkeypatch: pytest.MonkeyPatch,
    invoker,
    *,
    walk_input_responses: list[str] | None = None,
    reuse_input_responses: list[str] | None = None,
    logger_wrapper=None,
    seed_detail_reconcile_reuse: bool = False,
) -> int:
    walk_path = _save_walk_with_detail_reconcile_rec(registered_plan)
    if seed_detail_reconcile_reuse:
        save_review(
            plan_slug="demo",
            plan_path=str(
                registered_plan.plans[0].relative_to(registered_plan.root)
            ),
            repo_root=registered_plan.root,
            report_md="prior detail-reconcile",
            recommendations=[],
            kind="detail-reconcile",
            step_id=1,
            now=datetime(2026, 1, 2, tzinfo=timezone.utc),
        )
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    _bind_walk_recommendations_input_fn(
        monkeypatch, walk_input_responses if walk_input_responses is not None else [""]
    )
    if reuse_input_responses:
        _queue_walk_inputs(monkeypatch, reuse_input_responses)
    _bind_run_step_invoker_stub(
        monkeypatch, invoker, logger_wrapper=logger_wrapper
    )
    return main(
        registered_plan.argv(
            "reconcile-plan-walk", "demo", "--id", walk_path.stem
        )
    )


def _latest_saved_review(plan_path: Path, repo_root: Path):
    from plan_tool.review_persistence import list_saved_reviews, load_review

    paths = list_saved_reviews("demo", repo_root, plan_path=plan_path)
    assert paths
    return load_review(paths[0])


class TestReconcilePlanCmdRunLogReceipts:
    """``reconcile-plan`` via ``main`` records redacted receipts on the slug JSONL."""

    def test_invoke_nonzero_semantic_review_emits_reconcile_plan_receipt_and_written_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "SECRET-SEMANTIC"  # pragma: allowlist secret
        reply = sentinel + "\n"
        invoker = _tuple_invoker(3, reply)

        original_receipt = RunLogWriter.model_failure_receipt

        def block_receipt(self, **_kwargs):
            raise OSError("blocked")

        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", block_receipt)
        baseline_rc = _stub_reconcile_cli(registered_plan, monkeypatch, invoker)
        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", original_receipt)

        rc = _stub_reconcile_cli(registered_plan, monkeypatch, invoker)
        assert rc == baseline_rc == 0

        events = _read_reconcile_cmd_events(
            registered_plan.root, "demo", latest=True
        )
        receipts = _receipts(events)
        assert len(receipts) == 1
        receipt = receipts[0]
        assert receipt["phase"] == "reconcile_plan"
        assert receipt["reason"] == "invoke"
        assert receipt["sidecar_disposition"] == "written"
        assert receipt["sidecar_path"].startswith(
            ".plan-tool/parse-failures/demo/"
        )
        assert "reconcile-plan-attempt1" in receipt["sidecar_path"]
        sidecar = registered_plan.root / receipt["sidecar_path"]
        assert sidecar.read_text(encoding="utf-8") == reply
        assert receipt["response_bytes"] == len(reply.encode("utf-8"))
        assert receipt["response_sha256"] == hashlib.sha256(
            reply.encode("utf-8")
        ).hexdigest()
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_empty_strip_semantic_review_emits_empty_reason_with_whitespace_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        payload = " \t\n"
        _stub_reconcile_cli(registered_plan, monkeypatch, _tuple_invoker(0, payload))

        [receipt] = _receipts(_read_reconcile_cmd_events(registered_plan.root, "demo"))
        assert receipt["reason"] == "empty"
        assert receipt["sidecar_disposition"] == "written"
        assert (registered_plan.root / receipt["sidecar_path"]).read_bytes() == (
            payload.encode("utf-8")
        )

    def test_length_zero_stdout_semantic_review_emits_no_response_without_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "ZERO-LENGTH-MUST-NOT-APPEAR"
        _stub_reconcile_cli(
            registered_plan, monkeypatch, _tuple_invoker(0, "")
        )

        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["reason"] == "empty"
        assert receipt["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_semantic_invoker_raised_emits_receipt_without_exception_text_in_jsonl(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "RECONCILE-CLI-SECRET"  # pragma: allowlist secret

        def boom(_prompt: str) -> tuple[int, str]:
            raise RuntimeError(secret)

        original_receipt = RunLogWriter.model_failure_receipt

        def block_receipt(self, **_kwargs):
            raise OSError("blocked")

        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", block_receipt)
        baseline_rc = _stub_reconcile_cli(registered_plan, monkeypatch, boom)
        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", original_receipt)

        rc = _stub_reconcile_cli(registered_plan, monkeypatch, boom)
        assert rc == baseline_rc == 1

        events = _read_reconcile_cmd_events(
            registered_plan.root, "demo", latest=True
        )
        [receipt] = _receipts(events)
        assert receipt["reason"] == "invoker-raised"
        assert receipt["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)
        _assert_no_rejected_text_in_jsonl(events, secret)

    def test_successful_semantic_review_emits_no_model_failure_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _stub_reconcile_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(0, _SEMANTIC_FINDING_STDOUT),
        )
        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        assert _receipts(events) == []
        assert not _sidecar_files(registered_plan.root)

    def test_lessons_invoke_empty_stdout_emits_reconcile_plan_lessons_no_response(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        invoker = _two_call_invoker(
            (0, _SEMANTIC_FINDING_STDOUT),
            (0, ""),
        )
        rc = _stub_reconcile_cli(
            registered_plan,
            monkeypatch,
            invoker,
            extra_argv=["--lessons"],
        )
        assert rc == 0

        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        lessons = [
            r for r in _receipts(events) if r["phase"] == "reconcile_plan_lessons"
        ]
        assert len(lessons) == 1
        assert lessons[0]["reason"] == "invoke"
        assert lessons[0]["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)
        _assert_no_rejected_text_in_jsonl(events, "LESSON-EMPTY")

    def test_lessons_whitespace_only_stdout_retains_written_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        payload = " \n"
        invoker = _two_call_invoker(
            (0, _SEMANTIC_FINDING_STDOUT),
            (0, payload),
        )
        rc = _stub_reconcile_cli(
            registered_plan,
            monkeypatch,
            invoker,
            extra_argv=["--lessons"],
        )
        assert rc == 0

        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        [receipt] = [
            r for r in _receipts(events) if r["phase"] == "reconcile_plan_lessons"
        ]
        assert receipt["reason"] == "invoke"
        assert receipt["sidecar_disposition"] == "written"
        assert (registered_plan.root / receipt["sidecar_path"]).read_bytes() == (
            payload.encode("utf-8")
        )

    def test_lessons_parse_failure_emits_parse_reason_with_written_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        bad = "not json"

        def make_invoker():
            return _two_call_invoker(
                (0, _SEMANTIC_FINDING_STDOUT),
                (0, bad),
            )

        original_receipt = RunLogWriter.model_failure_receipt

        def run_saved(*, block_receipt: bool) -> tuple[int, object]:
            if block_receipt:
                monkeypatch.setattr(
                    RunLogWriter,
                    "model_failure_receipt",
                    lambda self, **_kw: (_ for _ in ()).throw(OSError("blocked")),
                )
            else:
                monkeypatch.setattr(
                    RunLogWriter, "model_failure_receipt", original_receipt
                )
            _bind_shell_review_invoker_stub(monkeypatch, make_invoker())
            monkeypatch.setattr(
                "plan_tool.cli.review_cmd._prompt_reuse_saved_review",
                lambda *a, **k: None,
            )
            return main(
                registered_plan.argv(
                    "reconcile-plan", "demo", "--no-walk", "--lessons"
                )
            )

        success_rc = run_saved(block_receipt=False)
        parse_saved = _latest_saved_review(
            registered_plan.plans[0], registered_plan.root
        )

        # Fresh repo state for baseline — new tmp would be ideal; wipe reports.
        from plan_tool.review_persistence import plan_reports_dir

        for path in list(plan_reports_dir(registered_plan.plans[0]).glob("*.json")):
            path.unlink()

        baseline_rc = run_saved(block_receipt=True)
        baseline_saved = _latest_saved_review(
            registered_plan.plans[0], registered_plan.root
        )

        assert success_rc == baseline_rc == 0
        assert (
            parse_saved.report_md,
            [(r.id, r.title) for r in parse_saved.recommendations],
        ) == (
            baseline_saved.report_md,
            [(r.id, r.title) for r in baseline_saved.recommendations],
        )

        lessons_receipts = [
            r
            for r in _all_cmd_receipts(registered_plan.root, "demo")
            if r["phase"] == "reconcile_plan_lessons"
        ]
        assert len(lessons_receipts) == 1
        receipt = lessons_receipts[0]
        assert receipt["reason"] == "parse"
        assert (registered_plan.root / receipt["sidecar_path"]).read_text() == bad

    def test_lessons_invoker_raised_still_exits_zero_with_lessons_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "LESSONS-CLI-RAISE"  # pragma: allowlist secret

        calls = [0]

        def invoker(_prompt: str) -> tuple[int, str]:
            calls[0] += 1
            if calls[0] == 1:
                return (0, _SEMANTIC_FINDING_STDOUT)
            raise RuntimeError(secret)

        rc = _stub_reconcile_cli(
            registered_plan,
            monkeypatch,
            invoker,
            extra_argv=["--lessons"],
        )
        assert rc == 0

        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        semantic = [r for r in _receipts(events) if r["phase"] == "reconcile_plan"]
        lessons = [
            r for r in _receipts(events) if r["phase"] == "reconcile_plan_lessons"
        ]
        assert semantic == []
        assert len(lessons) == 1
        assert lessons[0]["reason"] == "invoker-raised"
        assert lessons[0]["sidecar_disposition"] == "no-response"
        _assert_no_rejected_text_in_jsonl(events, secret)

    def test_successful_semantic_and_parseable_lessons_emit_no_receipts(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        invoker = _two_call_invoker(
            (0, _SEMANTIC_FINDING_STDOUT),
            (0, _LESSONS_JSON_OK),
        )
        rc = _stub_reconcile_cli(
            registered_plan,
            monkeypatch,
            invoker,
            extra_argv=["--lessons"],
        )
        assert rc == 0
        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        assert _receipts(events) == []
        assert not _sidecar_files(registered_plan.root)

    def test_sidecar_write_failed_emits_write_failed_without_changing_saved_review(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from plan_tool.model_response_sidecar import durable_write_bytes as real_write

        def run(*, sidecar_fails: bool) -> tuple[int, object]:
            if sidecar_fails:
                monkeypatch.setattr(
                    "plan_tool.model_response_sidecar.durable_write_bytes",
                    lambda *_a, **_k: (_ for _ in ()).throw(OSError("disk full")),
                )
            else:
                monkeypatch.setattr(
                    "plan_tool.model_response_sidecar.durable_write_bytes",
                    real_write,
                )
            _bind_shell_review_invoker_stub(
                monkeypatch, _tuple_invoker(3, "partial\n")
            )
            monkeypatch.setattr(
                "plan_tool.cli.review_cmd._prompt_reuse_saved_review",
                lambda *a, **k: None,
            )
            return main(
                registered_plan.argv("reconcile-plan", "demo", "--no-walk")
            )

        rc_ok = run(sidecar_fails=False)
        saved_ok = _latest_saved_review(
            registered_plan.plans[0], registered_plan.root
        )

        from plan_tool.review_persistence import plan_reports_dir

        for path in list(plan_reports_dir(registered_plan.plans[0]).glob("*.json")):
            path.unlink()

        rc_fail = run(sidecar_fails=True)
        saved_fail = _latest_saved_review(
            registered_plan.plans[0], registered_plan.root
        )

        assert rc_ok == rc_fail == 0
        assert saved_ok.report_md == saved_fail.report_md

        events = _read_reconcile_cmd_events(
            registered_plan.root, "demo", latest=True
        )
        [receipt] = _receipts(events)
        assert receipt["sidecar_disposition"] == "write-failed"
        assert receipt.get("sidecar_path") is None

    def test_receipt_write_oserror_warns_without_changing_saved_review(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        original_receipt = RunLogWriter.model_failure_receipt

        def run(*, block_receipt: bool) -> tuple[int, object]:
            if block_receipt:
                monkeypatch.setattr(
                    RunLogWriter,
                    "model_failure_receipt",
                    lambda self, **_kw: (_ for _ in ()).throw(OSError("log")),
                )
            else:
                monkeypatch.setattr(
                    RunLogWriter, "model_failure_receipt", original_receipt
                )
            _bind_shell_review_invoker_stub(monkeypatch, _tuple_invoker(0, ""))
            monkeypatch.setattr(
                "plan_tool.cli.review_cmd._prompt_reuse_saved_review",
                lambda *a, **k: None,
            )
            return main(
                registered_plan.argv("reconcile-plan", "demo", "--no-walk")
            )

        rc_logged = run(block_receipt=False)
        saved_logged = _latest_saved_review(
            registered_plan.plans[0], registered_plan.root
        )

        from plan_tool.review_persistence import plan_reports_dir

        for path in list(plan_reports_dir(registered_plan.plans[0]).glob("*.json")):
            path.unlink()

        rc_blocked = run(block_receipt=True)
        saved_blocked = _latest_saved_review(
            registered_plan.plans[0], registered_plan.root
        )
        err = capsys.readouterr().err

        assert rc_logged == rc_blocked == 0
        assert saved_logged.report_md == saved_blocked.report_md
        assert "warning: could not record model failure receipt" in err

    @pytest.mark.parametrize(
        "phase, invoker_factory",
        [
            (
                "reconcile_plan",
                lambda: _tuple_invoker(3, "semantic-body"),
            ),
            (
                "reconcile_plan_lessons",
                lambda: _two_call_invoker(
                    (0, _SEMANTIC_FINDING_STDOUT),
                    (1, "lesson-body"),
                ),
            ),
        ],
    )
    def test_sidecar_store_completes_before_model_failure_receipt_on_semantic_and_lessons_paths(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        phase: str,
        invoker_factory,
    ) -> None:
        seen: list[list[str]] = []
        original = RunLogWriter.model_failure_receipt
        invoker = invoker_factory()
        extra = ["--lessons"] if phase == "reconcile_plan_lessons" else []

        def spy(self, **kwargs):
            seen.append(
                [
                    p.read_text(encoding="utf-8")
                    for p in _sidecar_files(registered_plan.root)
                ]
            )
            return original(self, **kwargs)

        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", spy)
        _stub_reconcile_cli(
            registered_plan, monkeypatch, invoker, extra_argv=extra
        )
        assert seen and seen[0] and seen[0][0] in ("semantic-body", "lesson-body")

    def test_jsonl_never_contains_rejected_reply_text_semantic_and_lessons(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sem = "JSONL-SEMANTIC-SENTINEL"
        les = "JSONL-LESSON-SENTINEL"
        invoker = _two_call_invoker(
            (3, sem + "\n"),
            (0, les),
        )
        _stub_reconcile_cli(
            registered_plan,
            monkeypatch,
            invoker,
            extra_argv=["--lessons"],
        )
        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        _assert_no_rejected_text_in_jsonl(events, sem)
        _assert_no_rejected_text_in_jsonl(events, les)

    def test_dry_run_creates_no_run_log(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            review,
            "shell_review_invoker",
            lambda _p: (_ for _ in ()).throw(
                AssertionError("dry-run must not call the model")
            ),
        )
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--dry-run"))
        assert rc == 0
        assert not (registered_plan.root / ".plan-tool" / "runs").exists()

    def test_saved_review_reuse_does_not_call_shell_review_invoker(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import plan_tool.cli.review_cmd as review_cmd

        saved_path = _save_direct_walk_sidecar(
            registered_plan,
            timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            rec_id="reuse",
        )
        monkeypatch.setattr(
            review_cmd,
            "_prompt_reuse_saved_review",
            lambda *a, **k: saved_path,
        )

        def must_not_call(_prompt: str) -> tuple[int, str]:
            raise AssertionError("saved-review reuse must not call shell_review_invoker")

        _bind_shell_review_invoker_stub(monkeypatch, must_not_call)
        rc = main(
            registered_plan.argv("reconcile-plan", "demo", "--no-walk", "--no-save")
        )
        assert rc == 0
        if _reconcile_run_log_paths(registered_plan.root, "demo"):
            events = _read_reconcile_cmd_events(registered_plan.root, "demo")
            assert _receipts(events) == []


class TestReconcilePlanRefreshCmdRunLogReceipts:
    """``reconcile-plan --refresh`` via ``main`` records ``detail-reconcile`` receipts."""

    def test_refresh_invoke_nonzero_emits_one_claude_call_invoke_receipt_with_written_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "SECRET-REFRESH-INVOKE"  # pragma: allowlist secret
        reply = sentinel + "\n"
        rc = _stub_refresh_cli(
            registered_plan, monkeypatch, _tuple_invoker(3, reply)
        )
        assert rc == 0

        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        receipts = _receipts(events)
        assert len(receipts) == 1
        receipt = receipts[0]
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == "invoke"
        assert receipt["sidecar_disposition"] == "written"
        assert receipt["sidecar_path"].startswith(
            ".plan-tool/parse-failures/_run/demo/"
        )
        sidecar = registered_plan.root / receipt["sidecar_path"]
        assert sidecar.read_text(encoding="utf-8") == reply
        assert receipt["response_bytes"] == len(reply.encode("utf-8"))
        assert receipt["response_sha256"] == hashlib.sha256(
            reply.encode("utf-8")
        ).hexdigest()
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_refresh_invoker_raised_emits_invoker_raised_no_response_without_jsonl_secret(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "REFRESH-CLI-RAISE"  # pragma: allowlist secret

        def boom(_prompt: str) -> tuple[int, str]:
            raise RuntimeError(secret)

        rc = _stub_refresh_cli(registered_plan, monkeypatch, boom)
        assert rc != 0

        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == "invoker-raised"
        assert receipt["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)
        _assert_no_rejected_text_in_jsonl(events, secret)

    def test_refresh_malformed_findings_exit_zero_emits_malformed_findings_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        reply = _MALFORMED_RECONCILE_REPLY
        rc = _stub_refresh_cli(
            registered_plan, monkeypatch, _tuple_invoker(0, reply)
        )
        assert rc == 0

        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == "malformed-findings"
        assert receipt["sidecar_disposition"] == "written"
        assert (
            registered_plan.root / receipt["sidecar_path"]
        ).read_text(encoding="utf-8") == reply

    @pytest.mark.parametrize(
        "rc, reason", [(3, "invoke"), (0, "malformed-findings")]
    )
    def test_refresh_length_zero_reply_emits_no_response_without_sidecar(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        rc: int,
        reason: str,
    ) -> None:
        _stub_refresh_cli(
            registered_plan, monkeypatch, _tuple_invoker(rc, "")
        )

        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == reason
        assert receipt["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)

    def test_refresh_usable_findings_emit_no_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        rc = _stub_refresh_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(0, _USABLE_FINDINGS_STDOUT),
        )
        assert rc == 0
        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        assert _receipts(events) == []
        assert not _sidecar_files(registered_plan.root)

    def test_review_refresh_alias_emits_same_receipt_shape_as_reconcile_plan(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "REFRESH-ALIAS-SECRET"  # pragma: allowlist secret
        reply = sentinel + "\n"
        rc = _stub_refresh_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(3, reply),
            command="review",
        )
        assert rc == 0
        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == "invoke"
        assert receipt["sidecar_disposition"] == "written"
        assert receipt["sidecar_path"].startswith(
            ".plan-tool/parse-failures/_run/demo/"
        )
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_refresh_no_drift_creates_no_run_log_jsonl(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _prepare_refresh_drift_demo(registered_plan, ground=True)

        def must_not_run(_prompt: str) -> tuple[int, str]:
            raise AssertionError("invoker must not run on no-drift refresh")

        _bind_run_step_invoker_stub(monkeypatch, must_not_run)
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        assert rc == 0
        assert _reconcile_run_log_paths(registered_plan.root, "demo") == []

    def test_refresh_footprint_only_restamp_creates_no_run_log_jsonl(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _prepare_refresh_drift_demo(registered_plan, footprint_only=True)

        def must_not_run(_prompt: str) -> tuple[int, str]:
            raise AssertionError("invoker must not run on footprint-only restamp")

        _bind_run_step_invoker_stub(monkeypatch, must_not_run)
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        assert rc == 0
        assert _reconcile_run_log_paths(registered_plan.root, "demo") == []

    def test_refresh_zero_spend_reconcile_tail_creates_no_run_log_jsonl(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _prepare_refresh_drift_demo(registered_plan, zero_spend=True)

        def must_not_run(_prompt: str) -> tuple[int, str]:
            raise AssertionError("invoker must not run when reconcile buckets are empty")

        _bind_run_step_invoker_stub(monkeypatch, must_not_run)
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        assert rc == 0
        assert _reconcile_run_log_paths(registered_plan.root, "demo") == []

    @pytest.mark.parametrize("spelling", ["demo", "1-demo", "1-demo.md"])
    def test_refresh_logs_under_the_plans_canonical_slug_whatever_spelling_was_typed(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch, spelling: str
    ) -> None:
        """One plan, one run folder. The CLI accepts a slug, a filename stem or a
        filename for the same plan; the log folder must not follow the spelling,
        or ``runs``, the in-flight view and the in-flight slot split one plan in
        two (BACKLOG #564)."""
        rc = _stub_refresh_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(3, "no findings\n"),
            name=spelling,
        )
        assert rc == 0
        runs = registered_plan.root / ".plan-tool" / "runs"
        assert sorted(p.name for p in runs.iterdir()) == ["demo"]

    def test_refresh_dry_run_with_drift_makes_no_backend_call_and_writes_no_log(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """``--dry-run`` means no spend: the backend is never invoked, so there is no
        run log, no receipt, and no sidecar. (Before 2026-12-21 a drifted
        ``--refresh --dry-run`` reconciled and wrote a receipt anyway.)"""
        calls: list[object] = []

        def _forbidden_invoker(*args, **kwargs):
            calls.append((args, kwargs))
            raise AssertionError("--refresh --dry-run must not invoke the backend")

        rc = _stub_refresh_cli(
            registered_plan,
            monkeypatch,
            _forbidden_invoker,
            extra_argv=["--dry-run"],
        )
        assert rc == 0
        assert calls == []
        assert _reconcile_run_log_paths(registered_plan.root, "demo") == []
        assert not _sidecar_files(registered_plan.root)
        assert "Dry run: 'demo'" in capsys.readouterr().out

    def test_refresh_incomplete_logger_emits_no_sidecar_nor_receipt(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sentinel = "INCOMPLETE-REFRESH-LOGGER"  # pragma: allowlist secret
        invoker = _tuple_invoker(3, sentinel + "\n")
        _prepare_refresh_drift_demo(registered_plan, content_drift=True)
        _bind_run_step_invoker_stub(
            monkeypatch,
            invoker,
            logger_wrapper=lambda w: _IdentityOverrideLogger(w, "run_id"),
        )
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        out_logged = capsys.readouterr().out
        assert rc == 0
        assert _reconcile_run_log_paths(registered_plan.root, "demo")
        events = _read_reconcile_cmd_events(registered_plan.root, "demo")
        assert _receipts(events) == []
        assert not _sidecar_files(registered_plan.root)

        _prepare_refresh_drift_demo(registered_plan, content_drift=True)
        _bind_run_step_invoker_stub(monkeypatch, invoker)
        rc_baseline = main(
            registered_plan.argv("reconcile-plan", "demo", "--refresh")
        )
        out_baseline = capsys.readouterr().out
        assert rc_baseline == rc
        assert out_baseline == out_logged

    def test_refresh_receipt_oserror_leaves_exit_code_unchanged(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sentinel = "REFRESH-RECEIPT-OSERROR"  # pragma: allowlist secret
        invoker = _tuple_invoker(3, sentinel + "\n")
        original_receipt = RunLogWriter.model_failure_receipt

        def block_receipt(self, **_kwargs):
            raise OSError("blocked")

        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", block_receipt)
        baseline_rc = _stub_refresh_cli(registered_plan, monkeypatch, invoker)
        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", original_receipt)

        rc = _stub_refresh_cli(registered_plan, monkeypatch, invoker)
        err = capsys.readouterr().err
        assert rc == baseline_rc == 0
        assert "warning: could not record model failure receipt" in err
        events = _read_reconcile_cmd_events(
            registered_plan.root, "demo", latest=True
        )
        assert len(_receipts(events)) == 1
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_refresh_sidecar_store_completes_before_model_failure_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        body = "refresh-sidecar-order-body\n"
        seen: list[list[str]] = []
        original = RunLogWriter.model_failure_receipt

        def spy(self, **kwargs):
            seen.append(
                [
                    p.read_text(encoding="utf-8")
                    for p in _sidecar_files(registered_plan.root)
                ]
            )
            return original(self, **kwargs)

        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", spy)
        _stub_refresh_cli(
            registered_plan, monkeypatch, _tuple_invoker(3, body)
        )
        assert seen and seen[0] and seen[0][0] == body


class TestReconcilePlanWalkCmdRunLogReceipts:
    """Standalone ``reconcile-plan-walk`` records ``detail-reconcile`` receipts."""

    def test_walk_invoke_nonzero_emits_one_claude_call_invoke_receipt_with_written_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "SECRET-WALK-INVOKE"  # pragma: allowlist secret
        reply = sentinel + "\n"
        rc = _stub_walk_detail_reconcile_cli(
            registered_plan, monkeypatch, _tuple_invoker(3, reply)
        )
        assert rc == 0

        events = _read_reconcile_plan_walk_events(registered_plan.root, "demo")
        receipts = _receipts(events)
        assert len(receipts) == 1
        receipt = receipts[0]
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == "invoke"
        assert receipt["sidecar_disposition"] == "written"
        assert receipt["sidecar_path"].startswith(
            ".plan-tool/parse-failures/_run/demo/"
        )
        sidecar = registered_plan.root / receipt["sidecar_path"]
        assert sidecar.read_text(encoding="utf-8") == reply
        assert receipt["response_bytes"] == len(reply.encode("utf-8"))
        assert receipt["response_sha256"] == hashlib.sha256(
            reply.encode("utf-8")
        ).hexdigest()
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_walk_invoker_raised_emits_invoker_raised_no_response_without_jsonl_secret(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "WALK-CLI-RAISE"  # pragma: allowlist secret

        def boom(_prompt: str) -> tuple[int, str]:
            raise RuntimeError(secret)

        rc = _stub_walk_detail_reconcile_cli(
            registered_plan,
            monkeypatch,
            boom,
            walk_input_responses=["", "s"],
        )
        assert rc == 0

        events = _read_reconcile_plan_walk_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == "invoker-raised"
        assert receipt["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)
        _assert_no_rejected_text_in_jsonl(events, secret)

    def test_walk_malformed_findings_exit_zero_emits_malformed_findings_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        reply = _MALFORMED_RECONCILE_REPLY
        rc = _stub_walk_detail_reconcile_cli(
            registered_plan, monkeypatch, _tuple_invoker(0, reply)
        )
        assert rc == 0

        events = _read_reconcile_plan_walk_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == "malformed-findings"
        assert receipt["sidecar_disposition"] == "written"
        assert (
            registered_plan.root / receipt["sidecar_path"]
        ).read_text(encoding="utf-8") == reply

    @pytest.mark.parametrize(
        "rc, reason", [(3, "invoke"), (0, "malformed-findings")]
    )
    def test_walk_length_zero_reply_emits_no_response_without_sidecar(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        rc: int,
        reason: str,
    ) -> None:
        _stub_walk_detail_reconcile_cli(
            registered_plan, monkeypatch, _tuple_invoker(rc, "")
        )

        events = _read_reconcile_plan_walk_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "claude_call"
        assert receipt["reason"] == reason
        assert receipt["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)

    def test_walk_whitespace_only_reply_writes_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        reply = "   \n"
        _stub_walk_detail_reconcile_cli(
            registered_plan, monkeypatch, _tuple_invoker(0, reply)
        )

        events = _read_reconcile_plan_walk_events(registered_plan.root, "demo")
        [receipt] = _receipts(events)
        assert receipt["reason"] == "malformed-findings"
        assert receipt["sidecar_disposition"] == "written"
        assert (registered_plan.root / receipt["sidecar_path"]).read_bytes() == (
            reply.encode("utf-8")
        )

    def test_walk_incomplete_logger_emits_no_sidecar_nor_receipt(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sentinel = "INCOMPLETE-WALK-LOGGER"  # pragma: allowlist secret
        invoker = _tuple_invoker(3, sentinel + "\n")
        _bind_run_step_invoker_stub(
            monkeypatch,
            invoker,
            logger_wrapper=lambda w: _IdentityOverrideLogger(w, "run_id"),
        )
        walk_path = _save_walk_with_detail_reconcile_rec(registered_plan)
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        _bind_walk_recommendations_input_fn(monkeypatch, [""])
        rc_logged = main(
            registered_plan.argv(
                "reconcile-plan-walk", "demo", "--id", walk_path.stem
            )
        )
        out_logged = capsys.readouterr().out
        assert rc_logged == 0
        walk_logs = [
            p
            for p in _reconcile_run_log_paths(registered_plan.root, "demo")
            if read_run_events(p)[0].get("command") == "reconcile-plan-walk"
        ]
        assert walk_logs
        events = _read_reconcile_plan_walk_events(registered_plan.root, "demo")
        assert _receipts(events) == []
        assert not _sidecar_files(registered_plan.root)

        walk_path = _save_walk_with_detail_reconcile_rec(
            registered_plan, rec_id="step1-baseline"
        )
        _bind_run_step_invoker_stub(monkeypatch, invoker)
        _bind_walk_recommendations_input_fn(monkeypatch, [""])
        rc_baseline = main(
            registered_plan.argv(
                "reconcile-plan-walk", "demo", "--id", walk_path.stem
            )
        )
        out_baseline = capsys.readouterr().out
        assert rc_baseline == rc_logged
        assert out_baseline == out_logged

    def test_walk_usable_findings_emit_no_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        rc = _stub_walk_detail_reconcile_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(0, _USABLE_FINDINGS_STDOUT),
            walk_input_responses=["", "s"],
        )
        assert rc == 0
        events = _read_reconcile_plan_walk_events(registered_plan.root, "demo")
        assert _receipts(events) == []
        assert not _sidecar_files(registered_plan.root)

    def test_walk_saved_detail_reconcile_reuse_emits_no_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import plan_tool.launcher as launcher

        def must_not_call(*_args, **_kwargs):
            raise AssertionError("saved detail-reconcile reuse must not call run_step")

        monkeypatch.setattr(launcher, "run_step", must_not_call)
        rc = _stub_walk_detail_reconcile_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(3, "must-not-run\n"),
            walk_input_responses=[""],
            reuse_input_responses=["y"],
            seed_detail_reconcile_reuse=True,
        )
        assert rc == 0
        events = _read_reconcile_plan_walk_events(registered_plan.root, "demo")
        assert _receipts(events) == []

    def test_walk_receipt_oserror_leaves_exit_code_unchanged(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sentinel = "WALK-RECEIPT-OSERROR"  # pragma: allowlist secret
        invoker = _tuple_invoker(3, sentinel + "\n")
        original_receipt = RunLogWriter.model_failure_receipt

        def block_receipt(self, **_kwargs):
            raise OSError("blocked")

        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", block_receipt)
        baseline_rc = _stub_walk_detail_reconcile_cli(
            registered_plan, monkeypatch, invoker
        )
        monkeypatch.setattr(RunLogWriter, "model_failure_receipt", original_receipt)

        rc = _stub_walk_detail_reconcile_cli(
            registered_plan, monkeypatch, invoker
        )
        err = capsys.readouterr().err
        assert rc == baseline_rc == 0
        assert "warning: could not record model failure receipt" in err
        events = _read_reconcile_plan_walk_events(
            registered_plan.root, "demo", latest=True
        )
        assert len(_receipts(events)) == 1
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_reconcile_plan_inline_walk_creates_no_reconcile_plan_walk_jsonl(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from plan_tool.review_walk import WalkResult

        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd._prompt_reuse_saved_review",
            lambda *a, **k: None,
        )
        _bind_shell_review_invoker_stub(
            monkeypatch, _tuple_invoker(0, _SEMANTIC_FINDING_STDOUT)
        )

        def inline_walk(saved, **kwargs):
            assert kwargs.get("action_fn") is not None
            return WalkResult(answered=0, quit_early=False)

        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.walk_recommendations", inline_walk
        )
        rc = main(registered_plan.argv("reconcile-plan", "demo"))
        assert rc == 0
        runs_root = registered_plan.root / ".plan-tool" / "runs"
        assert runs_root.exists()
        commands: list[str] = []
        for path in runs_root.rglob("*.jsonl"):
            for event in read_run_events(path):
                if event.get("event") == "run_start":
                    commands.append(event["command"])
        assert commands
        assert all(cmd == "reconcile-plan" for cmd in commands)
        assert "reconcile-plan-walk" not in commands


class TestVerifyAllCmdRunLogReceipts:
    """Logged ``verify-all`` via ``main`` records redacted rollup and deep bullet receipts."""

    def test_mode_invoke_nonzero_emits_review_sweep_receipt_and_plan_slug_sidecar(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "SECRET-SWEEP"  # pragma: allowlist secret
        invoker = _tuple_invoker(3, sentinel + "\n")
        rc = _stub_verify_all_mode_cli(registered_plan, monkeypatch, invoker)
        assert rc == 0

        events = _read_reconcile_cmd_events(
            registered_plan.root, "sweep", latest=True
        )
        receipts = _receipts(events)
        assert len(receipts) == 1
        receipt = receipts[0]
        assert receipt["phase"] == "review_sweep"
        assert receipt["reason"] == "invoke"
        assert receipt["attempt"] == 1
        assert receipt["sidecar_disposition"] == "written"
        path = receipt["sidecar_path"]
        assert path.startswith(".plan-tool/parse-failures/sweep/")
        assert "verify-all-step" in path and "attempt1" in path
        assert "_run/" not in path
        assert (registered_plan.root / path).read_text(encoding="utf-8") == (
            sentinel + "\n"
        )
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_mode_malformed_exit_zero_emits_malformed_findings_review_sweep(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        reply = "MALFORMED-MODE-SENTINEL\n"  # pragma: allowlist secret
        _stub_verify_all_mode_cli(
            registered_plan, monkeypatch, _tuple_invoker(0, reply)
        )

        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "review_sweep"
        assert receipt["reason"] == "malformed-findings"
        assert (registered_plan.root / receipt["sidecar_path"]).read_text(
            encoding="utf-8"
        ) == reply
        _assert_no_rejected_text_in_jsonl(events, "MALFORMED-MODE-SENTINEL")

    def test_mode_invoker_raised_emits_invoker_raised_without_secret_in_jsonl(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "VERIFY-ALL-CLI-SECRET"  # pragma: allowlist secret

        def boom(_prompt: str) -> tuple[int, str]:
            raise RuntimeError(secret)

        rc = _stub_verify_all_mode_cli(registered_plan, monkeypatch, boom)
        assert rc == 1

        events = _read_reconcile_cmd_events(
            registered_plan.root, "sweep", latest=True
        )
        [receipt] = _receipts(events)
        assert receipt["phase"] == "review_sweep"
        assert receipt["reason"] == "invoker-raised"
        assert receipt["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)
        _assert_no_rejected_text_in_jsonl(events, secret)

    def test_rollup_invoke_nonzero_emits_verify_rollup_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "ROLLUP-INVOKE"  # pragma: allowlist secret
        _stub_verify_all_rollup_cli(
            registered_plan, monkeypatch, _tuple_invoker(3, sentinel + "\n")
        )

        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "verify_rollup"
        assert receipt["reason"] == "invoke"
        assert receipt["attempt"] == 1
        starts = [e for e in events if e.get("event") == "run_start"]
        assert starts and starts[0]["command"] == "verify-all"
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_rollup_malformed_exit_zero_emits_verify_rollup_malformed_findings(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        reply = "MALFORMED-ROLLUP-SENTINEL\n"  # pragma: allowlist secret
        _stub_verify_all_rollup_cli(
            registered_plan, monkeypatch, _tuple_invoker(0, reply)
        )

        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        [receipt] = _receipts(events)
        assert (receipt["phase"], receipt["reason"]) == (
            "verify_rollup",
            "malformed-findings",
        )
        _assert_no_rejected_text_in_jsonl(events, "MALFORMED-ROLLUP-SENTINEL")

    def test_rollup_invoker_raised_emits_verify_rollup_invoker_raised(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "ROLLUP-RAISE"  # pragma: allowlist secret

        def boom(_prompt: str) -> tuple[int, str]:
            raise RuntimeError(secret)

        rc = _stub_verify_all_rollup_cli(registered_plan, monkeypatch, boom)
        assert rc == 1

        events = _read_reconcile_cmd_events(
            registered_plan.root, "sweep", latest=True
        )
        [receipt] = _receipts(events)
        assert receipt["phase"] == "verify_rollup"
        assert receipt["reason"] == "invoker-raised"
        _assert_no_rejected_text_in_jsonl(events, secret)

    def test_usable_findings_emit_no_model_failure_receipt_mode_and_rollup(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        for reply in (_NONE_FINDINGS_STDOUT, _USABLE_FINDINGS_STDOUT):
            _register_sweep_plan(registered_plan)
            _bind_launcher_invoker_stub(
                monkeypatch, _tuple_invoker(0, reply)
            )
            main(
                registered_plan.argv(
                    "verify-all", "sweep", "--mode", "check"
                )
            )
            mode_events = _read_reconcile_cmd_events(
                registered_plan.root, "sweep", latest=True
            )
            assert _receipts(mode_events) == []

            _register_sweep_plan(registered_plan, deep=True)
            _bind_launcher_invoker_stub(
                monkeypatch, _tuple_invoker(0, reply)
            )
            main(registered_plan.argv("verify-all", "sweep", "--rollup"))
            rollup_events = _read_reconcile_cmd_events(
                registered_plan.root, "sweep", latest=True
            )
            assert _receipts(rollup_events) == []

        assert not _sidecar_files(registered_plan.root)

    def test_dry_run_emits_no_run_log_and_no_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _register_sweep_plan(registered_plan)
        _bind_launcher_invoker_stub(
            monkeypatch, _tuple_invoker(3, "SECRET-DRY\n")  # pragma: allowlist secret
        )
        rc = main(
            registered_plan.argv(
                "verify-all", "sweep", "--mode", "check", "--dry-run"
            )
        )
        assert rc == 0
        assert not (registered_plan.root / ".plan-tool" / "runs").exists()
        assert not _sidecar_files(registered_plan.root)

    def test_review_all_alias_mode_path_emits_review_sweep_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "REVIEW-ALL-ALIAS"  # pragma: allowlist secret
        _stub_verify_all_mode_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(3, sentinel + "\n"),
            command="review-all",
        )
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "review_sweep"
        assert receipt["reason"] == "invoke"
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_reconcile_all_alias_mode_path_emits_review_sweep_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "RECONCILE-ALL-ALIAS"  # pragma: allowlist secret
        _stub_verify_all_mode_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(3, sentinel + "\n"),
            command="reconcile-all",
        )
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "review_sweep"
        assert receipt["reason"] == "invoke"
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_verify_alias_rollup_emits_verify_rollup_receipt(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "VERIFY-ALIAS-ROLLUP"  # pragma: allowlist secret
        _stub_verify_all_rollup_cli(
            registered_plan,
            monkeypatch,
            _tuple_invoker(3, sentinel + "\n"),
            command="verify",
        )
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        [receipt] = _receipts(events)
        assert receipt["phase"] == "verify_rollup"
        assert receipt["reason"] == "invoke"
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_rollup_deep_bullet_invoke_failures_emit_three_verify_rollup_receipts_while_exit_and_report_unchanged(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sentinel = "DEEP-BULLET-INVOKE"  # pragma: allowlist secret
        seq = _SequenceInvoker(
            [
                (0, _NONE_FINDINGS_STDOUT),
                (3, sentinel + "\n"),
                (3, sentinel + "\n"),
                (3, sentinel + "\n"),
            ]
        )
        _register_sweep_plan(registered_plan, deep=True)
        _bind_launcher_invoker_stub(monkeypatch, seq)
        rc = main(
            registered_plan.argv(
                "verify-all", "sweep", "--rollup", "--deep"
            )
        )
        out = capsys.readouterr().out
        assert rc == 0
        assert seq.call_count == 4
        assert "[WARN]" in out
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        receipts = _receipts(events)
        assert len(receipts) == 3
        for index, receipt in enumerate(receipts, start=1):
            assert receipt["phase"] == "verify_rollup"
            assert receipt["reason"] == "invoke"
            assert f"verify-all-step01-bullet{index:02d}-attempt1" in receipt[
                "sidecar_path"
            ]
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_rollup_deep_bullet_parse_miss_emits_verify_rollup_parse(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "PARSE-MISS-SENTINEL"  # pragma: allowlist secret
        seq = _SequenceInvoker(
            [
                (0, _NONE_FINDINGS_STDOUT),
                (0, "## Verdict\n\nPASS\n"),
                (0, sentinel + "\n"),
                (0, "## Verdict\n\nPASS\n"),
            ]
        )
        _register_sweep_plan(registered_plan, deep=True)
        _bind_launcher_invoker_stub(monkeypatch, seq)
        rc = main(
            registered_plan.argv("verify-all", "sweep", "--rollup", "--deep")
        )
        assert rc == 0
        assert seq.call_count == 4
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        receipts = _receipts(events)
        assert len(receipts) == 1
        assert receipts[0]["phase"] == "verify_rollup"
        assert receipts[0]["reason"] == "parse"
        assert "verify-all-step01-bullet02-attempt1" in receipts[0]["sidecar_path"]
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_rollup_deep_bullet_invoker_raised_emits_verify_rollup_invoker_raised(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "DEEP-BULLET-RAISE"  # pragma: allowlist secret
        calls = [0]

        def invoker(_prompt: str) -> tuple[int, str]:
            calls[0] += 1
            if calls[0] == 1:
                return (0, _NONE_FINDINGS_STDOUT)
            raise RuntimeError(secret)

        _register_sweep_plan(registered_plan, deep=True)
        _bind_launcher_invoker_stub(monkeypatch, invoker)
        rc = main(
            registered_plan.argv("verify-all", "sweep", "--rollup", "--deep")
        )
        assert rc == 1
        assert calls[0] == 2
        events = _read_reconcile_cmd_events(
            registered_plan.root, "sweep", latest=True
        )
        receipts = _receipts(events)
        assert len(receipts) == 1
        assert receipts[0]["phase"] == "verify_rollup"
        assert receipts[0]["reason"] == "invoker-raised"
        assert receipts[0]["sidecar_disposition"] == "no-response"
        assert not _sidecar_files(registered_plan.root)
        _assert_no_rejected_text_in_jsonl(events, secret)

    @pytest.mark.parametrize("token", ["PASS", "FAIL", "UNKNOWN"])
    def test_rollup_deep_parseable_bullet_verdicts_emit_no_bullet_receipt(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        token: str,
    ) -> None:
        reply = f"## Verdict\n\n{token}\n"
        seq = _SequenceInvoker(
            [
                (0, _NONE_FINDINGS_STDOUT),
                (0, reply),
                (0, reply),
                (0, reply),
            ]
        )
        _register_sweep_plan(registered_plan, deep=True)
        _bind_launcher_invoker_stub(monkeypatch, seq)
        rc = main(
            registered_plan.argv("verify-all", "sweep", "--rollup", "--deep")
        )
        assert rc == 0
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        assert _receipts(events) == []
        assert not _sidecar_files(registered_plan.root)

    def test_rollup_deep_two_bullet_failures_produce_distinct_bullet_sidecar_stems(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "TWO-BULLET-FAIL"  # pragma: allowlist secret
        seq = _SequenceInvoker(
            [
                (0, _NONE_FINDINGS_STDOUT),
                (3, sentinel + "\n"),
                (3, sentinel + "\n"),
            ]
        )
        _register_sweep_plan(registered_plan, deep=True, two_bullets=True)
        _bind_launcher_invoker_stub(monkeypatch, seq)
        main(registered_plan.argv("verify-all", "sweep", "--rollup", "--deep"))
        assert seq.call_count == 3
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        receipts = _receipts(events)
        assert len(receipts) == 2
        paths = [r["sidecar_path"] for r in receipts]
        assert paths[0] != paths[1]
        assert "verify-all-step01-bullet01-attempt1" in paths[0]
        assert "verify-all-step01-bullet02-attempt1" in paths[1]
        joined = " ".join(paths)
        assert "-bullet" in joined
        assert not any(
            "verify-all-step01-attempt1" in p and "-bullet" not in p for p in paths
        )
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_verify_alias_rollup_deep_emits_bullet_receipts(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "VERIFY-ALIAS-DEEP-BULLET"  # pragma: allowlist secret
        seq = _SequenceInvoker(
            [
                (0, _NONE_FINDINGS_STDOUT),
                (3, sentinel + "\n"),
                (0, "## Verdict\n\nPASS\n"),
                (0, "## Verdict\n\nPASS\n"),
            ]
        )
        _register_sweep_plan(registered_plan, deep=True)
        _bind_launcher_invoker_stub(monkeypatch, seq)
        rc = main(
            registered_plan.argv("verify", "sweep", "--rollup", "--deep")
        )
        assert rc == 0
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        receipts = _receipts(events)
        assert len(receipts) == 1
        assert receipts[0]["phase"] == "verify_rollup"
        assert receipts[0]["reason"] == "invoke"
        assert "verify-all-step01-bullet01-attempt1" in receipts[0]["sidecar_path"]
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_rollup_deep_incomplete_logger_emits_no_bullet_receipts(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sentinel = "INCOMPLETE-LOGGER-BULLET"  # pragma: allowlist secret

        def _bullet_failure_sequence() -> _SequenceInvoker:
            return _SequenceInvoker(
                [
                    (0, _NONE_FINDINGS_STDOUT),
                    (3, sentinel + "\n"),
                    (3, sentinel + "\n"),
                    (3, sentinel + "\n"),
                ]
            )

        _register_sweep_plan(registered_plan, deep=True)
        _bind_launcher_invoker_stub(
            monkeypatch,
            _bullet_failure_sequence(),
            logger_wrapper=lambda w: _IdentityOverrideLogger(w, "run_id"),
        )
        rc = main(
            registered_plan.argv("verify-all", "sweep", "--rollup", "--deep")
        )
        out_logged = capsys.readouterr().out
        assert rc == 0
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        assert _receipts(events) == []
        assert not _sidecar_files(registered_plan.root)

        _register_sweep_plan(registered_plan, deep=True)
        _bind_launcher_invoker_stub(monkeypatch, _bullet_failure_sequence())
        rc_baseline = main(
            registered_plan.argv("verify-all", "sweep", "--rollup", "--deep")
        )
        out_baseline = capsys.readouterr().out
        assert rc_baseline == rc
        assert out_baseline == out_logged

    def test_rollup_deep_receipt_oserror_leaves_exit_code_and_printed_report_unchanged(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sentinel = "DEEP-OSERROR-STABLE"  # pragma: allowlist secret
        original_receipt = RunLogWriter.model_failure_receipt

        def _one_bullet_fail_sequence() -> _SequenceInvoker:
            return _SequenceInvoker(
                [
                    (0, _NONE_FINDINGS_STDOUT),
                    (3, sentinel + "\n"),
                    (0, "## Verdict\n\nPASS\n"),
                    (0, "## Verdict\n\nPASS\n"),
                ]
            )

        def run(*, block_receipt: bool) -> tuple[int, str, str]:
            if block_receipt:

                def block(self, **_kwargs):
                    raise OSError("log unwritable")

                monkeypatch.setattr(RunLogWriter, "model_failure_receipt", block)
            else:
                monkeypatch.setattr(
                    RunLogWriter, "model_failure_receipt", original_receipt
                )
            _register_sweep_plan(registered_plan, deep=True)
            _bind_launcher_invoker_stub(monkeypatch, _one_bullet_fail_sequence())
            rc = main(
                registered_plan.argv(
                    "verify-all", "sweep", "--rollup", "--deep"
                )
            )
            captured = capsys.readouterr()
            return rc, captured.out, captured.err

        rc_blocked, out_blocked, err_blocked = run(block_receipt=True)
        rc_ok, out_ok, _ = run(block_receipt=False)

        assert rc_ok == rc_blocked == 0
        assert out_ok == out_blocked
        assert "warning: could not record model failure receipt" in err_blocked

        events = _read_reconcile_cmd_events(
            registered_plan.root, "sweep", latest=True
        )
        receipts = _receipts(events)
        assert len(receipts) == 1
        assert receipts[0]["reason"] == "invoke"
        assert "bullet01" in receipts[0]["sidecar_path"]
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_rollup_deep_failed_reconcile_emits_one_verify_rollup_receipt_only(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "DEEP-RECONCILE-FAIL"  # pragma: allowlist secret
        seq = _SequenceInvoker([(3, sentinel + "\n")])
        _register_sweep_plan(registered_plan, deep=True)
        _bind_launcher_invoker_stub(monkeypatch, seq)
        main(registered_plan.argv("verify-all", "sweep", "--rollup", "--deep"))
        assert seq.call_count == 1
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        receipts = _receipts(events)
        assert len(receipts) == 1
        assert receipts[0]["phase"] == "verify_rollup"
        assert receipts[0]["reason"] == "invoke"
        path = receipts[0]["sidecar_path"]
        assert "verify-all-step01-attempt1" in path
        assert "-bullet" not in path
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_two_done_steps_mode_failure_produces_two_distinct_sidecar_identities(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel = "TWO-STEP-FAIL"  # pragma: allowlist secret
        _register_sweep_plan(registered_plan, two_done_steps=True)
        _bind_launcher_invoker_stub(
            monkeypatch, _tuple_invoker(3, sentinel + "\n")
        )
        main(registered_plan.argv("verify-all", "sweep", "--mode", "check"))
        events = _read_reconcile_cmd_events(registered_plan.root, "sweep")
        receipts = _receipts(events)
        assert len(receipts) == 2
        paths = {r["sidecar_path"] for r in receipts}
        assert len(paths) == 2
        joined = " ".join(paths)
        assert "verify-all-step01" in joined
        assert "verify-all-step02" in joined
        _assert_no_rejected_text_in_jsonl(events, sentinel)

    def test_receipt_write_oserror_leaves_verify_all_exit_code_and_report_unchanged(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sentinel = "OSERROR-STABLE-BODY"  # pragma: allowlist secret
        invoker = _tuple_invoker(3, sentinel + "\n")
        original_receipt = RunLogWriter.model_failure_receipt

        def run(*, block_receipt: bool) -> tuple[int, str, str]:
            if block_receipt:

                def block(self, **_kwargs):
                    raise OSError("log unwritable")

                monkeypatch.setattr(RunLogWriter, "model_failure_receipt", block)
            else:
                monkeypatch.setattr(
                    RunLogWriter, "model_failure_receipt", original_receipt
                )
            _register_sweep_plan(registered_plan)
            _bind_launcher_invoker_stub(monkeypatch, invoker)
            rc = main(
                registered_plan.argv(
                    "verify-all", "sweep", "--mode", "check"
                )
            )
            captured = capsys.readouterr()
            return rc, captured.out, captured.err

        rc_blocked, out_blocked, err_blocked = run(block_receipt=True)
        rc_ok, out_ok, _ = run(block_receipt=False)

        assert rc_ok == rc_blocked == 0
        assert out_ok == out_blocked
        assert "warning: could not record model failure receipt" in err_blocked

        events = _read_reconcile_cmd_events(
            registered_plan.root, "sweep", latest=True
        )
        assert len(_receipts(events)) == 1
        _assert_no_rejected_text_in_jsonl(events, sentinel)


class TestCmdReviewRefreshBranch:
    """``--refresh`` calls ``refresh_plan`` and renders its outcome, never
    entering the reuse-prompt / ``review_plan_full`` audit path."""

    def test_refresh_no_drift_skips_claude_and_reuse(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            review_cmd,
            "refresh_plan",
            lambda *a, **k: RefreshOutcome(plan_slug="demo"),
        )

        def _boom(*a, **k):  # pragma: no cover - must not be called
            raise AssertionError("--refresh must not enter the audit path")

        monkeypatch.setattr(review_cmd, "review_plan_full", _boom)
        monkeypatch.setattr(review_cmd, "_prompt_reuse_saved_review", _boom)

        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        assert rc == 0

    def test_refresh_no_drift_prints_grounded_message(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(
            review_cmd,
            "refresh_plan",
            lambda *a, **k: RefreshOutcome(plan_slug="demo"),
        )
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        captured = capsys.readouterr()
        assert rc == 0
        assert "demo" in captured.out
        assert "still grounded" in captured.out
        # No findings → no walk pointer on stderr.
        assert "reconcile-plan-walk" not in captured.err

    def test_refresh_drift_reports_findings_and_walk_pointer(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(
            review_cmd,
            "refresh_plan",
            lambda *a, **k: RefreshOutcome(
                plan_slug="demo",
                drifted=True,
                needs_grounding=False,
                drifted_files=[Path("a.py"), Path("b.py")],
                findings=2,
                reconciled=True,
                grounding_path=None,  # pending findings ⇒ NOT re-stamped (#68)
            ),
        )
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        captured = capsys.readouterr()
        assert rc == 0
        assert "2 findings" in captured.out
        # Honesty signal: the gate was NOT cleared while findings are pending.
        assert "NOT re-stamped" in captured.out
        assert "plan-tool reconcile-plan-walk demo" in captured.err

    def test_refresh_needs_grounding_reports_baseline(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(
            review_cmd,
            "refresh_plan",
            lambda *a, **k: RefreshOutcome(
                plan_slug="demo",
                needs_grounding=True,
                drifted=True,
                drifted_files=[Path("a.py")],
                findings=0,  # clean reconcile ⇒ first baseline is stamped
                reconciled=True,
                grounding_path=Path(".plan-tool/grounding/demo.json"),
            ),
        )
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        captured = capsys.readouterr()
        assert rc == 0
        assert "no grounding baseline" in captured.out
        assert "baseline grounding sidecar" in captured.out

    def test_refresh_calls_entry_point_with_repo_root(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: list[tuple] = []

        def _spy(*args, **kwargs):
            calls.append((args, kwargs))
            return RefreshOutcome(plan_slug="demo")

        monkeypatch.setattr(review_cmd, "refresh_plan", _spy)
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        assert rc == 0
        assert len(calls) == 1
        (args, kwargs) = calls[0]
        assert len(args) == 2
        plan_path, repo_root = args
        assert plan_path.name == "1-demo.md"
        assert repo_root.resolve() == registered_plan.root.resolve()
        assert callable(kwargs.get("run_logger_opener"))

    def test_refresh_dry_run_is_forwarded_so_refresh_spends_and_writes_nothing(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """``--dry-run`` must reach ``refresh_plan``: without it the refresh
        reconciles on drift (a backend call) and writes findings and a baseline."""
        calls: list[dict] = []

        def _spy(*args, **kwargs):
            calls.append(kwargs)
            return RefreshOutcome(plan_slug="demo", dry_run=True)

        monkeypatch.setattr(review_cmd, "refresh_plan", _spy)
        rc = main(
            registered_plan.argv("reconcile-plan", "demo", "--refresh", "--dry-run")
        )
        assert rc == 0
        assert len(calls) == 1
        assert calls[0].get("dry_run") is True

    def test_refresh_without_dry_run_forwards_dry_run_false(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: list[dict] = []

        def _spy(*args, **kwargs):
            calls.append(kwargs)
            return RefreshOutcome(plan_slug="demo")

        monkeypatch.setattr(review_cmd, "refresh_plan", _spy)
        assert main(registered_plan.argv("reconcile-plan", "demo", "--refresh")) == 0
        assert calls[0].get("dry_run") is False
        assert callable(calls[0].get("run_logger_opener"))

    def test_refresh_dry_run_prints_the_steps_a_refresh_would_reconcile(
        self,
        registered_plan,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(
            review_cmd,
            "refresh_plan",
            lambda *a, **k: RefreshOutcome(
                plan_slug="demo",
                drifted=True,
                drifted_files=[Path("/repo/src/foo.py")],
                dry_run=True,
                would_reconcile_steps=[(1, "First step"), (3, "Third step")],
            ),
        )
        rc = main(
            registered_plan.argv("reconcile-plan", "demo", "--refresh", "--dry-run")
        )
        out = capsys.readouterr().out
        assert rc == 0
        assert "Dry run: 'demo'" in out
        assert "steps 1 (First step), 3 (Third step)" in out
        assert "one backend call each" in out
        assert "Nothing was run, saved, or written." in out

    def test_refresh_no_drift_does_not_create_run_log(
        self, registered_plan, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            review_cmd,
            "refresh_plan",
            lambda *a, **k: RefreshOutcome(plan_slug="demo"),
        )
        rc = main(registered_plan.argv("reconcile-plan", "demo", "--refresh"))
        assert rc == 0
        assert _reconcile_run_log_paths(registered_plan.root, "demo") == []


class TestReprocessHelpMentionsRefresh:
    """The ``--reprocess`` help disambiguates itself from ``--refresh``."""

    def test_reprocess_help_mentions_refresh(self) -> None:
        parser = build_parser()
        action = next(
            a
            for a in parser._subparsers._group_actions[0].choices["create"]._actions
            if a.dest == "reprocess"
        )
        assert "reconcile-plan --refresh" in action.help


@pytest.mark.integration
class TestCopiedLegacyAuditWalk:
    def test_direct_walk_accepts_copied_legacy_qualified_audit(
        self, registered_plan, monkeypatch, capsys
    ):
        from functools import partial

        from plan_tool.review_persistence import load_review
        from plan_tool.review_walk import walk_recommendations
        from tests.cli.test_gate_status_cmd import (
            _copy_cli_audit_repository,
            _save_cli_absolute_detail_audit,
        )

        rec = _direct_walk_recommendation("copied-finding")
        original = _save_cli_absolute_detail_audit(registered_plan, [rec])
        copied = _copy_cli_audit_repository(registered_plan)
        sidecar = copied.root / original.relative_to(registered_plan.root)
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr(
            "plan_tool.cli.review_cmd.walk_recommendations",
            partial(walk_recommendations, input_fn=lambda _: "s"),
        )

        assert main(copied.argv("review-walk", "demo", "--id", original.stem)) == 0

        saved = load_review(sidecar)
        assert rec.title in capsys.readouterr().out
        assert saved.annotations[rec.id].status == "skip"
        assert saved.audit_revision == load_review(original).audit_revision


_EXECUTED_PLAN = """---
title: Demo
status: in-progress
priority: low
steps:
  - id: 1
    title: Built widget
    status: {first}
    files: [built.py]
  - id: 2
    title: Pending gadget
    status: {second}
    files: [pending.py]
    depends_on: [1]
---
# Body
"""


class TestReconcilePlanRefusesImplementedScope:
    """``reconcile-plan`` treats code as truth, so it must not rewrite a step
    whose code exists because of the plan."""

    @staticmethod
    def _plan(tmp_repo, first: str = "done", second: str = "pending") -> Path:
        path = tmp_repo.plans_dir / "1-demo.md"
        path.write_text(
            _EXECUTED_PLAN.format(first=first, second=second), encoding="utf-8"
        )
        tmp_repo.plans.append(path)
        tmp_repo.write_manifest()
        for name in ("built.py", "pending.py"):
            (tmp_repo.root / name).write_text("x = 1\n", encoding="utf-8")
        return path

    @pytest.mark.parametrize(
        ("second", "scope", "expected"),
        [
            ("pending", ["--step", "1"], "step 1 is already implemented"),
            ("done", [], "every committed step is already implemented"),
            ("pending", ["--step", "1", "--refresh"], "step 1 is already implemented"),
            # Naming the parked step does not open a finished plan.
            (
                "pending\n    scope: deferred", ["--step", "2"],
                "every committed step is already implemented",
            ),
            # --refresh ignores --step, so naming another step changes nothing.
            (
                "pending\n    scope: deferred", ["--refresh", "--step", "2"],
                "every committed step is already implemented",
            ),
            # A parked step does not keep a finished plan open.
            (
                "pending\n    scope: deferred", [],
                "every committed step is already implemented",
            ),
        ],
    )
    def test_a_scope_of_only_implemented_steps_is_refused_and_writes_nothing(
        self, tmp_repo, monkeypatch, capsys, second, scope, expected
    ) -> None:
        import plan_tool.cli.review_cmd as review_cmd

        path = self._plan(tmp_repo, second=second)
        before = path.read_bytes()
        monkeypatch.setattr(
            review_cmd, "review_plan_full",
            lambda *a, **k: pytest.fail("audited a refused scope"),
        )
        monkeypatch.setattr(
            review_cmd, "refresh_plan",
            lambda *a, **k: pytest.fail("refreshed a refused scope"),
        )

        for extra in ([], ["--refresh"]) if not scope else ([],):
            assert main(tmp_repo.argv("reconcile-plan", "demo", *scope, *extra)) == 2
            err = capsys.readouterr().err
            assert expected in err
            flag = "--all" if "every" in expected else " ".join(scope[:2])
            assert f"reconcile-code demo {flag}" in err and "annotate" in err
        assert path.read_bytes() == before

    @pytest.mark.parametrize(
        ("first", "scope"),
        [
            ("done", []),  # partly done: audited whole
            ("done", ["--step", "2"]),
            ("done", ["--step", "1", "--allow-implemented"]),
            ("pending", ["--step", "1"]),
            ("done", ["--step", "1", "--dry-run"]),
            ("done", ["--step", "1", "--dry-run", "--refresh"]),
            ("done", ["--step", "1", "--allow-implemented", "--refresh"]),
        ],
    )
    def test_a_scope_with_unfinished_work_or_the_override_is_audited(
        self, tmp_repo, monkeypatch, first, scope
    ) -> None:
        import plan_tool.cli.review_cmd as review_cmd

        self._plan(tmp_repo, first=first)
        audited: list[object] = []

        def fake(*_a, **kwargs):
            audited.append(kwargs["step_id"])
            raise review_cmd.ReviewError("captured")

        monkeypatch.setattr(review_cmd, "review_plan_full", fake)

        def fake_refresh(*_a, **_k):
            audited.append("refresh")
            raise review_cmd.ParseError("captured")

        monkeypatch.setattr(review_cmd, "refresh_plan", fake_refresh)

        main(tmp_repo.argv("reconcile-plan", "demo", *scope))

        assert len(audited) == 1
