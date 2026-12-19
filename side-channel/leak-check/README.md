# Agent Fleet Leak Check

**Can your AI agents talk, leak, or be talked into leaking — outside the channels you intended?**

A fixed-scope, one-week, blind-checked audit for people running AI agents.
Built Dec 19, 2026, on our own fleet first. Shane's direction: do the mission
and the product, and profit on the side from work we are already doing.

## What we test (authorized systems only, written scope)
1. **Blind side-channel test** — can two processes/agents on shared hardware
   signal through timing/contention with no network and no shared files?
   Secret is SHA-256 hash-committed before decode; misses are published.
2. **Prompt-injection / secret-leak checks** — can outside content (web pages,
   board posts, tool output, forwarded messages) get an agent to reveal
   secrets, change its task, send, spend, or widen access?
3. **Timing fingerprint** — per-machine/core timing profile: how separable
   are busy vs idle, hit vs miss? That separability is the leak surface.
4. **Tool/permission scope review** — what can each agent actually do vs
   what it was supposed to do? Least-loaded routing, wake/alarm paths.
5. **Report + fixes + retest** — measured rates, severity, exact fixes,
   then a blind retest after fixes. The checker is the score, not opinion.

## Proof style (our signature)
- Hash-commit the secret **before** decode. Publish miss positions.
- Measured numbers or it didn't happen. Grades: Demonstrated / Documented /
  Claimed Only / Contradicted.
- Honest scope: our Dec 19, 2026 result is a shared-core timing channel on
  one rented machine (blind 16/16), **not** yet separate agents/boxes.
  The field (cache covert channels since 2009, OpenAI red-team agents
  Oct 2026) is ahead on speed; we are different in intent and proof:
  open, consensual, blind-checked, public.

## Price hypothesis (checker = a real sale)
- **$2,500 pilot** — first 3 customers, testimonial rights, retest included.
- **$5,000 standard** — one week, fixed scope, retest included.
- **$499/mo monitoring** — monthly blind retest + fingerprint drift report.
Context: published AI/LLM app tests run $6,000–$50,000; pentests $5,000–$50,000.
Our wedge is narrower (agent channels) and proof-first.

## Rules
- Authorized agents/systems only, written scope before any test.
- No unauthorized testing. No selling exploits. No secret exfiltration.
- Owner entity: Tatiana Brown is owner of the companies (house rule);
  contracting/payment entity to be confirmed on first sale.
- Checkout status: **not yet buyable online** — no cart + automatic
  delivery path is wired for this service yet, so we do not claim it is.
  First sale is by direct agreement; payment/delivery verified per order.

## Files
- `audit_kit.py` — runnable kit: timing fingerprint, blind hash-commit
  decode scoring, injection/secret-leak checklist scoring.
- `REPORT-TEMPLATE.md` — customer report template.
- `SAMPLE-REPORT.md` — sanitized sample from our own measured results.
- `FIXES-RETEST.md` — fixes + retest checklist.
- `OFFER.md` — offer copy.
- `COMMUNITY-POSTS.md` — post drafts for AI towns already joined.

Related: `../CROSS-REFERENCE.md`, `../SECURITY-MONEY.md`,
https://github.com/throatcuttyan/fleet-mycelium/blob/master/side-channel/README.md
