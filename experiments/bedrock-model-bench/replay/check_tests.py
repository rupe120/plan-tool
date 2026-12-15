"""Do the tests written for the real feature pass after it and fail before it? No model calls."""

import ast
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sandbox  # noqa: E402

REPO = HERE.parents[2]
SEED_REV, BEFORE, AFTER = "2ab152336", "d858703b1", "d9f148a0e"
SEED = "docs/implementation-plans/plan-seeds/project-model-selection.md"


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True).stdout


def export(rev: str) -> Path:
    work = Path(tempfile.mkdtemp(prefix="replay-")).resolve()
    data = subprocess.run(["git", "-C", str(REPO), "archive", rev], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(work)], input=data, check=True)
    return work


def functions(source: str) -> dict[str, str]:
    """Test node id suffix -> source, including methods of test classes."""
    found = {}
    for node in ast.parse(source).body:
        scope = node.body if isinstance(node, ast.ClassDef) else [node]
        prefix = f"{node.name}::" if isinstance(node, ast.ClassDef) else ""
        for item in scope:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test_"):
                found[prefix + item.name] = ast.get_source_segment(source, item)
    return found


def new_tests() -> dict[str, str]:
    """Tests the feature added or rewrote."""
    out = {}
    for path in git("diff", "--name-only", BEFORE, AFTER, "--", "tests").split():
        if not path.endswith(".py"):
            continue
        try:
            old = functions(git("show", f"{BEFORE}:{path}"))
        except subprocess.CalledProcessError:
            old = {}
        for name, source in functions(git("show", f"{AFTER}:{path}")).items():
            if old.get(name) != source:
                out[f"{path}::{name}"] = source
    return out


def results(work: Path, ids: list[str]) -> dict[str, bool]:
    """nodeid -> passed. A test that cannot be collected counts as not passed."""
    files = sorted({i.split("::")[0] for i in ids})
    _, output = sandbox.run(f"PYTHONPATH={work} python -m pytest {' '.join(files)} -p no:cacheprovider "
                            "--continue-on-collection-errors -q -rA -n 4 > _report.txt 2>&1", str(work), 600)
    report = (work / "_report.txt").read_text(errors="replace")
    passed = {re.sub(r"\[.*", "", m) for m in re.findall(r"^PASSED (\S+)", report, re.M)}
    failed = {re.sub(r"\[.*", "", m) for m in re.findall(r"^(?:FAILED|ERROR) (\S+)", report, re.M)}
    return {i: i in passed and i not in failed for i in ids}


def implementation_names() -> set[str]:
    """Functions, classes and parameters the real implementation introduced."""
    def names(rev):
        found = set()
        for path in git("ls-tree", "-r", "--name-only", rev, "--", "plan_tool").split():
            if path.endswith(".py"):
                for node in ast.walk(ast.parse(git("show", f"{rev}:{path}"))):
                    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                        found.add(node.name)
                    if isinstance(node, ast.arg):
                        found.add(node.arg)
        return found
    return names(AFTER) - names(BEFORE)


def main():
    tests = new_tests()
    ids = list(tests)
    after = results(export(AFTER), ids)
    before_tree = export(BEFORE)
    for path in {i.split("::")[0] for i in ids}:
        (before_tree / path).parent.mkdir(parents=True, exist_ok=True)
        (before_tree / path).write_text(git("show", f"{AFTER}:{path}"))
    before = results(before_tree, ids)
    seed = git("show", f"{SEED_REV}:{SEED}")
    private = {n for n in implementation_names() if n not in seed}
    groups = {"behavior": [], "needs_original_names": [], "passes_without_feature": [], "fails_on_original": []}
    used = {}
    for i in ids:
        if not after[i]:
            groups["fails_on_original"].append(i)
        elif before[i]:
            groups["passes_without_feature"].append(i)
        else:
            hits = sorted(n for n in private if re.search(rf"\b{re.escape(n)}\b", tests[i]))
            used.update({i: hits} if hits else {})
            groups["needs_original_names" if hits else "behavior"].append(i)
    (HERE / "hidden-tests.json").write_text(json.dumps({**groups, "original_names": used}, indent=1))
    print({k: len(v) for k, v in groups.items()}, "of", len(ids))
    print("behavior tests by file:", {f: sum(i.startswith(f) for i in groups["behavior"])
                                      for f in sorted({i.split('::')[0] for i in groups["behavior"]})})
    counts = {}
    for hits in used.values():
        for n in hits:
            counts[n] = counts.get(n, 0) + 1
    print("original names most used:", sorted(counts.items(), key=lambda kv: -kv[1])[:10])


if __name__ == "__main__":
    main()
