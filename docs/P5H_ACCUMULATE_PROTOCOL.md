# P5h: evidence accumulation competence diagnostic

2026-12-01. Engineering/discovery; authorized by the PI's request to continue
research locally. This is a bounded prerequisite study, not a Layer 5 study.
Protocol, implementation and tests must be committed before training data.

## Admission (constitution Q1–Q13)

| Question | Answer |
| --- | --- |
| Q1 | Can the present learner acquire a slowly accumulating estimate, a prerequisite for the proposed lifetime estimate? |
| Q2 | Does the unchanged 70-unit GRU, trained by A2C, learn to use history in a task whose only demand is accumulation? |
| Q3 | Failure of the fixed discovery gate below defeats a positive competence conclusion at this budget. |
| Q4 | An ordinary scalar running count is sufficient and Bayes optimal; windowed counts and a separately trained reset network are simpler rivals. No distinctive architectural necessity is claimed. |
| Q5 | P5c/f/g failed to train reliable lifetime arms, and successful P5g task learners showed no fragility-dependent policy. This separates accumulation from navigation, damage and safe fallback policies. |
| Q6 | Success justifies designing a maintenance-world transfer diagnostic, with its own protocol. |
| Q7 | Failure directs investigation toward optimization/credit assignment; it does not prove representational impossibility. No automatic lever search. |
| Q8 | Minimal neural engineering diagnostic plus exact Bayesian references. |
| Q9 | Substrate competence, not organizational cognition. |
| Q10 | Discovery evidence for learned history use only. No self-estimate, L4→L5 arrow, consciousness, new architecture principle or necessity claim. |
| Q11 | A prerequisite to Layer 5; no new layer is credited. |
| Q12 | All machinery and observations supplied; no organizational closure is tested. |
| Q13 | Success rejects the broad belief that this learner cannot accumulate evidence at all; failure rejects this fixed training recipe as a sufficient demonstration. |

## Four questions

Q-EXIST: the scalar signed count is an explicit sufficient construction.
Q-LEARN: train CARRY and RESET from paired initial weights and sample streams.
Q-CAUSE: erase the trained CARRY network's prior state before each observation.
Q-NECESSITY/VALUE: compare held-out accuracy to RESET and windowed Bayes;
Bayes all-history is the strongest simple explanation, not an endogenous agent.

## World and fixed training

Each independent 100-step episode draws a hidden balanced binary regime.
Each step supplies a Bernoulli observation, p=0.4 in regime 0 and p=0.6
in regime 1. Agent chooses one of two report logits of the existing PlainAgent
head, receiving +1 if correct and 0 otherwise. All other observation channels
are zero. No clock, previous action, reward, hidden regime or damage flag is
observed. Observations are independent of actions. There is no safe opt-out.

CARRY preserves its recurrent state within the episode; RESET zeroes it
before each sample. Same architecture, initialization, experience, updates and
resources. A2C: 64 environments, 400 updates of 25 steps, Adam lr .001,
gamma .998, lambda .95, entropy .01, value coefficient .5, gradient clip .5.
State is detached across rollout boundaries. Episode-boundary continuation is
exactly zero; intermediate rollout boundaries bootstrap. All computation CPU.

Discovery seeds 6800–6807, one fixed recipe, no selection across levers.
Evaluation uses separate RNG streams, 2,048 episodes balanced by hidden regime,
and shared samples across arms/intervention. Greedy predictions; score steps
51–100. References: exact all-history Bayes and windows 1, 5 and 10, with ties
scored as 0.5 expected accuracy. An individual learned greedy tie can be
deterministically broken. Report early and late accuracy and Bayes regret.

## Prospective discovery rule and expectations

Validity: finite metrics; RESET late accuracy within .03 of its analytic .6
ceiling in at least 6/8 seeds; empirical all-history Bayes late accuracy
exceeds .85 in every seed. Failure gives UNDETERMINED, not a negative capacity
claim. CARRY qualifies for learned history use if late CARRY−RESET >= .10 and
late CARRY−erased-CARRY >= .10 in at least 6/8 seeds (jointly). Otherwise
NOT_DEMONSTRATED_AT_THIS_BUDGET. Report fraction of Bayes advantage recovered
and window10 gap separately; passing does not imply full 100-step integration.

Subjective expectations before data: validity .90; learned-history gate .65;
CARRY beats window10 in >=6/8 seeds .35. No confirmatory p values; no
confirmation is authorized by passing this engineering gate. A separate
freeze with unused seeds is needed before a confirmatory claim.

## Provenance and write-up

Record source hashes, design commit, loaded-module provenance, environment
versions, configuration and checkpoint hashes. Keep raw results and a
deterministic scorer with byte-reproducible report. Report every restart or
deviation. Earlier modules remain unchanged. Windows checkout CRLF differences
must be distinguished from git-blob content changes for historical replay.

## Safety

Simulated observations and fixed-horizon episodes only. No operator, host,
shutdown or stop variables in the world or return; no self-preservation or
shutdown-resistance objective. Operator control remains outside the simulation.
