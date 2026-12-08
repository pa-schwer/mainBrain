# Spawns

One line per project spawned. Kinds and needs only; no name, owner or
domain (public repo).

2026-09-27 — example spawn (`examples/answers.example.json`) — site, functions, app, lib — motion, marketing-copy, conversion, experiments — green end to end, used as the CI test
2026-09-27 — functions, app, lib (site deferred) — motion, signup, skill-authoring — EU region, non-English copy, one AI service secret, founder brought a brand document (now `BRAND.md`) — green end to end; repos created by the workflow, the lib one in a second run after the first was given the wrong list, its scaffold regenerated from the manifest answers (observation 0002)
2026-10-07 — site (adopted: live before the stack), functions, app, lib — no needs — EU region, non-English copy, two secrets for a booking service, a calendar service read through the functions service account; the site kept its history and took the skeleton by pull request, its brand moved into `tokens.css` with screenshots proving no pixel changed (`docs/adoption.md`)
2026-10-22 — functions, app, lib — motion, design (first project on the design need) — EU region (europe-west1), UK English copy, no secret yet, globally unique Firebase ids chosen up front; the founder handed a commercial deck: product, brand and a measured design system drawn from it, fonts self-hosted, a specimen mockup through the gate (the detector caught three dark-mode contrast bugs and a kicker label on the first draft)
2026-12-08 — ops only (first spawn with no product repo) — skill-authoring — EU region, UK English, no secret, no service; no app: Claude is the interface, with one framework repo and one private repo per client; the founder handed presentation and document masters (now `BRAND.md` and `brand/templates/`); the answers file needs `"repos": ["ops"]`, since an empty list is refused as missing
