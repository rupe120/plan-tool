"""Tests for the shared post-renumber heading rewrite and reference scan."""

from __future__ import annotations

from pathlib import Path

import pytest

from plan_tool.renumber_refs import (
    RefSweepHit,
    report_renumber,
    rewrite_detail_h1,
    scan_step_refs,
    warn_ref_hits,
)


class TestRewriteDetailH1:
    def test_matching_h1_is_rewritten_and_returns_true(self, tmp_path: Path) -> None:
        path = tmp_path / "02-build-core.md"
        path.write_text("# Step 2 — Build core\n\nBody line.\n", encoding="utf-8")

        assert rewrite_detail_h1(path, new_id=5) is True
        assert path.read_text(encoding="utf-8").splitlines()[0] == (
            "# Step 5 — Build core"
        )

    def test_heading_already_stale_before_the_rename_is_corrected(
        self, tmp_path: Path
    ) -> None:
        # The scan skips a numbered file's heading, so the rewrite must own it
        # even when an earlier renumber left it naming some other step.
        path = tmp_path / "05-build-core.md"
        path.write_text("# Step 3 — Build core\n", encoding="utf-8")

        assert rewrite_detail_h1(path, new_id=5) is True
        assert path.read_text(encoding="utf-8") == "# Step 5 — Build core\n"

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

        assert rewrite_detail_h1(path, new_id=5) is True

        first_line, separator, rest = path.read_bytes().partition(b"\n")
        assert first_line == b"# Step 5 \xe2\x80\x94 Build core\r"
        assert separator == b"\n"
        assert rest == body

    def test_non_h1_heading_is_a_noop(self, tmp_path: Path) -> None:
        path = tmp_path / "03-foo.md"
        original = b"## Step 3 \xe2\x80\x94 Foo\n\nBody line.\n"
        path.write_bytes(original)

        assert rewrite_detail_h1(path, new_id=5) is False
        assert path.read_bytes() == original

    def test_already_at_new_id_is_a_noop(self, tmp_path: Path) -> None:
        path = tmp_path / "03-foo.md"
        original = b"# Step 3 \xe2\x80\x94 Foo\n\nBody line.\n"
        path.write_bytes(original)

        assert rewrite_detail_h1(path, new_id=3) is False
        assert path.read_bytes() == original


    def test_undecodable_body_is_rewritten_and_keeps_its_mode(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "02-build-core.md"
        path.write_bytes(b"# Step 2\ncaf\xe9\n")
        path.chmod(0o640)

        assert rewrite_detail_h1(path, new_id=5) is True
        assert path.read_bytes() == b"# Step 5\ncaf\xe9\n"
        assert path.stat().st_mode & 0o777 == 0o640

    def test_failed_write_keeps_the_original_and_does_not_raise(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # An in-place write truncates first; the replacement must be atomic.
        path = tmp_path / "02-build-core.md"
        path.write_bytes(b"# Step 2\nbody\n")

        def fail(*_args: object) -> None:
            raise OSError("disk full")

        monkeypatch.setattr("os.replace", fail)

        assert rewrite_detail_h1(path, new_id=5) is False
        assert path.read_bytes() == b"# Step 2\nbody\n"
        assert list(tmp_path.iterdir()) == [path]


def test_report_asks_for_a_check_and_claims_nothing_about_the_step(
    tmp_path: Path, capsys,
) -> None:
    """One header, then a line per hit: a preview and an applied edit share it."""
    hits = [RefSweepHit(3, tmp_path / "demo.md", n, "see step 3") for n in (4, 9)]

    warn_ref_hits(hits)
    warn_ref_hits([])

    lines = capsys.readouterr().err.splitlines()
    assert len(lines) == 3
    assert "before this change" in lines[0]
    assert lines[1].endswith("demo.md:L4 mentions step 3: see step 3")


def test_renumber_report_lists_only_numbers_that_change(capsys) -> None:
    report_renumber([(1, 1), (3, 4)])
    report_renumber([(2, 2)])

    out = capsys.readouterr()
    lines = (out.out + out.err).splitlines()
    assert [line.split("info:")[-1].strip() for line in lines] == ["renumber:", "step 3 → 4"]


class TestScanStepRefs:
    def test_a_hit_names_the_mentioned_step_and_its_line(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "body.md"
        path.write_text("intro\nsee step 3\n", encoding="utf-8")

        assert scan_step_refs([path], moved_ids={3}) == [
            RefSweepHit(
                old_id=3,
                path=path,
                line_no=2,
                line="see step 3",
            )
        ]

    def test_a_single_line_file_reports_line_one(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "body.md"
        path.write_text("step 2\n", encoding="utf-8")

        assert scan_step_refs([path], moved_ids={2}) == [
            RefSweepHit(
                old_id=2,
                path=path,
                line_no=1,
                line="step 2",
            )
        ]

    def test_id_not_in_map_produces_no_hit(self, tmp_path: Path) -> None:
        path = tmp_path / "body.md"
        path.write_text("see step 7\n", encoding="utf-8")

        assert scan_step_refs([path], moved_ids={3}) == []

    def test_line_no_is_one_indexed(self, tmp_path: Path) -> None:
        path = tmp_path / "body.md"
        path.write_text("alpha\nbeta\nstep 4\n", encoding="utf-8")

        hits = scan_step_refs([path], moved_ids={4})

        assert [hit.line_no for hit in hits] == [3]

    @pytest.mark.parametrize(
        "text", ["steps 2–5", "steps 2-5", "Steps 2—5", "steps 2 to 5", "steps 2 through 5"]
    )
    def test_range_reports_every_moved_or_carved_id_inside_it(
        self, tmp_path: Path, text: str
    ) -> None:
        # Catches a range read as its first number: 3 and 5 would go unreported.
        path = tmp_path / "body.md"
        path.write_text(f"{text} shipped\n", encoding="utf-8")

        hits = scan_step_refs([path], moved_ids={3, 5, 6})

        assert [hit.old_id for hit in hits] == [3, 5]

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("steps 3 and 5 apply", [3, 5]),
            ("steps 3, 5", [3, 5]),
            ("steps 3, 5, and 7", [3, 5, 7]),
            ("Steps 3 or 5 & 7", [3, 5, 7]),
            ("steps 1, 3–5 and 7", [3, 4, 5, 7]),
        ],
    )
    def test_every_number_of_a_plural_list_is_checked(
        self, tmp_path: Path, text: str, expected: list[int]
    ) -> None:
        # Catches a list read as its first number: a moved later id goes unreported.
        path = tmp_path / "body.md"
        path.write_text(f"{text}\n", encoding="utf-8")
        moved = {i for i in (3, 4, 5, 7)}

        hits = scan_step_refs([path], moved_ids=moved)

        assert [hit.old_id for hit in hits] == expected

    @pytest.mark.parametrize(
        "text",
        [
            "See step 1 — 429 retry handling",  # em dash separates a title
            "See step 2 - 429 retry handling",  # so can a spaced hyphen
            "See steps 2 — 429 retries",  # an em dash, even after the plural
            "add step 1 and 5 retries",  # a list follows only the plural
            "move step 1 to 9 seconds",  # so does a word range
        ],
    )
    def test_numbers_that_are_not_step_ids_are_not_reported(
        self, tmp_path: Path, text: str
    ) -> None:
        path = tmp_path / "body.md"
        path.write_text(f"{text}\n", encoding="utf-8")

        assert scan_step_refs([path], moved_ids={5, 9, 429}) == []

    @pytest.mark.parametrize(
        ("text", "line"),
        [
            ("wired in step\n5 of this plan", "wired in step 5 of this plan"),
            ("  - scope-out (step\n    5) and more", "- scope-out (step 5) and more"),
            ("> see Step  \n> 5.", "> see Step > 5."),
            ("after steps\r\n3 and 5 land", "after steps 3 and 5 land"),
        ],
    )
    def test_a_reference_wrapped_after_the_word_is_reported_once(
        self, tmp_path: Path, text: str, line: str
    ) -> None:
        # Hard-wrapped prose and folded frontmatter must not hide a stale id.
        path = tmp_path / "body.md"
        path.write_bytes(f"{text}\n".encode())

        hits = scan_step_refs([path], moved_ids={5})

        assert [(h.old_id, h.line_no, h.line) for h in hits] == [(5, 1, line)]

    @pytest.mark.parametrize(
        "text",
        [
            "the next step\n\n5 files changed",  # a blank line ends the text
            "see steps 2,\n5. Another item",  # a list stays on its line
            "see steps 2 and\n5 more",
        ],
    )
    def test_numbers_beyond_the_wrap_rule_are_not_reported(
        self, tmp_path: Path, text: str
    ) -> None:
        path = tmp_path / "body.md"
        path.write_text(f"{text}\n", encoding="utf-8")

        assert scan_step_refs([path], moved_ids={5}) == []

    @pytest.mark.parametrize(
        "text", ["step\u00a05", "steps 2,\u00a05", "steps 2\u00a0and\u00a05"]
    )
    def test_any_horizontal_space_separates_a_reference(
        self, tmp_path: Path, text: str
    ) -> None:
        # A pasted non-breaking space looks like a space and must not hide an id.
        path = tmp_path / "body.md"
        path.write_text(f"{text}\n", encoding="utf-8")

        assert [h.old_id for h in scan_step_refs([path], moved_ids={5})] == [5]

    @pytest.mark.parametrize("text", ["step 5 - 3 retries", "steps 5-3"])
    def test_a_dash_counting_down_still_reports_the_first_id(
        self, tmp_path: Path, text: str
    ) -> None:
        path = tmp_path / "body.md"
        path.write_text(f"{text}\n", encoding="utf-8")

        assert [h.old_id for h in scan_step_refs([path], moved_ids={5})] == [5]

    def test_unnumbered_file_heading_is_checked(self, tmp_path: Path) -> None:
        # A rename leaves such a file's heading alone, so it can go stale.
        path = tmp_path / "custom-notes.md"
        path.write_text("# Step 4 — Notes\n", encoding="utf-8")

        assert [h.old_id for h in scan_step_refs([path], moved_ids={4})] == [4]

    def test_heading_number_is_skipped_but_its_title_is_checked(
        self, tmp_path: Path
    ) -> None:
        # The rename rewrites the heading number, which already names the new id.
        path = tmp_path / "02-build.md"
        path.write_text("# Step 2 — Wire step 3 output\n", encoding="utf-8")

        hits = scan_step_refs([path], moved_ids={2, 3})

        assert [hit.old_id for hit in hits] == [3]

    def test_undecodable_bytes_do_not_stop_the_scan(self, tmp_path: Path) -> None:
        # The scan runs after the plan is published, so it must not raise.
        path = tmp_path / "body.md"
        path.write_bytes(b"caf\xe9\nsee step 3\n")

        assert [h.line_no for h in scan_step_refs([path], moved_ids={3})] == [2]

    def test_unreadable_file_is_warned_about_and_the_rest_are_scanned(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        unreadable = tmp_path / "dir.md"
        unreadable.mkdir()
        readable = tmp_path / "b.md"
        readable.write_text("step 3\n", encoding="utf-8")

        hits = scan_step_refs([unreadable, readable], moved_ids={3})

        assert [hit.path for hit in hits] == [readable]
        assert "could not check dir.md" in capsys.readouterr().err

    def test_deduplicates_same_id_same_line(self, tmp_path: Path) -> None:
        path = tmp_path / "body.md"
        path.write_text("step 3 then step 3\n", encoding="utf-8")

        assert scan_step_refs([path], moved_ids={3}) == [
            RefSweepHit(
                old_id=3,
                path=path,
                line_no=1,
                line="step 3 then step 3",
            )
        ]

    def test_missing_file_is_skipped(self, tmp_path: Path) -> None:
        assert scan_step_refs([tmp_path / "absent.md"], moved_ids={3}) == []

    def test_multiple_files_report_in_file_then_line_order(
        self, tmp_path: Path
    ) -> None:
        first = tmp_path / "a.md"
        first.write_text("intro\nsee step 3\n", encoding="utf-8")
        second = tmp_path / "b.md"
        second.write_text("step 3 here\nnothing\n", encoding="utf-8")

        hits = scan_step_refs([first, second], moved_ids={3})

        assert [(hit.path, hit.line_no) for hit in hits] == [
            (first, 2),
            (second, 1),
        ]
