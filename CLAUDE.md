# mainBrain

The repo above the projects. It holds the blank skeleton of a working
stack, the library of every skill the projects use, and the generator that
turns a questionnaire into a ready workspace. Its job is to make the next
project start where the last one left off.

**This repo is public.** Nothing in it may name a customer, a person, an
account, a project id, a domain that is not an example, or a secret.
Examples use `example-owner` and `acme.example`. The projects it spawns are
private and stay out of here; they are referred to as "a project", never
by name.

This repo never contains product code, and never contains a spawned
project. A workspace generated here is written next to this repo, not
inside it.

## What is here

```
mainBrain/
├── skeleton/       one blank repo per kind, with {{PLACEHOLDERS}}
│   ├── ops/        orchestrator: schema, docs, scripts, harness seed
│   ├── site/       Astro + Tailwind → Cloudflare Workers
│   ├── functions/  Firebase Cloud Functions v2 + Firestore
│   ├── app/        Vite + React → Cloudflare Workers
│   ├── lib/        pure TypeScript, no I/O, no deploy target
│   └── _shared/    fragments rendered into several kinds (schema CI job, token check)
├── library/        the skills library
│   ├── catalog.json  every entry: kind, mode, origin, license, needs, defaults
│   ├── skills/       vendored bundles, each with its LICENSE
│   ├── agents/       code-simplifier
│   ├── commands/     mem
│   └── harness/      settings, hook, session-context, security guidance and patterns
├── handoff/        the human steps, one section per service, rendered per stack
├── guide/          the getting-started guide a kit carries, one folder per language
├── kit/            the lock of a kit: activation Worker, installer, end-to-end test
├── scripts/        spawn, skills, upstream, kit, check-library, check-drift, check-kit
├── examples/       two answers files: every kind, and ops alone
└── docs/           questionnaire, workflow, decisions, upstream rule, adoption, board, kit
```

## Spawning a project

The conversation is the questionnaire. When someone asks for a new
project, load `.claude/skills/spawn-project/SKILL.md` and follow it: it
asks the questions in `docs/questionnaire.md`, one batch, writes the
answers file, runs the generator, and hands over the workspace with its
`HANDOFF.md`.

```bash
bash scripts/spawn.sh <answers.json> --out <parent dir>
```

The generator renders the skeleton for each requested repo kind, copies
the schema into every product repo, installs the harness and the selected
skills into the ops repo, writes `HANDOFF.md` with only the human steps
that stack needs, installs dependencies, runs typecheck, tests, builds and
the token check in every repo, and makes the first commit on `main`. It
never talks to GitHub, Firebase or Cloudflare; `HANDOFF.md` is where that
starts, and each step there ends with the check that proves it done.

Autonomy is the goal: everything a session can do, the generator does.
What it cannot do (a billing account, a console click, a secret paste) is
written down step by step, with the proof, so the human does it once and
never guesses. Two steps move from human to machine with a one-time setup each, and
both wait for the founder's approval on every run (the `provisioning`
environment): `docs/repo-creation.md` arms the "Create repositories"
workflow, and `docs/gcp-provisioning.md` arms "Create Firebase projects",
which does `HANDOFF.md` F1 to F5 (projects, billing, budgets, APIs,
Firestore, Auth, deploy account and key, web config) through Workload
Identity Federation, with no key stored anywhere.

## Handing a project over as a kit

A workspace can leave as one zip for another person; `docs/kit.md` is the
whole story. `"guide": "fr"` in the answers makes the generator write
`DEMARRAGE.md` next to `HANDOFF.md`: the tutorial from the zip to a
working setup (install, GitHub, the databases, Cloudflare), then the
method with Claude Code, in French. `"licence": {"from", "to"}` adds
`LICENCE.md` to every repo, with terms that forbid handing the kit on
and an id that marks the recipient. `scripts/kit.py pack` makes the zip.

```bash
python3 scripts/kit.py pack <workspace> --no-lock            # anyone who holds the zip opens it
python3 scripts/kit.py pack <workspace> --service <url>      # installs once, then asks for a code
python3 scripts/kit.py code <kit id>                         # the founder issues one code
```

A zip cannot count its own uses, so the count lives in `kit/worker/`, a
Cloudflare Worker with a D1 database. The founder deploys it once, on
their own account; nothing here deploys it and no id of that account
enters this repo. The lock stops a second installation from the zip. It
leaves a copy of the installed folder open, and this repo is public:
`docs/kit.md` states both limits.

## The product board

Specs live in Notion, on one board shared by every project: Claude Design
writes a spec as a card, the session that builds it moves the card from
Ready to Live. `docs/board.md` is the board's structure and the recipe to
build it once per founder; `spawn-project` step 2b puts each new project
on it; the `product-board` skill, standing in every ops repo, is the
protocol a session follows. The links to a project's board live in that
project's ops repo, never here.

## The library

`library/catalog.json` is the index. Each entry says what the skill is,
where it came from, its license, which `needs` it answers and which repo
kinds get it by default. `scripts/skills.py select` shows what a project
would get; `scripts/skills.py install` puts it in an ops repo.

Three modes, and the mode decides how the skill starts in a project:
**standing** directives load from the session hook; **automatic** plugins
run their own hooks; **on-demand** skills trigger on the work. A **gate**
is read by path before a merge.

Adding a bundle: vendor it with its LICENSE under `library/skills/`, add
the catalog entry, mark any local change inline so an update can strip it,
give a standing entry its section in `library/harness/session-context.md`
(the hook loads nothing else), and run `scripts/check-library.sh`. Two advisors on one domain is the
failure to avoid: one source for static UI, one for motion, one for
what a screen keeps (`decomplexify`), one for security review.

## The way back: structural changes flow up

Every spawned project carries `.mainbrain/manifest.json`: the answers, the
mainBrain commit, and the list of files the skeleton owns in each repo. A
project that improves one of those files (a workflow, a script, a harness
file, a skill addendum, a convention) owes the change to mainBrain in the
same session, as a second pull request here. That is the rule written into
every spawned ops repo, and this is where it lands.

```bash
python3 scripts/upstream.py <path to a project's ops repo>          # what is owed, both directions
python3 scripts/upstream.py <path to a project's ops repo> --patch  # diffs against skeleton/, placeholders restored
bash scripts/check-drift.sh <path to a project's ops repo>          # the library side: skills, agent, command, harness
```

A change that only makes sense for one product stays in that product. A
change that would help the next project comes here first, then goes back
down to every project that wants it. Newest structure wins; the skeleton is
never older than the best project.

## Checks

```bash
bash scripts/check-library.sh          # catalog vs disk, placeholders vs spawn.py, json, shell, python
bash scripts/spawn.sh examples/answers.example.json --out /tmp/x --force   # the whole thing, end to end
bash scripts/check-kit.sh              # the guide for every stack shape, what a zip carries and refuses, the activation logic, the lock end to end
```

CI runs the three on every pull request. A skeleton change that does not spawn
green does not merge.

## Conventions

- Templates are plain files with `{{UPPER_SNAKE}}` placeholders. A
  placeholder spawn.py does not set fails the library check; a placeholder
  left in a generated file fails the spawn.
- Standard library only in `scripts/`: python3 and bash, no package to
  install. python3 is already required by the harness.
- Conventional commits. Every change goes through a pull request that
  Claude opens and merges when the checks are green, without asking.
- A change to the skeleton says why in `docs/decisions.md`, one line.
- The stack itself (Astro, Firebase, Vite, Cloudflare Workers, the
  three-environment workflow) is a decision recorded in `docs/decisions.md`.
  Adding a kind of repo is a new `skeleton/<kind>/` plus a `PURPOSE` and
  `FORBIDDEN` line in `spawn.py`, and its own CI template.
- Subagents run in parallel, here and in every spawned repo. A session
  launches several at once, without asking, whenever the work splits into
  independent parts: one review per skeleton kind, a sweep of the library,
  the leaves of an `unlazy` tree. Every launch goes out in one message, in
  the background, before the first result is read. `.claude/settings.json`
  allows `Agent`, and `library/harness/settings.json` carries the same rule
  into every ops repo.
- A design session's title starts with 🫟, here and in every spawned
  project. A design session is one whose goal is a mockup, a design
  system or its tokens, a logo, a design skill of the library, or a
  design critique or audit. Once the goal is clear, before the first
  change, the session reads its title and, when the 🫟 is missing,
  renames itself `🫟 <title>`, keeping the rest: in a cloud session with
  `get_session` and `set_session_title` from the `claude-code-remote`
  tools, loaded through ToolSearch; in a local one, by asking the founder
  to run `/rename 🫟 <title>`. The ops, app and site skeletons carry the
  rule in their CLAUDE.md; functions and lib hold no design work.

## Memory and skills for this repo

`.claude/memory/` holds what sessions here learn; it is committed and
public, so it holds nothing private. The standing directives (stop-slop,
task-observer, mem, code-simplifier, unlazy) load from `.claude/session-context.md`
through the SessionStart hook and point at the library copies, so this
repo does not carry a second copy of its own skills. `spawn-project` is the
one skill that lives in `.claude/skills/` here, because only this repo
uses it.
