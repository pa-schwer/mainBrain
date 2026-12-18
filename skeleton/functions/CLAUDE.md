# {{PROJECT}}-functions

The back end. Firebase Cloud Functions v2 and Firestore, TypeScript strict,
Node 22.

## Forbidden zone

**This repo must not contain HTML.**

No templates, no rendered pages, no JSX. A function returns JSON, or the
XML document a third-party webhook demands, and nothing else. Markup here
means a view is being built in the back end, and the view belongs in the
site or the app.

## Where this sits

```
{{PROJECT}}/
{{ARCHITECTURE_MAP}}
```

Sibling repos, no submodules. `{{PROJECT}}-ops` owns the data model. Read
its CLAUDE.md before changing anything that crosses a repo boundary.

## The schema rule

`src/schema/types.ts` is a copy. The original lives at
`{{PROJECT}}-ops/docs/schema/types.ts` and is the only place a data type may
change.

Never edit the copy. Change the canonical file, then copy it over in the
same work cycle. `{{PROJECT}}-ops/scripts/check-schema.sh` diffs the two and
exits 1 on drift, and the `schema` job in CI runs it on every pull request.

That job needs the `OPS_READ_TOKEN` secret, a fine-grained PAT with
`Contents: read` on `{{OWNER}}/{{PROJECT}}-ops`. Without it the job fails with
instructions. It does not skip: a schema check that passes without running
is the failure mode this whole arrangement exists to prevent.

## Functions

Every entry point is exported from `src/index.ts`. Firebase deploys what
that file exports, so a function missing from it does not exist in prod.

| Function | Trigger | State |
|---|---|---|
| `health` | HTTP | live: proves the deploy pipeline end to end |

`health` answers `{ ok, project, schemaVersion, now }`. Keep it: the deploy
workflow verifies every export is live, and a repo with no export has
nothing to verify.

## Loops and runaway processing

On Cloud Functions a loop that never ends is not a hang, it is a bill: the
platform scales the instance that is stuck, and a Firestore trigger that
writes to the path that fired it scales without limit. These are rules, not
advice.

- Every loop over data has a bound written in the code: a page size, a
  maximum count, a deadline. `while (true)` with a `break` somewhere inside
  is not a bound. The bound is a constant in `src/policy.ts` or in the
  schema's `LIMITS`, so a test can assert it.
- Every retry has a cap and a backoff, both constants.
- No Firestore-triggered function (`onDocumentWritten` and friends) without
  a line in `{{PROJECT}}-ops/docs/decisions.md`. If one exists, it never
  writes to the path that fired it without a guard that makes the second
  pass a no-op, and a test that proves the second pass is a no-op.
- A scheduled sweep processes a bounded batch per run and leaves the rest
  to the next run. It never recurses and never schedules itself.
- Every function runs under `maxInstances`, set once in `src/config.ts`.
  A runaway cannot outscale the ceiling. Raising it is a decision, recorded.
- A retried webhook produces the same state as the first delivery. A
  handler that is not idempotent is a loop with an external driver.
- A budget alert exists on each project (HANDOFF.md). It is the last
  safety net, and the only one that catches what the rules above miss.

## Secrets

Secret names this project uses: {{SECRET_NAMES_OR_NONE}}. They live in
Firebase Secret Manager, one set per project.

A secret is declared in `src/config.ts` with `defineSecret`, in the cycle
that first reads it, and listed in the runtime options of each function
that needs it. Not before: the deploy checks that every declared secret
exists, so declaring one ahead of its use blocks every deploy until someone
creates a value nothing reads. The scaffold declares none.

Before a cycle declares its first secret, the Secret Manager API has to be
enabled on each project and the secret created there, three times in all;
`HANDOFF.md` has the steps. Never commit a secret, echo one into a log
line, or paste one into an issue.

## Firestore

Paths are built in `src/paths.ts` and nowhere else. The scaffold has one
top-level collection, `accounts/{accountId}`; add to that file as the
schema grows.

A collection exists from its first document; there is nothing to create.
Adding one is three edits in one cycle: its type in the canonical schema,
its path in `src/paths.ts`, its rule in `firestore.rules`.

`firestore.rules` holds two invariants: an account reads only its own
subtree, and nothing is client-writable. Identity comes from an
`accountId` custom claim rather than a document lookup, which would cost a
read on every rule evaluation and can be raced during onboarding.

`firestore.indexes.json` is empty. An index lands with the query that needs
it. Firestore rejects a query with no index and prints the link to create
one, so an empty file fails loudly and an invented index fails silently.

All timestamps are epoch ms `number`, never a Firestore `Timestamp`.

## Firebase configuration is code

`firebase.json` and the files it names configure the three projects. The
`Deploy` workflow applies them to each project in turn: to staging on every
push to `main`, to preprod then to prod at promotion. A session changes
Firebase by changing these files, never in the console: a setting only the
console holds is drift, and the other projects never get it.

| What | File | Deploy target |
|---|---|---|
| Functions | `src/index.ts` | `functions` |
| Firestore rules, indexes | `firestore.rules`, `firestore.indexes.json` | `firestore` |
| Storage rules | `storage.rules` | `storage` |
| Sign-in providers | `auth.providers` in `firebase.json` | `auth` |

`auth.providers` takes `emailPassword`, `anonymous` and `googleSignIn`
(display name, support email, redirect URIs). The deploy turns a provider
on and never off; turning one off is a console change in each project,
recorded in `{{PROJECT}}-ops/docs/decisions.md`. Any other provider (Apple,
GitHub, SAML) needs a client secret from that provider's console, so it
starts as a `HANDOFF.md` step.

`storage.rules` holds the Firestore invariants: an account reads only
`accounts/{accountId}/`, and nothing is client-writable. The provisioning
run creates the default bucket (`HANDOFF.md` F1); the deploy stops on
Storage without it.

## Commands

```bash
npm run typecheck   # tsc --noEmit
npm test            # build, then node --test inside the Firestore and Auth emulators
npm run build       # tsc
npm run serve       # emulators: functions, firestore and auth
```

## Environments and deploy

| Alias | Project | Deploys from |
|---|---|---|
| `staging` | `{{FIREBASE_STAGING}}` | `main` |
| `preprod` | `{{FIREBASE_PREPROD}}` | `preprod` |
| `prod` | `{{FIREBASE_PROD}}` | `prod` |

Three environments, in this order. The founder tests a feature on staging,
journal in hand. The session rehearses the release on preprod before it
reaches customers. Prod serves customers.

One Firebase project per environment, so one database each: its own
Firestore, its own Storage bucket, its own Auth users, its own Secret
Manager. No code path reads across projects, and nothing copies data from
one database to another. Staging holds disposable test data. Preprod holds
what the rehearsals leave there. A copy of prod data into preprod, when a
migration needs prod-shaped data to rehearse on, is a decision the founder
takes and `{{PROJECT}}-ops/docs/decisions.md` records; no script does it.

`.firebaserc` holds the aliases. `.env.{{FIREBASE_STAGING}}`,
`.env.{{FIREBASE_PREPROD}}` and `.env.{{FIREBASE_PROD}}` hold per-project
params that `firebase-tools` binds to `defineInt` and `defineString` in
`src/config.ts`. They are committed and carry config only.

`.github/workflows/deploy.yml` runs on every push to `main`, `preprod` or
`prod`, after the tests, and deploys every target listed under "Firebase
configuration is code" to that branch's project. No key exists. The job
acts as `github-deploy@<project>` through Workload Identity Federation:
each project trusts this repository's GitHub OIDC token on one branch,
`main` for staging, `preprod` for preprod and `prod` for prod. The
repository variables `GCP_WIF_PROVIDER_STAGING`, `GCP_WIF_PROVIDER_PREPROD`
and `GCP_WIF_PROVIDER_PROD` name the three providers. The job refuses to
run when the variable is absent, a provider in the wrong variable fails
authentication, and the job verifies after deploying that every export is
live.

The job checks the promotion order before it authenticates, so a push to
the wrong branch cannot reach customers' data. A push to `preprod` deploys
a commit that is on `main` and nothing else. A push to `prod` deploys a
commit `preprod` holds, after the `Deploy` run on `preprod` went green for
it, and nothing else. Any other push fails red with the fix in its log. A
re-run passes the same check, so prod redeploys its own commit while
preprod rehearses the next release. A run whose commit is no longer the
one its branch holds deploys nothing: re-run the latest run instead.

The service account needs four roles in Google Cloud IAM on its project:
**Editor**, **Secret Manager Admin**, **Cloud Functions Admin** and
**Cloud Run Admin**. `HANDOFF.md` has the why for each.

Never add a service account key to make a deploy pass. A red
authentication step means the pool, the provider or the variable is wrong,
and `HANDOFF.md` F4 says how to check each.

Promotion is two fast-forwards, on the founder's go prod, with the
rehearsal between them:

```bash
git fetch origin && git push origin <sha>:refs/heads/preprod
# The rehearsal: the Deploy run on preprod goes green. It ends with
# "all exported functions are deployed on preprod".
git push origin <sha>:refs/heads/prod
```

`<sha>` is the commit the acceptance journal names for this repo. The full
ref name creates the branch on the first go.

`preprod` only ever moves forward to a commit that was on `main` and tested
on staging. `prod` only ever moves forward to a commit `preprod` holds and
deployed green: in a release, the same commit. No commit reaches `preprod`
or `prod` any other way. A red rehearsal stops
the release and leaves prod untouched. A rollback is a release: a revert on
`main`, promoted the same way. `{{PROJECT}}-ops/docs/workflow.md` holds the
whole procedure.

## Conventions

- TypeScript strict. `noUncheckedIndexedAccess` and
  `exactOptionalPropertyTypes` are on.
- Conventional commits.
- `main` deploys to staging, `preprod` to preprod, `prod` to prod.
  `preprod` only moves on the founder's go after a staging test, and `prod`
  only moves once the rehearsal on preprod is green. Features go through a
  pull request that Claude merges when CI is green.
- The working agreement in `{{PROJECT}}-ops/docs/workflow.md` applies here
  in full: one goal per session, side findings to
  `{{PROJECT}}-ops/docs/bugs.md`, an acceptance journal for every release
  to staging, and no promotion to preprod or prod until the founder has
  filled it.
- Substantial work runs under `unlazy`, read by path from
  `{{PROJECT}}-ops/.claude/skills/unlazy/SKILL.md`, and independent parts
  run as parallel subagents, as `{{PROJECT}}-ops/CLAUDE.md` says under
  "Conventions".
- A feature starts from its card on the product board, and the session
  moves the card as it goes: `{{PROJECT}}-ops/.claude/skills/product-board/SKILL.md`,
  with the links in `{{PROJECT}}-ops/CLAUDE.md`, "Product board".
- All copy in {{COPY_LANGUAGE}}, by the rules in `{{PROJECT}}-ops/BRAND.md`.
  Read that file in full before writing anything a user will read.
- Every feature lands with a happy-path test, error logging, and a line in
  `{{PROJECT}}-ops/docs/decisions.md` if an architectural choice was made.
