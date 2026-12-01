"""Shared plan texts for the unclosed-fence guard tests.

The lenient frontmatter splitter (``scope_fence._strip_frontmatter``) and the strict
one (``parser._split_frontmatter``, read by ``parse_plan``) disagree when a line only
the lenient one accepts as ``---`` sits inside the frontmatter. The guard must reject a
plan unclosed in either body.
"""

# Trailing-space closing ``---``: the lenient body pairs the two backtick lines and sees
# no unclosed fence; the strict body (after the real ``---``) ends in one.
LENIENT_MISSES_STRICT_CATCHES = (
    "---\nname: x\n--- \n```\n---\n\n## A\n```\nunclosed\n"
)

# An indented ``---`` inside a block scalar, then an indented fence line: the lenient
# body opens a fence that swallows the real ``## Out of scope`` section, while the strict
# body is balanced.
STRICT_MISSES_LENIENT_CATCHES = (
    "---\ntitle: |\n  Demo\n  ---\n  ```\nstatus: planning\n---\n\n"
    "## Out of scope\n\nDo not touch X.\n"
)
