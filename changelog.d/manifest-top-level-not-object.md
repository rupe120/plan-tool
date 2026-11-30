### Fixed

- A `.plan-tool/plans.json` whose top level is not a JSON object (for example `[]`) now stops with one `ManifestError` line naming the file and the type found, instead of a Python traceback.
