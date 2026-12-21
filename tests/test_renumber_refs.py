"""Tests for the shared post-renumber heading rewrite and reference scan."""

from __future__ import annotations

from pathlib import Path

import pytest

from plan_tool.renumber_refs import RefSweepHit, rewrite_detail_h1, scan_step_refs


class TestRewriteDetailH1:
    def test_matching_h1_is_rewritten_and_returns_true(self, tmp_path: Path) -> None:
        path = tmp_path / "02-build-core.md"
        path.write_text("# Step 2 — Build core\n\nBody line.\n", encoding="utf-8")

        assert rewrite_detail_h1(path, old_id=2, new_id=5) is True
        assert path.read_text(encoding="utf-8").splitlines()[0] == (
            "# Step 5 — Build core"
        )

    def test_non_matching_h1_is_a_noop_and_returns_false(self, tmp_path: Path) -> None:
        path = tmp_path / "02-build-core.md"
        original = b"# Step 2 \xe2\x80\x94 Build core\n\nBody line.\n"
        path.write_bytes(original)

        assert rewrite_detail_h1(path, old_id=3, new_id=5) is False
        assert path.read_bytes() == original

    def test_rewrite_preserves_all_bytes_after_the_heading_line(
        self, tmp_path: Path
    ) -> None:
        body = b"".join(
            [
                b"plain ascii\r\n",
                b"trailing spaces   \r\n",
                b"unicode: \xc3\xa9\xe2\x9c\x93\n",
                b"no final newline",
            ]
        )
        path = tmp_path / "02-build-core.md"
        path.write_bytes(b"# Step 2 \xe2\x80\x94 Build core\r\n" + body)

        assert rewrite_detail_h1(path, old_id=2, new_id=5) is True

        first_line, separator, rest = path.read_bytes().partition(b"\n")
        assert first_line == b"# Step 5 \xe2\x80\x94 Build core\r"
        assert separator == b"\n"
        assert rest == body

    def test_non_h1_heading_is_a_noop(self, tmp_path: Path) -> None:
        path = tmp_path / "03-foo.md"
        original = b"## Step 3 \xe2\x80\x94 Foo\n\nBody line.\n"
        path.write_bytes(original)

        assert rewrite_detail_h1(path, old_id=3, new_id=5) is False
        assert path.read_bytes() == original

    def test_already_at_new_id_is_a_noop(self, tmp_path: Path) -> None:
        path = tmp_path / "03-foo.md"
        original = b"# Step 3 \xe2\x80\x94 Foo\n\nBody line.\n"
        path.write_bytes(original)

        assert rewrite_detail_h1(path, old_id=3, new_id=3) is False
        assert path.read_bytes() == original


class TestScanStepRefs:
    def test_shifted_id_hit_has_correct_kind_old_id_new_id_and_line_no(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "body.md"
        path.write_text("intro\nsee step 3\n", encoding="utf-8")

        assert scan_step_refs([path], old_to_new={3: 5}) == [
            RefSweepHit(
                kind="shifted-id",
                old_id=3,
                new_id=5,
                path=path,
                line_no=2,
                line="see step 3",
            )
        ]

    def test_carved_id_hit_has_kind_carved_id_and_new_id_none(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "body.md"
        path.write_text("step 2\n", encoding="utf-8")

        assert scan_step_refs([path], old_to_new={2: None}) == [
            RefSweepHit(
                kind="carved-id",
                old_id=2,
                new_id=None,
                path=path,
                line_no=1,
                line="step 2",
            )
        ]

    def test_id_not_in_map_produces_no_hit(self, tmp_path: Path) -> None:
        path = tmp_path / "body.md"
        path.write_text("see step 7\n", encoding="utf-8")

        assert scan_step_refs([path], old_to_new={3: 5}) == []

    def test_line_no_is_one_indexed(self, tmp_path: Path) -> None:
        path = tmp_path / "body.md"
        path.write_text("alpha\nbeta\nstep 4\n", encoding="utf-8")

        hits = scan_step_refs([path], old_to_new={4: 6})

        assert [hit.line_no for hit in hits] == [3]

    @pytest.mark.parametrize(
        "text", ["steps 2–5", "steps 2-5", "Steps 2 — 5"]
    )
    def test_range_reports_every_moved_or_carved_id_inside_it(
        self, tmp_path: Path, text: str
    ) -> None:
        # Catches a range read as its first number: 3 and 5 would go unreported.
        path = tmp_path / "body.md"
        path.write_text(f"{text} shipped\n", encoding="utf-8")

        hits = scan_step_refs([path], old_to_new={3: None, 5: 4, 6: 5})

        assert [(hit.old_id, hit.new_id) for hit in hits] == [(3, None), (5, 4)]

    def test_deduplicates_same_id_same_line(self, tmp_path: Path) -> None:
        path = tmp_path / "body.md"
        path.write_text("step 3 then step 3\n", encoding="utf-8")

        assert scan_step_refs([path], old_to_new={3: 5}) == [
            RefSweepHit(
                kind="shifted-id",
                old_id=3,
                new_id=5,
                path=path,
                line_no=1,
                line="step 3 then step 3",
            )
        ]

    def test_missing_file_is_skipped(self, tmp_path: Path) -> None:
        assert scan_step_refs([tmp_path / "absent.md"], old_to_new={3: 5}) == []

    def test_multiple_files_report_in_file_then_line_order(
        self, tmp_path: Path
    ) -> None:
        first = tmp_path / "a.md"
        first.write_text("intro\nsee step 3\n", encoding="utf-8")
        second = tmp_path / "b.md"
        second.write_text("step 3 here\nnothing\n", encoding="utf-8")

        hits = scan_step_refs([first, second], old_to_new={3: 5})

        assert [(hit.path, hit.line_no) for hit in hits] == [
            (first, 2),
            (second, 1),
        ]
