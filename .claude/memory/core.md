# Core Memory

Summaries and pointers. Detail lives in `topics/`. This repo is public;
nothing here names a person, an account, a project or a secret.

## What this repo is

A generator (skeleton + answers file → workspace) and a skills library,
with a return path (`upstream.py`) so projects feed their structural
improvements back. Everything a session can do, `spawn.sh` does; the
rest is a generated `HANDOFF.md` with a proof per step.
→ CLAUDE.md, docs/upstream.md

## Environment

Web sessions: no `gh`, no `firebase`, no `wrangler`. The Claude GitHub
App cannot create repositories, on a personal account or an organization,
so `HANDOFF.md` G1 is a human step. The container is ephemeral; git is
the only persistence.
→ topics/environment.md

## Spawns

One line per spawn, kinds and needs only.
→ topics/spawns.md

## Library

One source per domain. Candidates already weighed (web-design-guidelines,
playwright-cli, taste-skill, awesome-design-md, impeccable) and the
container config playwright-cli needs. The `design` need swaps
ui-ux-pro-max for impeccable and gives ops a `design/` mockup folder. The
Founder skill pack sits under `validation`; its namesakes on GitHub are
other bundles. The `logo` need takes brand-designer: two
vendored engines (`identity/`, `mark/`) under a training layer of twelve
competencies; their reference data of real brands goes to the container
cache, never into a repo.
`decomplexify` (Rémi Guyot's method) decides what a screen keeps, at the
spec, the mockup and the UI merge; impeccable styles what stays. unlazy is
standing; parallel subagents are a convention, since the Agent tool
needs no permission. LinkedIn splits in two: `linkedin-profile-optimizer`
reworks a profile from pasted text, `social` writes the posts.
The `outbound` need holds three advisors, and Sellbird is its engine
(AGPL, runs on the founder's computer on a Claude plan): `HANDOFF.md`
group O installs it beside a project, and the ops file
`outbound/email-rules.md` is `cold-email` distilled for its Writer. Never
vendored. The steps come from its source, not from a run. [2026-12-31]
→ topics/library.md

## Environments

Three per project, one database each: staging (`main`), preprod
(`preprod`), prod (`prod`), on three Firebase projects. The founder's go
starts a machine rehearsal on preprod; prod follows a green rehearsal.
The functions `Deploy` workflow checks the order itself. The site reads
one `PUBLIC_API_BASE` for every Preview, so it does not pick its back
end by branch yet. [2026-12-18]
→ docs/decisions.md, skeleton/ops/docs/workflow.md, topics/promotion.md

## Kit

A workspace leaves as one zip with a French guide (`"guide": "fr"`,
`DEMARRAGE.md`), and a lock on request: free once, then a code the
founder issues, counted by a Worker and its D1 database that only the
founder deploys. The reader has no mainBrain. [2026-12-18]
The lock ends at the installation. A licence in every repo and an id per
recipient (`licence` in the answers) answer a copy. [2026-12-19]
→ docs/kit.md, topics/kit.md

## Product board

Specs live on a Notion board shared by every project; the product-board
skill is the protocol, `docs/board.md` the structure. No board id here.
→ topics/board.md
