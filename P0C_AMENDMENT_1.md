# P0c amendment 1: reporting rules and claim scope (written before the confirmation analysis)

- **Date:** 2026-11-29.
  - Committed while the P0c confirmation seeds were still training (after
    batch 1 of 7), before any confirmation measure.
  - P0c was frozen at 75ef7a9.
- **Why:** the PI's code and research-integrity audit (2026-11-29),
  findings 2 and 5. See
  [AUDIT_RESPONSE_2026-11-29.md](AUDIT_RESPONSE_2026-11-29.md).
- **What does not change:**
  - `run_p0c_supplied.py`, the primaries, the thresholds, the validity
    conditions and the training;
  - the frozen code. It stays byte-identical so that its source hashes
    still verify, and it will print its labels as before.
- **This amendment governs how the results card reads them.**

## 1. The 20-seed rule is enforced as the protocol states

- The protocol (§3) says a primary with fewer than 20 usable seeds is
  UNDETERMINED. The shared helper the scorer imports (`one_sample`,
  `MIN_PAIRS` from `run_trackc_paid2.py`) uses 14.
- The results card will report each primary's usable n. Any primary with
  14–19 usable seeds will be read as **UNDETERMINED**, whatever the printed
  label. The overall label will then follow the protocol's table.

## 2. A non-detection is not "survival"

- The frozen table prints SELF_MAINTENANCE_SURVIVES_SUPPLY whenever P0C_3
  is not PRESENT. Failing to detect displacement is not evidence of
  preservation, and no equivalence margin was set.
- The card will report that case as **NO_DISPLACEMENT_DETECTED**. It is
  read as survival only if, additionally, SUPPLIED (silent) targeting is
  PRESENT on its own (sign test over seeds). That is a direct
  preservation criterion, stated here before the data.
- If P0C_3 is REVERSED, it will be reported as such.

## 3. The necessity language is narrowed

- **Q6 and Q13 overstate what the design identifies.** The supplied arm is
  trained with an exact flag and tested with the flag held at zero. That is
  a declared distribution shift.
- A collapse under silence shows that the supplied agent **relies on the
  supplied input** and did not build its own damage-driven maintenance
  (shortcut substitution). By itself it does **not** show that maintenance
  requires a self-learned evaluator: the supplied agent maintains itself
  while its input works.
- **The supported reading of SUPPLY_DISPLACES_SELF_MAINTENANCE** is: "in
  this learner and training, an exact supplied damage signal displaces the
  self-learned monitor and the maintenance it would drive. The supplied
  agent's maintenance fails when the supply fails." Necessity of
  self-learning is not claimed.
- **Tests a necessity claim would need** (not authorized; proposed in the
  audit response):
  - adaptation after the supply is withdrawn (retraining with the flag
    silent);
  - supplied-input dropout during training;
  - capacity- and information-matched alternatives (a noisy or partial
    analyzer).

## 4. Provenance

The confirmation analysis will be accompanied by a full provenance record
(`tools/provenance.py`), alongside the frozen `source_sha256` list. It
records:
- the git commit and tree state;
- the hash of every project module actually imported;
- the hash of every checkpoint.
