# Promotion between environments

What the three-environment change taught, beyond what the docs say.

- A promotion pushes a sha to a full ref name:
  `git push origin <sha>:refs/heads/preprod`. A short destination
  (`origin/main:preprod`) fails with "not a full refname" when the branch
  does not exist yet, which is every project's first go. And
  `origin/main` promotes whatever reached `main` after the founder's
  test; the journal's sha does not. [2026-12-18]
- A re-run of a GitHub Actions run keeps the commit of its first attempt.
  A deploy guard that only asks "was this commit ever allowed" lets a
  re-run of an old run put an old release back. The guard also asks
  whether the commit is still the tip of the run's branch. [2026-12-18]
- The guard on `prod` asks for a commit `preprod` holds and deployed
  green, not for the tip of `preprod`: tip equality blocks a prod
  redeploy (secret rotation) while preprod rehearses the next release.
  [2026-12-18]
- A deploy guard that cannot run from a session gets a gate that runs
  its shell against a fake `gh`, one case per refusal, and a gate that
  runs the documented git commands against a scratch remote holding
  `main` only. Reading the commands is how the first-go failure got
  through two reviews of the earlier two-environment docs. [2026-12-18]
- No step sets a branch ruleset on `preprod` and `prod`. A force push
  moves either back; the guard then only admits a commit that was
  rehearsed green. Rulesets on private repositories depend on the
  account's plan, so it is not a HANDOFF step yet. [2026-12-18]
