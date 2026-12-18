### G4 — The ops read token

Where: https://github.com/settings/personal-access-tokens/new

Every product repo's CI clones `{{PROJECT}}-ops` to check its schema copy,
and `GITHUB_TOKEN` only reaches the repo it runs in. So:

1. Token name `{{PROJECT}}-ops-read`. Expiration: one year (put the date in
   your calendar; the `schema` job goes red with a 401 the day it expires).
2. Repository access: **Only select repositories** → `{{PROJECT}}-ops`.
   The default, "Public repositories", sees no private repo and yields a
   404 that reads like a typo in the owner.
3. Repository permissions: **Contents: Read**. Nothing else.
4. Generate, copy the value once.
5. In each product repo, Settings → Secrets and variables → Actions → New
   repository secret, name `OPS_READ_TOKEN`, paste the value:

{{OPS_TOKEN_REPO_LIST}}

Paste it nowhere else. Not in a chat, not in a file, not in an issue.

Proof: the `schema matches {{PROJECT}}-ops` job is green in each of those
repos. Red with "OPS_READ_TOKEN is not set" means the secret is missing;
red with `-> 404` means step 2 was skipped; `-> 401` means it expired or
was mistyped.
