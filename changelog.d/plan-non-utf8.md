### Fixed

- A registered plan file that is not UTF-8 no longer crashes `plan-tool`. Commands on that plan name the file, and `list`,
  `validate` and `sweep` report it as malformed. Before this fix, one such file stopped commands on other plans too.
