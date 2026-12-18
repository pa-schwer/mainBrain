# Workflow

The founder owns the product and tests it. Claude is the CTO. The founder
validates on staging and does not read code, so every check a reviewer
would have done is a machine's job, and one human decision remains: go
prod.

## A feature, start to finish

Every feature is a card on the product board (`CLAUDE.md`, "Product
board"). The card's Stage says where the feature is; each step below
names the move the session makes.

1. **Spec.** The founder and Claude Design write the spec on the card:
   what the feature does for the user, and the mockup, linked in Design.
   A Claude Design handoff that reaches a session with no spec on the
   card gets written onto it first. The card goes to Ready when the spec
   is complete.
2. **Questions.** Before any code, the session asks what would change the
   build and nothing else, in one batch, on the card under Dev notes, and
   moves it to Questions. The founder answers there and moves it back to
   Ready. A spec with no open question gets no questions and goes straight
   to Building.
3. **Proto on staging.** The first deliverable is something the founder can
   click. It may be plain on the surface. It is prod-grade on four things
   from the first commit, because those are the costliest to redo: the data
   model, the security rules, the secrets, the invariants that state a
   promise. The card is at Building, with every pull request listed and
   its `SPEC-n` id in each pull request title.
4. **Journal.** When the staging deploy is green, the session writes an
   acceptance journal from `docs/acceptance/TEMPLATE.md` into
   `docs/acceptance/<date>-<feature>.md`: what to check, step by step in
   product terms, and the crash scenarios to provoke on purpose. Every
   crash family in the template gets an answer. The card goes to Staging
   with the staging link and the journal link.
5. **Test.** The founder walks the journal on staging and fills the Results
   column. What is `ko` and blocks goes back to the session, and the card
   back to Building; what is `ko` and does not block goes to
   `docs/bugs.md`. No code is discussed.
6. **Go prod.** The founder says go on a journal with every line filled.
   It is the one human decision. Claude promotes the tested commit to
   preprod and waits for the rehearsal: the functions `Deploy` run on
   `preprod` is green, each front end's Preview of `preprod` built, a
   data migration that ships with the release ran against the preprod
   database and its check passes, `health` answers. Claude promotes to
   prod after that, says what shipped, and moves the card to Live with
   the date. The card stays at Staging through the rehearsal. A red
   rehearsal stops the release: prod is untouched, the card goes back to
   Building, and Last update says what failed. A release with an unfilled
   journal does not go to prod.

## Environments

Three. On staging the founder tests a feature, journal in hand. On
preprod the machines rehearse the release before it reaches customers.
Prod serves customers.

| | staging | preprod | prod |
|---|---|---|---|
| Git | `main` | `preprod`, fast-forwarded from `main` on the founder's go | `prod`, fast-forwarded from `preprod` once preprod is green |
| Back end project | `{{FIREBASE_STAGING}}` | `{{FIREBASE_PREPROD}}` | `{{FIREBASE_PROD}}` |
| Database | its own Firestore, disposable test data | its own Firestore, what the rehearsals leave | its own Firestore, customers' data |
| Front ends | Preview of `main` | Preview of `preprod` | production branch `prod` |
| Third-party accounts | test mode | test mode | live mode |

Project ids, numbers and hostnames are recorded in each repo's config and
in `docs/environments.md` once they exist. They are not guessed.

One Firebase project per environment, so each has its own Firestore,
Storage bucket, Auth users and Secret Manager. A secret exists three
times, once per project. No code path reads across projects, and nothing
copies data from one database to another (`runbook.md`, "Data between
environments").

The founder's go starts two pushes in every repo that deploys, with the
rehearsal between them (`runbook.md`, "Promote to prod"):

```bash
# 1. The tested commit goes to preprod.
git fetch origin && git push origin <sha>:refs/heads/preprod

# 2. The rehearsal on preprod is green: the same commit goes to prod.
git push origin <sha>:refs/heads/prod
```

`<sha>` is the commit the journal names for that repo: what staging ran
when the founder tested. A commit that reached `main` after the test stays
on staging. The full ref name creates the branch on the first go.

`preprod` only ever moves forward to a commit that was on `main` and was
tested on staging. `prod` only ever moves forward to a commit `preprod`
holds and deployed green: in a release, the same commit. Nothing is
committed to `preprod` or `prod` directly. A rollback is a release: a
revert on `main`, promoted the same way.

The first go prod creates `preprod` and `prod`, so it also moves each
front-end Worker's production branch from `main` to `prod` and starts one
production build of `prod` (`HANDOFF.md` C1). Cloudflare offers only
branches that exist, so until then `main` builds as production, on staging
values.

## Branches and merges

Features land on a branch and go through a pull request, because the pull
request is where the gates run. When the gates are green Claude merges it.
The founder is never asked to merge, approve, or read a diff.

The gates, in order, all automated:

- typecheck and tests, in CI
- the schema check against `{{PROJECT}}-ops`, in CI
- the design-token check, in CI for site and app
- a security review, run by Claude on every pull request that touches the
  functions repo or its security rules
- a simplification pass, run by Claude before merge
- an animation review, run by Claude with `review-animations` on every
  site or app pull request that touches motion, when that skill is
  installed; Block is red
- a UI review, run by Claude with `web-design-guidelines` on every site or
  app pull request that touches markup, styles or components; a finding
  on accessibility, focus, forms or its anti-pattern list is red
- an interface simplification review, run by Claude with `decomplexify`
  on every site or app pull request that adds or changes something a
  user sees; a component with no verdict, an addition that names no
  removal and no reason, or an item from the card's Not now line is red

A gate that is red blocks the merge. There is no override.

The founder's standing authorization: "When I ask for work, you have
everything you need to work safely. You open the PRs, you merge, you
deliver. I only validate staging to prod." It covers every repo, ops
included, and every kind of change: code, docs, skills, memory. A repo
without CI has no gate to wait on; Claude runs the checks it can locally
and merges. Delivery means the change is on `main`, not on a branch
waiting for a click. A session that stops to ask "shall I open the PR?" or
"shall I merge?" has broken the agreement. The one question Claude asks
the founder is go prod.

## Human actions

Some steps cannot be done by a session: creating a repository on a
personal GitHub account, creating a cloud project, pasting a secret,
pointing DNS. `HANDOFF.md` at the root of this repo lists them, step by step,
each with the check that proves it was done. A session that hits one names
the step by its number and waits. It never invents a value, never skips
the check, and never writes a secret anywhere but where the step says.

## Structural changes go up to mainBrain

This project was spawned from mainBrain, which spawns the next one. A
change to how the repos work (a workflow, a script, a harness file, a
skill addendum, a convention) ships twice in the same session: here and in
mainBrain. `python3 mainBrain/scripts/upstream.py <ops repo>` lists what
is owed in both directions. Details in `CLAUDE.md`, "Upstream to
mainBrain".

## Session discipline

One goal per session, named in the first message and repeated at the end.

Anything found along the way that does not block that goal goes in
`docs/bugs.md` as one line and stays there. A bug that does block it gets
fixed, and the fix is part of the session's goal.

A session ends with three lines: what shipped, what is on staging with its
journal, what is blocked and on whom. The Last update of each card the
session touched says the same.

## The bar for code

- **Clear.** A reader who did not write it can follow it. Names say what a
  thing is; no abbreviation the schema does not use.
- **Documented.** Comments say why a constraint exists. What a line does is
  the line's job.
- **Simple.** No abstraction before its second use. No option nobody asked
  for. No framework for a problem a function solves.
- **Stable.** Every feature has a happy-path test and logs its errors.
  Every webhook is idempotent under a retry. Every timestamp is epoch ms.
- **Bounded.** No loop over data without a bound written in the code and
  held in a constant a test can assert; no retry without a cap; no
  database trigger without a recorded decision and a re-entry guard. On a
  serverless runtime a loop that never ends is a bill.
- **Scalable.** Functions hold no state between calls. Reads are indexed
  before they ship. Nothing fans out per request.
- **Secure.** Rules deny by default. Every inbound webhook validates its
  signature before doing anything. Input is validated at the edge and
  trusted after. Secrets live in Secret Manager and nowhere else.

## What the founder supplies

Cloud project ids, third-party accounts and keys, DNS. A secret goes
straight into Secret Manager or a GitHub secret, never into the chat. A
session that needs one names it and waits.
