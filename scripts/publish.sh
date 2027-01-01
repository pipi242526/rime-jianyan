#!/bin/bash
# Promote the tested tree without merging build history into the data branch.
set -euo pipefail
version=$(cat out/VERSION)
[[ "$version" =~ ^v[0-9.]+$ ]]
python3 -B scripts/privacy.py
test -s out/tests.json
test -s out/hare/t9.schema.yaml
test -s out/mac/checksums.json
(cd build/release && shasum -a 256 -c SHA256SUMS.txt)
index=$(mktemp -d)
trap 'rm -f "$index/manifest"; rmdir "$index"' EXIT
gitdir=$(git rev-parse --absolute-git-dir)
tree=$(
  cd out
  export GIT_DIR="$gitdir" GIT_WORK_TREE="$PWD" GIT_INDEX_FILE="$index/manifest"
  git read-tree --empty
  git add -f .
  git write-tree
)
if [ -n "${GITHUB_ACTIONS:-}" ]; then
  git config user.name 'github-actions[bot]'
  git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
fi
if git show-ref --verify --quiet refs/remotes/origin/stable; then
  commit=$(git commit-tree "$tree" -p origin/stable -m "简言拼音 $version")
else
  commit=$(git commit-tree "$tree" -m "简言拼音 $version")
fi
git ls-tree -r --name-only "$commit" > build/manifest
if grep -E '(^|/)(build|sync|user.yaml|installation.yaml|.*userdb.*|.*\.gram|custom_phrase.txt|.*\.log|\.DS_Store)(/|$)' build/manifest; then exit 1; fi
if [ "${1:-}" = --dry-run ]; then echo "$commit"; exit; fi
git push --atomic origin "$commit:refs/heads/stable" "$commit:refs/tags/$version"
gh release create "$version" build/release/* --verify-tag --title "简言拼音 $version" --notes-file out/CHANGELOG.md
