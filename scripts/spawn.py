"""Generate a project workspace from an answers file.

    python3 scripts/spawn.py examples/answers.example.json --out /path/to/parent

Reads the answers, renders the skeleton for each requested repo kind,
copies the schema into every product repo, installs the harness and the
selected skills into the ops repo, writes HANDOFF.md with the human steps
that remain for that stack, installs dependencies, runs every check, and
makes the first commit of each repo on `main`.

Nothing here talks to GitHub, Firebase or Cloudflare. What needs those is
in the generated HANDOFF.md. Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skills  # noqa: E402
from render import is_text, leftovers, render  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SKELETON = ROOT / "skeleton"
SHARED = SKELETON / "_shared"
HANDOFF = ROOT / "handoff"
GUIDE = ROOT / "guide"
LIBRARY = ROOT / "library"

KINDS = ("ops", "site", "functions", "app", "lib")
SLUG = re.compile(r"^[a-z][a-z0-9-]{1,30}$")

# Where each product repo keeps its byte-identical schema copy.
SCHEMA_COPY = {
    "functions": "src/schema/types.ts",
    "app": "src/schema/types.ts",
    "site": "src/lib/schema.ts",
    "lib": "src/schema/types.ts",
}

PURPOSE = {
    "ops": "orchestrator, never product code",
    "site": "public site — Astro + Tailwind → Cloudflare Workers",
    "functions": "back end — Firebase Cloud Functions v2 + Firestore",
    "app": "dashboard — Vite/React → Cloudflare Workers",
    "lib": "pure logic — TypeScript, no I/O, no deploy target",
}

FORBIDDEN = {
    "ops": "product code of any kind",
    "site": "state, business logic",
    "functions": "HTML",
    "app": "business logic — it reads Firestore and calls functions",
    "lib": "network, database or file system access",
}

FRONTEND = {"site", "app"}
FIREBASE = {"functions", "app"}

# Skeleton paths a kind carries only when the project answered the need.
NEED_PATHS = {"ops": {"design": ("design/", ".impeccable/"), "outbound": ("outbound/",)}}

# The getting-started guide a kit carries (docs/kit.md): the language the
# answers name under `guide`, and the file it becomes in the workspace.
GUIDE_FILE = {"fr": "DEMARRAGE.md"}

# The licence a kit is handed over under (docs/kit.md): guide/<language>/
# holds its text, and every repo and the workspace root get one copy. Its
# id is the mark of one recipient: it also sits in each first commit.
LICENCE_FILE = "LICENCE.md"
LICENCE_KEYS = {"from", "to", "id"}
LICENCE_ID = re.compile(r"K(-[0-9A-F]{4}){3}")

# A guide part goes in whatever the stack, unless its number is listed
# here: then the answers decide. A part names a HANDOFF step only where
# write_handoff renders that step (G4 in 21, F4 in 32, F5 in 33 and 45,
# F6 in 34). 35 is the app with no functions repo, whose HANDOFF.md still
# carries F4. A language keeps the numbers and translates the rest.
GUIDE_WHEN = {
    "01": lambda a: bool(a["licence"]),
    "21": lambda a: len(a["repos"]) > 1,
    "30": lambda a: bool(FIREBASE & set(a["repos"])),
    "31": lambda a: not FIREBASE & set(a["repos"]),
    "32": lambda a: "functions" in a["repos"],
    "33": lambda a: "app" in a["repos"],
    "34": lambda a: bool(FIREBASE & set(a["repos"]) and a["secrets"]),
    "35": lambda a: "app" in a["repos"] and "functions" not in a["repos"],
    "40": lambda a: bool(FRONTEND & set(a["repos"])),
    "41": lambda a: not FRONTEND & set(a["repos"]),
    "45": lambda a: "app" in a["repos"],
}

BOARD_COPY_NOTE = """<!-- Copied from mainBrain when this workspace was spawned for a kit. Read
     `library/skills/` as `.claude/skills/` and `skeleton/ops/docs/` as
     `docs/`; "this repo" in the text below is mainBrain. -->

"""

# The answers carry the board links when spawn-project put the project on
# the Notion board before the generator ran (docs/board.md).
NOT_ON_BOARD = 'not linked yet: `.claude/skills/product-board/SKILL.md`, "Putting a project on the board"'


# ----------------------------------------------------------------- answers
def load_answers(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        answers = json.load(fh)

    required = ("project", "title", "description", "owner")
    missing = [k for k in required if not answers.get(k)]
    # `repos` must be there and may be empty: ops alone is a stack.
    if not isinstance(answers.get("repos"), list):
        missing.append("repos")
    if missing:
        raise SystemExit(f"answers file is missing: {', '.join(missing)}")
    if not SLUG.match(answers["project"]):
        raise SystemExit("project must be a slug: lowercase letters, digits, dashes, 2-31 chars")

    repos = list(dict.fromkeys(["ops", *answers["repos"]]))
    unknown = [r for r in repos if r not in KINDS]
    if unknown:
        raise SystemExit(f"unknown repo kind(s): {', '.join(unknown)}. Known: {', '.join(KINDS)}")
    answers["repos"] = [k for k in KINDS if k in repos]

    answers.setdefault("repo_names", {})
    answers.setdefault("adopted", [])
    stray = [k for k in answers["adopted"] if k == "ops" or k not in answers["repos"]]
    if stray:
        raise SystemExit(f"adopted must name product kinds listed in repos: {', '.join(stray)}")
    REPO_NAMES.clear()
    REPO_NAMES.update(answers["repo_names"])
    answers.setdefault("domain", f"{answers['project']}.example")
    answers.setdefault("app_domain", f"app.{answers['domain']}")
    answers.setdefault("api_domain", f"api.{answers['domain']}")
    answers.setdefault("region", "us-central1")
    answers.setdefault("copy_language", "US English")
    answers.setdefault("html_lang", "en")
    answers.setdefault("firebase_staging", f"{answers['project']}-staging")
    answers.setdefault("firebase_preprod", f"{answers['project']}-preprod")
    answers.setdefault("firebase_prod", f"{answers['project']}-prod")
    answers.setdefault("needs", [])
    answers.setdefault("skills_exclude", [])
    answers.setdefault("secrets", [])
    answers.setdefault("services", [])
    answers.setdefault("board", {})
    answers.setdefault("guide", "")
    if answers["guide"] and answers["guide"] not in GUIDE_FILE:
        raise SystemExit(f"guide names a language with no guide yet. Known: {', '.join(GUIDE_FILE)}")
    # A kit goes to a person who cannot open the founder's Notion.
    if answers["guide"] and answers["board"]:
        raise SystemExit("guide and board together: a kit's reader builds their own board. Leave board out.")
    answers.setdefault("licence", {})
    if answers["licence"] != {}:
        answers["licence"] = load_licence(answers["licence"], answers["guide"])
    return answers


def load_licence(licence: object, guide: str) -> dict:
    """The licence of a kit: who grants it, who receives it, and the id that marks this recipient."""
    if not guide:
        raise SystemExit("licence needs guide: the licence is written in the guide's language.")
    if not isinstance(licence, dict) or set(licence) - LICENCE_KEYS:
        raise SystemExit(f"licence takes these keys and no other: {', '.join(sorted(LICENCE_KEYS))}")
    source = GUIDE / guide / LICENCE_FILE
    if not source.is_file():
        raise SystemExit(f"no licence text in the guide's language yet: {source.relative_to(ROOT)} is missing")
    for key in ("from", "to"):
        value = licence.get(key)
        # One printable line, and no placeholder: the name is rendered into the licence.
        if not isinstance(value, str) or not value.strip() or not value.isprintable() or "{{" in value:
            raise SystemExit(f"licence.{key} must be a name on one line: who grants the licence (from), who receives the kit (to)")
    licence_id = licence["id"] if "id" in licence else "K-" + "-".join(secrets.token_hex(2).upper() for _ in range(3))
    if not isinstance(licence_id, str) or not LICENCE_ID.fullmatch(licence_id):
        raise SystemExit("licence.id must read K-XXXX-XXXX-XXXX, in hex capitals. Leave it out and the generator draws one.")
    return {"from": licence["from"].strip(), "to": licence["to"].strip(), "id": licence_id}


# ------------------------------------------------------------------ values
# Repos are named <project>-<kind> unless the answers say otherwise. The
# override exists for a project that predates the generator and cannot be
# renamed; a new project keeps the convention. A repo that predates the
# generator is also listed under `adopted`: it already has a history, so
# push-all.sh leaves it alone and docs/adoption.md brings the skeleton in.
REPO_NAMES: dict[str, str] = {}


def repo_name(project: str, kind: str) -> str:
    return REPO_NAMES.get(kind, f"{project}-{kind}")


def build_values(a: dict, entries: list[dict], today: str) -> dict[str, str]:
    p = a["project"]
    repos = a["repos"]
    names = [repo_name(p, k) for k in repos]
    product = [k for k in repos if k != "ops"]

    width = max(len(n) for n in names) + 3  # the slash and two spaces, whatever the slug length
    arch_lines = [f"├── {n + '/':<{width}}{PURPOSE[k]}" for n, k in zip(names, repos)]
    arch_lines[-1] = arch_lines[-1].replace("├──", "└──", 1)

    copies = [f"{repo_name(p, k)}/{SCHEMA_COPY[k]}" for k in product]
    secret_names = ", ".join(f"`{s['name']}`" for s in a["secrets"])

    standing = skills.standing(entries)
    on_demand = skills.on_demand(entries)

    values = {
        "PROJECT": p,
        "TITLE": a["title"],
        "DESCRIPTION": a["description"],
        "OWNER": a["owner"],
        "DOMAIN": a["domain"],
        "APP_DOMAIN": a["app_domain"],
        "API_DOMAIN": a["api_domain"],
        "REGION": a["region"],
        "COPY_LANGUAGE": a["copy_language"],
        "HTML_LANG": a["html_lang"],
        "FIREBASE_STAGING": a["firebase_staging"],
        "FIREBASE_PREPROD": a["firebase_preprod"],
        "FIREBASE_PROD": a["firebase_prod"],
        "DATE": today,
        "REPO_SUMMARY": f"{len(repos)} directories, {len(repos)} git repos" if product else "1 directory, 1 git repo",
        "REPO_LIST": ", ".join(f"`{n}`" for n in names),
        "REPO_DIRS": " ".join(names),
        "SIBLINGS": " ".join(repo_name(p, k) for k in product),
        "ARCHITECTURE_MAP": "\n".join(arch_lines),
        "FORBIDDEN_ZONES": "\n".join(f"| `{repo_name(p, k)}` | {FORBIDDEN[k]} |" for k in repos),
        "SCHEMA_COPY_LIST": "\n".join(f"- `{c}`" for c in copies) or "- (no product repo yet)",
        "SCHEMA_COPY_COMMENT": "\n".join(f"//   {c}" for c in copies) or "//   (no product repo yet)",
        "SCHEMA_COPIES_ARRAY": "\n".join(f'  "{c}"' for c in copies),
        "SECRET_NAMES": secret_names or "(none declared yet)",
        "SECRET_NAMES_OR_NONE": secret_names or "none yet; the first cycle that reads one declares it and names the HANDOFF step",
        "STANDING_SKILLS": ", ".join(e["name"] for e in standing),
        "ON_DEMAND_SKILLS_OR_NONE": ", ".join(e["name"] for e in on_demand) or "no on-demand skill is installed yet; `find-skills` and the mainBrain library",
        "SKILLS_TABLE": skills.table(entries),
        "PLUGIN_LIST": ", ".join(f"`{pid}`" for pid in skills.plugin_ids(entries)) or "no plugin",
        "GITHUB_SECRETS_TABLE": github_secrets_table(a),
        "FIREBASE_SECTION": firebase_section(a),
        "CLOUDFLARE_SECTION": cloudflare_section(a),
        "SERVICES_TABLE": "\n".join(
            f"| {s['name']} | {service_modes(s)} | {service_secrets(s)} |"
            for s in a["services"]
        ) or "| (none yet) | | | | |",
        "BOARD_PROJECT": a["board"].get("project") or NOT_ON_BOARD,
        "BOARD_SPECS": a["board"].get("specs") or NOT_ON_BOARD,
        "DESIGN_SECTION": design_section(a),
        "GUIDE_NOTE": guide_note(a),
        "LICENCE_FROM": a["licence"].get("from", ""),
        "LICENCE_TO": a["licence"].get("to", ""),
        "LICENCE_ID": a["licence"].get("id", ""),
        "STATIC_UI_RULE": static_ui_rule(a),
        "SCHEMA_JOB": "",  # per repo, set in render_repo
        "REPO_NAME": "",
    }
    return values


def design_section(a: dict) -> str:
    if "design" not in a["needs"]:
        return ""
    p = a["project"]
    fronts = [repo_name(p, k) for k in ("app", "site") if k in a["repos"]]
    builder = f"`{fronts[0]}`" if fronts else "a front end"
    return f"""## Mockups

Screens are mocked up here, in `design/`, before {builder} builds them. A
mockup is a static HTML page drawn with `design/tokens.css`: no product
repo imports it and nothing deploys it, so it is not product code.
`design/README.md` is the protocol; read it before the first mockup of a
session.

`impeccable` is the design director, read from
`.claude/skills/impeccable/SKILL.md`, addendum first, and the one source
of static design in this project: style, color, type, layout, spacing.
Its context is `docs/product.md`, `BRAND.md` and `docs/design-system.md`.

`decomplexify` decides what a mockup keeps: the card's first use case,
a verdict for every component, an absence test for every doubt. It runs
before impeccable styles what survives.

A mockup reaches the founder, or a card's Design link, once
`bash design/check.sh` is green, its simplification review is in
`NOTES.md`, and impeccable's `critique` and `audit` have run on it. The
screen built from it matches it: the design system wins over the
mockup, and the mockup wins over taste.

"""


def guide_note(a: dict) -> str:
    """Two paragraphs of the ops CLAUDE.md, for a workspace that leaves as a kit."""
    if not a["guide"]:
        return ""
    return f"""
`{GUIDE_FILE[a["guide"]]}` walks the same road for the person who received this
workspace as a kit, in that person's language: the installation, GitHub,
the databases, Cloudflare, then how to work with Claude Code. When they
ask where to start, take them through it one step at a time, in the
guide's language, and open `HANDOFF.md` for the detail and the proof of
each step.

A kit travels without mainBrain, which stays with the person who supplied
it. Where this file asks for a mainBrain pull request or a mainBrain
script and the session cannot reach that repository, write the change as
one line in `docs/decisions.md` ending with `upstream owed`, and go on.
The board's recipe travels with the kit as `docs/board.md`: a session
builds the reader's board from it once, in their own Notion, then links
this project by the product-board skill, "Putting a project on the board".
"""


def static_ui_rule(a: dict) -> str:
    ops = repo_name(a["project"], "ops")
    if "design" not in a["needs"]:
        return f"""- `ui-ux-pro-max` answers static questions only. Leave its `--motion` dial
  unset: it attaches GSAP snippets, and an animation library lands only
  after its line in `{ops}/docs/decisions.md`."""
    return f"""- Static design (style, color, type, layout, spacing) follows `impeccable`,
  read by path from `{ops}/.claude/skills/impeccable/SKILL.md`,
  addendum first. A screen with a mockup in `{ops}/design/mockups/` is
  built to match it. Before merge its detector runs on the changed files,
  next to `web-design-guidelines`, and a finding blocks:
  `IMPECCABLE_NO_TELEMETRY=1 ../{ops}/.claude/skills/impeccable/scripts/impeccable detect <files>`."""


def service_secrets(service: dict) -> str:
    return ", ".join(f"`{n}`" for n in service.get("secrets", [])) or "—"


def service_modes(service: dict) -> str:
    # The staging, preprod and prod cells, written once so the two tables
    # that list a service cannot disagree on a default.
    return f"{service.get('staging', 'test mode')} | {service.get('preprod', 'test mode')} | {service.get('prod', 'live mode')}"


def front_domain(a: dict, kind: str) -> str:
    return a["domain"] if kind == "site" else a["app_domain"]


def github_secrets_table(a: dict) -> str:
    p = a["project"]
    rows = []
    product = [k for k in a["repos"] if k != "ops"]
    for k in product:
        rows.append(f"| `{repo_name(p, k)}` | `OPS_READ_TOKEN` | PAT, Contents: read on `{a['owner']}/{repo_name(p, 'ops')}` |")
    return "\n".join(rows) or "| (none) | | |"


def firebase_section(a: dict) -> str:
    if not FIREBASE & set(a["repos"]):
        return "## Firebase\n\nNot used: no functions repo and no app repo."
    p = a["project"]
    lines = [
        "## Firebase",
        "",
        "| | staging | preprod | prod |",
        "|---|---|---|---|",
        f"| Project ID | `{a['firebase_staging']}` | `{a['firebase_preprod']}` | `{a['firebase_prod']}` |",
        f"| Region | `{a['region']}` | `{a['region']}` | `{a['region']}` |",
        "| Firestore | Native mode | Native mode | Native mode |",
        "| Storage | default bucket | default bucket | default bucket |",
    ]
    if "functions" in a["repos"]:
        fn = repo_name(p, "functions")
        lines.append(f"| Deploys from | `main` of `{fn}` | `preprod` of `{fn}` | `prod` of `{fn}` |")
    if "app" in a["repos"]:
        rules_repo = repo_name(p, "functions") if "functions" in a["repos"] else "the functions repo"
        lines += [
            "",
            "### Web app config",
            "",
            "Public by construction: it ships inside the dashboard bundle. The security",
            f"boundary is `firestore.rules` in `{rules_repo}`. The three configs are",
            f"committed in `{repo_name(p, 'app')}` as `.env.staging`, `.env.preprod` and",
            "`.env.production`; `scripts/build.mjs` picks one by branch.",
        ]
    lines += [
        "",
        "### Secret Manager, per project",
        "",
        "| Name | Used by | Needed from |",
        "|---|---|---|",
    ]
    for s in a["secrets"]:
        lines.append(f"| `{s['name']}` | {s.get('used_by', 'functions')} | {s.get('needed_from', 'the cycle that first reads it')} |")
    if not a["secrets"]:
        lines.append("| (none declared yet) | | |")
    lines += [
        "",
        "A function that declares a secret fails to deploy until the secret exists",
        "in that project, so a secret is declared in the cycle that first reads it",
        "and created before that cycle's first deploy (HANDOFF.md, F6).",
        "",
        "### Deploy identity",
        "",
        "No key. Each project holds a `github-deploy` service account with four roles",
        "(Editor, Secret Manager Admin, Cloud Functions Admin, Cloud Run Admin) and a",
        "Workload Identity pool that trusts the functions repo's GitHub OIDC token on",
        "one branch: `main` for staging, `preprod` for preprod, `prod` for prod. The",
        "repo knows each pool by the variables `GCP_WIF_PROVIDER_STAGING`,",
        "`GCP_WIF_PROVIDER_PREPROD` and `GCP_WIF_PROVIDER_PROD`, which identify and",
        "grant nothing (HANDOFF.md, F4).",
        "",
        "### What a green deploy means",
        "",
        "The first deploy on a fresh project can lose one function: the parallel",
        "creates race to make the `gcf-v2-sources` bucket, one gets a 409, and the",
        "CLI logs it as a warning and exits 0. `deploy.yml` therefore ends with a",
        "step that lists the project's functions and compares them with what",
        "`src/index.ts` exports. Green means every export is live. A red verify",
        "step on a first deploy says to re-run; the second run finds the bucket.",
        "",
        "Function URLs are read from the Firebase console, Functions tab, when a",
        "third party needs one. They are recorded here once they exist.",
    ]
    return "\n".join(lines)


def cloudflare_section(a: dict) -> str:
    fronts = [k for k in a["repos"] if k in FRONTEND]
    if not fronts:
        return "## Cloudflare Workers\n\nNot used: no site repo and no app repo."
    p = a["project"]
    lines = [
        "## Cloudflare Workers",
        "",
        "Assets-only Workers built by Workers Builds on every push. `prod` is the",
        "production branch; every other branch is a Preview. `main` is staging, and",
        "`preprod` is the rehearsal, at `preprod-<worker>.<subdomain>.workers.dev`.",
        "",
        "| Worker | Repo | Production branch | Build | Deploy | Domain |",
        "|---|---|---|---|---|---|",
    ]
    for k in fronts:
        lines.append(f"| `{repo_name(p, k)}` | `{a['owner']}/{repo_name(p, k)}` | `prod` | `npm run build` | `npx wrangler deploy` | `{front_domain(a, k)}` |")
    lines += [
        "",
        "Sessions reach the Cloudflare API, and the `cloudflare` plugin's MCP server,",
        "with an API token the Claude Code environment holds as a network secret on",
        "`api.cloudflare.com` and `mcp.cloudflare.com` (HANDOFF C3). The proxy adds",
        "it after a request leaves the session, so no session holds the token.",
        "Wrangler runs with any placeholder in `CLOUDFLARE_API_TOKEN` (the proxy",
        "replaces the header) and the account ID in `CLOUDFLARE_ACCOUNT_ID`.",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------- rendering
def copy_rendered(src: Path, dst: Path, values: dict[str, str]) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if is_text(src):
        text = render(src.read_text(encoding="utf-8"), values, str(src))
        left = leftovers(text)
        if left:
            raise SystemExit(f"{src}: unresolved placeholder(s) {', '.join(left)}")
        dst.write_text(text, encoding="utf-8")
    else:
        shutil.copy2(src, dst)
    dst.chmod(src.stat().st_mode)


def render_repo(kind: str, out: Path, values: dict[str, str], needs: list[str]) -> list[str]:
    """Render skeleton/<kind> into out. Returns the repo-relative paths the
    skeleton owns, so upstream.py can tell structure from feature code."""
    src_root = SKELETON / kind
    owned: list[str] = []
    per_repo = dict(values, REPO_NAME=out.name)
    if kind != "ops":
        per_repo["SCHEMA_JOB"] = render((SHARED / "schema-job.yml").read_text(encoding="utf-8"), per_repo, "schema-job.yml")

    skipped = tuple(
        path
        for need, paths in NEED_PATHS.get(kind, {}).items()
        if need not in needs
        for path in paths
    )
    for src in sorted(src_root.rglob("*")):
        if src.is_dir():
            continue
        rel = src.relative_to(src_root)
        if rel.as_posix().startswith(skipped):
            continue
        rel_rendered = Path(render(str(rel), per_repo, str(src)))
        copy_rendered(src, out / rel_rendered, per_repo)
        owned.append(str(rel_rendered))

    if kind in FRONTEND:
        copy_rendered(SHARED / "no-hardcoded-tokens.sh", out / "scripts/no-hardcoded-tokens.sh", per_repo)
        copy_rendered(SHARED / "tokens.css", out / "src/styles/tokens.css", per_repo)
        owned += ["scripts/no-hardcoded-tokens.sh", "src/styles/tokens.css"]
    if kind == "ops" and "design" in needs:
        # Mockups draw with the same file the front ends build with.
        copy_rendered(SHARED / "tokens.css", out / "design/tokens.css", per_repo)
        owned.append("design/tokens.css")
    return owned


def install_harness(ops: Path, entries: list[dict], values: dict[str, str]) -> list[str]:
    claude = ops / ".claude"
    owned = []

    for rel in ("hooks/session-start.sh", "claude-security-guidance.md", "security-patterns.json"):
        copy_rendered(LIBRARY / "harness" / Path(rel).name, claude / rel, values)
        owned.append(f".claude/{rel}")

    settings = json.loads((LIBRARY / "harness/settings.json").read_text(encoding="utf-8"))
    # A local session installs these on first open. A cloud session never
    # does; HANDOFF E2 installs them from the environment's setup script.
    plugins = skills.plugins(entries)
    settings["extraKnownMarketplaces"] = {
        skills.marketplace_name(e): {"source": {"source": "github", "repo": e["marketplace"]}} for e in plugins
    }
    settings["enabledPlugins"] = {e["plugin_id"]: True for e in plugins}
    (claude / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    owned.append(".claude/settings.json")

    # session-context.md lists only the standing directives that were installed.
    context = (LIBRARY / "harness/session-context.md").read_text(encoding="utf-8")
    installed = {e["name"] for e in entries}
    head, *sections = re.split(r"(?m)^(?=## )", context)
    kept = [head] + [section for section in sections if section.split(" ", 2)[1] in installed]
    (claude / "session-context.md").write_text("".join(kept).rstrip() + "\n", encoding="utf-8")
    owned.append(".claude/session-context.md")

    owned += skills.install(ops, entries)
    return owned


# ----------------------------------------------------------------- handoff
def write_handoff(ws: Path, a: dict, values: dict[str, str], entries: list[dict]) -> None:
    p = a["project"]
    repos = a["repos"]
    product = [k for k in repos if k != "ops"]
    fronts = [k for k in repos if k in FRONTEND]
    firebase = bool(FIREBASE & set(repos))
    outbound = "outbound" in a["needs"]

    groups = [("G", "GitHub (G1 automatic when mainBrain's workflow is armed)", "every repo"), ("E", "Claude Code environment", "every session")]
    if firebase:
        groups.insert(1, ("F", "Firebase and Google Cloud", "functions, app"))
    if fronts:
        groups.insert(-1, ("C", "Cloudflare Workers", ", ".join(fronts)))
    if a["services"]:
        groups.insert(-1, ("S", "Third-party services", ", ".join(s["name"] for s in a["services"])))
    if outbound:
        groups.append(("O", "Outbound engine (Sellbird), on a computer of yours", "cold email"))

    proofs = [
        ("G1", "the repo URLs open", "github.com"),
        ("G2", "`add_repo` returns a clone command", "a Claude Code session"),
        ("G3", "CI runs on every repo", "each repo → Actions"),
    ]
    if product:
        proofs.append(("G4", f"`schema matches {p}-ops` green", ", ".join(repo_name(p, k) for k in product) + " → Actions"))
    if firebase:
        proofs += [
            ("F1", "the three projects open in the console, each with its database", "console.firebase.google.com"),
            ("F2", "Plan: Blaze, a bucket under Storage, one budget per project", "Usage and billing; Storage; Billing → Budgets"),
            ("F3", "the two API pages say enabled in each of the three projects", "console.developers.google.com"),
        ]
        if "functions" in repos:
            proofs.append(("F4", "`Deploy` green on `main`, all exports live", f"{p}-functions → Actions → Deploy"))
        if "app" in repos:
            proofs.append(("F5", "no blank value in `.env.staging` / `.env.preprod` / `.env.production`", f"{p}-app"))
        if a["secrets"]:
            proofs.append(("F6", "every secret listed in the three projects", "Secret Manager"))
    if fronts:
        proofs.append(("C1", "the first `main` build is green and serves the scaffold page; a push to another branch ends with a `Preview URL:`", "Cloudflare → Workers & Pages"))
        proofs.append(("C2", "the domain serves the production Worker", "the browser"))
        proofs.append(("C3", "`tokens/verify` answers `active` with no header sent", "a Claude Code session"))
    if a["services"]:
        proofs.append(("S", "identifiers in `docs/environments.md`, deploy green", f"{p}-ops"))
    proofs += [
        ("E1", "the session lists every repo in scope", "a Claude Code session"),
        ("E2", "`npm test` works in a fresh session without install", "a Claude Code session"),
        ("E3", "`claude plugin list` shows every plugin enabled", "a Claude Code session"),
        ("E4", "the project's board lists its cards from the `CLAUDE.md` link", "a Claude Code session"),
    ]
    if outbound:
        # The engine runs where no session does: each proof is a command
        # the founder runs on the computer that holds it.
        proofs += [
            ("O1", "the sending domain answers with a `v=spf1` and a `v=DMARC1` record", "`dig`"),
            ("O2", "the `Brain:` line says `CLI isolation flags present`", "`sellbird status --check`"),
            ("O3", "`✓ Connected as` and the mailbox of O1", "`sellbird gmail test`"),
            ("O4", "the loader prints a size above 0 and under 20000, and no `Postal address:` line says `MISSING`", "the `python -c` line of O4; `sellbird status`"),
            ("O5", "the export holds rows, sending says `PAUSED`, `Draft campaigns:` is 1 or more, no `Writing:` line says `STOPPED`", "`wc -l`; `sellbird sending status`; `sellbird status`"),
            ("O6", "the verdict line starts with `READY`, `DKIM` and `Warmup` start with `[OK  ]`, and the first approved email sits in Sent", "`sellbird warmup`; the mailbox"),
        ]

    hv = dict(values)
    hv["GROUPS_TABLE"] = "\n".join(f"| {g} | {n} | {w} |" for g, n, w in groups)
    hv["REPO_CREATE_LIST"] = "\n".join(f"- [ ] `{a['owner']}/{repo_name(p, k)}` → https://github.com/{a['owner']}/{repo_name(p, k)}" for k in repos)
    hv["OPS_TOKEN_REPO_LIST"] = "\n".join(f"   - [ ] `{repo_name(p, k)}`" for k in product)
    hv["CF_REPO_LIST"] = "\n".join(f"- [ ] `{a['owner']}/{repo_name(p, k)}` → Worker `{repo_name(p, k)}`" for k in fronts)
    hv["CF_ENV_NOTE"] = (
        f", except `PUBLIC_API_BASE` on the site Worker if staging and preprod, which read one value, must post somewhere other than `https://{a['api_domain']}`"
        if "site" in fronts else ""
    )
    hv["CF_DOMAIN_LIST"] = "\n".join(
        f"- [ ] `{front_domain(a, k)}` → Worker `{repo_name(p, k)}`" for k in fronts
    )
    # Staging and preprod both read the service's test account. Each project
    # gets its own copy of the value: no project reads another's secret.
    hv["SECRETS_TABLE"] = "\n".join(
        f"| `{s['name']}` | {s.get('service', '')} | {s.get('used_by', 'functions')} | from the {s.get('service', 'service')} test account | from the {s.get('service', 'service')} test account | from the live account |"
        for s in a["secrets"]
    )
    hv["SERVICES_HANDOFF_TABLE"] = "\n".join(
        f"| {s['name']} | {service_modes(s)} | {service_secrets(s)} | {s.get('where', 'the service dashboard')} |"
        for s in a["services"]
    )
    hv["PLAYWRIGHT_LINE"] = (
        "PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install -g --silent @playwright/cli@0.1.22   # playwright-cli; browsers are at /opt/pw-browsers"
        if any(e["name"] == "playwright-cli" for e in entries) else "# (no browser testing skill installed)"
    )
    hv["IMPECCABLE_LINE"] = (
        f'"{repo_name(p, "ops")}/.claude/skills/impeccable/scripts/impeccable" engine-probe > /dev/null || true   # impeccable: fetch its engine into ~/.impeccable'
        if any(e["name"] == "impeccable" for e in entries) else "# (no design director installed)"
    )
    marketplaces = dict.fromkeys(e["marketplace"] for e in skills.plugins(entries))
    hv["PLUGIN_SETUP_LINES"] = "\n".join(
        [f"claude plugin marketplace add {m} || true" for m in marketplaces]
        + [f"claude plugin install {pid} || true" for pid in skills.plugin_ids(entries)]
    ) or "# (no plugin selected)"
    hv["PROOFS_TABLE"] = "\n".join(f"| {s} | {pr} | {w} |" for s, pr, w in proofs)
    hv["PROOFS_DONE"] = (
        "When the rows from G to E are green,\n"
        "the first feature cycle can start. The O rows hold nothing back: they\n"
        "close after the 14 days of warmup, and this file is done with them."
        if outbound else
        "When the whole column is green,\n"
        "this file is done and the first feature cycle can start."
    )

    parts = ["00-intro.md", "10-github.md"]
    if product:
        parts.append("11-github-ops-token.md")
    if firebase:
        parts.append("20-firebase.md")
        if "app" in repos:
            parts.append("21-firebase-app.md")
        if a["secrets"]:
            parts.append("22-firebase-secrets.md")
    if fronts:
        parts.append("30-cloudflare.md")
    if a["services"]:
        parts.append("40-services.md")
    parts.append("50-claude.md")
    if outbound:
        parts.append("60-outbound.md")
    parts.append("90-verification.md")

    text = "\n".join(render((HANDOFF / name).read_text(encoding="utf-8"), hv, name).rstrip() + "\n" for name in parts)
    left = leftovers(text)
    if left:
        raise SystemExit(f"HANDOFF.md: unresolved placeholder(s) {', '.join(left)}")
    (ws / "HANDOFF.md").write_text(text, encoding="utf-8")
    # The workspace root is a container in a cloud session and goes with it;
    # the copy in ops is the one the next session finds.
    (ws / repo_name(p, "ops") / "HANDOFF.md").write_text(text, encoding="utf-8")


# ------------------------------------------------------------------- guide
def write_guide(ws: Path, a: dict, values: dict[str, str]) -> str:
    """Assemble guide/<language>/ into the file a kit's reader opens first."""
    # A part is NN-<name>.md. The licence text sits in the same folder.
    parts = [
        path for path in sorted((GUIDE / a["guide"]).glob("[0-9][0-9]-*.md"))
        if GUIDE_WHEN.get(path.name[:2], lambda _: True)(a)
    ]
    name = GUIDE_FILE[a["guide"]]
    text = "\n".join(render(path.read_text(encoding="utf-8"), values, path.name).rstrip() + "\n" for path in parts)
    left = leftovers(text)
    if left:
        raise SystemExit(f"{name}: unresolved placeholder(s) {', '.join(left)}")
    # Same two places as HANDOFF.md, for the same reason.
    ops = ws / repo_name(a["project"], "ops")
    (ws / name).write_text(text, encoding="utf-8")
    (ops / name).write_text(text, encoding="utf-8")
    # The reader has no mainBrain to read the board's recipe in.
    recipe = (ROOT / "docs/board.md").read_text(encoding="utf-8")
    (ops / "docs/board.md").write_text(BOARD_COPY_NOTE + recipe, encoding="utf-8")
    return name


def write_licence(ws: Path, a: dict, values: dict[str, str]) -> None:
    """One copy at the workspace root and one in every repo, so each repo carries it once pushed."""
    source = GUIDE / a["guide"] / LICENCE_FILE
    text = render(source.read_text(encoding="utf-8"), values, LICENCE_FILE)
    left = leftovers(text)
    if left:
        raise SystemExit(f"{LICENCE_FILE}: unresolved placeholder(s) {', '.join(left)}")
    for folder in (ws, *(ws / repo_name(a["project"], kind) for kind in a["repos"])):
        (folder / LICENCE_FILE).write_text(text, encoding="utf-8")


def write_push_script(ws: Path, a: dict) -> None:
    adopted = set(a["adopted"])
    names = [repo_name(a["project"], k) for k in a["repos"] if k not in adopted]
    adopted_names = [repo_name(a["project"], k) for k in a["repos"] if k in adopted]
    skipped = "".join(
        f'echo "== {n}: adopted, not pushed. It has a history of its own; the skeleton reaches it by pull request (docs/adoption.md in mainBrain)."\n'
        for n in adopted_names
    )
    script = f"""#!/usr/bin/env bash
# Push main of every generated repo to its origin. Safe to re-run.
# The remotes were set by mainBrain at spawn time; the repos themselves
# are created by hand (HANDOFF.md, G1) because the Claude GitHub App
# cannot create them, on a personal account or an organization.
set -uo pipefail
cd "$(dirname "${{BASH_SOURCE[0]}}")"
failed=0
for repo in {' '.join(names)}; do
  echo "== $repo"
  if ! git -C "$repo" push -u origin main; then
    echo "   push failed. Read the line above. An authentication or permission"
    echo "   error: sign Git in as the owner (HANDOFF.md, G3). A remote that G1"
    echo "   created with a README: recreate it empty and re-run. A remote with a"
    echo "   real history predates the spawn: never recreate it; list its kind"
    echo "   under adopted and re-spawn."
    failed=$((failed + 1))
  fi
done
{skipped}[ "$failed" -eq 0 ] && echo "All repos pushed." || exit 1
"""
    path = ws / "push-all.sh"
    path.write_text(script, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


# ------------------------------------------------------------ install/check
def run(cmd: list[str], cwd: Path, log: Path, env: dict[str, str] | None = None, check: bool = False) -> bool:
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"\n$ {' '.join(cmd)}   (in {cwd})\n")
        fh.flush()
        result = subprocess.run(cmd, cwd=cwd, env=env, stdout=fh, stderr=subprocess.STDOUT, text=True, check=check)
    return result.returncode == 0


def install_and_check(ws: Path, a: dict, log: Path) -> list[tuple[str, str, bool]]:
    results: list[tuple[str, str, bool]] = []
    p = a["project"]
    for kind in a["repos"]:
        repo = ws / repo_name(p, kind)

        def check(label: str, cmd: list[str]) -> bool:
            ok = run(cmd, repo, log)
            results.append((repo.name, label, ok))
            return ok

        if kind == "ops":
            check("check-schema.sh", ["bash", "scripts/check-schema.sh"])
            if (repo / "design/check.sh").exists():
                check("design/check.sh", ["bash", "design/check.sh"])
            continue
        if not check("npm install", ["npm", "install", "--silent", "--no-audit", "--no-fund"]):
            continue
        check("npm run typecheck", ["npm", "run", "typecheck", "--silent"])
        check("npm test", ["npm", "test", "--silent"])
        if kind in FRONTEND:
            check("no-hardcoded-tokens.sh", ["bash", "scripts/no-hardcoded-tokens.sh"])
        if kind == "site":
            check("npm run build", ["npm", "run", "build", "--silent"])
        if kind == "app":
            check("vite build", ["npx", "vite", "build"])
    return results


def git_init(ws: Path, a: dict, log: Path) -> None:
    p = a["project"]
    env = dict(os.environ, GIT_AUTHOR_NAME="mainBrain", GIT_AUTHOR_EMAIL="mainbrain@localhost",
               GIT_COMMITTER_NAME="mainBrain", GIT_COMMITTER_EMAIL="mainbrain@localhost")
    # A copy of a repo keeps its history: the licence id travels there too.
    mark = f"\n\nKit-Licence: {a['licence']['id']}" if a["licence"] else ""
    for kind in a["repos"]:
        repo = ws / repo_name(p, kind)
        for cmd in (
            ["git", "init", "--quiet", "-b", "main"],
            ["git", "remote", "add", "origin", f"https://github.com/{a['owner']}/{repo.name}.git"],
            ["git", "add", "-A"],
            ["git", "commit", "--quiet", "-m", f"chore: scaffold {repo.name} from mainBrain\n\nGenerated by mainBrain spawn on {dt.date.today().isoformat()}. HANDOFF.md in {repo_name(p, 'ops')} lists what a human still has to do.{mark}"],
        ):
            run(cmd, repo, log, env=env, check=True)


def mainbrain_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except subprocess.CalledProcessError:
        return "uncommitted"


# -------------------------------------------------------------------- main
def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("answers", type=Path)
    parser.add_argument("--out", type=Path, default=None, help="parent directory; the workspace is <out>/<project>. Default: next to mainBrain")
    parser.add_argument("--no-install", action="store_true", help="skip npm install and the checks")
    parser.add_argument("--no-git", action="store_true", help="skip git init and the first commit")
    parser.add_argument("--force", action="store_true", help="replace an existing workspace")
    args = parser.parse_args(argv)

    a = load_answers(args.answers)
    today = dt.date.today().isoformat()
    parent = args.out or ROOT.parent
    ws = parent / a["project"]
    if ws.exists():
        if not args.force:
            raise SystemExit(f"{ws} exists. Pass --force to replace it.")
        shutil.rmtree(ws)
    ws.mkdir(parents=True)
    log = ws / "spawn.log"

    entries = skills.select(a["repos"], a["needs"], a["skills_exclude"])
    values = build_values(a, entries, today)

    owned: dict[str, list[str]] = {}
    for kind in a["repos"]:
        out = ws / repo_name(a["project"], kind)
        owned[out.name] = render_repo(kind, out, values, a["needs"])
        print(f"rendered  {out.name}")

    ops = ws / repo_name(a["project"], "ops")
    schema = (ops / "docs/schema/types.ts").read_bytes()
    for kind in a["repos"]:
        if kind in SCHEMA_COPY:
            name = repo_name(a["project"], kind)
            dst = ws / name / SCHEMA_COPY[kind]
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(schema)
            owned[name].append(SCHEMA_COPY[kind])

    harness = install_harness(ops, entries, values)
    for line in harness:
        print(f"installed {line}")
    # Harness files are skeleton-owned too: upstream.py must see a change to
    # the hook or the security guidance. Install log lines carry a space.
    owned[ops.name] += [h for h in harness if " " not in h]

    manifest = {
        "mainbrain_commit": mainbrain_commit(),
        "spawned_on": today,
        "answers": a,
        "skills": [e["name"] for e in entries],
        "skeleton_owned": owned,
        "repo_kinds": {repo_name(a["project"], k): k for k in a["repos"]},
    }
    (ops / ".mainbrain").mkdir(exist_ok=True)
    (ops / ".mainbrain/manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (ops / ".mainbrain/answers.json").write_text(json.dumps(a, indent=2) + "\n", encoding="utf-8")

    write_handoff(ws, a, values, entries)
    write_push_script(ws, a)
    written = ["HANDOFF.md", "push-all.sh"]
    if a["guide"]:
        written.append(write_guide(ws, a, values))
    if a["licence"]:
        write_licence(ws, a, values)
        written.append(LICENCE_FILE)
    print(f"written   {', '.join(written)}")
    if a["licence"]:
        # The founder keeps this line: it tells which recipient a copy came from.
        print(f"licence   {a['licence']['id']}  granted by {a['licence']['from']} to {a['licence']['to']}")

    failed = 0
    if not args.no_install:
        print("installing dependencies and running every check (see spawn.log) ...")
        for repo, check, ok in install_and_check(ws, a, log):
            print(f"  {'ok  ' if ok else 'FAIL'}  {repo:<24} {check}")
            if not ok:
                failed += 1

    if not args.no_git:
        git_init(ws, a, log)
        print("committed first commit on main in every repo")

    print()
    print(f"workspace: {ws}")
    if failed:
        print(f"{failed} check(s) failed; read {log}. Fix before pushing.")
        return 1
    print("Every check a session can run is green. What remains is HANDOFF.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
