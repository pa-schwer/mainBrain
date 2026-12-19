---
id: 12
title: "A spawned workspace assumes its generator stays reachable"
status: open
type: open-source
skill: [spawn-project, product-board]
proposes_skill: []
siblings_checked: "spawn-project hands a workspace to the founder who owns mainBrain; product-board points at mainBrain's docs/board.md for the recipe; neither covers a reader outside"
area: "what a workspace needs from mainBrain after it leaves: the upstream rule, the board recipe, the two provisioning workflows"
date: 2026-12-18
session_context: "The founder asked for a zip of a project that another person installs. The ops CLAUDE.md, the board skill and HANDOFF.md each send a session back to mainBrain, which that person cannot reach"
parked_until:
resolved:
resolution:
reference: docs/kit.md
---

**Issue:** Every ops repo says "open the second pull request in
mainBrain", "the recipe is mainBrain's `docs/board.md`" and "trigger
mainBrain's workflow". Each is true for the founder and a dead end for
anyone who receives the workspace as a kit. The session found the three
by reading the rendered files for the word, one at a time.

**Suggested improvement:** A check that lists every mention of mainBrain
in a rendered workspace and fails on one with no fallback for a kit
(`guide` set). Today `guide_note` answers the upstream rule and the
board; a new mention added to the skeleton tomorrow would go unseen.

**Principle:** A generated thing that points back at its generator works
only as far as the generator's owner goes. Whoever else receives it
needs the answer inside the package.
