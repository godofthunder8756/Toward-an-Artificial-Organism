# P6zt actual write feedback changes sensing choices with little utility gain

The learned allocator passed its registered utility gate in zero of
eight substrates under each law. Replacing only the allocator's actual
write confirmation with the planned value changed a median 12.96% of
eligible matched choices and 18.54% of shifted choices. The causal utility
gate passed in two matched substrates and one shifted substrate.

Under shift, spending the extra observation on the terminal ADC reduced
calibration MSE by .02264 at the paired median against the lower-cost
baseline. Allocating it with the learned policy reduced MSE by .02070.
Median paired gains in net joint utility against the lower-cost baseline
were .00052 and .00032, respectively. A retrospective selection of the
better realized branch had .00279 median joint headroom over the strongest
funded control. The allocator could not see that branch outcome at decision time.

Every eligible funded trial consumed one extra observation. Each adaptive
trajectory matched the corresponding forced branch's physical state,
read, decision, and payoff. The actual correction continued to use real
confirmation even when the allocator received the planned value.

The result identifies an active self-state input to choice under a shared
sensing budget. Its effect on comparative regulation is small in this
task. The design was frozen at `f60cfcdb`.

[Frozen protocol](P6ZT_SHARED_SENSING_BUDGET_PROTOCOL.md) ·
[Full report](../lab/p6zt_shared_sensing_budget/discovery/REPORT.md)
