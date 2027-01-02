#!/bin/bash
# Run from repository root in a Python environment with requirements.txt installed.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
if [[ -z "${C:-}" ]]; then export C="$PWD/.cache"; fi
mkdir -p "$C"
python3 scripts/sources.py
unset GH_TOKEN
if git show-ref --verify --quiet refs/remotes/origin/stable; then
  ref=$(git rev-parse origin/stable)
  # A new archive must not inherit deleted files from a preceding release.
  if [[ -e "$C/previous" ]]; then
    mv "$C/previous" "$(mktemp -d "$C/prior.XXXXXX")/previous"
  fi
  mkdir "$C/previous"
  git archive "$ref" hare mac | tar -xf - -C "$C/previous"
  git show "$ref:state.json" > "$C/prior.json"
  git show "$ref:vocabulary.tsv" > "$C/previous.tsv"
elif [[ -e "$C/previous" || -f "$C/prior.json" ]]; then
  echo "Missing origin/stable for existing comparison cache" >&2
  exit 1
fi
python3 scripts/sources.py fetch
python3 -u scripts/build.py
python3 -u scripts/test.py
python3 -u scripts/spoken_test.py
python3 scripts/package.py
bash scripts/publish.sh --dry-run
