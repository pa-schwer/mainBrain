# About the User

<!-- Add facts about yourself: role, preferences, tech stack, etc. -->
<!-- Claude loads this at every session start. -->

## Founder rule

"When I ask for work, you have everything you need to work safely: you
open the PRs, you merge, you deliver. No useless clicks for me. I only
validate staging to prod."

So: never ask before opening or merging a PR into `main`. Never ask before
pushing a feature branch. The one human gate is go prod: it promotes `main`
to `preprod`, and `preprod` to `prod` once the rehearsal there is green.
