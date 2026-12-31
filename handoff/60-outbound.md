## O — Outbound engine

The `outbound` need put three advisors in `{{PROJECT}}-ops`: `prospecting`,
`cold-email` and `revops`. They say who to write to, how, and what to do
with a reply. None of them sends. The engine is Sellbird
(https://github.com/ethanplusai/sellbird): it finds businesses, reads
each company's own site, finds the person who decides, verifies one
address, drafts a short sequence, sends it from a mailbox of yours and
drafts an answer to each reply. Every email waits for your approval.

Sellbird runs on a computer of yours that stays on. A cloud session
cannot run it: the container ends with the session and holds no mailbox.
So you do the whole group on that computer. Sellbird's own `CLAUDE.md`
guides a Claude Code session through a wider setup: a second sender,
LinkedIn, tools it recommends. This file is the path for `{{PROJECT}}`.
Where the two disagree, this file wins.

Three rules hold from O1 to O6:

- Sellbird stays in its own folder, outside this workspace. Its licence
  (AGPL-3.0) gives whoever receives the code the right to pass it on, so
  no file of it enters a repo of `{{PROJECT}}`.
- That folder holds the names and addresses of real people. No list, no
  export and no reply from it enters a repo.
- The law of the recipient's country decides who may receive a cold
  email. `.claude/skills/prospecting/references/compliance.md` in
  `{{PROJECT}}-ops` holds the line per country. Read it before O5.

Nothing in the product waits on this group: the first feature cycle
starts without it.

### O1 — A sending domain, its mailbox and the warmup

Do this one first. Sellbird's own check refuses a domain younger than
30 days, and the mailbox warms for 14 of them. Both clocks run while you
do the rest.

Where: a domain registrar, then Google Workspace (about $7 a month for
one mailbox) or Microsoft 365.

1. Buy a second domain for cold email. Never send it from `{{DOMAIN}}`:
   a campaign that lands in spam takes the domain's reputation with it,
   and `{{DOMAIN}}` carries the product's own mail.
2. Create one mailbox on it, in the name of the person who signs the
   emails.
3. Publish SPF, DKIM and DMARC for the domain. The mailbox provider's
   admin console gives the three records.
4. Enrol the mailbox in a warmup service the same day. Write the date
   down: O4 asks for it.

Proof: `dig +short TXT <sending domain>` prints a line with `v=spf1`, and
`dig +short TXT _dmarc.<sending domain>` prints a line with `v=DMARC1`.
O6 reads DKIM.

### O2 — Install the engine

Where: the computer that stays on, in a folder outside this workspace.
It needs Python 3.11 or later and Claude Code's `claude` CLI
(https://code.claude.com/docs/en/setup), on a Claude Pro or Max plan.

On macOS `python3` is 3.9, too old: run `brew install python@3.13` first
and write `python3.13` in place of `python3` below. A `.venv` built with
3.9 has to go before the next try: `rm -rf .venv`.

Run the lines one at a time: `claude login` asks questions.

```bash
git clone https://github.com/ethanplusai/sellbird.git ~/sellbird
cd ~/sellbird
git checkout b9787e43dd06f75fb000b42aab8cd611fd93abb4
python3 -m venv .venv && source .venv/bin/activate && pip install -e .
claude update
claude login
sellbird status --check
```

The `git checkout` line pins the version these steps describe: 0.5.0,
the commit of 2026-12-11. Sellbird gets a mailbox and a list of people,
so a newer version is a choice you make after you read its
`CHANGELOG.md`: `git checkout main && git pull`, then `pip install -e .`
again. In a new terminal, `cd ~/sellbird && source .venv/bin/activate`
brings the `sellbird` command back. Run each command from that folder.

Sellbird thinks through that `claude` CLI, on the plan's quota, with no
API key. It draws on the same quota as your own sessions, and O4 sets
where it stops. Its documentation tells you to check the plan's terms
for a loop that runs on a subscription: read them before you leave it
running.

Proof: `sellbird status --check` prints the pipeline counts, then a
`Brain:` line that says `CLI isolation flags present` and not `NOT READY`.
That line does not test the login: O4 does, with its first call.

### O3 — The mailbox and the address verifier

Where: `~/sellbird/.env`, copied from `.env.example` (`cp .env.example
.env`). Paste each value there and nowhere else: never in a chat, never
in a repo.

1. The mailbox, for Gmail. In Google Cloud Console, signed in as the
   mailbox of O1: a new project → enable the Gmail API → OAuth consent
   screen, user type Internal → Credentials → OAuth client ID → type
   "Desktop app". With user type External left in testing, Google ends
   the sign-in after 7 days. Paste the client's id and secret as
   `GMAIL_CLIENT_ID` and `GMAIL_CLIENT_SECRET`, run `sellbird gmail
   auth`, and sign in as the mailbox of O1 in the browser it opens. For
   Microsoft 365 or SMTP, `.env.example` says what to fill.
2. An address verifier: `REOON_API_KEY`. Reoon's free tier checks 600
   addresses a month. Without a verifier each address Sellbird finds
   stays a guess, and Sellbird never sends to a guess.

Proof: `sellbird gmail test` prints `✓ Connected as` and the mailbox of
O1 (`sellbird microsoft test` for Microsoft 365). SMTP has no test
command: the first email of O6 proves it.

### O4 — The product, the offer and the rules

Where: `~/sellbird`, once `https://{{DOMAIN}}` is live. Sellbird learns
the product from the public site.

```bash
sellbird train https://{{DOMAIN}}
```

It prints `Training complete!`, which also proves the login of O2. It
writes `sellbird.local.yaml`: the product, the ideal customer and a few
offer ideas. Once that file exists, Sellbird reads it in place of
`sellbird.yaml`. Read it and correct it: Sellbird writes each email from
it.

Then set these keys in that same file. A dot in a key is one level of
YAML: `writer.email_rules` is the line `email_rules:` indented under
`writer:`. Sellbird ignores a key it does not know, without a word, so a
key typed at the wrong level changes nothing.

| Key | Value | Why |
|---|---|---|
| `persona.name`, `persona.email` | the person who signs, and the mailbox of O1 | Training fills both with a placeholder on the product's domain. The emails go out in that name, and O6 checks the domain of that address |
| `product.offer.entry` | the one free, useful thing a first email offers, picked from `product.offer.entry_ideas` or your own | Training lists ideas and never picks. Left empty, each first email ends with a bare question |
| `icp.geography` | cities, such as `Denver, CO` | The free source of O5 searches 40 km around each place. A country is one point on the map |
| `channels.email.provider` | `gmail`, `microsoft` or `smtp`: the one O3 connected | Sellbird sends and reads replies through it |
| `writer.email_rules` | the absolute path of `{{PROJECT}}-ops/outbound/email-rules.md` on that computer | The emails take their shape from the `cold-email` skill, the one advisor on outbound. A path that does not resolve stops the Writer: it never falls back to another shape |
| `compliance.postal_address` | a postal address where you receive mail | US law asks for one under each cold email. Sellbird adds it, with the opt-out line |
| `channels.email.warmup.start_date` | the date of O1, as `YYYY-MM-DD` | No cold email for 14 days, then a daily cap that climbs a few emails a day. Without the date Sellbird sends at full volume from the first day |
| `channels.email.require_approval` | `true` | Each email waits in the Outbox for you |
| `channels.linkedin.enabled` | `false` | That channel automates the account, against LinkedIn's terms |
| `usage.max_daily_claude_percent` | `80`, the default, or lower | Sellbird stops while the plan's own gauge, your sessions included, sits at or above this figure. Lower keeps more of the plan for you |
| `usage.quiet_hours.timezone` | your IANA time zone, such as `Europe/Berlin` | Sellbird rests from 22:00 to 07:00 by that clock. Its default is New York's |

Training leaves no `writer:` block in the file. Add it at the left
margin:

```yaml
writer:
  email_rules: "/absolute/path/to/{{PROJECT}}-ops/outbound/email-rules.md"
```

Clone `{{PROJECT}}-ops` on that computer so the rules file is there, and
`git pull` it when a session changes the rules. A session changes the
emails by a pull request on that file. You never edit Sellbird's own
prompts or skills for it.

Proof: in `~/sellbird`, with the venv active,

```bash
python -c "from sellbird.config import load_config, load_email_rules; print(len(load_email_rules(load_config())))"
```

prints the size of the rules Sellbird loaded: above 0 and under 20000.
A 0 means Sellbird did not read the key. And `sellbird status` prints no
`Postal address:` line that says `MISSING`.

### O5 — The first list, with nothing sent

Where: `~/sellbird`.

```bash
sellbird sending pause            # nothing leaves until O6
sellbird signals --confirm free   # every signal that costs nothing to collect
sellbird discover --estimate      # what the search would cost, then it exits
sellbird discover                 # the default source: OpenStreetMap, free
sellbird run                      # the loop: one action each 15 minutes; Ctrl-C stops it
sellbird export --out ~/sellbird/prospects.csv
```

`sellbird discover` stays on OpenStreetMap, the default, and
OpenStreetMap knows mapped trades only: dentists, lawyers, plumbers,
roofers, electricians, restaurants and a few more. For another market it
ends with `DISCOVERY COMPLETED NO QUERIES`. Skip it then: the loop finds
companies by itself. `sellbird discover --providers` lists every source
with its price. The three built on Google Maps and Google Business
Profile listings (DataForSEO Business Listings, DataForSEO Google Maps,
Scavio Google Maps) stay off: they are the bulk Maps data the compliance
file rules out.

`sellbird run` is the loop. Each cycle it finds companies, finds who
decides, verifies one address or drafts. It also searches the web for
companies: the result pages of DuckDuckGo, Bing and Google, with G2 and
Clutch among its queries. Sellbird has no setting that turns that search
off, so a list from the loop holds more than OpenStreetMap gave.

Let it work through a few cycles before the export. It rests in two
cases, and its log says which: between 22:00 and 07:00 by the clock of
O4, and while the plan's gauge sits at or above the figure of O4. While
sending is paused the drafts stay draft campaigns. They reach the Outbox
in O6.

Proof: `wc -l ~/sellbird/prospects.csv` counts more than the header line,
`sellbird sending status` says `PAUSED`, and `sellbird status` shows
`Draft campaigns:` at 1 or more and no `Writing:` line that says
`STOPPED`.

### O6 — Open sending

Where: `~/sellbird`, once the sending domain is 30 days old and the
warmup of O1 has run 14 days.

1. Run `sellbird warmup`. Its first line names the domain it tested:
   the sending domain of O1, never `{{DOMAIN}}`. Under the second row of
   `=` signs, one line gives the verdict. `READY` and `READY WITH
   CAVEATS` open the way, and a domain under 90 days old gets the
   second. `NOT CHECKED` means run it again. `NOT READY` counts what to
   fix.
2. Run `sellbird sending resume`. Leave `sellbird run` going in one
   terminal, run `sellbird dashboard` in a second and open the link it
   prints. After one cycle the drafts sit under Outbound, in Waiting
   for you.
3. Approve one email at a time, after you open the prospect's site. A
   draft's claim rests on an automated read of one page, and that read
   can be wrong. Check that the draft ends with your first name. An
   approved email leaves on a later cycle.

Keep `require_approval` on. `sellbird sending pause` stops everything at
once.

Proof: in `sellbird warmup`, the verdict line starts with `READY`, and
the `DKIM` line and the `Warmup` line both start with `[OK  ]`. The
`Warmup service` line may say `info`. The first email you approved sits
in the mailbox's Sent folder, with the postal address and the opt-out
line under it.
