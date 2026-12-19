# Bugs

Findings that did not block the session that found them. One line each,
newest last. A line leaves this file in the commit that fixes it.

Format: `YYYY-MM-DD — area — what is wrong — found while`

---
2026-12-18 — handoff — F4 sits in `20-firebase.md`, so a stack with an app and no functions gets a step that names a `-functions` repo it does not have; the proofs table already leaves F4 out there — found while writing the kit guide
2026-12-18 — handoff — G3 and E2 state their proof for every repo ("its CI runs", "`npm test` in any repo"), and the ops repo has neither a workflow nor a `package.json`, so an ops-only stack cannot show either — found while writing the kit guide
2026-12-18 — handoff — E4 sends the reader to mainBrain `docs/board.md` and to a "Product Dev" page; a kit reader has neither, the kit guide covers it and `HANDOFF.md` still says it — found while writing the kit guide
2026-12-18 — skeleton/ops — `CLAUDE.md` writes `/mem load`, `/mem save` and `/mem recall` as commands; `mem.md` says the three are agent actions and only `show` and `forget` are commands — found while writing the kit guide
2026-12-19 — scripts/kit.py — `pack` copies each repo's `.git` whole and filters it by name: a submodule's history, objects no commit reaches and the old content of a file whose name is plain go unread. Building `.git` from a fetch of the repo's branches would make a kit hold what a clone holds, and the filters under `.git` could go — found by the automated security review of the kit's pull request
