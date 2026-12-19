#!/usr/bin/env bash
# The kit holds together: the guide for every shape of stack, the licence
# and its mark, what pack carries and refuses, the activation logic, and
# the lock end to end against the local Worker.
#
#   bash scripts/check-kit.sh            all five
#   bash scripts/check-kit.sh --guide    the guide alone (no node, no network)
#   bash scripts/check-kit.sh --licence  the licence in every repo and its id in every first commit
#   bash scripts/check-kit.sh --pack     what a zip carries and what pack refuses
#   bash scripts/check-kit.sh --worker   the activation logic (node 22.13 or later)
#   bash scripts/check-kit.sh --e2e      pack, install, lock, code (fetches wrangler through npx)
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
want="${1:---all}"
fails=0
fail() { echo "FAIL: $*"; fails=$((fails + 1)); }

check_guide() {
  echo "== guide =="
  local tmp; tmp="$(mktemp -d)"
  # Every shape that changes a chapter or a HANDOFF step the guide may
  # name: the repos, then whether the back end declares a secret.
  local shapes=(
    'full|["site","functions","app","lib"]|[]'
    'ops|[]|[]'
    'site|["site"]|[]'
    'functions|["functions"]|[]'
    'app|["app"]|[]'
    'lib|["lib"]|[]'
    'secret|["functions"]|[{"name":"EXAMPLE_SECRET","service":"Example","used_by":"functions"}]'
  )
  local shape name repos secrets ws guide handoff steps step before
  for shape in "${shapes[@]}"; do
    before="$fails"
    IFS='|' read -r name repos secrets <<< "$shape"
    jq -n --argjson repos "$repos" --argjson secrets "$secrets" \
      '{project: "acme", title: "Acme", description: "An example.", owner: "example-owner", repos: $repos, secrets: $secrets, guide: "fr"}' > "$tmp/$name.json"
    if ! python3 scripts/spawn.py "$tmp/$name.json" --out "$tmp/$name" --no-install --no-git > "$tmp/$name.log" 2>&1; then
      fail "$name: the spawn stopped: $(tail -1 "$tmp/$name.log")"; continue
    fi
    ws="$tmp/$name/acme"; guide="$ws/DEMARRAGE.md"; handoff="$ws/HANDOFF.md"
    [ -s "$guide" ] || { fail "$name: no DEMARRAGE.md at the workspace root"; continue; }
    cmp -s "$guide" "$ws/acme-ops/DEMARRAGE.md" || fail "$name: the ops repo holds another DEMARRAGE.md"
    grep -q 'DEMARRAGE.md' "$ws/acme-ops/CLAUDE.md" || fail "$name: the ops CLAUDE.md does not name the guide"
    [ -s "$ws/acme-ops/docs/board.md" ] || fail "$name: the board recipe did not travel"
    if grep -nE '\{\{[A-Z0-9_]+\}\}' "$guide"; then fail "$name: a placeholder is left in the guide"; fi
    # A step the guide names is a step this stack's HANDOFF.md holds.
    steps="$(grep -oE '\b[GFCE][1-9]\b' "$guide" | sort -u | tr '\n' ' ')"
    for step in $steps; do
      grep -qE "^### $step " "$handoff" || fail "$name: the guide names $step, which this stack's HANDOFF.md lacks"
    done
    # The two chapters that depend on the stack, told by the groups HANDOFF.md holds.
    if grep -q '^## F ' "$handoff"; then
      grep -qE '\bF[1-9]\b' "$guide" || fail "$name: a database and no database step"
    else
      grep -qE '\bF[1-9]\b' "$guide" && fail "$name: a database step with no database"
    fi
    if grep -q '^## C ' "$handoff"; then
      grep -qE '\bC[1-9]\b' "$guide" || fail "$name: a front end and no Cloudflare step"
    else
      grep -qE '\bC[1-9]\b' "$guide" && fail "$name: a Cloudflare step with no front end"
    fi
    [ "$fails" -eq "$before" ] && echo "  ok  $name: $(grep -c '' "$guide") lines, steps $steps"
  done
  # Without the answer, nothing of the kit reaches the workspace.
  jq 'del(.guide)' "$tmp/full.json" > "$tmp/none.json"
  python3 scripts/spawn.py "$tmp/none.json" --out "$tmp/none" --no-install --no-git > /dev/null 2>&1 || fail "the spawn without a guide stopped"
  if find "$tmp/none" -name 'DEMARRAGE.md' -o -name 'board.md' | grep -q .; then fail "a workspace with no guide answer holds kit files"; fi
  grep -q 'DEMARRAGE\|kit' "$tmp/none/acme/acme-ops/CLAUDE.md" && fail "the ops CLAUDE.md names the kit with no guide answer"
  # An unknown language stops the spawn before anything is written.
  jq '.guide = "xx"' "$tmp/full.json" > "$tmp/xx.json"
  python3 scripts/spawn.py "$tmp/xx.json" --out "$tmp/xx" --no-install --no-git > /dev/null 2>&1 && fail "a guide language with no guide was accepted"
  [ -e "$tmp/xx/acme" ] && fail "an unknown guide language left a workspace"
  # A kit carries no link to the founder's board.
  jq '.board = {project: "https://www.notion.so/acme-0", specs: "collection://0"}' "$tmp/full.json" > "$tmp/board.json"
  python3 scripts/spawn.py "$tmp/board.json" --out "$tmp/board" --no-install --no-git > /dev/null 2>&1 && fail "a guide with board links was accepted"
  [ -e "$tmp/board/acme" ] && fail "a guide with board links left a workspace"
  rm -rf "$tmp"
}

# A licence in the answers reaches every repo inside its first commit,
# with one id that marks the recipient. Without the answer, nothing.
check_licence() {
  echo "== licence =="
  local tmp ws repo name id msg before="$fails"
  tmp="$(mktemp -d)"
  jq -n '{project: "acme", title: "Acme", description: "An example.", owner: "example-owner", repos: ["site", "lib"],
    guide: "fr", licence: {from: "Example Studio", to: "Example Reader"}}' > "$tmp/with.json"
  spawned() { python3 scripts/spawn.py "$tmp/$1.json" --out "$tmp/$1" --no-install > "$tmp/$1.log" 2>&1; }
  refused() {  # refused <answers name> <jq filter that spoils the answers> <what it is>
    jq "$2" "$tmp/with.json" > "$tmp/$1.json"
    spawned "$1" && fail "$3 was accepted"
    [ -e "$tmp/$1/acme" ] && fail "$3 left a workspace"
  }
  if spawned with; then
    ws="$tmp/with/acme"
    id="$(jq -r '.answers.licence.id' "$ws/acme-ops/.mainbrain/manifest.json")"
    [[ "$id" =~ ^K(-[0-9A-F]{4}){3}$ ]] || fail "the manifest holds no licence id: $id"
    grep -q "^licence   $id  granted by Example Studio to Example Reader$" "$tmp/with.log" || fail "the spawn does not print the line the founder keeps"
    [ -s "$ws/LICENCE.md" ] || fail "no LICENCE.md at the workspace root"
    if grep -nE '\{\{[A-Z0-9_]+\}\}' "$ws/LICENCE.md"; then fail "a placeholder is left in the licence"; fi
    for name in "$id" "Example Studio" "Example Reader"; do
      grep -q -- "$name" "$ws/LICENCE.md" || fail "the licence does not name $name"
    done
    grep -q -- "$id" "$ws/DEMARRAGE.md" && grep -q 'LICENCE.md' "$ws/DEMARRAGE.md" || fail "the guide does not name the licence and its id"
    for repo in acme-ops acme-site acme-lib; do
      cmp -s "$ws/LICENCE.md" "$ws/$repo/LICENCE.md" || fail "$repo holds another LICENCE.md, or none"
      git -C "$ws/$repo" ls-files --error-unmatch LICENCE.md > /dev/null 2>&1 || fail "$repo: the first commit does not carry LICENCE.md"
      [ -z "$(git -C "$ws/$repo" status --porcelain)" ] || fail "$repo: the working tree differs from the first commit"
      msg="$(git -C "$ws/$repo" log -1 --format=%B)"
      grep -q "^Kit-Licence: $id$" <<< "$msg" || fail "$repo: the first commit's message does not carry the id"
    done
    [ "$fails" -eq "$before" ] && echo "  ok  one licence, one id, in the root, 3 repos and 3 first commits"
  else
    fail "the spawn with a licence stopped: $(tail -1 "$tmp/with.log")"
  fi

  # An id the answers give is the id the workspace carries.
  jq '.licence.id = "K-0000-AAAA-0001"' "$tmp/with.json" > "$tmp/given.json"
  if spawned given; then
    grep -q 'K-0000-AAAA-0001' "$tmp/given/acme/acme-lib/LICENCE.md" || fail "an id given in the answers was not kept"
  else
    fail "the spawn with a given licence id stopped"
  fi

  # Without the answer, nothing of the licence reaches the workspace.
  jq 'del(.licence)' "$tmp/with.json" > "$tmp/none.json"
  if spawned none; then
    find "$tmp/none" -name 'LICENCE.md' | grep -q . && fail "a workspace with no licence answer holds a LICENCE.md"
    grep -q 'LICENCE' "$tmp/none/acme/DEMARRAGE.md" && fail "the guide names a licence with no licence answer"
    git -C "$tmp/none/acme/acme-ops" log -1 --format=%B | grep -q 'Kit-Licence' && fail "a first commit carries a licence id with no licence answer"
  else
    fail "the spawn without a licence stopped"
  fi

  refused noguide 'del(.guide)' "a licence with no guide"
  refused noto 'del(.licence.to)' "a licence with no recipient"
  refused nofrom '.licence.from = "  "' "a licence granted by nobody"
  refused stray '.licence.note = "x"' "a licence with a stray key"
  refused badid '.licence.id = "42"' "a licence id in another shape"
  refused emptyid '.licence.id = ""' "an empty licence id"
  refused null '.licence = null' "a licence that is no object"
  refused list '.licence = []' "a licence that is a list"
  refused twolines '.licence.to = "Example\rReader"' "a name on two lines"
  refused placeholder '.licence.to = "{{TITLE}}"' "a name that holds a placeholder"
  rm -rf "$tmp"
}

# pack carries what a clone of each repo would hold, and refuses what
# must not reach another person.
check_pack() {
  echo "== pack =="
  local tmp ws ops n=0
  tmp="$(mktemp -d)"
  if ! bash scripts/spawn.sh examples/answers.ops-only.json --out "$tmp" --no-install > "$tmp/spawn.log" 2>&1; then
    fail "the ops-only example did not spawn: $(tail -1 "$tmp/spawn.log")"; rm -rf "$tmp"; return
  fi
  ws="$(ls -d "$tmp"/*/ | head -n 1)"; ws="${ws%/}"; ops="$(ls -d "$ws"/*-ops)"
  pack() { n=$((n + 1)); python3 scripts/kit.py pack "$ws" --out "$tmp/out$n" --no-lock > "$tmp/pack$n.log" 2>&1; }
  refused() {  # refused <what was planted> <text the refusal names>
    if pack; then fail "pack carried $1"; elif ! grep -q "$2" "$tmp/pack$n.log"; then fail "the refusal of $1 does not name it"; fi
    [ -e "$tmp/out$n" ] && fail "a refused pack left a zip behind ($1)"
  }

  # What git ignores stays on the packer's machine, a secret included.
  mkdir "$ops/.unlazy" && echo "a ledger with absolute paths" > "$ops/.unlazy/ledger"
  echo '{"permissions": {}}' > "$ops/.claude/settings.local.json"
  [ "$(git -C "$ops" check-ignore .unlazy/ledger .claude/settings.local.json | wc -l)" -eq 2 ] || fail "control: the ops repo does not ignore the planted files"
  # A branch may carry the name of a key file: git wrote that ref and its reflog.
  git -C "$ops" branch deploy.key
  if pack; then
    unzip -Z1 "$tmp/out$n"/*.zip > "$tmp/names"
    grep -q '\.unlazy\|settings\.local\.json' "$tmp/names" && fail "pack carried a file git ignores"
    grep -q -- '-ops/CLAUDE\.md$' "$tmp/names" || fail "the kit holds no ops CLAUDE.md"
    grep -q -- '-ops/\.git/HEAD$' "$tmp/names" || fail "the kit holds no git history"
  else
    fail "pack stopped on a clean workspace: $(tail -1 "$tmp/pack$n.log")"
  fi

  echo "//registry.npmjs.org/:_authToken=example" > "$ops/.npmrc"
  refused "an .npmrc with a token" '\.npmrc'; rm "$ops/.npmrc"
  echo "example" > "$ops/deploy.key"
  refused "a file named like a key" 'deploy\.key'; rm "$ops/deploy.key"
  mkdir -p "$ops/docs/.git" && echo "X=1" > "$ops/docs/.git/.env"
  refused "a secret under a nested .git" 'docs/\.git/\.env'; rm -r "$ops/docs/.git"
  echo "example" > "$ops/.git/id_ed25519"
  refused "a key file dropped into .git" '\.git/id_ed25519'; rm "$ops/.git/id_ed25519"
  echo "example" > "$ops/.git/refs/heads/id_rsa"
  refused "a key file dropped among the refs" 'refs/heads/id_rsa'; rm "$ops/.git/refs/heads/id_rsa"
  ln -s /etc/hostname "$ops/outside"
  refused "a link that leaves the workspace" 'outside'; rm "$ops/outside"
  local planted="example-token"
  git -C "$ops" config remote.origin.pushurl "https://$planted@git.acme.example/acme-ops.git"
  refused "a credential in .git/config" '\.git/config'; git -C "$ops" config --unset remote.origin.pushurl
  mkdir -p "$ops/.git/modules/lib"
  printf '[remote "origin"]\n\turl = https://%s@git.acme.example/lib.git\n' "$planted" > "$ops/.git/modules/lib/config"
  refused "a credential in a submodule's config" 'modules/lib/config'; rm -r "$ops/.git/modules"
  pack || fail "pack stopped once the workspace was clean again: $(tail -1 "$tmp/pack$n.log")"

  # A reflog keeps the URL a pull named, its token included.
  cp "$ops/.git/logs/HEAD" "$tmp/reflog"
  printf '%s %s check <check@acme.example> 0 +0000\tpull https://%s@git.acme.example/acme-ops.git main: Fast-forward\n' \
    "$(git -C "$ops" rev-parse HEAD)" "$(git -C "$ops" rev-parse HEAD)" "$planted" >> "$ops/.git/logs/HEAD"
  refused "a token in a reflog" 'logs/HEAD'; cp "$tmp/reflog" "$ops/.git/logs/HEAD"
  pack || fail "pack stopped once the reflog was clean again: $(tail -1 "$tmp/pack$n.log")"

  # A secret committed and deleted since still travels in .git, and so does
  # one that a merge alone added, on a branch nobody has checked out.
  g() { git -C "$ops" -c user.name=check -c user.email=check@acme.example "$@"; }
  echo "X=1" > "$ops/.env.local" && g add -f .env.local && g commit -q -m "a mistake"
  g rm -q .env.local && g commit -q -m "the mistake undone"
  refused "a secret only a commit still holds" 'env\.local (gone from the folder'
  g checkout -q -b aside && g commit -q --allow-empty -m "one side"
  g checkout -q -b other main && g commit -q --allow-empty -m "the other side"
  g merge -q --no-ff --no-commit aside > /dev/null 2>&1
  echo "example" > "$ops/deploy.pem" && g add -f deploy.pem && g commit -q -m "a merge that adds a file"
  g checkout -q main
  refused "a secret only a merge commit holds" 'deploy\.pem (gone from the folder'
  rm -rf "$tmp"
}

check_worker() {
  echo "== activation logic =="
  (cd kit/worker && node --test test/activate.test.mjs) || fail "the activation tests"
}

check_e2e() {
  echo "== lock, end to end =="
  bash kit/test/e2e.sh kit/worker || fail "the end-to-end run"
}

case "$want" in
  --guide) check_guide; verified="guide verified" ;;
  --licence) check_licence; verified="licence verified" ;;
  --pack) check_pack; verified="pack verified" ;;
  --worker) check_worker; verified="activation logic verified" ;;
  --e2e) check_e2e; verified="lock verified end to end" ;;
  --all) check_guide; check_licence; check_pack; check_worker; check_e2e; verified="kit verified" ;;
  *) echo "usage: check-kit.sh [--guide | --licence | --pack | --worker | --e2e]"; exit 2 ;;
esac

echo
if [ "$fails" -gt 0 ]; then
  echo "$fails problem(s)."
  exit 1
fi
echo "$verified"
