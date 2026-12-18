# Acceptance journal — <feature>

One journal per release to staging. Claude writes it when the staging
deploy is green, before telling the founder to test. The founder fills the
Results column. A release with an unfilled journal does not go to prod.
The founder's go starts the rehearsal on preprod, which Claude records
below, and prod follows a green rehearsal.

Everything below is in product terms. No code, no file names, no stack
traces. If a check needs a tool the founder does not have, the check is
wrong, not the founder.

## Release

| | |
|---|---|
| Feature | <name, one line> |
| Card | <SPEC-n, link to the card on the product board> |
| Commit on `main` | `<sha>`, one per repo that deploys: what staging runs for the test, and what the go promotes |
| Staging deploy | <link to the green run> |
| Written on | <date> |

## What you need

- <a login, a browser, a phone: the physical prerequisites>
- <where to look: the dashboard URL, the console page, the inbox>

## Checks

Happy path first, then the variations. Each check has steps a person can
follow and one observable expected result.

| # | Do this | Expect this | Result |
|---|---|---|---|
| 1 | <steps> | <what you see, with numbers where there are numbers> | |
| 2 | | | |

## Crash scenarios

What can go wrong, provoked on purpose. Every family below is answered:
either a scenario the founder can trigger on staging, or "not reproducible
on staging, covered by test <name> in CI", or "does not apply because
<reason>". A family with no answer is a gap in the release.

| Family | Scenario | Trigger it | Expect this | Result |
|---|---|---|---|---|
| External service down | | | | |
| Retry or redelivery of the same event | | | | |
| Malformed or unexpected input | | | | |
| Missing config or secret | | | | |
| Permission denied | | | | |
| Two events at the same time | | | | |
| Quota, rate limit, budget cap | | | | |
| Timeout against a promised budget | | | | |
| Data edge: unknown id, paused account, empty field | | | | |
| Runaway loop or repeated sends | | | | |

## Results

Filled by the founder. `ok`, `ko`, or `skip` with a word.

Anything `ko` goes to `docs/bugs.md` if it does not block the release, or
back to the session if it does.

A remark about the screen itself rather than the task (where to tap,
what a word means, what to look at first) is a finding too: the session
runs that screen through `decomplexify` again.

## Rehearsal on preprod

Filled by Claude after the go below and before prod. Nothing here is for
the founder to do. One `ko` stops the release: prod is untouched and the
card goes back to Building.

| Check | Proof | Result |
|---|---|---|
| Functions `Deploy` run on `preprod` | <link to the green run> | |
| Preview of `preprod`, each front end | <Preview link, one per front end> | |
| Data migration on the preprod database | <its check and what it returned, or "none in this release"> | |
| `health` on preprod | <what it answered> | |

## Verdict

- [ ] go prod: Claude rehearses the release on preprod, and prod follows a green rehearsal
- [ ] not yet: <what blocks>
