### Fixed

- The conceptual completeness audit's stop rule no longer lets adjacent findings tagged `[out-of-scope-deferred]` extend a scope-bound audit. Tagged advisory findings stay in the saved report and do not count toward novelty. A reply the parser cannot read unambiguously keeps its findings and earns no dry-pass credit, and a resumed audit recounts under the updated rule. The audit guide explains which findings are excluded.
