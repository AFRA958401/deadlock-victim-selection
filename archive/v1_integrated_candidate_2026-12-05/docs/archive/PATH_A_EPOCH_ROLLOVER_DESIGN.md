# Path A: bounded victimisation epochs (revised prototype)

## Rule
Path A limits a process to at most K selections in a *victimisation epoch*. Eligible cycle members are scored as before. If all members of the detected cycle have reached K in the current epoch, the policy resets the epoch counters for those cycle members and selects a victim instead of returning no victim.

## What is established
For each epoch, the selection count for a process is bounded by K because selection is only permitted while its epoch counter is below K. Epoch rollover is explicit and cycle-local. Under the assumptions that a cycle is correctly detected and victim rollback releases the required resources, the rule avoids leaving a detected cycle unresolved solely because all members reached the cap.

## What is NOT established
This is not a lifetime bound: epoch rollover can allow repeated victimisations over time. It does not prove starvation-freedom, eventual completion, or a finite global recovery bound under arbitrary arrivals and changing cycles. It also does not establish performance superiority.

## Required future proof/model work
Formalise detection and rollback assumptions; model overlapping cycles and resource multiplicity; prove a cycle-breaking action releases at least one edge in the detected SCC; evaluate repeated rollover and victim fairness; include unresolved cycles and termination as outcomes.
