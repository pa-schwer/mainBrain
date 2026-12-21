---
id: 13
title: "Parallel research subagents share one web-search budget, and nothing splits it"
status: open
type: open-source
skill: []
proposes_skill: []
siblings_checked: "none: the rule lives in the parallel-subagent convention of CLAUDE.md and library/harness/settings.json, which carry no family; unlazy launches parallel leaves too and would inherit the same fix"
area: "parallel subagent convention; research fan-out"
date: 2026-12-21
session_context: "A market-research session fanned out eight parallel research subagents, then five verification subagents, through the deep-research coordinator pattern."
parked_until:
resolved:
resolution:
reference:
---

**Issue:** Eight research subagents launched in one message shared a single
web-search cap for the session. The first agents to run consumed it; the
others ran out after 6 to 35 searches each and finished on direct page
fetches. Every agent reported the same gap: the checks in the local
language, the ones that decide whether a market is open, never ran. A
second round of five verification agents, each told "at most 30 searches",
used its 30 and finished its checks. The coordinator prompt set no per-agent
budget in the first round, so nothing protected the late runners.

**Suggested improvement:** Where the convention tells a session to launch
subagents in parallel, add one line: any shared, capped resource (web
searches, API quotas, rate-limited endpoints) gets divided before launch,
and each brief states its share ("at most N searches; spend them on the
checks that decide the verdict first"). Apply it to the `Agent` rule in
CLAUDE.md and in `library/harness/settings.json`'s companion text, and to
unlazy's parallel leaves.

**Principle:** A cap shared by parallel workers is consumed first-come; give
each worker an explicit share in its brief, and tell it which questions to
spend that share on first.
