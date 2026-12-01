# P5j freeze

2026-12-01. Selected recipe is P5i's `Config(gamma=0.)`, unchanged.
Basis: P5i's frozen engineering gate passed in 8/8 discovery seeds6900–6907.
P5h's gamma .998 control failure is retained; no new training lever selected.

Confirmation: seeds7000–7027, 28 independent initializations, 400 updates
per arm. No confirmation seed trained or inspected before this freeze.
Primary margins, control validity and Holm rule are exactly those in
P5J_CONFIRM_PROTOCOL.md. The runner's fixed constants implement the freeze.

This file and the design/code/tests are committed together before data.
The commit identity is recorded by the runner in raw.json; a self-referential
commit hash is intentionally not written into its own hashed source.
No changes to recipe, scorer, exclusions or budget after data.
