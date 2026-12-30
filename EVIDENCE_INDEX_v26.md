---
title: "Evidence index v26: when the cheapest retry beats memory"
description: "A reduced maintenance economy, finite bounds on the value of feedback, and matched native update cuts after the v6 resource no-go."
---

## Decision

**NO-GO for architecture selection in this task.** Ordinary work can
carry information about the route that succeeded. But the benefit of
remembering it is limited by how much work an uninformed controller
must repeat. With a receipt after one write, a one-bit policy saved
0.112% of initial local reserve on stable routes and 0.041% on changing
routes. Both fell below the proposed 2% admission floor.

This is an engineering screen plus a finite analytic bound. It does
not show that a larger learner, a different economy or self-awareness
in general is impossible. It does show why selecting a more elaborate
learner on these inputs would not answer the intended question.
The [admission card](./ACI_MAINTENANCE_ADMISSION_v1.md) follows
[index v25](./EVIDENCE_INDEX_v25.md). No new confirmation, organism
architecture, neural training or physical work was undertaken.

## What is measured and what is assumed

The [screen](./lab/aci_maintenance_economy.py) reconstructs the original
fixed-sensor F1 trajectories for 29600 through 29603 with both original
supply schedules. All eight final states' recorded summary measures and
flow totals matched the prior [continuing-use archive](./lab/aci_reuse_screen_results.json.gz).
The measured workload is the native cognitive precursor payment on each
step from 133 through 196. Eight consecutive blocks contain eight updates
each. There is no reward for choosing the right port and no new supply.

The native trace already pays for successful updates. The reduced task
requires delivery to one of two buffers. Each update is represented by
the digest of its 17 cognitive fields. Both buffers accept writes, but
only one feeds the next read. Failure to read forces a retry of the
prefix at the alternative buffer. A local dispatcher completes the job
even in the history-free control. The identity of the readable buffer is
independent of the two original supply schedules. Both starting addresses
have equal weight. The links are hidden from the policy.

The second buffer, feedback, rework bill and timing are **supplied**.
The simulator is not charged a second time for native work. The model
subtracts incremental retry and memory debt from the observed reserve;
it does not reinject those debts into the native dynamics. Failed writes
are priced at the measured cognitive payment, not at a measured cost of
copying a digest. The native cut below tests a different question.

* Stable: keep the original link.
* Changing: switch once at one of the seven boundaries, uniformly.
* Masked: keep the link but hide the dispatcher's feedback across blocks.
* Independent: enumerate every possible eight-block binary link sequence.

The default policy tries zero initially, then uses the most recent
successful address. A retained bit and its update cost 0.003 each per
gap. The masked control pays but cannot use the evidence. The comparator
needs no persistent bit and may retry within the same block. All blocks
must complete: even one missed block would violate the 90% per-life
service floor. Disabling retry in the test fixture leaves the incorrect
address unable to deliver the subsequent read.

## Results and less expensive alternatives

Savings below are mean differences in reserve, divided by each trajectory's
step-132 reserve. Positive values favor one-bit memory. Compare with the
best history-free schedule under the **same** receipt delay, and separately
with a history-free controller allowed to check after the first write.

| Receipt after | Stable, same delay | Change, same delay | Stable vs early | Change vs early |
|---------------|--------------------|--------------------|-----------------|-----------------|
| 1 write       | 0.1120%            | 0.0407%            | 0.1120%         | 0.0407%         |
| 2 writes      | 0.3458%            | 0.2077%            | 0.0928%         | -0.0453%        |
| 4 writes      | 0.9569%            | 0.6442%            | 0.0536%         | -0.2592%        |
| 8 writes      | 2.3127%            | 1.6127%            | -0.0261%        | -0.7262%        |

The apparent 2.31% success in one cell depends on withholding early
feedback from the comparator. It disappears when the comparator can
retry early. A history-free policy has a 50% chance of first-try success
in each block for every fixed address schedule, by symmetry. Sending
the whole block to both buffers always costs at least as much in this
model. A still cheaper pilot could only weaken the case for memory.

With immediate receipts, one, four and eight blocks yielded respectively
0%, 0.0021% and 0.1120% stable savings. Under change the sequence was 0%,
-0.0153% and 0.0407%. In both masked and independent controls the paid
memory lost 0.1376% at eight blocks, exactly its seven gap charges. These
are conditional expectations over a finite grid, not independent
replications or confidence intervals.

### Upper bounds

For block `i` let `d_i` be the measured cost of the prefix that would
be repeated. The history-free expected debt is `sum(d_i)/2`. With a
stable route the last-success debt is `d_1/2 + 7*0.006`. With one
unknown switch it adds `sum(d_2 ... d_8)/7`. The observation-respecting
optimum uses the minority count of next links in each allowed history
cell. This is exact for the stated policy class because the dispatcher
reveals the same receipt regardless of the first guess and there is no
effect of the guess on future demand. The optimal policy is granted the
regime distribution, not the switch time.

* With immediate feedback, even a perfect observer with **zero costs**
  can save only 0.269% on average. The paid optimal-history policy saves
  0.112% on stable paths and 0.077% under change.
* With eight-write delays, paid optimal history under change reaches
  1.900%. Its free-history bound is 2.038%. That small margin is not a
  case for declaring storage and updates free.
* Retrospective timing check: allow any eight distinct first-write
  positions on the same 64-update trace. A fair random first address,
  followed by immediate retry, has expected debt no greater than half
  the sum of the eight largest charges. A zero-cost oracle cannot save
  more. The largest such bound on any start was **1.0234%**. Even
  rearranging the work cannot get to 2% under these assumptions.

### Accounting

Mean initial reserve was 30.5328. Mean native terminal reserve was
29.2972 before incremental debt. The 64 scored cognitive updates cost
1.5923 on average. Over all 66 native steps, including the two-step tail,
mean gross input was 186.2318, background loss 135.8284 and boundary
waste efflux 0.1064. Internal transfers included 41.7192 synthesis and
upkeep, 0.7827 movement and 1.7429 cognitive updates. The largest native
balance residual was below `2.6e-12`. These global flows are not additions
to local reserve.

All 8,768 simulated receipt histories completed all 70,144 blocks. Their
lowest modeled remaining reserve was 27.61. At the eight native block
endpoints the minimum catalyst, membrane and enclosed catalyst fraction
were 27.10, 38.83 and 0.8523. These are sampled engineering checks, not
evidence of uninterrupted viability. The aligned debts are in the
[screen records](./lab/aci_maintenance_economy_results.json.gz).

## Does a native update affect a different operation?

The [post hoc native check](./lab/aci_write_consequences.py) forked each
of the 512 observed updates individually, retained precursor and waste
charges, transport and passive decay, and withheld only the cognitive
update increments. The intact reconstruction had to match the native
fields bit for bit before a cut was accepted. Each branch took one more
ordinary step. No cut was carried back into another trial.

All 512 cuts changed next-step polarization and precursor fields. Median
Euclidean differences were 0.001434 and 0.00008170 respectively. The
minimum differences were 0.000770 and 0.00005755. These magnitudes do
not establish useful action, loss of capability, or an observable
internal acknowledgment. They show a causal effect of ordinary updates
while their cost is held fixed. The combined cut does not localize the
effect to a particular field. See the [matched cuts](./lab/aci_write_consequences_results.json.gz).

## Does one operation of delay change the decision?

To test whether retry can restore the original trajectory, the
[timing check](./lab/aci_recovery_timing.py) actually transfers the retry
charge from precursor to waste at peak catalyst. A failed attempt costs
the current native cognitive payment again. On remembered routes each
gap also costs 0.006. The native solver carries those expenses forward.
There is no direct reward for remembering.

Compare immediate restoration with one operation of delay. In the latter
branch, let the missed increment affect one step, then copy only the 17
cognitive fields from the immediately restored branch with the same
retry debit. Do not reset the changed polarization, catalyst, precursor
or other fields. This is an idealized intervention by the experimenter,
not a recovery algorithm available to the organism. The dispatcher acts
on the reference sequence of write identifiers, not endogenous detection
of a failed transmission. These are separate engineering cases, not the
uniform switch-time distribution used in the reduced screen.

| Link history              | Immediate retry | One operation late |
|---------------------------|-----------------|--------------------|
| Stable                    | 0.0524%         | 0.0563%            |
| Switched after block four | 0.0473%         | 0.0517%            |

Entries are mean savings relative to trying address zero first, balanced
over both initial addresses, as a percentage of starting reserve.
All 128 recorded branches met sampled viability floors. Of the delayed
branches, all 48 with at least one miss still had a different motor field
at the end. The differences persisted but did not approach the material
gate. No inference of loss of a required future capability follows.
The [timing records](./lab/aci_recovery_timing_results.json.gz) include
per-block charges, checks and final tensor digests.

## Implication for the roadmap

The cheaper alternative that survived was retry, not better inference.
The current fixture has no independent reason that a mistake must remain
hidden for a whole block. It also guarantees recovery. Do not extend the
horizon, slow the comparator or weaken the threshold to admit it.
Evidence that a naturally missed update irreversibly removes an otherwise
available later action, or that native feedback really has a long delay,
would challenge the cheap-retry assumption. Without that evidence stop
this branch before comparing architectures. No inference of sentience,
subjective experience or acquisition of an identity model follows.

## Reproduction

Run from the repository root. All three programs print JSON without replacing
the archives. The [tests](./lab/test_aci_maintenance_economy.py) include
the disabled-retry control, all 256 history-free address schedules at
two delays, independently calculated debts and measured cut invariants.
One complete start (29600, supply link zero) replayed exactly, including
all 64 cuts. All 512 cuts and 128 timing records also reproduced on
rerun. This is not independent replication.

```powershell
python -m lab.aci_maintenance_economy
python -m lab.aci_write_consequences
python -m lab.aci_recovery_timing
python -m pytest -q lab\test_aci_maintenance_economy.py lab\test_aci_admission.py
python verify_all.py --skip-pytest --self-perception
```
