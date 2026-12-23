### Fixed

- Replacing a plan, `create` now stops without writing when it cannot archive the old one. It overwrote the old plan
  and dropped its manifest entry.
- A failure part way through removing an archived plan's detail folder keeps the archived copy and names it. That
  copy was deleted as well.
- A failed `create` clears a plan's branch link only when that run set it.
