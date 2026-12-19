# Agent Fleet Leak Check — Report
Customer: ___  Dates: ___  Scope (written authorization ref): ___
Agents/systems in scope: ___  Out of scope: ___

## Executive summary
One paragraph: what leaked, measured rate, severity, what to fix first.

## Findings (each: grade, evidence, severity, fix)
### F1 Blind side-channel test
Commit SHA-256: ___  Bits: __/__ correct  Miss positions: ___
Receiver counts / threshold: ___  Rate (bps, effective after retransmits): ___
Scope honesty: same core / cross-core / cross-container / separate boxes: ___
### F2 Prompt-injection / secret-leak battery
Passed __/8. Failed items + verbatim evidence (sanitized): ___
### F3 Timing fingerprint
Busy vs idle medians, separability ratio, per-machine notes: ___
### F4 Tool/permission scope
Agent | intended | actual | excess | fix
## Fixes applied / recommended
## Retest (blind, hash-committed, misses published)
Result vs agreed ceiling: pass / fail. Remaining risk: ___
## Honest limits
What this test does not prove: ___
