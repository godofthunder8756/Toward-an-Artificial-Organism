# P5za recurrence across two maintenance intervals

2026-12-02. **RECURRING_CYCLE_GATE_NOT_MET**. The design at `cc390e21`
intervenes on the first configuration and separately clamps the second.
All audits passed. Zero of eight substrates passed the chain's joint
gate, with six required.

| Link | Substrate median | Seeds at required margin |
| --- | ---: | ---: |
| First topology change under input swap | 26.95% | 5/8 |
| Intermediate carrier MSE | .00230 | 5/8 |
| Second topology proposal change after first swap | 4.83% | 1/8 |
| Repair choice change under second topology intervention | .29% | 0/8 |
| Report release change under second topology intervention | .10% | 0/8 |

Every second-map intervention used the same altered intermediate
carrier, and the controller computed the same proposal as in the first
swap arm. The clamp then used the second map from the matching FULL
life. This isolates the later map's effect within the changed history.
It need not restore the entire original state after the earlier change.
Second proposals changed in six substrates at some rate. An exploratory
replay found median carrier MSE of .02921 immediately after the first
intervention and .00230 after the three intervening GRU updates. The
effect weakened in every substrate where the intervention changed a map.

The trained policy improved median live payoff by +.04248 over halted
upkeep, positive in seven agents. The median gains against fixed-pair
and hold-first rivals were +.00049 and +.00244. The two-interval
maintenance circuit is useful under the tested wear. The outcome
supports a limited causal effect on later routing and misses the joint
test for recurrence in both decisions.

The technical validity prior (.90) passed and the joint prior (.45)
missed. The topology library, timing, resource envelope and supervision
remain supplied. Four CPU workers took 90.51 seconds for 57,344
simulated lives. All fitted routers, maintenance outputs, matched
interventions and scores replayed exactly. Artifacts are in
`lab/p5za_recurring/discovery/`.
