# Library

## Candidates weighed and their verdicts [2026-09-30]

- `vercel-labs/agent-skills` web-design-guidelines (MIT): installed as a
  gate on site and app PRs [2026-09-30]. About 100 code-level rules, output `file:line`. The
  upstream skill fetches its rules from GitHub on each run; vendor
  `vercel-labs/web-interface-guidelines/command.md` instead. Its Animation
  section yields to review-animations, its Content & Copy section (US
  English, Title Case) to BRAND.md. ui-ux-pro-max already holds 119 UX
  rules that overlap part of it, with no diff-review mode.
- `microsoft/playwright-cli` (Apache 2.0, 0.1.x on a Playwright alpha):
  replaced webapp-testing [2026-10-01], pinned at 0.1.22. Runs in the web
  container once `open` gets `PLAYWRIGHT_MCP_BROWSER=chromium` and
  `PLAYWRIGHT_MCP_EXECUTABLE_PATH=/opt/pw-browsers/chromium`; later
  commands reuse that browser. Without them it looks for Chrome at
  `/opt/google/chrome` and fails. `PLAYWRIGHT_MCP_OUTPUT_DIR` keeps its
  files out of the repo. It blocks `file://`, so serve pages over http.
- `Leonxlnx/taste-skill` (MIT): out. Second static advisor, also drives
  motion (a MOTION_INTENSITY dial, prescribes the Motion library), assumes
  Next.js Server Components, landing pages only. Its anti-default list
  (section 0.D) lives in `skeleton/site/CLAUDE.md`.
- `VoltAgent/awesome-design-md` (MIT): out. 74 DESIGN.md files imitating
  real brands; the skeleton's design source is `ops/docs/design-system.md`.

## ui-ux-pro-max drifts into motion [2026-09-30]

v2.13 has `--variance/--motion/--density` dials; `--motion` attaches GSAP
snippets. The plugin is not vendored, so no addendum can stop it; the rule
sits in the site and app `CLAUDE.md` instead.

## Product UI coverage [2026-09-30]

ui-ux-pro-max covers dashboards and product types (BI/Analytics styles, a
density dial, a shadcn stack), and animate targets product components
(drawers, toasts, dropdowns). Upstream `emilkowalski/skills` also ships
`pick-ui-library`, vendored for the app [2026-09-30]: each pick is a
decision line in the project before the install.

## unlazy and parallel subagents [2026-10-12]

`Leonxlnx/unlazy` 2.1.0 vendored with its run-time files (scripts, lib,
references, templates, SECURITY, research). Node only, no network, nothing
runs on load; `gate-check --approve` is the one door to running a
`CHECK:`. Registry mirrors (aiskillstore) carry 2.0.0: take upstream. `references/gates.md` writes `node scripts/gate-lint.mjs`
relative to cwd; the addendum says it means the skill dir.

The Agent tool needs no permission in Claude Code; `Agent` in
`permissions.allow` only states it. A multi-repo cloud session reads
nothing from a repo's `settings.json` but `enabledPlugins` and
`extraKnownMarketplaces`, so the written convention in each `CLAUDE.md` is
what carries the authorization there. `Workflow` is a separate tool that
does need a rule or a prompt; not pre-approved.

## Founder skill pack [2026-10-22]

"Founder skill" names `Jakeschincariol/founder-skill` (MIT, `fd9385b`),
whose README is titled "The Founder skill": eleven `founder-*` skills,
vendored under the `validation` need, addenda in brand, marketing and
launch. Other repos share the name and are other bundles, not weighed:
`djanmagno/founder-skills` (42 skills, SaaS idea to revenue),
`gvkhosla/founder-skills` (an npx CLI), `shawnpang/startup-founder-skills`
(50 skills), `lool-ventures/founder-skills` (a Cowork plugin),
`wulaosiji/founder-skills` (pitch decks). If one is asked for, weigh it
against the founder-* domain first: two advisors on one domain.

Upstream's `tests/` run against the vendored copies when copied next to a
`skills/` folder holding them (`_load.py` resolves `SKILLS_DIR` from its
own path); `test_repo` also reads the README and the plugin manifests, so
copy those with it. The tools take paths through `${CLAUDE_SKILL_DIR}`,
and the pack writes `founder/` in the cwd: the ops repo root.

## Design need: impeccable [2026-10-22]

`npx skills find` reached skills.sh from the web container (the earlier
"blocked" note was stale). Design search, by installs: anthropics
frontend-design 1M, taste-skill 657K (out since 2026-09-30),
pbakaus/impeccable 351K, emilkowalski apple-design 234K. Taken:
impeccable 4.7.0 at `69c34b7`, as the `design` need, superseding
ui-ux-pro-max (catalog key `supersedes`). Facts that shaped the fit:

- Its engine is a Rust binary the launcher fetches from the repo's GitHub
  releases into `~/.impeccable`, checked against digests pinned in
  `scripts/engine.sha256` (the release's own sidecar proves only the
  transfer); it ran in the container.
- `detect <dir>` scans static HTML and CSS, exit 2 on findings, 0 clean.
- Context lookup: PRODUCT.md / DESIGN.md (any case) in the project root,
  `.agents/context/` or `docs/`. So `docs/product.md` is found;
  `docs/design-system.md` is not, and the addendum points at it.
- Telemetry (the "roll" API pings) is off with `"telemetry": false` in
  `.impeccable/config.json` or `IMPECCABLE_NO_TELEMETRY=1`.
- Its hook installs into `.claude/settings.local.json`; `pin` writes
  skill shortcuts. Both stay off.
- emilkowalski's newer `prototype` and `break-ui` overlap impeccable's
  `generate` and `harden`; not taken.

## Logo need: logo-design [2026-10-27]

"Logo design skill" names `kaankiziltug/logo-design-skill` (MIT, 1.4.5 at
`7340903`), whose README is titled "Logo Design Skill". Taken under a new
`logo` need, opt-in. skills.sh search for "logo", by installs:
ui-ux-pro-max `design` 41.8K (a raster generator that needs a Gemini,
Atlas Cloud or MuAPI key), rknall SVG Logo Designer 8.2K ("as-is", no
license granted), op7418 logo-generator 3.9K (MIT in the README, no
LICENSE file), resciencelab logo-creator 3.2K (three API keys),
kaankiziltug 1.2K. The last is the only one with a full method, tools
and tests, and no key.

- Upstream ships 1,432 reference SVGs of real brands, outside its MIT
  license (TRADEMARKS.md). The bundle leaves them and `gallery.html` out,
  as upstream's lite zip does; `scripts/setup.sh` fetches them at the
  vendored commit into `~/.cache/logo-design/` (sparse, blobless: under
  two seconds), and a marked fallback in `svglib.py` reads them there.
  Nothing lands in a repo, so `check-drift.sh` sees no drift either.
- `render_png.py` finds no renderer in the web container: no cairosvg,
  rsvg-convert or Inkscape, and `/opt/pw-browsers` is not on PATH.
  topics/environment.md has the Chromium details; setup.sh writes the
  wrapper.
- The founder-brand addendum hands the logo brief to logo-design where
  both are installed. impeccable has no logo work.
- First use, three rounds in one session [2026-10-27]: round 1 took the
  fast track (no questions) and put a message bubble in every concept,
  rejected as kitsch; round 2 drew the letters from primitives with round
  caps, rejected as a toy. Round 3 outlined real OFL faces (Fraunces,
  Instrument Serif, Instrument Sans) with fontTools + uharfbuzz, both
  pip-installable in the web container. The addendum now says so. Ask
  the five questions when the founder is in the chat.
- founder-brand carries `scripts/tm-screen.py`: the USPTO knockout screen,
  run on every name candidate before the shortlist. The index behind
  tmsearch.uspto.gov answers a plain JSON POST; the per-serial details
  endpoint answers too. A name is BLOCKED, WATCH or OPEN; OPEN is a
  candidate for the attorney's search, not a clearance.

## decomplexify [2026-11-02]

- Rémi Guyot's interface simplification, written here (no bundle of the
  method exists): first use case and Not now list at the spec, five
  operations with one verdict per component on every mockup and changed
  screen, the absence test for every doubt, a removal named for every
  addition. Gate, default for site and app, under the `simplicity` need.
- Domain split with impeccable: decomplexify decides what stays and where
  it ranks, impeccable decides how it looks; `distill` starts from it.
  The code-simplifier pass ("simplification" in the questionnaire) is a
  different thing: code, not screens.
- Sources that hold the method: the Blend Web Mix 2019 talk write-up
  (blogdumoderateur, HORSE/CORSE, absence test, fanatical focus), the
  LunaWeb interview (First Use Case, ego, 2017 removal roadmap), La
  Fabrique by CA (280-character pitch, toboggan product, golden nuggets).

## LinkedIn: profile and posts are two skills [2026-11-11]

- skills.sh search for "linkedin", by installs: deepline
  linkedin-url-lookup 38.3K (enrichment, not advice), resumeskills
  linkedin-profile-optimizer 13.2K (recruiter-facing only), samber
  linkedin-ghostwriting 5.8K, claude-office-skills LinkedIn Automation
  5.3K (automates the account: the risk cold-email warns about),
  kostja94 linkedin-posts 3.7K, sergebulaev linkedin-marketing 2K.
  coreyhaines31 `social` 96.1K is the leader for posts.
- `social` (2.5.2 at `3e72962`) holds nothing on the profile: no
  headline, About, Featured or banner. Posts, carousels, calendars,
  short-form video, listening. Taken unmodified under the `social` need.
- The profile takes `linkedin-profile-optimizer` from
  `sergebulaev/linkedin-skills` (MIT, `8f8bc4b`), one skill of twelve,
  under `linkedin-profile`. It works from pasted profile text: no actor
  reads a profile URL. The bundle's other skills stay out: post writer,
  planner and humanizer double `social` and `stop-slop`; its Python
  posts through Publora and reads through Apify, both keyed.
- The addendum: no figure in a rewrite unless the person gave it;
  upstream's uplift benchmarks are a vendor's, cited without a link;
  output in `linkedin/profiles/` in the ops repo, never here.
- LinkedIn outreach already sits in `cold-email`,
  `references/linkedin-outreach.md`.

## Brand need: brand-designer replaces logo-design [2026-11-17]

- skills.sh search for "logo branding", "brand identity", "logo design",
  "brand guidelines", read before ranking: `fatihaydost/brand-identity-skill`
  (MIT, 333 installs) is the only one that builds logo, type and palette
  together and measures them; `arnabbagxd/brand-building-skills` (2.8K)
  and its derivative `cofoundy/brand-skills` stop at a brief for a
  designer; `rampstackco/claude-skills` splits logo and identity inside a
  suite of 40; `anthropics/skills` brand-guidelines applies one company's
  guide; `rknall/claude-skills` SVG Logo Designer (9.1K) has no license
  and nothing the two engines lack but three small ideas.
- One bundle, `library/skills/brand-designer/`: `identity/` (brand-identity
  at `af7ba40`), `mark/` (the former logo-design at `7340903`), and
  `SKILL.md`, `references/`, `evals/`, `scripts/setup.sh` written here.
  Both upstream `SKILL.md` are `ENGINE.md`. The identity engine is the
  spine; `references/routing.md` holds the phase table and the conflicts.
- The identity engine runs in the web container as it is: `uv` is on
  PATH and fetches fonttools, uharfbuzz and skia-pathops; it drives
  `/usr/bin/google-chrome` over DevTools and adds `--no-sandbox` itself;
  Google Fonts files download through the session proxy. Three sets to
  the board take under a minute of machine time, the kit twelve seconds.
- Its kit has no `favicon.ico`, apple-touch icon, maskable icon, manifest
  or head snippet. `mark/scripts/export_variants.py --web-icons` makes
  them from the kit's `symbol-only.svg`; `evals/smoke.sh` proves the
  bridge end to end.
- Its `assets/library/` names 318 real brands with their sites: fetched
  by `setup.sh` into `~/.cache/brand-identity/library`, like the logos.
- The founder's method for a skill: research the competencies that
  separate the best practitioners, then write the training for each
  (rules, procedure, gate, drill). No file held it before this bundle;
  `references/sources.md` and `evals/README.md` show it applied. Three
  research agents by slice, one comparing the bundles, three writing the
  cards from the research files.


## A standing entry needs its hook section [2026-12-18]

- `mode: standing` in the catalog loads nothing by itself. The session
  hook reads `library/harness/session-context.md`, and `spawn.py` keeps
  the sections whose name is an installed entry. `find-skills` was
  standing in the catalog from the start with no section, so no ops repo
  ever loaded a directive for it. `check-library.sh` now fails on a
  standing entry with no section, and on a section the catalog lacks.

## Outbound engine: Sellbird weighed, not vendored [2026-12-31]

- `ethanplusai/sellbird` (AGPL-3.0-only since 0.4.0, MIT before that as
  Harvey; 0.5.0 at `b9787e4`, 13.3K stars) is a Python app that runs on
  the founder's machine. A heartbeat every 15 minutes finds businesses
  (OpenStreetMap by default), reads each company's own site for buying
  signals, finds the owner, verifies one address, drafts a sequence, sends
  from a Gmail, Microsoft 365 or SMTP mailbox and drafts an answer to each
  reply. It thinks through the Claude Code CLI on a Pro or Max plan, with
  no API key, and holds each email in an Outbox until a human approves it.
- It is the engine the `outbound` need lacks: `prospecting`, `cold-email`
  and `revops` advise, and nothing in the library sends.
- Not vendored. A kit's `LICENCE.md` forbids handing the kit on, and AGPL
  gives each recipient the right to pass the code on: the two cannot sit
  in one zip. It is also an app with a database, a dashboard and a
  mailbox, so it installs beside a project and stays out of `library/`.
- One advisor holds: `writer.email_rules` in `sellbird.yaml` names a
  Markdown file that replaces Sellbird's built-in email shape, so
  `cold-email` stays the source and Sellbird's `skills/email_frameworks.md`
  yields. Its send gate keeps 220 words and one link whatever that file
  says.
- Against the compliance line of `prospecting`: OpenStreetMap and a
  company's own pages pass. The paid Google Maps sources (DataForSEO,
  Scavio) are bulk Maps extraction through a vendor and stay off.
  `channels.linkedin` automates the account, the risk `cold-email` warns
  about, and stays off.
- Fit: a product sold to small businesses that publish a site and name
  their owner, in a country where B2B cold email runs on opt-out (the US).
  A B2C product, or one whose users are minors, gets nothing from it. A
  sale to a few large accounts gets research and drafts at low volume.
  For the EU, its optional Precleared check knows fourteen countries, and
  a country outside that list gets no check from it.
- It needs what a cloud session lacks: a machine that stays on, a
  signed-in `claude` CLI whose plan quota it shares with the founder's own
  sessions (`max_daily_claude_percent`), a sending domain with its
  mailbox, 14 days of warmup and an address verifier. Its own doc tells
  the user to check the provider's terms for that use of a subscription.
- `sellbird export` stops after verification and writes a CSV: the list
  with no sending, the first test that costs nothing.

## Outbound engine wired in: HANDOFF group O [2026-12-31]

- A project that answers `outbound` now gets group O in `HANDOFF.md`
  (`handoff/60-outbound.md`, six steps, six proof rows) and
  `outbound/email-rules.md` in its ops repo (`NEED_PATHS` in `spawn.py`).
  A project without the need gets neither. The example answers carry the
  need, so CI renders the group on each pull request.
- Group O is the one group whose proofs no session can run: Sellbird lives
  on the founder's computer. Each proof is a command the founder runs
  there. `PROOFS_DONE` in `handoff/90-verification.md` says the first
  feature cycle starts when G to E are green, without waiting for O.
- The steps come from Sellbird's source and docs at `b9787e4` (0.5.0). No
  session installed or ran it. The first founder who walks group O is its
  first real test: what breaks there goes back into
  `handoff/60-outbound.md` the same day.
- O2 pins the install to that commit by its full hash (Sellbird tags no
  release). Moving the pin is a read of the handoff against
  `sellbird/cli.py` (subcommands, flags, the lines `status` and `warmup`
  print), `sellbird.yaml` and `sellbird/config.py` (keys and defaults),
  then the new hash, version and date in O2. Nothing in CI does it: this
  repo holds no copy of Sellbird.
- `sellbird.local.yaml` replaces `sellbird.yaml` whole once it exists
  (`sellbird train` writes it). So the handoff says "set these keys in
  that file" and never gives a partial file to paste.
- What a first draft of the steps got wrong, each read in the source at
  that commit: the `warmup` report fails a sending domain younger than 30
  days, so day 14 is too early; with sending paused the drafts stay draft
  campaigns and reach the Outbox only after `sending resume` and one more
  cycle; `train` never picks the offer, signs as a placeholder on the
  product's domain and leaves no `writer:` block; a key at the wrong YAML
  level is ignored in silence, so the O4 proof runs Sellbird's own loader;
  `usage.max_daily_claude_percent` is a ceiling on the plan's gauge, the
  founder's sessions included; the OpenStreetMap source knows about
  thirty trades; the loop also searches the web for companies, with no
  setting to turn that off.
- With a rules file set, Sellbird adds no sign-off and drops its word
  caps, and it writes the follow-ups as one template for a batch. The
  rules file carries the length and the sender's name for that reason.
- A script proved that each command, key and printed line the steps name
  exists in the source, and it passed on a text with 22 defects. Two cold
  readers found them: one walked the steps in order against the source,
  one read the rules against the skill. An existence check does not
  replace a walk-through.
- The rules file names the version of `cold-email` it was distilled from,
  and `check-library.sh` fails when the library holds another. An update
  of `cold-email` ends with a read of the rules against the new text.
- `cold-email` and `prospecting` carry a mainBrain addendum now
  (`local_change: true`): strip it before an update from upstream, put it
  back after. `revops` has none.
- `guide/` does not cover group O. A kit with the outbound need carries
  the steps in `HANDOFF.md` alone.
