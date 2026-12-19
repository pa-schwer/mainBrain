#!/usr/bin/env bash
# Installe le projet de ce kit dans le dossier courant :  bash installer.sh
#
# scripts/kit.py copies this file into every locked kit. It asks the
# activation service for the key, decrypts payload.enc, checks its sha256
# and puts the workspace at ./<project>.
#
# It runs on the bash 3.2 of macOS, on Linux and in Git Bash on Windows,
# so it uses no associative array, no mapfile, no ${var,,}.
#
# Two variables serve the tests:
#   KIT_SERVICE  replaces the service URL of kit.json
#   KIT_CODE     answers the code question, so a test needs no terminal

# sh reads this line too, and stops here with a sentence a person can act on.
if [ -z "${BASH_VERSION:-}" ]; then
  echo "Lancez ce programme avec bash : bash installer.sh" >&2
  exit 1
fi

set -euo pipefail

# Byte-wise patterns and case mapping: [a-f] means the same on every machine.
export LC_ALL=C

here="$(cd "$(dirname "$0")" && pwd)"
kit_json="$here/kit.json"
payload="$here/payload.enc"
again="bash installer.sh"
nothing="L'installation n'a rien écrit sur votre ordinateur."
work=""
key=""

# The decrypted archive and the half-extracted project stay inside $work,
# and the project moves to its place in one rename. So one rm leaves no
# trace, and this script deletes no folder a person made.
cleanup() {
  if [ -n "$work" ] && [ -d "$work" ]; then
    rm -rf "$work"
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

say() { printf '%s\n' "$@"; }
stop() { printf '%s\n' "$@" >&2; exit 1; }

matches() {
  local pattern="^($2)\$"
  [[ "$1" =~ $pattern ]]
}

sha256_of() {
  if command -v sha256sum > /dev/null 2>&1; then
    sha256sum < "$1" | cut -d ' ' -f 1
  elif command -v shasum > /dev/null 2>&1; then
    shasum -a 256 < "$1" | cut -d ' ' -f 1
  else
    openssl dgst -sha256 -r < "$1" | cut -d ' ' -f 1
  fi
}

# kit.py writes kit.json one "name": value pair per line, so sed reads it
# and the person needs no JSON tool. tr drops the carriage returns that a
# Windows unzip tool may add.
kit_field() {
  tr -d '\r' < "$kit_json" \
    | sed -n 's/^[[:space:]]*"'"$1"'"[[:space:]]*:[[:space:]]*"\{0,1\}\([^",]*\)"\{0,1\},\{0,1\}[[:space:]]*$/\1/p'
}

# ------------------------------------------------------------ 1. the tools
missing=""
for tool in curl openssl tar git; do
  command -v "$tool" > /dev/null 2>&1 || missing="$missing $tool"
done
if [ -n "$missing" ]; then
  stop "Il manque sur cet ordinateur :$missing" \
       "Installez ce qui manque, puis relancez : $again" \
       "Sous Windows, Git for Windows fournit ces outils. Lancez la commande dans Git Bash."
fi

# -------------------------------------------------------------- 2. the kit
broken_zip() {
  stop "$1" "Décompressez le zip une nouvelle fois, puis relancez : $again"
}
[ -f "$kit_json" ] || broken_zip "Le fichier kit.json manque à côté de installer.sh."
kit="$(kit_field kit)"
project="$(kit_field project)"
service="$(kit_field service)"
iv="$(kit_field iv)"
sum="$(kit_field sha256)"
sealed="$(kit_field payload_sha256)"
format="$(kit_field format)"
if ! matches "$kit" '[0-9a-f]{32}' || ! matches "$iv" '[0-9a-f]{32}' \
  || ! matches "$sum" '[0-9a-f]{64}' || ! matches "$sealed" '[0-9a-f]{64}' \
  || ! matches "$project" '[a-z][a-z0-9-]{1,30}' \
  || ! matches "$service" 'https?://[A-Za-z0-9.:/_~-]+'; then
  broken_zip "Le fichier kit.json contient une erreur."
fi
if [ "$format" != "1" ]; then
  stop "Ce kit utilise un format que cet installateur ne connaît pas." \
       "Demandez un nouveau kit à la personne qui vous l'a remis."
fi
service="${KIT_SERVICE:-$service}"
service="${service%/}"

# ------------------------------------------------- 3. nothing gets replaced
if [ -e "./$project" ] || [ -L "./$project" ]; then
  stop "Le dossier « $project » existe ici : $(pwd)/$project" \
       "L'installation ne remplace aucun dossier. Déplacez-le ou renommez-le, puis relancez : $again"
fi

# Every check that needs no key runs before the request: the service
# counts an installation as soon as it answers, even when a later step
# fails here. So a payload.enc that lost or changed a byte stops now.
[ -s "$payload" ] || broken_zip "Le fichier payload.enc manque à côté de installer.sh."
[ "$(sha256_of "$payload")" = "$sealed" ] \
  || broken_zip "Le fichier payload.enc est incomplet ou a changé depuis la création du kit."

work="$(mktemp -d ./.installation.XXXXXX 2> /dev/null)" || {
  work=""
  stop "Ce dossier refuse l'écriture : $(pwd)" \
       "Placez le kit dans un dossier où vous pouvez créer des fichiers, puis relancez : $again"
}

# ------------------------------------------------------------ 4. the service
no_answer() {
  stop "Le service d'activation n'a pas répondu. $nothing" \
       "Vérifiez votre connexion internet, puis relancez : $again"
}

# The service answered, with something this script does not know.
odd_answer() {
  stop "Le service d'activation a donné une réponse inattendue. $nothing${1:+ $1}" \
       "Prévenez la personne qui vous a remis le kit."
}

# Sets $status and $answer. The answer stays in memory: it holds the key,
# and no file may hold the key. curl prints the three digits of the HTTP
# status after the body.
ask_service() {
  local out
  out="$(curl -sS --connect-timeout 20 --max-time 60 \
    -H 'Content-Type: application/json' -d "$1" \
    -w '%{http_code}' "$service/activate" 2> /dev/null)" || return 1
  [ "${#out}" -ge 3 ] || return 1
  status="${out: -3}"
  answer="${out%???}"
}

# The answers are small and flat: one string value per name.
answer_field() {
  printf '%s\n' "$answer" | tr -d '\r\n' \
    | sed -n 's/.*"'"$1"'"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p'
}

read_code() {
  local typed=""
  if [ -n "${KIT_CODE+set}" ]; then
    typed="$KIT_CODE"
  else
    printf 'Code : '
    if [ -t 0 ]; then
      IFS= read -r typed || true
    elif (exec < /dev/tty) 2> /dev/null; then
      IFS= read -r typed < /dev/tty || true
    else
      # A pipe echoes nothing: end the prompt line here.
      IFS= read -r typed || true
      printf '\n'
    fi
  fi
  # The service hashes the code without dashes or spaces, in upper case.
  code="$(printf '%s' "$typed" | tr -d ' \t\r-' | tr '[:lower:]' '[:upper:]')"
  # A code that fails here would fail at the service too. This alphabet
  # needs no JSON escaping, so the request carries the code as it stands.
  if ! matches "$code" '[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{20}'; then
    stop "Ce code ne convient pas : un code compte 20 lettres et chiffres. $nothing" \
         "Vérifiez le code, puis relancez : $again"
  fi
}

say "Demande d'activation auprès du service..."
status=""
answer=""
ask_service "{\"kit\":\"$kit\"}" || no_answer
error="$(answer_field error)"
if [ "$status" = "403" ] && [ "$error" = "code_required" ]; then
  say "Ce kit a servi à une première installation. Une tentative qui s'arrête en cours de route compte pour une installation." \
      "Une nouvelle installation demande un code : la personne qui vous a remis le kit vous le donne."
  read_code
  ask_service "{\"kit\":\"$kit\",\"code\":\"$code\"}" || no_answer
  error="$(answer_field error)"
fi
case "$status:$error" in
  200:*)
    key="$(answer_field key)"
    ;;
  403:bad_code)
    stop "Le service refuse ce code : il contient une erreur, ou il a servi à une autre installation." \
         "$nothing Demandez un code à la personne qui vous a remis le kit."
    ;;
  404:unknown_kit)
    stop "Le service d'activation ne connaît pas ce kit. $nothing" \
         "Prévenez la personne qui vous a remis le kit."
    ;;
  *)
    odd_answer
    ;;
esac
answer=""
# From here the service has counted this installation. A failure below
# says so, since the next try asks for a code.
counted="Le service a compté cette tentative : la prochaine demandera un code."
matches "$key" '[0-9a-f]{64}' || odd_answer "$counted"

# ------------------------------------------------------- 5. the workspace

say "Installation du projet « $project »..."
archive="$work/workspace.tar.gz"
# Raw key and IV, the way kit.py encrypted: OpenSSL 3 and the LibreSSL of
# macOS read the same bytes. A changed byte fails here or at the sha256.
if ! openssl enc -d -aes-256-cbc -K "$key" -iv "$iv" -in "$payload" -out "$archive" 2> /dev/null \
  || [ "$(sha256_of "$archive")" != "$sum" ]; then
  key=""
  stop "Le contenu du kit ne passe pas la vérification : le fichier payload.enc a changé depuis sa création." \
       "$nothing $counted" \
       "Demandez un nouveau kit à la personne qui vous l'a remis."
fi
key=""

if ! tar -xzf "$archive" -C "$work" || [ ! -d "$work/$project" ]; then
  stop "L'extraction du projet a échoué. Les lignes au-dessus donnent la raison." \
       "$nothing $counted" \
       "Prévenez la personne qui vous a remis le kit."
fi
rm -f "$archive"
# Each repo's .git/config comes from the machine that packed the kit. git
# init on a repo that exists keeps its history and reads again what this
# file system does with the execute bit, so Git for Windows reports no
# changed file.
for repo in "$work/$project"/*/; do
  if [ -d "$repo.git" ]; then
    git -C "$repo" init -q > /dev/null 2>&1 || true
  fi
done
mv "$work/$project" "./$project"

say "" "Installation terminée." "Votre projet se trouve ici : $(pwd)/$project"
if [ -f "./$project/DEMARRAGE.md" ]; then
  say "Étape suivante : ouvrez le fichier $project/DEMARRAGE.md et suivez-le."
fi
