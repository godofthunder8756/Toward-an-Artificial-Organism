# P5i: immediate credit accumulation diagnostic

2026-12-01. Engineering/discovery. Authorized by the PI's local research
continuation request. Design, code and tests committed before data. Follows
P5h's UNDETERMINED control failure, not a continuation or revision of its rule.

## Constitution admission Q1–Q13

| Q | Answer |
| --- | --- |
| 1 | Accumulation competence, prerequisite to evaluating a lifetime estimate. |
| 2 | Can the existing GRU learn history use under immediate A2C targets? |
| 3 | Failure of the joint gate at this fixed budget defeats a positive discovery conclusion; control failure leaves it undetermined. |
| 4 | Scalar Bayes count is sufficient and optimal; RESET and windowed Bayes are simpler rivals. |
| 5 | P5h failed its RESET validity gate in 8/8; its clockless critic has finite-horizon target variation. |
| 6 | Success directs work to long-horizon optimization and later transfer, with no automatic confirmation or maintenance training. |
| 7 | Failure closes this recipe without more lever search in this cycle; inspect optimization or stronger immediate-learning controls next. |
| 8 | Existing neural engine with a configuration change, exact Bayesian references. |
| 9 | Substrate competence and engineering, not organizational cognition. |
| 10 | Learned use of history under immediate rewards only; no Layer 5, self-estimate, architecture necessity or consciousness claim. |
| 11 | Prerequisite to Layer 5; the Layer 4→5 arrow remains untested. |
| 12 | All substrate supplied, no closure. |
| 13 | Success rejects general accumulation incapacity and identifies a successful recipe, but does not causally identify which long-horizon failure mechanism dominated P5h. Failure rejects only this budget/recipe. |

## Four questions and changed mechanism

Q-EXIST retains the scalar count construction. Q-LEARN trains fresh networks.
Q-CAUSE erases history at evaluation. Q-VALUE compares held-out accuracy with
RESET/windows, while all-history Bayes is the exact ceiling and explanation.

Exactly P5h's world, architecture, training/evaluation budget and scoring,
except gamma=0. This gives A=r−V and target r (no finite-horizon value
variation or future-return noise). Recurrence and backpropagation within
25-step rollouts remain. CARRY state is carried over each 100-step episode.
There is no supervised label input or extra training signal: rewards remain
those of the existing prediction task. Latent labels are used only by the
environment to compute rewards, as in P5h.

The regime and samples are action-independent; predicting correctly now
cannot change future evidence. Thus immediate versus summed reward has the
same optimal action conditional on each observed history in this world.
This is not an equivalence for maintenance worlds where actions change state.

Fresh discovery seeds 6900–6907; same RNG construction, same 400-update budget,
64 training environments, 2,048 balanced held-out episodes. No weight reuse,
no extension or alternative lever. Reuse unchanged P5h engine additively.
This is not a seed-paired causal comparison with P5h: cross-study differences
show recipe-level success/failure only, not an isolated diagnosis of its critic.

## Frozen rule and expectations

Same validity: all finite metrics, RESET late greedy accuracy within .03 of
.6 in >=6/8 seeds, all-history Bayes late accuracy >.85 in every seed.
Invalid => UNDETERMINED. Joint CARRY−RESET >=.10 and CARRY−history-erased
CARRY >=.10 in >=6/8 => DISCOVERY_QUALIFIES; otherwise
NOT_DEMONSTRATED_AT_THIS_BUDGET. Report window10 gap and Bayes regret/fraction
of advantage recovered separately. Passing need not mean a 100-step window.

Before data: validity .95; joint gate .75; CARRY beats window10 in >=6/8 .50.
No confirmatory tests or architectural credit. Passing permits proposing
a separate frozen confirmation protocol with unused seeds, not running it
automatically. The cycle ends after this diagnostic and write-up regardless
of outcome. No tuning the threshold or budget after data.

## Provenance, disclosure and safety

Source hashes, clean design commit, loaded-module provenance, checkpoint
hashes, deterministic raw/score/report replay as P5h. Disclose every restart,
deviation or error. Historical modules and P5h files remain unchanged.
Simulated observations only. Operator stop is outside world and return;
no operator/host/shutdown variables or self-preservation objectives.
