"""Pack a spawned workspace into the kit a founder hands to one person,
and keep the lock that goes with it.

    python3 scripts/kit.py pack <workspace dir> [--out DIR] (--no-lock | --service URL) [--d1 MODE]
    python3 scripts/kit.py code <kit id> [--d1 MODE]
    python3 scripts/kit.py status [--d1 MODE]

pack writes <project>-kit.zip next to the workspace. A locked kit holds
the workspace as an AES-256-CBC payload, plus installer.sh, which asks the
activation service (kit/worker/) for the key. The service gives the key
once without a code, then once per code. `code` issues one code for one
kit and prints it once. `status` lists the kits with their counts. With
--no-lock the zip holds the workspace in clear and no installer.

The key lives in the D1 database of the service and nowhere else. This
script prints it nowhere and writes it to no file.

The kit carries every file of the workspace, each .git included, except
node_modules, the dist and .astro at a repo root, and spawn.log. pack
leaves out what each repo's git ignores, so a kit holds what a clone
would. It refuses a workspace that holds a file with a secret's name
(.env, *.pem, a service account key), a git config with a credential in a
URL, or a link that points outside the workspace.

The lock stops a second installation from the zip. A person who holds an
installed folder can copy it: its files are plain text.

D1 transport, from --d1 or KIT_D1:

    api           the Cloudflare API. Needs CLOUDFLARE_ACCOUNT_ID and
                  KIT_D1_DATABASE_ID. Sends CLOUDFLARE_API_TOKEN as the
                  bearer, or a placeholder a session proxy replaces.
                  KIT_CF_API overrides the base URL for tests.
    local:<dir>   `npx wrangler d1 execute DB --local` in <dir>, the worker
                  directory. Tries the service before any deploy.

Standard library only. openssl does the encryption.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fnmatch
import gzip
import hashlib
import http.client
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Iterator

ROOT = Path(__file__).resolve().parent.parent
INSTALLER = ROOT / "kit" / "installer"

# No 0 O 1 I: a person reads the code on a screen and types it.
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 20

# Every value that reaches SQL matches its pattern first. The local
# transport inlines values into the statement, so the pattern is the guard.
PATTERNS = {
    "kit": re.compile(r"[0-9a-f]{32}"),
    "key": re.compile(r"[0-9a-f]{64}"),
    "hash": re.compile(r"[0-9a-f]{64}"),
    "label": re.compile(r"[a-z][a-z0-9-]{1,30}"),
    "ms": re.compile(r"[0-9]{1,15}"),
}

# installer.sh reads the URL with sed and hands it to curl, so the pattern
# keeps it to plain characters. Plain http is for loopback: the key
# travels over this connection. No path: the Worker answers /activate at
# its root and nowhere else.
LOOPBACK = r"http://(127\.0\.0\.1|localhost)(:[0-9]{1,5})?"
SERVICE = re.compile(rf"https://[A-Za-z0-9.-]+(:[0-9]{{1,5}})?|{LOOPBACK}")
# The bearer token and the key travel to this address.
CF_API = re.compile(rf"(https://[A-Za-z0-9.-]+|{LOOPBACK})(/[A-Za-z0-9._~/-]*)?")

# In a repo, git says what it ignores and pack leaves that out: a clone
# holds none of it. These names cover a directory git does not track.
SKIP_ANYWHERE = {"node_modules"}
SKIP_AT_REPO_ROOT = {"dist", ".astro"}  # deeper, a vendored bundle may own a dist/
SKIP_AT_WORKSPACE_ROOT = {"spawn.log"}

# Names of files that hold a secret. A kit goes to another person, so
# pack refuses a workspace where one of them would travel. .env.staging
# and its two siblings are public config and stay out of this list.
SECRET_NAMES = (
    ".env", ".env.local", ".env.*.local", ".dev.vars", ".netrc", ".git-credentials",
    "*.pem", "*.key", "*.p12", "id_rsa*", "id_ed25519*",
    "service-account*.json", "gha-creds-*.json", "*-firebase-adminsdk-*.json",
)
NPM_TOKEN = re.compile(r"(?im)^[^#;\n]*_(authToken|auth|password)\s*=")
# A user name or a token before the host of any http URL in .git/config
# (url, pushurl, insteadOf, proxy), or the authorization header a CI
# checkout leaves there.
GIT_CREDENTIAL = re.compile(r'''(?im)https?://[^/\s"@]+@|^\s*extraheader\s*=''')
# Git reads a config in each of these files, in a submodule and a worktree too.
GIT_CONFIG_NAMES = {"config", "config.worktree"}
# What git itself writes under refs/ and logs/: one object id, a symbolic
# ref, or the lines of a reflog. A file there that reads otherwise was put
# there by hand.
GIT_REF_DIRS = ((".git", "refs"), (".git", "logs"))
GIT_OID = r"(?:[0-9a-f]{64}|[0-9a-f]{40})"
GIT_REF = re.compile(rf"{GIT_OID}\n?|ref: refs/\S+\n?|(?:{GIT_OID} {GIT_OID} [^\n]*\n)*")

SQL_ADD_KIT = "INSERT INTO kits (id, key, label, created_at) VALUES (?1, ?2, ?3, CAST(?4 AS INTEGER))"
# One guarded statement: it adds the row when the kit exists and no row
# otherwise, and RETURNING says which case happened. The local transport
# reports no change count.
SQL_ADD_CODE = (
    "INSERT INTO codes (code_hash, kit, created_at) "
    "SELECT ?1, id, CAST(?3 AS INTEGER) FROM kits WHERE id = ?2 RETURNING kit"
)
# The counts come from the two guarded columns, kits.free_used_at and
# codes.used_at. The service answers 200 when its write to installs
# fails, so that table can run behind. The key column stays out.
SQL_STATUS = (
    "SELECT k.id, k.label, k.created_at, k.free_used_at, "
    "(SELECT COUNT(*) FROM codes c WHERE c.kit = k.id AND c.used_at IS NOT NULL) AS code_installs, "
    "(SELECT COUNT(*) FROM codes c WHERE c.kit = k.id AND c.used_at IS NULL) AS unused_codes "
    "FROM kits k ORDER BY k.created_at, k.id"
)


def die(message: str) -> None:
    raise SystemExit(f"kit: {message}")


# ---------------------------------------------------------------------- D1
class D1Error(Exception):
    pass


def checked(kind: str, value: object) -> str:
    text = str(value)
    if not PATTERNS[kind].fullmatch(text):
        # The value stays out of the message: it may be the key.
        die(f"refusing a {kind} value that does not match {PATTERNS[kind].pattern}")
    return text


def scrub(text: str, params: list[tuple[str, object]]) -> str:
    """An error from D1 may echo the statement. The key stays off the terminal."""
    for kind, value in params:
        if kind == "key":
            text = text.replace(str(value), "<key>")
    return text


def sql_literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


class ApiD1:
    """The Cloudflare API. Parameters travel beside the statement."""

    def __init__(self) -> None:
        ids = {}
        for name in ("CLOUDFLARE_ACCOUNT_ID", "KIT_D1_DATABASE_ID"):
            ids[name] = os.environ.get(name, "")
            if not ids[name]:
                die(f"{name} is not set. --d1 api needs it; --d1 local:<worker dir> needs no account.")
            if not re.fullmatch(r"[A-Za-z0-9-]{1,64}", ids[name]):
                die(f"{name} holds a character no Cloudflare id has")
        self.base = os.environ.get("KIT_CF_API", "https://api.cloudflare.com/client/v4").rstrip("/")
        if not CF_API.fullmatch(self.base):
            die("KIT_CF_API takes an https URL (http is for 127.0.0.1 and localhost)")
        self.url = f"{self.base}/accounts/{ids['CLOUDFLARE_ACCOUNT_ID']}/d1/database/{ids['KIT_D1_DATABASE_ID']}/query"
        # In a Claude Code session the proxy replaces the header, so a placeholder is enough there.
        self.token = os.environ.get("CLOUDFLARE_API_TOKEN") or "placeholder"

    def query(self, sql: str, params: list[tuple[str, object]]) -> list[dict]:
        body = json.dumps({"sql": sql, "params": [checked(kind, value) for kind, value in params]}).encode()
        request = urllib.request.Request(self.url, data=body, method="POST", headers={
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "User-Agent": "kit.py",
        })
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                answer = json.load(response)
        except urllib.error.HTTPError as error:
            raise D1Error(scrub(f"HTTP {error.code} from the D1 API: {api_errors(error.read())}", params))
        except (urllib.error.URLError, http.client.HTTPException, OSError) as error:
            raise D1Error(f"no whole answer from {self.base}: {getattr(error, 'reason', None) or type(error).__name__}")
        except ValueError:
            raise D1Error("the D1 API answered something other than JSON")
        if not isinstance(answer, dict) or not answer.get("success"):
            raise D1Error(scrub(api_errors(json.dumps(answer).encode()), params))
        try:
            return (answer.get("result") or [{}])[0].get("results") or []
        except (KeyError, IndexError, TypeError, AttributeError):
            raise D1Error("the D1 API answered in a shape this script does not know")


def api_errors(raw: bytes) -> str:
    try:
        errors = json.loads(raw).get("errors") or []
        text = "; ".join(str(item.get("message", item)) for item in errors)
    except (ValueError, AttributeError):
        text = ""
    return text or "no detail given"


class LocalD1:
    """The local database of `wrangler dev`, for a try before any deploy."""

    def __init__(self, directory: Path) -> None:
        if not any((directory / name).is_file() for name in ("wrangler.jsonc", "wrangler.json", "wrangler.toml")):
            die(f"{directory} holds no wrangler config. --d1 local:<dir> takes the worker directory.")
        self.directory = directory
        self.npx = shutil.which("npx") or ""
        if not self.npx:
            die("npx is missing. --d1 local runs wrangler through it: install Node.js.")

    def query(self, sql: str, params: list[tuple[str, object]]) -> list[dict]:
        values = [checked(kind, value) for kind, value in params]
        inlined = re.sub(r"\?(\d+)", lambda found: sql_literal(values[int(found.group(1)) - 1]), sql)
        result = subprocess.run(
            [self.npx, "wrangler", "d1", "execute", "DB", "--local", "--json", "--command", inlined],
            cwd=self.directory, stdin=subprocess.DEVNULL, capture_output=True, text=True,
            env=dict(os.environ, WRANGLER_SEND_METRICS="false"),
        )
        try:
            answer = json.loads(result.stdout)
        except ValueError:
            tail = (result.stderr or result.stdout).strip().splitlines()[-3:]
            raise D1Error(scrub("wrangler gave no JSON: " + " | ".join(tail), params))
        if isinstance(answer, dict) and "error" in answer:
            error = answer["error"]
            if isinstance(error, dict):
                error = error.get("text", error)
            raise D1Error(scrub(str(error), params))
        if result.returncode != 0 or not isinstance(answer, list) or not answer:
            raise D1Error(f"wrangler d1 execute exited {result.returncode}")
        return answer[0].get("results") or []


def open_d1(mode: str):
    if mode == "api":
        return ApiD1()
    if mode.startswith("local:") and len(mode) > len("local:"):
        return LocalD1(Path(mode[len("local:"):]).resolve())
    die(f"--d1 takes api or local:<worker dir>, got {mode!r}")


# --------------------------------------------------------------- workspace
def find_workspace(path: Path) -> tuple[Path, str]:
    """The workspace and its project slug, read from the ops repo's manifest."""
    refusal = f"{path} is not a spawned workspace: expected one <project>-ops directory in it holding .mainbrain/manifest.json"
    if not path.is_dir():
        die(refusal)
    workspace = path.resolve()
    manifests = sorted(workspace.glob("*/.mainbrain/manifest.json"))
    if len(manifests) != 1:
        die(refusal)
    try:
        project = json.loads(manifests[0].read_text(encoding="utf-8"))["answers"]["project"]
    except (OSError, ValueError, KeyError, TypeError):
        die(f"{manifests[0]} does not parse, or holds no answers.project")
    if not isinstance(project, str) or not PATTERNS["label"].fullmatch(project):
        die(f"{manifests[0]}: answers.project is not a project slug")
    return workspace, project


def skipped(rel: PurePosixPath) -> bool:
    name, depth = rel.name, len(rel.parts)
    return (
        name in SKIP_ANYWHERE
        or (depth == 2 and name in SKIP_AT_REPO_ROOT)
        or (depth == 1 and name in SKIP_AT_WORKSPACE_ROOT)
    )


def git_repos(workspace: Path) -> list[Path]:
    return [repo for repo in sorted(workspace.iterdir()) if (repo / ".git").is_dir()]


def git_names(repo: Path, what: str, *listing: str) -> list[str]:
    """The paths one git command lists for a repo, split on the NUL of -z."""
    try:
        done = subprocess.run(["git", "-C", str(repo), *listing, "-z"], capture_output=True)
    except FileNotFoundError:
        die("git is missing. pack asks it what each repo ignores and what its commits hold.")
    if done.returncode != 0:
        die(f"git could not list {what} in {repo.name}: {done.stderr.decode(errors='replace').strip()}")
    return [name for name in done.stdout.decode("utf-8", "surrogateescape").split("\0") if name]


def git_ignored(repo: Path) -> set[PurePosixPath]:
    """What git ignores in one repo, as paths from the workspace. An ignored directory comes as one path."""
    names = git_names(repo, "what it ignores", "ls-files", "--others", "--ignored", "--exclude-standard", "--directory")
    return {PurePosixPath(repo.name, name.rstrip("/")) for name in names}


def git_committed(repo: Path) -> set[PurePosixPath]:
    """Every path a commit of one repo touched, as paths from the workspace.

    The commits a branch, a tag, the stash or a reflog still reaches all
    travel in .git, so a file deleted since is still in the kit.
    """
    # -m: without it git lists nothing for a merge, and a merge can add a file.
    names = git_names(repo, "what its commits hold", "log", "--all", "--reflog", "-m", "--name-only", "--pretty=format:")
    return {PurePosixPath(repo.name, name) for name in names}


def walk(workspace: Path) -> list[tuple[PurePosixPath, Path, os.stat_result]]:
    """Every directory, file and link the kit carries, sorted, parents first."""
    found: list[tuple[PurePosixPath, Path, os.stat_result]] = []
    ignored: set[PurePosixPath] = set()
    for repo in git_repos(workspace):
        ignored |= git_ignored(repo)

    def visit(directory: Path, rel: PurePosixPath, in_git: bool) -> None:
        for name in sorted(os.listdir(directory)):
            child, path = rel / name, directory / name
            # Inside a repo's .git a branch may carry the name dist: git owns every name there.
            if not in_git and (skipped(child) or child in ignored):
                continue
            info = os.lstat(path)
            if stat.S_ISDIR(info.st_mode):
                found.append((child, path, info))
                visit(path, child, in_git or (name == ".git" and len(child.parts) == 2))
            elif stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):
                found.append((child, path, info))
            # A socket or a pipe is no project file: the kit leaves it out.

    visit(workspace, PurePosixPath(), False)
    return found


def refuse_secrets(workspace: Path, entries: list[tuple[PurePosixPath, Path, os.stat_result]]) -> None:
    def text(path: Path) -> str:
        return path.read_text(encoding="utf-8", errors="replace")

    def secret_name(name: str) -> bool:
        return any(fnmatch.fnmatch(name, pattern) for pattern in SECRET_NAMES)

    hits = []
    for rel, path, info in entries:
        if stat.S_ISLNK(info.st_mode):
            # The installer would recreate the link on another machine.
            target = os.readlink(path)
            lands = os.path.normpath(os.path.join(str(rel.parent), target))
            if os.path.isabs(target) or lands == ".." or lands.startswith("../"):
                hits.append(f"{rel} (a link to {target}, outside the workspace)")
        elif not stat.S_ISREG(info.st_mode):
            continue
        elif ".git" in rel.parts[:-1] and rel.name in GIT_CONFIG_NAMES:
            if GIT_CREDENTIAL.search(text(path)):
                hits.append(f"{rel} (a URL or a header with a credential: git remote set-url, or git config --unset)")
        elif ".git" in rel.parts[:-1] and "logs" in rel.parts[:-1] and GIT_CREDENTIAL.search(text(path)):
            # A reflog keeps the URL a pull named, its token included.
            hits.append(f"{rel} (a URL with a credential in a reflog: git reflog expire --expire=now --all)")
        elif rel.parts[1:3] in GIT_REF_DIRS and GIT_REF.fullmatch(text(path)):
            continue  # a branch may carry any name
        elif secret_name(rel.name):
            hits.append(str(rel))
        elif rel.name == ".npmrc" and NPM_TOKEN.search(text(path)):
            hits.append(f"{rel} (a registry token)")
    carried = {rel for rel, _, _ in entries}
    for repo in git_repos(workspace):
        for rel in sorted(git_committed(repo) - carried):
            if secret_name(rel.name):
                hits.append(f"{rel} (gone from the folder, still in a commit of {repo.name}: pack a fresh spawn of the project)")
    if hits:
        die("these files cannot travel, since a kit goes to another person. Clear them, then pack again:\n  " + "\n  ".join(hits))


def exec_mode(info: os.stat_result) -> int:
    """Git keeps one permission bit. The kit keeps the same one, whatever the packer's umask."""
    return 0o755 if info.st_mode & stat.S_IXUSR else 0o644


def write_tar(project: str, entries: list[tuple[PurePosixPath, Path, os.stat_result]], dest: Path) -> None:
    """A gzip tar whose single top directory is <project>/.

    Owner fields stay empty so the archive names no account of the
    packer's machine. The gzip header carries no time, so one tree gives
    one sha256. GNU headers carry a file name as raw bytes: the bsdtar of
    macOS, run in a C locale, refuses a pax name with an accent in it.
    """
    def header(name: str, mtime: float) -> tarfile.TarInfo:
        item = tarfile.TarInfo(name)
        item.mtime = int(mtime)
        item.uid = item.gid = 0
        item.uname = item.gname = ""
        return item

    with open(dest, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as packed:
        with tarfile.open(fileobj=packed, mode="w", format=tarfile.GNU_FORMAT) as tar:
            top = header(project, max((info.st_mtime for _, _, info in entries), default=0))
            top.type, top.mode = tarfile.DIRTYPE, 0o755
            tar.addfile(top)
            for rel, path, info in entries:
                item = header(f"{project}/{rel}", info.st_mtime)
                if stat.S_ISDIR(info.st_mode):
                    item.type, item.mode = tarfile.DIRTYPE, 0o755
                    tar.addfile(item)
                elif stat.S_ISLNK(info.st_mode):
                    item.type, item.mode, item.linkname = tarfile.SYMTYPE, 0o777, os.readlink(path)
                    tar.addfile(item)
                else:
                    item.size, item.mode = info.st_size, exec_mode(info)
                    with open(path, "rb") as source:
                        tar.addfile(item, source)


# --------------------------------------------------------------------- zip
def zip_entry(name: str, mode: int, mtime: float, kind: int = stat.S_IFREG) -> zipfile.ZipInfo:
    moment = time.localtime(mtime)[:6]
    entry = zipfile.ZipInfo(name, moment if moment[0] >= 1980 else (1980, 1, 1, 0, 0, 0))
    entry.create_system = 3  # Unix: unzip ignores the permission bits of any other system
    entry.external_attr = (kind | mode) << 16
    if kind == stat.S_IFDIR:
        entry.external_attr |= 0x10  # the DOS directory flag, for Windows tools
    entry.compress_type = zipfile.ZIP_DEFLATED
    return entry


def zip_directory(archive: zipfile.ZipFile, name: str, mtime: float) -> None:
    archive.writestr(zip_entry(name + "/", 0o755, mtime, stat.S_IFDIR), b"")


def zip_file(archive: zipfile.ZipFile, name: str, source: Path, mode: int, compress: int = zipfile.ZIP_DEFLATED) -> None:
    info = source.stat()
    entry = zip_entry(name, mode, info.st_mtime)
    entry.compress_type = compress
    # zipfile wants to know before it writes that a member passes 2 GiB.
    with archive.open(entry, "w", force_zip64=info.st_size >= 1 << 31) as target, open(source, "rb") as data:
        shutil.copyfileobj(data, target)


@contextlib.contextmanager
def new_zip(dest: Path) -> Iterator[zipfile.ZipFile]:
    """Write beside the destination, then rename: a failed pack leaves no half zip."""
    partial = dest.with_name(dest.name + ".part")
    try:
        with zipfile.ZipFile(partial, "w") as archive:
            yield archive
        os.replace(partial, dest)
    finally:
        if partial.exists():
            partial.unlink()


def kit_file(name: str) -> Path:
    path = INSTALLER / name
    if not path.is_file():
        die(f"{path} is missing: the kit takes its files from kit/installer/")
    return path


# ------------------------------------------------------------------ crypto
def sha256_stream(source: BinaryIO) -> str:
    digest = hashlib.sha256()
    for chunk in iter(lambda: source.read(1 << 20), b""):
        digest.update(chunk)
    return digest.hexdigest()


def sha256_file(path: Path) -> str:
    with open(path, "rb") as source:
        return sha256_stream(source)


def encrypt(openssl: str, key: str, iv: str, clear: Path, payload: Path, expected: str) -> None:
    """Raw key and IV, no password derivation: OpenSSL 3 and the LibreSSL
    of macOS then read the same bytes. openssl takes a raw key as an
    argument and offers no other way."""
    cipher = ["enc", "-aes-256-cbc", "-K", key, "-iv", iv]
    done = subprocess.run([openssl, *cipher, "-in", str(clear), "-out", str(payload)], capture_output=True, text=True)
    if done.returncode != 0:
        die("openssl could not encrypt the workspace: " + done.stderr.strip().replace(key, "<key>"))
    # Decrypt once before the service learns the kit: a payload nobody
    # can open would spend the free installation of its reader.
    back = subprocess.Popen([openssl, *cipher, "-d", "-in", str(payload)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    opened = sha256_stream(back.stdout)
    if back.wait() != 0 or opened != expected:
        die("openssl does not decrypt its own payload back to the same bytes, so pack makes no kit")


# ---------------------------------------------------------------- commands
def cmd_pack(args: argparse.Namespace) -> int:
    workspace, project = find_workspace(args.workspace)
    top = f"{project}-kit"
    out = (args.out or workspace.parent).resolve()
    if out == workspace or workspace in out.parents:
        die("--out is inside the workspace: the next pack would carry this zip")
    dest = out / f"{top}.zip"
    if dest.exists():
        die(f"{dest} exists. Move it or pass another --out: each pack makes a new kit.")

    entries = walk(workspace)
    refuse_secrets(workspace, entries)
    if not (workspace / "DEMARRAGE.md").is_file():
        print(f"note: {workspace.name}/DEMARRAGE.md is missing, and LISEZ-MOI.md sends the reader to it", file=sys.stderr)

    if args.no_lock:
        guide = kit_file("LISEZ-MOI.sans-verrou.md")
        newest = max((info.st_mtime for _, _, info in entries), default=time.time())
        try:
            out.mkdir(parents=True, exist_ok=True)
            with new_zip(dest) as archive:
                zip_directory(archive, top, newest)
                zip_file(archive, f"{top}/LISEZ-MOI.md", guide, 0o644)
                zip_directory(archive, f"{top}/{project}", newest)
                for rel, path, info in entries:
                    name = f"{top}/{project}/{rel}"
                    if stat.S_ISDIR(info.st_mode):
                        zip_directory(archive, name, info.st_mtime)
                    elif stat.S_ISLNK(info.st_mode):
                        archive.writestr(zip_entry(name, 0o777, info.st_mtime, stat.S_IFLNK), os.readlink(path))
                    else:
                        zip_file(archive, name, path, exec_mode(info))
        except OSError as error:
            die(f"the zip failed ({error}). Nothing was written: pack again.")
        print(f"zip  {dest}")
        print("no lock: every person who holds this zip can install it")
        return 0

    service = args.service.rstrip("/")
    if not SERVICE.fullmatch(service):
        die("--service takes an https URL with no path, such as https://kit.acme.example (http is for 127.0.0.1 and localhost)")
    # A kit registered in one database and sent to the Worker of another installs nowhere.
    if args.d1.startswith("local:") != service.startswith("http://"):
        die("--d1 local:<dir> goes with a --service on 127.0.0.1 or localhost, and --d1 api with an https --service. KIT_D1 sets --d1.")
    guide, installer = kit_file("LISEZ-MOI.md"), kit_file("installer.sh")
    openssl = shutil.which("openssl")
    if not openssl:
        die("openssl is missing. Install it, then pack again.")
    database = open_d1(args.d1)

    kit_id, key, iv = secrets.token_hex(16), secrets.token_hex(32), secrets.token_hex(16)
    with tempfile.TemporaryDirectory(prefix="kit-") as scratch:
        clear_tar, payload = Path(scratch) / "workspace.tar.gz", Path(scratch) / "payload.enc"
        write_tar(project, entries, clear_tar)
        digest = sha256_file(clear_tar)
        encrypt(openssl, key, iv, clear_tar, payload, digest)
        clear_tar.unlink()
        sealed = sha256_file(payload)

        # The service learns the kit before the zip exists: a zip it does
        # not know would install nowhere.
        row = [("kit", kit_id), ("key", key), ("label", project), ("ms", int(time.time() * 1000))]
        try:
            database.query(SQL_ADD_KIT, row)
        except D1Error as error:
            die(f"the service did not register the kit, so pack writes no zip: {error}")

        # One key per line: installer.sh reads this file with sed. It
        # checks payload_sha256 before it asks the service, so a damaged
        # payload.enc costs its reader no installation.
        described = json.dumps(
            {
                "kit": kit_id,
                "project": project,
                "service": service,
                "iv": iv,
                "sha256": digest,
                "payload_sha256": sealed,
                "format": 1,
            },
            indent=2,
        ) + "\n"

        try:
            out.mkdir(parents=True, exist_ok=True)
            with new_zip(dest) as archive:
                zip_directory(archive, top, time.time())
                zip_file(archive, f"{top}/LISEZ-MOI.md", guide, 0o644)
                zip_file(archive, f"{top}/installer.sh", installer, 0o755)
                archive.writestr(zip_entry(f"{top}/kit.json", 0o644, time.time()), described)
                # Encrypted bytes do not compress.
                zip_file(archive, f"{top}/payload.enc", payload, 0o644, zipfile.ZIP_STORED)
        except OSError as error:
            die(f"the service holds kit {kit_id} and the zip failed ({error}). Pack again: no zip carries that kit, so it stays unused.")

    print(f"zip  {dest}")
    print(f"kit  {kit_id}")
    print(f"The first installation needs no code. For one more: python3 scripts/kit.py code {kit_id}")
    return 0


def cmd_code(args: argparse.Namespace) -> int:
    if not PATTERNS["kit"].fullmatch(args.kit):
        die("a kit id is 32 lowercase hex characters; `status` lists them")
    code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
    # The service hashes what the installer sends: no dash, upper case.
    code_hash = hashlib.sha256(code.encode()).hexdigest()
    try:
        rows = open_d1(args.d1).query(SQL_ADD_CODE, [("hash", code_hash), ("kit", args.kit), ("ms", int(time.time() * 1000))])
    except D1Error as error:
        die(f"the service did not store the code: {error}")
    if not rows:
        die(f"the service knows no kit {args.kit}; `status` lists the kits")
    # stdout carries the code alone, so a script can capture it.
    print("-".join(code[i:i + 5] for i in range(0, CODE_LENGTH, 5)))
    print(f"One installation of kit {args.kit}. The service keeps its hash: this line is the one copy of the code.", file=sys.stderr)
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    try:
        rows = open_d1(args.d1).query(SQL_STATUS, [])
    except D1Error as error:
        die(f"the service did not answer: {error}")

    def moment(ms: object) -> str:
        return dt.datetime.fromtimestamp(int(ms) / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    for row in rows:
        first = f"first install {moment(row['free_used_at'])}" if row.get("free_used_at") else "not installed"
        print(f"{row['id']}  {row['label']}  created {moment(row['created_at'])}  {first}  "
              f"code installs {row['code_installs']}  unused codes {row['unused_codes']}")
    if not rows:
        print("no kit registered")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    d1 = {"default": os.environ.get("KIT_D1", "api"), "metavar": "MODE", "help": "api, or local:<worker dir>. Default: KIT_D1, then api"}

    pack = commands.add_parser("pack", help="zip a spawned workspace into <project>-kit.zip")
    pack.add_argument("workspace", type=Path, help="the directory spawn.sh wrote: <out>/<project>")
    pack.add_argument("--out", type=Path, default=None, help="where the zip goes. Default: next to the workspace")
    lock = pack.add_mutually_exclusive_group(required=True)
    lock.add_argument("--service", metavar="URL", help="the activation service the installer asks, e.g. https://kit.acme.example")
    lock.add_argument("--no-lock", action="store_true", help="the workspace in clear, no installer, no service")
    pack.add_argument("--d1", **d1)
    pack.set_defaults(run=cmd_pack)

    code = commands.add_parser("code", help="issue one code for one more installation of a kit")
    code.add_argument("kit", help="the kit id that pack printed")
    code.add_argument("--d1", **d1)
    code.set_defaults(run=cmd_code)

    status = commands.add_parser("status", help="one line per kit: installs and codes")
    status.add_argument("--d1", **d1)
    status.set_defaults(run=cmd_status)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
