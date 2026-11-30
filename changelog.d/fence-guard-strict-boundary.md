### Fixed

- The unclosed-code-fence check on a plan (run, detail, scope-out, the run prompt render and the audit input) now judges the same plan body that parsing reads. A closing `---` that only the lenient reader accepts, such as an indented `---` line inside a block scalar, could hide an unclosed fence from the check while the parsed body still had one. Such a plan is now refused with the unmatched-fence message instead of being read with its later sections swallowed by the open fence.
