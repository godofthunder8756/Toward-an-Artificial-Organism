# P7ba traces independent motor and routing effects in one acquired life

The carrier used the P7ay evaluator and allocator, with a new motor fit from the measured returns of five physical repair pulses. The motor received the same error assessment as the allocator. The motor-only replay kept the paid operation fixed. The allocator-only replay held the actual motor pulse fixed. The source reversal left measurement magnitude and primary readings unchanged.

| Registered criterion | Scheduled matched | Scheduled shifted | Acquired matched | Acquired shifted |
| --- | ---: | ---: | ---: | ---: |
| Assessment changes the motor pulse and a post-repair error pattern | 1/8 | 0/8 | 2/8 | 0/8 |
| Two independent specialists respond in the same lives | 0/8 | 0/8 | 0/8 | 0/8 |
| Independently chosen probes return changed evidence to evaluation | 0/8 | 0/8 | 0/8 | 0/8 |
| Both specialists respond and the same life completes a return | 0/8 | 0/8 | 0/8 | 0/8 |
| Source-aware motor improves verification and final data | 0/8 | 0/8 | 0/8 | 1/8 |

Across 2,132 eligible offers, reversing the source label changed 59 physical motor pulses and 45 paid switching decisions. One acquired life had both effects in separate replays. On matched seed 6304 at offset 6195, changing the source estimate given to the allocator changed a switch to lane 1 into an immediate probe of lane 0. Changing only the estimate given to the motor changed its actual command from .18 to .09 at the same payment and signed calibration. A later unforced probe pair on different lanes occurred elsewhere. The same-life test did not reach a complete return in this assay.

In that same life, both later branches had one unit. The switched branch saved and the other chose to renew. Paying for an equivalent probe in each branch at that offer returned different evidence and changed the next assessment. The independently chosen return stopped at the saved unit. In the earlier P7ay acquired return on seed 6301, adding the new motor kept the two early work choices but moved the alternate continuation from renewal to protection despite its two earned units. The earlier shifted scheduled return survived the motor change. This makes the shared dynamics of the decisions part of the experiment. [Case replay](../lab/audit_p7ba_combined_lives.py)

In an exploratory transfer on five cases selected for their prior causal effects, the P7az continuation and the P7ba motor ran together without refitting. The acquired case with independent use by both specialists still changed its motor pulse and post-repair error. The two branches each chose protection with one unit, though each could afford a probe that returned altered evidence in the diagnostic replay. Three scheduled cases completed learned returns with no independent motor response. All five fell short of the conjunction of independent specialist use and a completed return. [Combined replay](../lab/audit_p7azba_specialist_continuation.py)

[Frozen protocol](P7BA_SHARED_EVALUATION_SPECIALISTS_PROTOCOL.md) · [Full report](../lab/p7ba_shared_evaluation_specialists/discovery/REPORT.md)
