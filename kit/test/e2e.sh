#!/usr/bin/env bash
# The kit, end to end, against the real Worker on this machine:
# pack, first installation, refused second one, code, status.
#
#   bash kit/test/e2e.sh <worker dir> [workspace dir]
#
# <worker dir> is kit/worker. With no workspace, the script spawns the
# ops-only example through scripts/spawn.sh.
#
# Needs npx (it fetches wrangler), python3, curl, openssl, unzip and git.
# Every request goes to 127.0.0.1: no account, no deploy, no secret.
#
# wrangler runs in a copy of the worker directory, so each run starts
# from an empty database and the worker directory keeps its own state.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
KIT="$ROOT/scripts/kit.py"

if [ $# -lt 1 ] || [ ! -f "$1/src/index.js" ] || [ ! -f "$1/schema.sql" ]; then
  echo "usage: bash kit/test/e2e.sh <worker dir> [workspace dir]"
  echo "<worker dir> holds src/index.js, schema.sql and the wrangler config"
  exit 2
fi
worker="$(cd "$1" && pwd)"
workspace="${2:-}"

for tool in npx python3 curl openssl unzip git; do
  command -v "$tool" > /dev/null 2>&1 || { echo "MISSING $tool"; exit 2; }
done

tmp="$(mktemp -d "${TMPDIR:-/tmp}/kit-e2e.XXXXXX")"
server=""
grouped=0
passed=0
failed=0

# npx starts node, which starts workerd: the pid of npx alone leaves
# workerd alive. With setsid the server leads its own process group and
# one signal reaches all of it. Where setsid is missing (macOS), the
# script walks the children of its own pid.
kill_tree() {
  local child
  for child in $(pgrep -P "$1" 2> /dev/null); do
    kill_tree "$child"
  done
  kill "$1" 2> /dev/null || true
}
stop_server() {
  [ -n "$server" ] || return 0
  if [ "$grouped" -eq 1 ]; then
    kill -TERM -- "-$server" 2> /dev/null || true
  fi
  kill_tree "$server"
  wait "$server" 2> /dev/null || true
  server=""
}
finish() {
  stop_server
  if [ "$failed" -eq 0 ] && [ "$passed" -gt 0 ]; then
    rm -rf "$tmp"
  else
    echo "kept for reading: $tmp"
  fi
}
trap finish EXIT
trap 'exit 130' INT TERM

ok()  { echo "PASS  $1"; passed=$((passed + 1)); }
bad() { echo "FAIL  $1"; failed=$((failed + 1)); }
check() { if eval "$2"; then ok "$1"; else bad "$1"; fi; }
free_port() { python3 -c "import socket; s = socket.socket(); s.bind(('127.0.0.1', 0)); print(s.getsockname()[1])"; }

# The test talks to loopback, whatever proxy this machine sets.
export NO_PROXY="127.0.0.1,localhost${NO_PROXY:+,$NO_PROXY}"
export no_proxy="$NO_PROXY"
export WRANGLER_SEND_METRICS=false
unset KIT_SERVICE KIT_CODE KIT_CF_API

# ---- the workspace -------------------------------------------------------
if [ -z "$workspace" ]; then
  if [ ! -f "$ROOT/scripts/spawn.sh" ]; then
    echo "no scripts/spawn.sh next to kit.py: pass a spawned workspace as the second argument"
    exit 2
  fi
  bash "$ROOT/scripts/spawn.sh" "$ROOT/examples/answers.ops-only.json" --out "$tmp/spawned" --no-install > "$tmp/spawn.out" 2>&1 \
    || { cat "$tmp/spawn.out"; echo "the example did not spawn"; exit 2; }
  workspace="$(ls -d "$tmp/spawned"/*/ | head -n 1)"
fi
workspace="$(cd "$workspace" && pwd)"

# ---- the service ---------------------------------------------------------
mkdir "$tmp/worker"
cp -R "$worker/src" "$worker/schema.sql" "$tmp/worker/"
cp "$worker"/wrangler.* "$tmp/worker/"
[ -f "$worker/package.json" ] && cp "$worker/package.json" "$tmp/worker/"
[ -d "$worker/node_modules" ] && ln -s "$worker/node_modules" "$tmp/worker/node_modules"

( cd "$tmp/worker" && npx wrangler d1 execute DB --local --file schema.sql < /dev/null ) > "$tmp/schema.log" 2>&1 \
  || { tail -n 20 "$tmp/schema.log"; echo "the schema did not apply"; exit 2; }

port="$(free_port)"
inspector="$(free_port)"
service="http://127.0.0.1:$port"
dev="npx wrangler dev --local --ip 127.0.0.1 --port $port --inspector-port $inspector --show-interactive-dev-session=false"
if command -v setsid > /dev/null 2>&1; then
  ( cd "$tmp/worker" && exec setsid $dev < /dev/null > "$tmp/dev.log" 2>&1 ) &
  grouped=1
else
  ( cd "$tmp/worker" && exec $dev < /dev/null > "$tmp/dev.log" 2>&1 ) &
fi
server=$!

# GET /activate answers 405 once the Worker runs.
ready=0
for _ in $(seq 1 120); do
  if [ "$(curl -s -o /dev/null -w '%{http_code}' "$service/activate" 2> /dev/null)" = "405" ]; then
    ready=1
    break
  fi
  kill -0 "$server" 2> /dev/null || break
  sleep 0.5
done
if [ "$ready" -ne 1 ]; then
  tail -n 30 "$tmp/dev.log"
  echo "wrangler dev did not come up on $service"
  exit 2
fi
echo "service  $service  (pid $server)"

export KIT_D1="local:$tmp/worker"
kit() { python3 "$KIT" "$@"; }
fresh() {  # unzip the kit into a new directory, print the kit folder
  local dir
  dir="$(mktemp -d "$tmp/unzip.XXXXXX")"
  unzip -q "$zip" -d "$dir"
  echo "$dir/$project-kit"
}
install() {  # install <kit folder> <log name> [VAR=value ...]; no terminal
  local dir="$1" log="$tmp/$2.log"
  shift 2
  # bash 3.2 calls an empty "$@" unset under set -u.
  ( cd "$dir" && env ${@+"$@"} bash installer.sh < /dev/null > "$log" 2>&1 )
}
clean() {  # the kit folder holds its four files and nothing else
  [ "$(ls -A "$1" | sort | tr '\n' ' ')" = "LISEZ-MOI.md installer.sh kit.json payload.enc " ]
}
same() { diff -r -x node_modules -x dist -x .astro -x spawn.log "$workspace" "$1" > "$tmp/diff.log" 2>&1; }

# ---- the scenario --------------------------------------------------------
kit pack "$workspace" --out "$tmp/out" --service "$service" > "$tmp/pack.log" 2>&1; rc=$?
check "pack registers the kit in the local D1 and writes the zip" '[ $rc -eq 0 ]'
id="$(sed -n 's/^kit  //p' "$tmp/pack.log")"
zip="$(sed -n 's/^zip  //p' "$tmp/pack.log")"
if [ -z "$id" ] || [ ! -f "$zip" ]; then
  cat "$tmp/pack.log"
  bad "pack printed a kit id and a zip path"
  exit 1
fi
project="$(basename "$zip" -kit.zip)"

# A payload.enc that changed on the way stops before the request: the
# installation below is still the free one.
damaged="$(fresh)"
printf 'x' >> "$damaged/payload.enc"
install "$damaged" install-0-damaged; rc=$?
check "a damaged payload.enc: exit 1 before the service is asked, nothing left" \
  '[ $rc -eq 1 ] && clean "$damaged" && grep -q "a changé depuis la création" "$tmp/install-0-damaged.log"'

first="$(fresh)"
install "$first" install-1; rc=$?
check "first installation: no code, exit 0" '[ $rc -eq 0 ]'
check "the installed workspace equals the source (diff -r)" 'same "$first/$project"'

second="$(fresh)"
install "$second" install-2-nocode; rc=$?
check "second installation with no code: asks for one, exit 1, nothing left" \
  '[ $rc -eq 1 ] && clean "$second" && grep -q "demande un code" "$tmp/install-2-nocode.log"'
install "$second" install-2-wrong KIT_CODE=wrong; rc=$?
check "KIT_CODE=wrong: exit 1, nothing left" '[ $rc -eq 1 ] && clean "$second"'
install "$second" install-2-bad KIT_CODE=AAAAA-AAAAA-AAAAA-AAAAA; rc=$?
check "a well-formed code the service never issued: exit 1, nothing left" \
  '[ $rc -eq 1 ] && clean "$second" && grep -q "refuse ce code" "$tmp/install-2-bad.log"'

code="$(kit code "$id" 2> "$tmp/code.err")"
check "code prints one code" '[[ "$code" =~ ^[A-HJ-NP-Z2-9]{5}(-[A-HJ-NP-Z2-9]{5}){3}$ ]]'
install "$second" install-2-code "KIT_CODE=$code"; rc=$?
check "the code installs: exit 0, same workspace" '[ $rc -eq 0 ] && same "$second/$project"'

third="$(fresh)"
install "$third" install-3-reuse "KIT_CODE=$code"; rc=$?
check "the same code a second time: exit 1, nothing left" '[ $rc -eq 1 ] && clean "$third"'

stop_server
install "$third" install-3-down; rc=$?
check "service down: exit 1, nothing left" '[ $rc -eq 1 ] && clean "$third" && grep -q "pas répondu" "$tmp/install-3-down.log"'

kit status > "$tmp/status.log" 2>&1
check "status: the kit, its first install, 1 code install, 0 unused codes" \
  'grep -Eq "^$id  $project  created .*  first install .*  code installs 1  unused codes 0$" "$tmp/status.log"'

# The database knows the key; no other place does.
key="$( cd "$tmp/worker" && npx wrangler d1 execute DB --local --json --command "SELECT key FROM kits" < /dev/null 2> /dev/null \
  | sed -n 's/.*"key": *"\([0-9a-f]\{64\}\)".*/\1/p' )"
check "the key is in no output, no zip and no kit folder" \
  '[[ "$key" =~ ^[0-9a-f]{64}$ ]] && ! grep -r -a -q -F "$key" "$tmp"/*.log "$tmp/code.err" "$tmp/out" "$tmp"/unzip.*'

echo
cat "$tmp/status.log"
echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
