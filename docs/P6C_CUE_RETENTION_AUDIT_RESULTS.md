# P6c phase-resolved readability of the fourth cue

**RECURRENT LOSS IN 8/8.** Both cues are almost perfectly
decodable just after the fourth probe. Over the next two
recurrent updates the fourth cue becomes substantially harder to
recover, while the first remains readily decodable. The design
was frozen at `dadff280`.

| Probe timing | First cue AUROC | Fourth cue AUROC |
| --- | ---: | ---: |
| After cue arrival at the fourth probe | .9989 | 1.0000 |
| After two more recurrent updates | .9969 | .6859 |
| Before the late wear interval | .9959 | .6241 |
| After powered wear, before the administered fault | .9955 | .5359 |
| After the administered fault | .9888 | .5276 |

The registered wear-loss criterion requires strong readability
at the sixth output and is reached in none. Later stages still
reduce readability in the paired medians. The late probe also
fails the available-but-unused criterion in all eight, narrowing
the case for improving the final reader alone. This is a
comparison of trained probes of equal capacity, with no claim of
information loss for every decoder. The deployed scores were
bitwise unchanged. Probe fits and the audit replayed exactly.
