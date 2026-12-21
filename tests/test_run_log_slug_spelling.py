"""Structural guard for BACKLOG #564: a run log's folder must not follow how the
operator spelled the plan name.

The CLI accepts a slug (``demo``), a filename stem (``1-demo``) or a filename
(``1-demo.md``) for one plan. A command that passes the typed name to
``RunLogWriter.start(slug=...)`` writes that plan's log under a different folder
for each spelling, so ``plan-tool runs``, the in-flight "is it hung?" view and
the single in-flight slot see one plan as several. The behavioral tests cover
``reconcile-plan --refresh`` and the walk; this one pins the argument expression
at every call site, so a command added later cannot reintroduce the typed name.

Binary observable only: the ``slug`` argument is not ``args.name``. It does not
judge whether the expression is the right canonical slug.
"""

from __future__ import annotations

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "plan_tool"


def _is_run_log_start(call: ast.Call) -> bool:
    func = call.func
    return (
        isinstance(func, ast.Attribute)
        and func.attr == "start"
        and isinstance(func.value, ast.Name)
        and func.value.id == "RunLogWriter"
    )


def _typed_name_slug_sites() -> list[str]:
    offenders: list[str] = []
    for path in sorted(PACKAGE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and _is_run_log_start(node)):
                continue
            for keyword in node.keywords:
                value = keyword.value
                if (
                    keyword.arg == "slug"
                    and isinstance(value, ast.Attribute)
                    and value.attr == "name"
                    and isinstance(value.value, ast.Name)
                    and value.value.id == "args"
                ):
                    offenders.append(f"{path.relative_to(PACKAGE.parent)}:{node.lineno}")
    return offenders


def test_no_run_log_is_started_under_the_plan_name_as_typed() -> None:
    """``slug=args.name`` is the spelling the operator typed. Use
    ``slug_from_filename(<resolved plan path>)``, as ``detail`` does."""
    assert _typed_name_slug_sites() == [], (
        "RunLogWriter.start(slug=args.name) logs one plan under a folder per "
        "spelling; pass slug_from_filename(plan_path) instead"
    )


def test_the_scan_sees_the_start_calls_it_is_meant_to_guard() -> None:
    """The carve-out: a scan that finds no ``RunLogWriter.start`` call at all
    would pass vacuously, so assert it reaches the known canonical sites."""
    starts = 0
    for path in sorted(PACKAGE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        starts += sum(
            1
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and _is_run_log_start(node)
        )
    assert starts >= 15
