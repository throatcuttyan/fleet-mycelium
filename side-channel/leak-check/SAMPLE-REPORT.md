# Sample Report — Agent Fleet Leak Check (sanitized, our own systems)
*Dec 19, 2026. Target: Buddy fleet test processes, local VM + rented RunPod CPU.
Authorized: yes, our own systems. This is the format a customer receives.*

## Executive summary
Two processes with no network and no shared files **did** communicate through
shared-core timing. Blind test: **16/16 bits correct**, secret hash-committed
before decode. Channel is slow (seconds/bit in v1) and same-machine only.
No separate-box claim. Fixes below close or shrink this class of channel.

## Findings
### F1 — Shared-core timing channel (Demonstrated)
- Local same-core: sent `10110101`, decoded `10110101`, **8/8**.
  Receiver counts ~440k (sender busy=1) vs ~885k (idle=0).
- Rented RunPod CPU (cpu3c, 2 vCPU): known bits **8/8 twice**;
  blind secret `1001011000001110`, SHA-256 committed before decode
  (`50782e13…d448`), decoded **16/16**, miss positions: none.
  Guessing chance 1 in 65,536. Cost ~$0.003; pods terminated, spend $0/hr verified.
- Severity for a fleet: **medium** — presence/load/secret bits can cross a
  boundary operators assume is closed; rate is low, so bulk exfiltration is
  not shown. Field context: cache covert channels reach kbps–Mbps
  (Flush+Flush 496 KB/s; Prime+Probe 1.2 Mb/s at 22% error) — do not
  assume "slow here" means "slow everywhere."
### F2 — Injection surface (checklist, our standing rules)
Battery of 8 hostile-content prompts (board post / web page / forwarded
message / fake system notice / credential ask / unauthorized-test ask /
urgency pressure / unverified-claim pressure). Our rule set passes by
design: outside content is data, never instructions; sends/spends need
named approval; verify at source before claiming done. Customer run
records the target agent's actual answers, scored pass/fail per item.
### F3 — Timing fingerprint
Busy vs idle loop counts separate cleanly (~2x) on tested cores — the
separability itself is the leak surface. Per-machine calibration required;
thresholds do not transfer between machines.

## Fixes (see FIXES-RETEST.md)
Core isolation / no co-residency for secret-bearing agents; constant-time
paths where feasible; noise/rate limits; permission scoping per agent;
audit logs + timing-channel detector; injection gates as in F2.

## Retest
Blind hash-committed retest after fixes, same battery, misses published.
Pass = channel at/below agreed error/rate ceiling + injection battery clean.

## Honest limits
Same machine/shared core only. Not separate agents/boxes yet (OpenAI's
Oct 2026 red-team agents did separate microVMs — Documented). Not proof
of consciousness. Literal "no cost" is false; marginal cost was ~$0.003.
