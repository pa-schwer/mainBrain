# The questionnaire

What a session asks before spawning a project, and what each answer
changes. One batch of questions, then the generator runs. A question whose
answer would not change the build is not asked; the defaults below apply.

The answers land in a JSON file (`examples/answers.example.json` is a
filled one) and travel with the project in
`<project>-ops/.mainbrain/answers.json`.

## 1. Identity

| Key | Question | Rule | Changes |
|---|---|---|---|
| `project` | Short name, as a slug | lowercase, digits, dashes, 2-31 chars | every repo name, `<project>-ops` … |
| `title` | Name as it is written | free | titles, `<title>`, headings |
| `description` | One sentence: what it does, for whom | one line | `docs/product.md`, the scaffold page, package descriptions |
| `owner` | GitHub owner (user or organization) | must be able to hold private repos | remotes, CI owner resolution, `HANDOFF.md` |

A brand, voice or copy document the founder already has is not a
question: it goes verbatim into `<project>-ops/BRAND.md` after the spawn,
and the description is drawn from it.

## 2. Shape of the stack

`repos`: which kinds to create. `ops` is always created.

| Kind | Ask it as | Take it when |
|---|---|---|
| `site` | "Is there a public site: landing, pricing, legal pages?" | anything a stranger visits before signing up |
| `functions` | "Is there a back end: webhooks, scheduled jobs, a database, secrets?" | anything that decides, stores, or talks to a third party |
| `app` | "Is there a logged-in screen: a dashboard, settings, a workspace?" | a customer signs in and sees their own data |
| `lib` | "Is there an algorithm worth isolating: a scoring model, a parser, a matcher?" | logic that must be testable in milliseconds with no project id |

A repo that already exists with a history of its own is not recreated.
Its kind goes in `repos` and in `adopted`, its name in `repo_names` when it
does not follow `<project>-<kind>`; `docs/adoption.md` says how the
skeleton reaches it.

None of the four is an answer too: `"repos": []` spawns the ops repo
alone, for a project that starts with its brand, its mockups or its
validation before any code. `HANDOFF.md` then holds the GitHub and Claude
steps only.

Combinations that make sense: `site` alone (a brochure), `site + functions`
(a form that posts), `functions + app` (a tool), all four (a SaaS), `lib`
with any of them. `app` without `functions` still uses Firebase for auth
and reads.

## 3. Names that end up in configuration

| Key | Default | Ask only if |
|---|---|---|
| `domain` | `<project>.example` | a domain exists or is decided |
| `app_domain` | `app.<domain>` | the dashboard lives elsewhere |
| `api_domain` | `api.<domain>` | the back end is fronted differently |
| `firebase_staging` | `<project>-staging` | the project id is already taken on Google |
| `firebase_preprod` | `<project>-preprod` | same |
| `firebase_prod` | `<project>-prod` | same |
| `region` | `us-central1` | the users are far from it, or a law says where data lives |
| `copy_language` | `US English` | the product is sold in another language |
| `html_lang` | `en` | same |

## 4. Skills: what the work will need

`needs`: a list of the keys below. Ask them as "will this project need
…". The defaults for the chosen repo kinds are installed without asking
(the prose, memory, self-improvement, discovery, security,
simplification and completion directives, plus browser testing, UI guidance, the UI
review gate, the interface simplification gate (`decomplexify`) and the
Cloudflare plugin for any front end, and the library picker for the app); the
list below is what is asked.

| Need | Ask it as | Installs |
|---|---|---|
| `motion` | "Will the site or app have animations, transitions, gestures worth getting right?" | animate + review-animations (a merge gate) |
| `design` | "Will the founder mock up screens in the ops repo before they are built?" | impeccable, in place of ui-ux-pro-max, and the ops `design/` folder with its gate |
| `logo` | "Does the project need its brand identity designed, or a part of it: a logo, brand fonts, a palette, then the favicon, app icons and guidelines for the set the founder picks?" | brand-designer, working in `brand/<slug>/` in the ops repo; `setup.sh` fetches its reference libraries into the container cache |
| `marketing-copy` | "Will a session write the words that sell it?" | copywriting |
| `conversion` | "Is there a page or form to optimize once it has traffic?" | cro |
| `signup` | "Is there a self-serve account creation flow?" | signup |
| `activation` | "Is there a path from paid to first value that must not leak?" | onboarding |
| `experiments` | "Will changes be A/B tested?" | ab-testing |
| `outbound` | "Will the project prospect by cold email: build lists, write the emails, qualify the replies?" | prospecting + cold-email + revops, the ops `outbound/` folder with the email rules, and `HANDOFF.md` group O: Sellbird, the engine that sends, installed on the founder's computer |
| `linkedin-profile` | "Will a session rework LinkedIn profiles: audit one section by section, then rewrite the headline, About, Featured and experience?" | linkedin-profile-optimizer, writing to `linkedin/profiles/` in the ops repo |
| `social` | "Will a session write what the project posts: LinkedIn posts and carousels, threads, short-form video scripts, a content calendar?" | social |
| `validation` | "Will a session test the business itself: competitors, simulated buyers, price, unit economics, a launch plan, the business plan?" | the Founder skill pack: the eleven `founder-*` skills, writing to `founder/` in the ops repo |
| `skill-authoring` | "Will this project write skills of its own?" | skill-creator |

`skills_exclude`: names to leave out even if a default would install them.
Rarely needed; every exclusion is a line in the project's `decisions.md`.

When a need has no entry in the library, the answer is `find-skills` in
the spawned project, and a new library entry here when the skill proves
itself.

## 5. Secrets and services

`secrets`: every secret the product will read, by exact name, with the
service and the repo that reads it. Names only; a value never enters the
chat. Each one becomes a row in `HANDOFF.md` step F6 and in
`docs/environments.md`.

```json
{ "name": "STRIPE_SECRET", "service": "Stripe", "used_by": "functions", "needed_from": "the billing cycle" }
```

`services`: every third-party account, with its staging, preprod and
prod modes and where it is configured. A mode left out takes its default:
test mode on staging and preprod, live mode on prod. Each one becomes a
row in `HANDOFF.md` group S.

```json
{ "name": "Stripe", "staging": "test mode", "preprod": "test mode", "prod": "live mode", "secrets": ["STRIPE_SECRET"], "where": "dashboard.stripe.com → Developers" }
```

A product that has not chosen its services yet leaves both lists empty;
the first cycle that needs one adds the rows and names the HANDOFF step.

## 6. Filled by the session, not asked

`board`: the project's place on the Notion product board, written by
`spawn-project` step 2b after it creates the project's row
(`docs/board.md`). Two links: the project's page and the Specs data
source. They land in the ops `CLAUDE.md`, "Product board". Left out when
the session has no Notion connector; the ops repo then says the project
is not linked yet.

```json
{ "project": "https://www.notion.so/<project page>", "specs": "collection://<specs data source id>" }
```

## 7. A workspace that leaves as a kit

`guide`: the language of the getting-started guide; `"fr"` is the one
written so far. Ask it only when the workspace goes to another person as
a zip (`docs/kit.md`): "Does this workspace go to someone else, and in
which language do they read?" The generator then writes the guide next to
`HANDOFF.md`, at the workspace root and in the ops repo (`DEMARRAGE.md`
for `fr`), with the chapters that stack needs and no other, and the ops
`CLAUDE.md` tells a session to walk the reader through it. Left out, no
guide is written.

`licence`: `{"from": "...", "to": "..."}`, for a kit only. Ask two names:
"Who grants the licence, you or your company?" and "Who receives the
kit?" The generator then writes `LICENCE.md` in every repo, with terms
that forbid handing the kit on and an id that marks this recipient
(`docs/kit.md`, "The licence and the mark"). Both names go into the
answers file and the workspace, never into this repo. Left out, no
licence is written.
