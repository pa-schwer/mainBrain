# Letting mainBrain create Firebase projects

Out of the box a session cannot create a Google Cloud project, link it to
billing, or let a repository deploy to it. `HANDOFF.md` F1 to F5 ask a
human for each. This page moves those five steps to the
"Create Firebase projects" workflow of this repo: the session triggers
it, a human approves the run, and the workflow provisions staging,
preprod and prod, one Firebase project and one database each, with an
identity that only this repository can assume.

One setup, about thirty minutes, once per Google Cloud organization. Every
step below is a Cloud Shell command or a console click, in order, with
its proof.

## What it protects

- **No key in GitHub.** The workflow authenticates through Workload
  Identity Federation: GitHub mints a short-lived OIDC token for the run,
  Google trusts it for one service account, from one repository. Nothing
  to rotate, nothing to leak. The projects it creates trust their
  functions repo the same way, one branch each (`main` for staging,
  `preprod` for preprod, `prod` for prod), so no deploy holds a key
  either.
- **One folder, one billing account.** The identity can create projects in
  the `mainbrain-projects` folder and link them to one billing account.
  It cannot touch a project outside the folder.
- **A human approves every run.** Both provisioning workflows run in the
  `provisioning` environment, which requires a reviewer. The session
  triggers, the founder clicks Approve, then it runs. Creating a project
  and linking billing is the one act here that can create a bill, so it
  never happens without that click.
- **Budgets first.** The first thing the script does on a new project,
  after linking billing, is a budget with alerts at 50, 90 and 100 %.

## 0. An organization

The right to create projects (`roles/resourcemanager.projectCreator`) is
granted at organization or folder level only. A personal Google account
with no organization cannot delegate it to anyone, and a service account
cannot create a project without a parent. So the workflow needs an
organization, and an organization needs a domain you own. A domain that
outlives any one product suits it best: the organization holds every
product's projects, and its domain never shows to a customer.

- Create a Google Cloud organization with **Cloud Identity Free**,
  in a private browser window so the new admin account stays apart from
  your personal one:
  https://workspace.google.com/gcpidentity/signup?sku=identitybasic
  Sign up with the domain, then verify it with the TXT record Google
  gives you. On Cloudflare DNS, Google offers to add the record itself.
- Sign in to https://console.cloud.google.com with the new admin account
  and accept the terms. The organization appears in the project picker.
  A picker that shows only "No organization" is signed in with another
  account.

Proof: the project picker, signed in as the admin, lists the domain as an
organization.

Projects that already exist under your personal account can be migrated
into the organization later (IAM & Admin → Settings → Migrate); it is not
required for new projects.

## 1. The billing account

Reuse one that your personal account owns, or create one with the card.
Either way the admin account gets exactly one: signed in with the account
that owns it, https://console.cloud.google.com/billing → the account →
Account management → Add principal → the admin account, role **Billing
Account Administrator**. Rename the account while there, so a budget
alert says which one it is.

The admin's billing page lists it under "No organization": the account
belongs to your personal account, not to the organization, and that is
fine. The script in step 2 and the workflow both find it because it is
the only open account they can see, and both stop if they see two.

Proof: `gcloud billing accounts list` in the admin's Cloud Shell shows one
line, `OPEN: True`.

## 2. The folder, the identity, the rights

One script, `scripts/arm-gcp.sh`. In Cloud Shell
(https://shell.cloud.google.com), signed in as the organization admin,
with your owner in both places and, for `<commit>`, the full id of a
commit whose copy of the script you have read (a session guiding you
gives it):

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/<owner>/mainBrain/<commit>/scripts/arm-gcp.sh) <owner>/mainBrain
```

The organization admin runs it, so its source is a fixed commit, never a
branch that can move between your reading and your running.

It reads the organization and the billing account, and stops unless it
finds exactly one of each. Then, in order:

1. grants the admin Folder Admin, Project Creator and Organization Policy
   Administrator on the organization, which the admin role lacks;
2. creates the folder `mainbrain-projects`, and outside it, under the
   organization, the project `mainbrain-admin-<last six digits of the
   organization id>`, with the APIs the provisioner calls;
3. sets the exceptions below;
4. creates the `mainbrain-provisioner` service account in the admin
   project: Project Creator on the folder, Billing User and Billing Costs
   Manager on the billing account, nothing on the organization. A
   project's creator becomes its owner, so the provisioner owns the
   projects it creates and nothing else; it cannot reach the admin
   project that holds its own identity;
5. lets GitHub Actions act as it through Workload Identity Federation:
   this repository by id, on `main`, in a job of the `provisioning`
   environment, so only an approved run gets a token;
6. creates `mainbrain-team-access`, the identity "Grant team access" runs
   under with no approval: Firebase Authentication Admin, Browser and
   Service Usage Consumer on the folder, nothing else, reachable through
   its own pool `github-team` by this repository's
   `grant-team-access.yml` on `main`, dispatched by hand. Its own pool,
   because the provisioner trusts every token of the first one;
7. prints the three repository variables of step 4.

Grants and policies take minutes to apply, a folder policy up to fifteen,
and the script waits for them. A run that stops anyway can be started
again as is: it finds what exists and creates the rest.

### The folder's exceptions to the organization's defaults

An organization created on or after 3 May 2024 enforces Google's
secure-by-default policies. Three of them break this stack, so the
folder overrides those three. The others stay, the ban on service
account keys included: nothing here uses a key. The folder holds product
projects only, and every one of them serves public HTTPS functions; the
admin project lives outside it and gets the domain exception alone, for
the federated grant.

| Constraint | What it breaks | Folder setting |
|---|---|---|
| `iam.allowedPolicyMemberDomains` | the `allUsers` invoker grant a public HTTPS function or a webhook needs; on the admin project, the federated grant of item 5 above | allow all |
| `iam.automaticIamGrantsForDefaultServiceAccounts` | Editor on the default compute account, which Cloud Functions v2 builds and runs as | not enforced |
| `storage.uniformBucketLevelAccess` | Firebase's default Storage bucket, which an enforcing organization can refuse | not enforced |

An older organization enforces none of the three, and the script changes
nothing there. The overrides name the classic constraints; the script
lists any "managed" constraint the organization also enforces, the key
bans aside, so a red provisioning run can be read against it.

Two of the three trade a default away on purpose. Allow-all is the only
setting that admits `allUsers`, which every webhook needs. Editor on the
default compute account is what Cloud Functions v2 expects to build and
run with; the narrower list of roles would have to be proven on a real
deploy first.

Proof: the script ends with `done` and three variables.

## 3. The GitHub token, widened

The workflow writes two things into the project's repositories: the
deploy identity's three provider ids as Actions variables of the functions
repo (`GCP_WIF_PROVIDER_STAGING`, `GCP_WIF_PROVIDER_PREPROD`,
`GCP_WIF_PROVIDER_PROD`), and the public Firebase web config as three
files of the app repo (`.env.staging`, `.env.preprod`,
`.env.production`).
The `REPO_ADMIN_TOKEN` from `docs/repo-creation.md` needs two more
permissions:

Where: https://github.com/settings/personal-access-tokens → the token →
Repository permissions:

- **Variables: Read and write**
- **Contents: Read and write**

Keep Administration: Read and write. Regenerate if GitHub asks, and paste
the new value into the `REPO_ADMIN_TOKEN` secret.

## 4. Variables on this repository

Where: this repository → Settings → Secrets and variables → Actions →
tab **Variables**. They identify, they do not authenticate.

| Name | Value |
|---|---|
| `GCP_WIF_PROVIDER` | the `projects/…/providers/github` line the script printed |
| `GCP_PROVISIONER_SA` | the `mainbrain-provisioner@…` line |
| `GCP_FOLDER_ID` | the folder number |

No billing secret: the workflow uses the one billing account the
provisioner can see. A `GCP_BILLING_ACCOUNT` secret, if set, names it
instead, for an identity that can see several.

## 5. The provisioner's own APIs

`arm-gcp.sh` enables them on the admin project. Nothing to do.

## 6. The approval gate

Where: this repository → Settings → Environments → New environment →
name `provisioning` → **Required reviewers** → add yourself → Save.

Both provisioning workflows declare `environment: provisioning`. From now
on a triggered run shows "Waiting for review" in Actions until you click
**Review deployments → Approve**. Nothing is created before that click.

Proof: Actions → "Create repositories" → Run workflow with
`repos: mainbrain-smoke-test`: the run waits; approve it; it runs.

## 7. Proof, end to end

Actions → "Create Firebase projects" → Run workflow:

- `project`: `mainbrain-smoke`
- `region`: your region
- `functions_repo`, `app_repo`: empty
- budgets: defaults (10 for staging, 10 for preprod, 50 for prod)

Approve the run. It should print, for `mainbrain-smoke-staging`,
`mainbrain-smoke-preprod` and `mainbrain-smoke-prod`, one `created` or
`ok` line per step and end with the three web configs. Then delete the
three projects
(https://console.cloud.google.com/cloud-resource-manager → select →
Delete; they are removed after 30 days and billed nothing meanwhile).

## How a session uses it

`spawn-project`, after the repositories exist and the first commit is
pushed: trigger "Create Firebase projects" with the slug, the region and
the two repo names from the answers file, and with `staging_id`,
`preprod_id` and `prod_id` when the answers override `<slug>-staging`,
`<slug>-preprod` and `<slug>-prod`. The three ids must differ: the run
stops before it creates anything when two are equal. Tell the founder a
run is waiting for approval, and wait. When the run is green, the
functions repo's `Deploy` workflow goes green on its next push, and
`HANDOFF.md` F1 to F5 are done for the three projects. What remains
human is F6: the values of third-party secrets.

## Giving a person access

A project's only owner is the provisioner, so the founder's own Google
account cannot open it in the console: no Firestore data, no Auth email
templates (`HANDOFF.md` F7), no Google sign-in setup (F8). The
"Grant project access" workflow fixes that, behind the same approval:
a session triggers it with the project ids and the founder's address,
the founder approves, and the run grants `roles/firebase.admin` (every
Firebase product, Firestore data included) on each project, after
checking that the project sits in the folder.

`roles/owner` is not on offer: Google grants it to an account outside
the organization only through a console invitation. The address is
masked in the log, since this repository's run logs are public.

Proof: the run ends with `granted roles/firebase.admin on <id>` for each
id, and https://console.firebase.google.com/project/<id>/firestore opens
for that account.

## Giving a person team access

A project with an admin space lets in the accounts that carry the
Firebase Auth custom claim `team: true`, and its server functions check
that claim on every call. The app never sets it. The "Grant team access"
workflow does, with no approval:

1. The person creates an account in the project's app with their
   address, on each project they need (staging, preprod, prod), or signs
   in with it: the grant binds to the account that holds the address, so
   the person proves it opens with their own password first.
2. A session, or the founder, runs Actions → "Grant team access" with
   the project ids, that address and `grant`. It runs at once.

It does not run as the provisioner, which can create projects and link
billing, but as `mainbrain-team-access` (step 2, item 6), which can
manage the sign-in accounts of the folder's projects and nothing else.
Who can dispatch a workflow in this repository can therefore grant
team access. An organization armed before that identity existed runs
`arm-gcp.sh` again, once, at a commit that carries it: the run fails on
`Unable to acquire impersonated credentials` until then.

The run finds the one account with that address in each project, adds
`team: true` to the claims it already has (`accountId` stays), and reads
them back. `revoke` removes the claim and ends the account's sessions.
The address is masked in the log, and no uid is printed.

A project whose app does not verify addresses lets anyone sign up with
an address first, and the grant goes to whichever account holds it.
Step 1 is the binding: an account the person opens with their own
password is theirs. The run says when the address is unverified, and
nothing more, since its log is public.

Proof: the run ends with `team access granted on <id>` for each id, and
the project's admin space opens for that account.

## Reading a red run

Filled in as failures are met, the way `docs/repo-creation.md` was.

| The log says | It means | Fix |
|---|---|---|
| `GCP_WIF_PROVIDER is not set` (or another name) | step 4 not done | add the variable |
| `Waiting for review` for a long time | nobody approved | Actions → the run → Review deployments |
| `permission 'resourcemanager.projects.create' denied` | the identity lacks projectCreator on the folder, or the folder id is wrong | run `arm-gcp.sh` again, then compare `GCP_FOLDER_ID` with what it prints |
| `The caller does not have permission` on `billing projects link` | `roles/billing.user` missing on the billing account | run `arm-gcp.sh` again |
| `can use 0 open billing accounts` or `2` | step 1 gave the admin none, or more than one | step 1, then `arm-gcp.sh` again |
| `PERMISSION_DENIED` on `iam.workloadIdentityPools.create`, or a 403 on the auth config or the Storage bucket, a minute after `created firebase` | the project is new and the owner grant has not reached that service yet; the script waits up to eight minutes for each | run the workflow again; it skips what exists |
| `could not set GCP_WIF_PROVIDER_…` or `could not write .env.…`, with `Resource not accessible by personal access token` | step 3 not done: `REPO_ADMIN_TOKEN` lacks Variables or Contents on that repository | widen the token, then run the workflow again; it skips what exists |
| `Unable to acquire impersonated credentials` | the provider accepts this repository on `main` in the `provisioning` environment only | dispatch the workflow from `main`; a renamed or recreated repository needs `arm-gcp.sh` again |
| `Unable to acquire impersonated credentials` in "Grant team access" | `mainbrain-team-access` or its pool `github-team` does not exist yet | run `arm-gcp.sh` again, at a commit that creates them |
| `lookup on <id> answered 403` in "Grant team access" | the folder grants of `mainbrain-team-access` have not reached the project yet | wait a few minutes, then run it again |
