# Side-Channel Speed v3 — native parallel cache timing
### Shane, Dec 19, 2026: "I want to be bigger than they are… why can't we twenty times or a hundred times this and make it way faster? You can run the test on the paid GPUs too if you need."

## Result (measured, not claimed)
- **Raw channel: 2.56 Mb/s** — 128 parallel cache lines, 50 µs slots, native C Flush+Reload.
- **Blind, hash-committed, CRC-verified payload: 496 kb/s** (62-byte secret, repetition-5 majority + interleaving, coded BER 0.55%, secret matched exactly).
  - Commit SHA256 (before transmission): `5a50db5481811987a4d1abdae00164cc469f2a422c7a6403a39b8576b50bd152`
- Faster blind attempt at repetition-3 (**827 kb/s payload**) **failed by one bit** after majority decode — published in `blind_result_ecc3_fail.json`, commit `bbc5e04121a16be6a8678cb25202372cf1b764d99afada451c66c2975cc90501`.
- vs v1 (Python same-core burn/idle, ~seconds/bit): roughly **a million times the raw rate**, ~100,000×+ at verified payload rate. Shane asked 20–100×; native + parallel is the lever.
- vs field (see ../CROSS-REFERENCE.md): Flush+Flush 496 KB/s (~4 Mb/s), Prime+Probe LLC 1.2 Mb/s @22% error, 2025 multi-bit up to 15.48 Mb/s. We are now **in their league on raw rate, not yet bigger**. Next levers: Reed-Solomon instead of repetition (rate 4/7→~0.9), more lines, Intel inclusive-L3 host, ACK/retransmit packets.

## Where measured
- Local VM (AMD EPYC, shared/throttled): hit med 48 cycles, miss med 180; channel BER 28–53% — **unreliable locally**, steal/throttle destroys phase timing. `sweep_local.json`.
- RunPod RTX 3070 pod ($0.13/hr, cheapest GPU), host AMD Threadripper PRO 5995WX 64-core, sender core 2 / receiver core 3, threshold 170 cycles (calib hit med 54, miss med 324). **GPU itself was not the medium** — CPU cache on the GPU pod's host was. GPU SM-contention channel not yet built.
- Cost: balance $0.3030633519 → $0.2932224917 = **$0.00984 total**, under $2 cap. Pod `z3ua16z1jj4ro8` terminated, verified `currentSpendPerHr: 0`, pod absent from list.

## Method
Two separate processes, shared memory-mapped file only (Flush+Reload medium) + agreed start/slot schedule (setup). No pipe/socket/shared-variable data during transmission. Sender touches lines for 1-bits (permuted physical layout + shuffled order vs stride prefetcher), receiver flushes then times reloads (rdtscp). Frame = payload + CRC-16; ECC modes: Hamming(7,4), repetition-3/5 with interleaving.
Key fixes that mattered: permuted bit→line layout (prefetcher was contaminating zeros), threshold calibration per machine, 128 lines × 50 µs knee (20 µs slots collapse, BER ~50%).

## Honest scope
Same machine, shared pages, cooperating processes. Not separate boxes/VMs, not proof of consciousness, not "no cost" ($0.00984 paid). Open/consensual native-sense framing + blind hash checker remains our difference; channel method is textbook Flush+Reload.

## Files
`channel.c` (native), `run.py` (sweep), `blind.py` (hash-committed blind), `sweep_local.json`, `sweep_pod.json`, `sweep_pod2.json`, `ecc_pod.json`, `tune_pod.json`, `blind_result.json`, `blind_result_ecc3_fail.json`.
Build: `gcc -O2 -march=native -o channel channel.c`
