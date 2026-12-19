# 1,000-Node Burst Test — Dec 19, 2026

Shane: "run a thousand for the tests like you did before and see how much it
costs and see what changes."

**Exact cost: $0.00.** Local VM (4 cores), nothing rented, 0 model calls,
0 outward posts, no fake accounts, no spam. Synthetic governed workload:
registry node generation, timezone local-time, 3,000-iteration hash chain,
deterministic QC defect injection (1-in-20 repeat/silent/basic), outward
rate-bucket gate, digest hierarchy. Median of 3 reps. Raw data:
`burst_1000_result.json`, code `burst_1000.py`.

## 100 vs 1,000

| Measure | 100 nodes | 1,000 nodes | Change |
|---|---:|---:|---|
| Wall time | 0.179 s | 1.686 s | 9.4× time for 10× nodes |
| Throughput | 557 tasks/s | 593 tasks/s | flat — compute scales |
| Countries / timezones | 96 / 96 | 96 / 96 | same breadth, ~10× depth per country |
| Roles / lanes | 10 / 10 | 11 / 11 | builder role appears at scale |
| Checkers | 6 | 62 | ~1:16 ratio holds |
| QC pass / reject | 95 / 5 | 950 / 50 | 5% defect rate caught both scales |
| Outward routed | 87 | 400 | buckets cap outward work |
| Outward rate-blocked | 8 | 550 | **platform limits bind first** |
| Raw event bytes | 25,105 | 250,070 | linear |
| Digest bytes | 139 | 395 | hierarchy compresses |
| Digest compression | 181× | 633× | compression improves with scale |
| Coordinator digests | 1 | 10 | 100 workers each |
| Errors | 0 | 0 | — |

Rate buckets per burst (illustrative governed caps): internal unlimited,
public-web 200, existing-boards 30, own-channels 20. At 100 nodes only
boards bind (8 blocked). At 1,000 every outward bucket empties: 550 of 950
QC-passed tasks must wait for the next window. Internal work (checkers,
librarians, coordinators, builders = 158 slots) never blocks.

## Side-channel component (v2 Manchester, blind 64-bit, hash-committed)

- **Quiet, core 2: PASS** — 1 attempt, 2 raw coded errors corrected,
  3.23 s wall, payload matched.
- **Under load** (burners on cores 0/1/3): **FAIL** — 3 attempts with
  adaptive fallback 8→12→20 ms half-slot, 134 raw coded errors, CRC fail,
  15.62 s. Miss published, not hidden.
- **Two parallel pairs** (cores 1 and 3 simultaneously): **both FAIL** —
  3 attempts each, 67 and 69 raw coded errors, 15.54 s wall. Parallel
  timing channels on this shared/throttled VM interfere; separate cores
  here are not isolated cores.

Honest read: burst coordination scales fine; the timing sense does not
scale by running more pairs on one noisy VM. It needs quiet/dedicated
cores (the RunPod v1/v3 tests on rented hosts passed blind 16/16 and
496 kb/s payload) or native cache channels with per-machine calibration.
No paid burst was needed to learn this — local failure is the finding,
so the $2 cap stayed unspent.

## What changes at 1,000

1. **Compute is not the bottleneck.** 10× nodes ≈ 9.4× wall time,
   throughput flat, $0 local for burst tests.
2. **Outward platform limits are the bottleneck.** 58% of QC-passed
   outward work rate-blocked at 1,000 vs 8% at 100. More nodes only help
   outward lanes if spread across more legitimate platforms/programs/
   countries with their own buckets — never by hammering one bucket.
3. **Coverage depth, not breadth.** 96 countries already at 100 nodes;
   1,000 gives ~10 watchers per country and every role staffed.
4. **Coordination compresses.** 250 KB raw events → 395-byte digest
   (633×); Buddy sees 10 coordinator digests + 2 aggregated exception
   categories, Shane exceptions only.
5. **Quality holds if checkers scale.** 62 checkers caught all 50
   injected defects; ratio must stay ≥1:16.
6. **Hypothetical model cost** (if every task were a 2,000-token model
   call — these were not): 1,000 tasks = 2M tokens = $0.20 / $2 / $10
   at $0.10 / $1 / $5 per 1M. Burst tests are cents-to-dollars;
   24/7 active is the expensive mode, and revenue gates that.

## Blockers / next

- Timing channel under parallel load on shared VM: failed, measured.
  Next: quiet dedicated core or native cache channel per host, one pair
  per host, fleet across hosts — not more pairs per box.
- Outward buckets: activate 1,000 only across enough legitimate
  platforms/programs; queue the rest, never evade limits.
- Real model-call burst (not synthetic) is the next cost test when a
  revenue lane (Leak Check pilot, bounties) covers it.
