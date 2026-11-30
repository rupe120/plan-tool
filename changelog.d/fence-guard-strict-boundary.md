### Fixed

- The unclosed-code-fence check on a plan (run, detail, scope-out, the run prompt render and the audit input) now refuses a plan whose fence is unclosed in either frontmatter split: the one parsing reads or the lenient one the scope-fence readers use. The two differ when a line only the lenient splitter accepts as `---`, such as an indented `---` inside a block scalar, sits in the frontmatter, and a check that judged only one split let the other reader silently swallow later sections.
