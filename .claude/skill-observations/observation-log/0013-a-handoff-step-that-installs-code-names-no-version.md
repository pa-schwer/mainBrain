---
id: 13
title: "A handoff step that installs code from the network names no version"
status: open
type: open-source
skill: [spawn-project]
proposes_skill: []
siblings_checked: "spawn-project renders the handoff and never reads what a step installs; the security guidance flags a download with no checksum in scripts and a fetch in handoff/, and a session meets it only when the plugin reviews the diff"
area: "handoff/: a human step that clones or installs third-party code, copied into every project spawned after it"
date: 2026-12-31
session_context: "A session wrote a handoff group that installs an open-source app on the founder's computer. The first draft cloned the default branch. The session read the security guidance later, for another reason, and only then pinned the clone to the commit it had checked the steps against."
parked_until:
resolved:
resolution:
reference: handoff/60-outbound.md
---

**Issue:** A handoff part can tell a human to `git clone` and install a
third-party app. The step is copied into every project, and the code it
fetches changes after the session that checked it. Nothing in
`check-library.sh` looks at it: the session pinned the commit because it
happened to open `.claude/claude-security-guidance.md` before the commit.
A second gap sits beside it. The steps name commands, config keys and
printed lines of that app, and this repo holds no copy of the app, so no
check here can tell when a new version breaks a step.

**Suggested improvement:** `check-library.sh` fails on a `git clone` in
`handoff/` or `guide/` with no `git checkout <full hash>` in the same
code block, and on `curl ... | sh`. The part that pins an app also says,
in one line, the version and date it was read against, so the next
session knows what to diff.

**Principle:** A step a human copies is code that runs later, on a
machine no check reaches. It names what it was checked on, or it
describes something else by the time it runs.
