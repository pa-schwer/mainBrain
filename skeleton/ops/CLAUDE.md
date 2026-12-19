# {{PROJECT}}-ops

Orchestrator and guardian of the data model. Skills, docs, canonical schema,
cross-repo scripts.

This repo never contains product code. If you are about to write a React
component, a Cloud Function, or an Astro page here, you are in the wrong
repo.

Spawned from mainBrain on {{DATE}}. `docs/product.md` says what the product
is; this file says how the repos work.

## Product

{{DESCRIPTION}}

The rest is in `docs/product.md`: who it is for, what it promises, what the
promises cost when missed. A promise with a number in it becomes a constant
with a test in the functions repo, never prose alone.

How it speaks is in `BRAND.md` at the root of this repo: the voice, the
copy rules, the checklist for any pull request that changes visible text.

## Architecture map

{{REPO_SUMMARY}}, no submodules. Each deploys independently.

```
{{PROJECT}}/
{{ARCHITECTURE_MAP}}
```

Forbidden zones, enforced by review:

| Repo | Must not contain |
|---|---|
{{FORBIDDEN_ZONES}}

## The schema rule

`{{PROJECT}}-ops/docs/schema/types.ts` is the ONLY place a data type may be
changed.

Every product repo holds an exact copy, updated in the same work cycle as
the canonical file:

{{SCHEMA_COPY_LIST}}

Never edit a copy.

`scripts/check-schema.sh` runs before any commit touching data shapes, and
in every product repo's CI. It exits 1 on drift and prints the diff.

Repos sharing a data shape drift within a week. When they do, the drift
surfaces as a runtime bug in production rather than a type error in CI.
That is the whole reason this repo exists.

Schema changes are additive: new fields are optional, nothing is renamed,
nothing changes type. A change that cannot be additive ships with a tested
migration in the same pull request.

All timestamps are epoch ms `number`, never a database `Timestamp`. The
same type crosses the wire to the dashboard without a converter, and a
latency metric is a subtraction.

## Secrets

Secret names this project uses: {{SECRET_NAMES_OR_NONE}}.

A secret lives in Firebase Secret Manager or in a GitHub repository secret.
None is ever committed, echoed into a log line, written into memory files,
or pasted into an issue. `scripts/bootstrap.sh` does not touch them.
`docs/environments.md` says what each is called and where it lives.

## Conventions

- TypeScript strict everywhere.
- Conventional commits.
- Three environments, one database each. `main` deploys to staging.
  `preprod` deploys to preprod and only moves on the founder's go after a
  staging test. `prod` deploys to prod and only moves once the rehearsal
  on preprod is green. Every change goes through a pull request that
  Claude opens and merges when the gates are green, without asking.
  Delivered means on `main`. The founder is asked one thing, go prod. See
  `docs/workflow.md`.
- All copy in {{COPY_LANGUAGE}}, by the rules in `BRAND.md`. Read that file in
  full before writing anything a user will read.
- Design tokens are never hardcoded. They come from `docs/design-system.md`,
  which is a placeholder until the tokens are supplied. Until then build
  with Tailwind defaults; do not invent brand values as a stand-in.
- Every feature lands with a happy-path test, error logging, and a line in
  `docs/decisions.md` if an architectural choice was made.
- No unbounded loop over data, ever. A bound is a constant a test can
  assert.
- Subagents run in parallel. A session launches several at once, without
  asking, whenever the work splits into independent parts: a search across
  repos, one review per dimension, the leaves of an `unlazy` tree. Every
  launch goes out in one message, in the background, before the first
  result is read. Each brief names the files that subagent may write, and
  the session re-runs a subagent's checks before trusting its report.
  `.claude/settings.json` allows `Agent`.
- A design session's title starts with 🫟. A design session is one whose
  goal is a mockup, the design system or its tokens, a logo, or a design
  critique or audit; a session that builds a screen from its mockup is a
  build session and keeps its title. Once the goal is clear, before the
  first change, the session reads its title and, when the 🫟 is missing,
  renames itself `🫟 <title>`, keeping the rest: in a cloud session with
  `get_session` and `set_session_title` from the `claude-code-remote`
  tools, loaded through ToolSearch; in a local one, by asking the founder
  to run `/rename 🫟 <title>`.

## Workflow

`docs/workflow.md` is the working agreement: the founder specs with a
mockup and tests on staging, Claude builds and merges, one human decision
remains and it is go prod. On the go, Claude promotes the tested commit
from `main` to `preprod`, rehearses the release there, and promotes it to
`prod` when the rehearsal is green. Every release to staging comes with an
acceptance journal in `docs/acceptance/`, written from the template there.
Prod waits for a filled journal and a green rehearsal. One goal per
session. Findings outside that goal go to `docs/bugs.md` as one line and
are left alone.

{{DESIGN_SECTION}}## Product board

Specs live on the founder's product board in Notion, one board for every
project. Claude Design writes a spec as a card; the session that builds
it reads the card and moves it from Ready to Live as the work goes. The
founder reads the board, not the repos.

| | |
|---|---|
| This project's board | {{BOARD_PROJECT}} |
| Specs data source | {{BOARD_SPECS}} |

The protocol is `.claude/skills/product-board/SKILL.md`, loaded at
session start. The board's structure (properties, stages, views) belongs
to mainBrain's `docs/board.md`; a session here never changes it.
`docs/roadmap.md` keeps the milestones; the features are cards.

## Human actions

`HANDOFF.md` in this repo lists every step a human still has to do for
this project, step by step, with the check that proves it was done. The
generator also writes it at the root of the workspace; this copy is the
one that outlives the session, so a step done gets its box ticked here.
A session that needs one of them names the step and waits; it never
works around it.
{{GUIDE_NOTE}}
## Upstream to mainBrain

This repo was generated by mainBrain, and mainBrain generates the next
project. A structural improvement made here and left here is lost to every
project after this one. So:

**What is structural.** Anything the skeleton owns: a CI workflow, a
deploy workflow, a script under `scripts/`, the harness under `.claude/`
(hook, settings, security guidance, patterns), a skill addendum, a
convention in a CLAUDE.md, a section of `docs/workflow.md`, the acceptance
template, a rule in `firestore.rules` that every project needs, a token or
schema check. `.mainbrain/manifest.json` lists the exact files, per repo.
Feature code, product copy, the schema's types and `docs/product.md` are
not structural.

**The rule.** A structural change lands in two pull requests in the same
session: one here, one in mainBrain (skeleton, library or handoff). The
session opens both, merges both on green, and writes the mainBrain commit
in the `decisions.md` line for the change. A structural change with no
mainBrain pull request is not delivered.

**The check.** `python3 mainBrain/scripts/upstream.py <this repo>` lists
every skeleton-owned file this project changed since spawn (to upstream)
and every one mainBrain changed since (to pull down). `--patch` writes the
upstream side as diffs against the skeleton, placeholders restored. Run it
at the start of any session that touches structure, and at the end.

**The direction.** mainBrain wins on the generic; this repo wins on the
specific. A rule that only makes sense for this product stays here and is
written so the reverse render leaves it out.

## Scripts

- `scripts/bootstrap.sh` — clone siblings, install deps, check prerequisites.
  Re-runnable. Reports what is missing; never deploys.
- `scripts/check-schema.sh` — diff canonical schema against every copy.
  Exit 1 on drift. Skips a sibling that is not cloned.

## Memory

Hierarchical memory at `.claude/memory/`.

**Session start:** run `/mem load` in background to load context.
**During session:** run `/mem save <observation>` when something worth
keeping turns up.
**When stuck:** run `/mem recall <query>` before asking a question that was
already answered.

Structure: `core.md` holds summaries and pointers, `topics/<topic>.md` holds
the detail. Memory is committed to git, so nothing private or secret goes in
it.

## Skills

Installed from the mainBrain library on {{DATE}}. Three kinds live here, and
the difference decides how each one starts.

**Standing directives.** {{STANDING_SKILLS}} apply to every session. The
SessionStart hook in `.claude/hooks/session-start.sh` loads their directives
from `.claude/session-context.md` before the first turn, because a skill
that only triggers on a description match is not enforceable.

**Automatic, via plugin.** security-guidance runs from its own hooks,
declared by the plugin and not redeclared here: a pattern check on every
edit, a model review of the diff at the end of every turn, and an agentic
review on every commit and push Claude makes. Its repo rules are
`.claude/claude-security-guidance.md` and `.claude/security-patterns.json`.
It is the single source of security review.

`.claude/settings.json` names the plugins ({{PLUGIN_LIST}}), but a cloud
session never installs plugins from a repository: the environment's setup
script does (HANDOFF E2). A session whose skill list lacks them runs in an
environment without that script.

**On demand.** {{ON_DEMAND_SKILLS_OR_NONE}} trigger on what the work is.
They stay out of `session-context.md` on purpose: a directive that fires
every session for a tool used once a month is noise.

`.claude/agents/code-simplifier.md` is an agent rather than a skill, so it
is invoked, never loaded.

The order of work on any code change: write, run code-simplifier on the
changed files, run tests, lint and typecheck, commit. security-guidance
reads along at each edit, at the end of the turn, and at the commit.

| Bundle | Mode | Origin | License |
|---|---|---|---|
{{SKILLS_TABLE}}

Bundles marked with a local change say so inline, so an update can strip
it. The library copy in mainBrain is the reference: run
`mainBrain/scripts/check-drift.sh <this repo>` to see where this repo's
copies differ from it, in either direction.
