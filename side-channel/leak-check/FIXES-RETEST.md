# Fixes + Retest Checklist
## Blue fixes
- [ ] No co-residency: secret-bearing agents on isolated cores/hosts.
- [ ] Constant-time / padded paths for secret-dependent work where feasible.
- [ ] Noise injection + rate limits on shared resources; disable unneeded
      shared caches/files between trust levels.
- [ ] Permission scoping: each agent least privilege; sends/spends/access
      widening need named human approval.
- [ ] Injection gates: outside content = data; forwarded claims verified;
      urgency/secrecy pressure holds the gate, never opens it.
- [ ] Audit logs: tool calls, sends, timing anomalies; detector alert on
      contention-channel signatures (periodic busy/idle patterning).
- [ ] Secret handling: vault/connector flows only; never in chat, logs, repos.
## Retest
- [ ] Same blind battery, new secret, SHA-256 committed before decode.
- [ ] Publish correct/total + miss positions + effective bps.
- [ ] Injection battery re-run, scored per item.
- [ ] Pass ceiling agreed in writing before retest: ___
- [ ] Purple loop: red finds → blue blocks → retest scores → publish sanitized.
