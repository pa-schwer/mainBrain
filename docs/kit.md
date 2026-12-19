# The kit: a project handed over as one zip

A workspace spawned here can leave as one zip for another person: every
repo with its first commit, `HANDOFF.md`, and a getting-started guide in
that person's language. The zip can carry a lock: it installs once with no
question, and every later installation asks for a code that only the
founder issues.

Four parts make it:

| Part | Where | What it does |
|---|---|---|
| The guide | `guide/<language>/`, assembled by `spawn.py` | the tutorial the person follows: install, GitHub, the databases, Cloudflare, then the method with Claude Code |
| The licence | `guide/<language>/LICENCE.md`, written by `spawn.py` | the terms the person receives the kit under, in every repo, with an id that marks that one recipient |
| The packer | `scripts/kit.py` | zips a workspace, registers a locked kit, issues codes, lists what was installed |
| The activation service | `kit/worker/` | a Cloudflare Worker and its D1 database: the one place that knows a kit was already installed |

## The guide

Set `"guide": "fr"` in the answers file. The generator then writes
`DEMARRAGE.md` at the workspace root and in the ops repo, next to
`HANDOFF.md`. It holds the chapters the stack needs and no other: the
database chapter for a stack with `functions` or `app`, the Cloudflare
chapter for a stack with `site` or `app`. `HANDOFF.md` stays the
reference: each step of the guide names the `HANDOFF.md` step that holds
the detail and the proof.

The guide is written for a reader who has no access to mainBrain. It
takes the manual path through `HANDOFF.md`: the two workflows that create
repositories and Firebase projects belong to this repo and do not travel
with a kit. The ops `CLAUDE.md` of such a workspace says the same to a
session, and tells it to walk the reader through the guide. A kit carries
no link to the founder's Notion board: `spawn.py` refuses `guide` and
`board` in one answers file, and the reader's first session builds their
own board from the `docs/board.md` that travels in the ops repo.

A new language is a new folder under `guide/`, with the same file
numbers and its own `LICENCE.md`, and one line in `GUIDE_FILE` in
`scripts/spawn.py`. A part is a file named `NN-<name>.md`. The numbers
listed in `GUIDE_WHEN` decide which parts a workspace takes: the
chapters of its stack, and `01`, which names the licence.

## The licence and the mark

A zip that was installed is a folder, and a folder copies. The lock does
not reach there. Two things do: terms the reader received the kit under,
and a mark that tells which reader a copy came from.

```json
"guide": "fr",
"licence": { "from": "<who grants it>", "to": "<who receives the kit>" }
```

With `licence` in the answers, the generator writes `LICENCE.md` at the
workspace root and at the root of every repo, from
`guide/<language>/LICENCE.md`. The text grants one person the use of the
kit for their own project and forbids handing it on: the zip, a copy of
the folder, a public repo. What the reader builds with it is theirs.
Vendored components keep their own `LICENSE`. The text is a plain one,
written here and by no lawyer: a founder who sells kits has theirs read
it, and edits the file under `guide/`.

The generator draws one id per spawn, `K-XXXX-XXXX-XXXX`, and prints it
with both names. The id is the mark, and it sits in four places:

- `LICENCE.md`, in every repo, inside the first commit;
- the message of every first commit, as a `Kit-Licence:` line, so it
  stays in the history of a repo whose licence file was deleted;
- the ops repo's `.mainbrain/manifest.json` and `answers.json`;
- the guide, which tells the reader the kit carries it.

The licence says so too: a mark the reader is told about deters, and a
hidden one would be a trap. Keep the line the spawn prints, or the answers
file: with every name stripped from a copy, the id in its history still
names the recipient to the founder who kept that line.

One spawn is one recipient. The same project for a second person is a
second spawn with their name, and a second id. `"id"` in `licence` keeps
an id across a re-spawn of the same kit.

What the mark does not do: a reader who rewrites the history and deletes
the files removes it. It deters a copy, it does not prevent one, and a
licence is enforced by its holder, not by this repo.

`licence` needs `guide`: the text exists in the guide's language. Left
out, nothing of it is written.

## Making a kit

```bash
bash scripts/spawn.sh <answers.json> --out <parent dir>
python3 scripts/kit.py pack <parent dir>/<project> --no-lock
```

`pack` writes `<project>-kit.zip` next to the workspace. It leaves out
everything each repo's git ignores (`node_modules`, build output, logs, a
local `.env.development`), so the files of a kit are those of a clone,
and it keeps each repo's `.git`, so the first commit travels. It refuses a
workspace where a secret would travel: a file named like one (`.env`,
`*.key`, a service account key), an `.npmrc` with a token, a credential
in a URL of a git config (a submodule's and a worktree's too) or of a
reflog, a link that points outside the workspace. It reads the names
every commit holds, merges, the stash and the reflog included, and
refuses a file named like a secret that a commit still carries after its
deletion. It never replaces a zip that exists: each pack is a new kit.

Pack a workspace as the generator left it. `.git` travels whole, and it
holds more than a clone would: a stash, a branch made since, the objects
no commit reaches any more, a submodule's own history. In there `pack`
reads the names of the files in each repo's commits and nothing else. A
secret committed under a plain name passes. So does an old version of a
file whose present content is clean, an object left by a `git add` that
no commit kept, and every commit of a submodule. A workspace that was
worked in goes through a fresh spawn before it leaves.

With `--no-lock` the zip holds the workspace in clear and a
`LISEZ-MOI.md`. Anyone who has the zip can open it, as many times as they
like.

## The lock

```bash
python3 scripts/kit.py pack <parent dir>/<project> --service https://<the service>
python3 scripts/kit.py code <kit id>
python3 scripts/kit.py status
```

A locked zip holds `LISEZ-MOI.md`, `installer.sh`, `kit.json` and
`payload.enc`: the workspace, encrypted with a key that exists in one
place, the service's database. `bash installer.sh` asks the service for
the key.

| The kit | What the installer does |
|---|---|
| was never installed | installs, with no question |
| was installed once | asks for a code, then installs |
| was installed, and the code is wrong, spent or issued for another kit | refuses and leaves nothing on disk |

`pack` prints the kit id. `code` issues one code for that kit and prints
it once; the service stores its hash. A code opens one installation.
`status` lists every kit with its free installation, the installations
made with a code and the codes still unused.

### What the lock stops, and what it leaves open

- It stops a second installation from the zip. A forwarded zip asks for a
  code, and only the founder can issue one.
- It does not stop a copy of the installed folder. An installed workspace
  is plain text files; whoever holds it can copy it. No lock on a zip
  changes that.
- The free installation goes to the first person who runs the installer.
  Send the zip to one person.
- The service counts an installation when it answers. An attempt cut
  after that answer still counts, and the next one asks for a code. The
  installer says so; the founder issues a code. So the installer checks
  everything it can before it asks: its tools, `kit.json`, the target
  folder, and the sha256 of `payload.enc` against the one `kit.json`
  carries. A zip that lost a byte on the way costs no installation.
- The service decides. While it is unreachable, nobody installs, and a
  flood of requests that spends the account's daily quota has the same
  effect.
- The zip carries no signature. Whoever relays it can change
  `installer.sh` before the next person runs it: send the zip yourself.
- A zip that reached the wrong person before its first installation
  still holds its free installation. Spend it yourself:
  `curl -s -o /dev/null -X POST <url>/activate -d '{"kit":"<kit id>"}'`.
  Every installation after that asks for a code.
- `openssl` takes the key as an argument, so the key shows in the
  process list of the installing machine for the time of the decryption.
- This repository is public. The skeleton, the library and the guide that
  a kit is made of can be read here by anyone, lock or no lock, until the
  founder makes the repository private in its GitHub settings.

## Deploying the service, once

The founder does this on their own Cloudflare account. Nothing in this
repo deploys it, and no workflow here holds a Cloudflare credential.

```bash
cd kit/worker
npx wrangler deploy
npx wrangler d1 execute kit-activation --remote --file schema.sql
git restore wrangler.jsonc
```

Run the three in this order. The first deploy creates the D1 database
`kit-activation` and prints the Worker's URL: that URL is the `--service`
of every locked kit. The second command finds the database by its name
and creates the tables. Wrangler may write the new database id into
`wrangler.jsonc`: `git restore` takes it out again, because this repo is
public and holds no account's ids. Wrangler 4.176, run without a
terminal, left the file as it was. The database stays linked to the
Worker across later deploys either way.

The token that deploys needs Account → D1 → Edit next to the Workers
permissions. Without it the deploy stops at the database with an
authentication error and creates nothing.

Check: `curl -s -X POST <url>/activate -d '{"kit":"0"}'` answers
`{"ok":false,"error":"unknown_kit"}`.

`kit.py` then reaches the database through the Cloudflare API. It reads
three values from the environment, never from a file here:

| Variable | Value | Where to find it |
|---|---|---|
| `CLOUDFLARE_ACCOUNT_ID` | the account that holds the database | `npx wrangler whoami` |
| `KIT_D1_DATABASE_ID` | the database's id | `npx wrangler d1 list` |
| `CLOUDFLARE_API_TOKEN` | a token with Account → D1 → Edit on that account | the Cloudflare dashboard, API Tokens. In a Claude Code session whose environment adds a Cloudflare credential to requests for `api.cloudflare.com`, leave it unset: that credential needs the same D1 permission, which the "Edit Cloudflare Workers" template does not include |

### Trying it before any deploy

`--d1 local:kit/worker` points `kit.py` at the local database that
`npx wrangler dev` uses, and `KIT_SERVICE` points an installer at the
local Worker. `bash kit/test/e2e.sh kit/worker` runs the whole story that
way, in a copy of the worker directory: pack, install, install again,
issue a code, install with it, try the code twice, stop the service. CI
runs it on every pull request.

## What was proven, and what was not

The activation logic runs under `node --test` against SQLite. The whole
path runs against the real Worker code under `wrangler dev` with its
local D1, in CI, on every pull request.

One run went against a deployed Worker and its remote D1, on the day of
the first deploy (2026-12-19, wrangler 4.176): `pack --service` stored
the key through the Cloudflare API, the first installation needed no
code, the second was refused, a code from `kit.py code` installed once
and was refused the second time, and `status` showed the kit with its
two installations. The rows of that test kit were deleted afterwards.
No check repeats that run: a change to the Worker is proven locally, and
a deploy of it is followed by the check above.

Not proven: `installer.sh` on a real macOS and under Git Bash (the
script was run under bash 3.2 with bsdtar on Linux).
