# Runbook

Operational procedures. Each one assumes it is being read at 2am by someone
who did not write it.

## Deploy to staging

Push to `main`. The functions repo's `deploy.yml` runs the tests and
deploys functions and rules to `{{FIREBASE_STAGING}}`. Site and app deploy
from `main` as Cloudflare preview deployments.

Nothing else to do. If the job is red, the log names the missing secret,
the mismatched credential, or the IAM permission. `HANDOFF.md` has the
step for each.

## Promote to prod

Only after the founder has walked the release's acceptance journal in
`docs/acceptance/` on staging, filled every Result, and said go. No
journal, or a journal with empty lines, means no promotion. The go is the
one human decision. The three steps below are the session's, in every
repo that deploys.

1. Promote the tested commit to preprod.

   ```bash
   git fetch origin && git push origin <sha>:refs/heads/preprod
   ```

   `<sha>` is the commit the journal names for this repo: what staging ran
   when the founder tested, even when `main` has moved since. The full ref
   name creates `preprod` on the first go. The push triggers the functions
   deploy on `{{FIREBASE_PREPROD}}` and a Cloudflare Preview of `preprod`
   for site and app.

2. Wait for the rehearsal on preprod. Every check is a machine's job, and
   each result goes in the journal's "Rehearsal on preprod" block.

   - The functions `Deploy` run on `preprod` is green. Its last step
     prints "all exported functions are deployed on preprod". The first
     go is preprod's first deploy: when that step is red and says to
     re-run, re-run once before calling the rehearsal red
     (`environments.md`, "What a green deploy means").
   - Each front end's Preview of `preprod` built. The build log ends with
     a `Preview URL:`, at `preprod-<worker>.<subdomain>.workers.dev`.
   - A data migration that ships with the release ran against the preprod
     database, and its check passes. A release with no migration says
     "none" on this line.
   - `health` answers on preprod.
     `curl https://{{REGION}}-{{FIREBASE_PREPROD}}.cloudfunctions.net/health`
     returns `ok: true` and `project: "{{FIREBASE_PREPROD}}"`.

3. Promote to prod once every check above is green.

   ```bash
   git push origin <sha>:refs/heads/prod
   ```

   The same `<sha>`. The push triggers the functions deploy on
   `{{FIREBASE_PROD}}` and the Cloudflare production builds of site and
   app. On the first go the push creates `prod` while each Worker's
   production branch is still `main`, so Cloudflare builds `prod` as a
   Preview: do the first-go step of `HANDOFF.md` C1, which moves the
   production branch to `prod` and starts its production build.

A red rehearsal stops the release. Prod is untouched, the card goes back
to Building, and Last update says what failed. The fix lands on `main`
and the release starts again from staging.

Each push is a fast-forward, nothing else. If a push is rejected as
non-fast-forward, someone committed to `preprod` or `prod` directly; stop
and find out who and why before forcing anything.

The order cannot be skipped by mistake. The functions `Deploy` workflow
refuses a `preprod` push whose commit is not on `main`, and a `prod` push
whose commit `preprod` does not hold or did not deploy green. A re-run on
`prod` passes the same check, so prod redeploys its own commit while
preprod rehearses the next release. A re-run keeps the commit of its first
attempt, so the workflow also refuses a run whose commit is no longer the
one its branch holds: re-run the latest `Deploy` run on the branch, never
an older one.

A `prod` push made out of order fails red and deploys nothing, and it
leaves `prod` on a commit the rehearsal has not seen. Promote that commit
to preprod, wait for the green run, then re-run the failed `Deploy` run on
`prod`: the second push answers "Everything up-to-date" and starts no run
of its own.

Rollback: a release like any other. Revert the commit on `main` through
a pull request, then promote the revert the same way: preprod, the
rehearsal, prod. `preprod` and `prod` only move forward, so the remote
rejects an older commit pushed to either.

## Data between environments

Three databases, one per Firebase project: `{{FIREBASE_STAGING}}`,
`{{FIREBASE_PREPROD}}`, `{{FIREBASE_PROD}}`. Each project has its own
Firestore, its own Storage bucket, its own Auth users and its own Secret
Manager, so a secret exists three times. The functions `Deploy` workflow
applies the same `firebase.json`, rules and indexes to each project in
turn.

Nothing copies data from one database to another, and no code path reads
across projects. Staging holds disposable test data. Preprod holds what
the rehearsals leave there. Prod holds customers' data.

A migration can need prod-shaped data to rehearse on. A copy of prod into
preprod for that is the founder's decision, and `docs/decisions.md`
records it. No script does it.

## Secret rotation

1. Create the new version in Secret Manager.
2. Redeploy functions: re-run the latest `Deploy` run of that
   environment's branch. A running function holds the old version until it
   is replaced; rotation without a deploy changes nothing.
3. Verify with a real request against staging. Repeat steps 1 to 3 on
   preprod before touching prod: each project holds its own copy of the
   secret.
4. Disable the old version. Do not destroy it the same day; a failed
   rotation needs something to roll back to.

Rotating a secret that signs inbound webhooks invalidates signature
validation the moment it takes effect. Rotate it in a quiet window and
watch the first inbound event.

## A third-party service is down

1. Check the service's status page before anything else.
2. Say what is lost and what is queued. Do not promise a backfill the
   service cannot replay.
3. Tell affected users. Someone who thinks the product is working while it
   is not will blame the product, correctly.
4. Log the window in `decisions.md` only if it changes the architecture.

## A promised budget is breached

Every promise with a number is a constant with a test. When the measured
value crosses it in prod:

1. Read the constant and the test; the comment says what the number costs.
2. Find the step that ate the budget. Acknowledge first, work after.
3. Fix on `main`, verify on staging, promote.
