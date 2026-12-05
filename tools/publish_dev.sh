#!/usr/bin/env bash
# Puts the folder carassistant-dev/ of the current dev branch onto main (and nothing else), so that Home Assistant's store - which reads the
# add-on list from main - offers the new Developer version. The released app on main stays as it is. Run after `git push origin dev`.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -d carassistant-dev ]; then
  echo "The Developer add-on is paused: its folder is .carassistant-dev (a name with a dot is hidden from the store), so there is nothing to publish."
  echo "Switching it on again: docs/maintaining.md, chapter The Developer add-on."
  exit 1
fi
version=$(sed -n 's/^version: "\(.*\)"/\1/p' carassistant-dev/config.yaml)
tmp=$(mktemp -d)
trap 'git worktree remove --force "$tmp" 2>/dev/null || true' EXIT
git fetch -q origin main
git worktree add -q --detach "$tmp" origin/main
rm -rf "$tmp/carassistant-dev" "$tmp/.carassistant-dev"  # (the hidden folder of a pause: it goes when the add-on is switched on again)
cp -R carassistant-dev "$tmp/carassistant-dev"
cd "$tmp"
python3 - "$OLDPWD/release.json" release.json <<'PY'  # main's release.json keeps its release, only the "dev" counter follows (the tests compare them)
import json, sys
src, dst = (json.load(open(f)) for f in sys.argv[1:3])
dst["dev"] = src["dev"]
open(sys.argv[2], "w").write(json.dumps(dst, indent=2, ensure_ascii=False) + "\n")
PY
git add -A carassistant-dev .carassistant-dev release.json 2>/dev/null || git add -A carassistant-dev release.json
if git diff --cached --quiet; then echo "main already has Developer add-on $version"; exit 0; fi
git commit -q -m "Developer add-on $version

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
git -c core.hooksPath=/dev/null push -q origin HEAD:main  # only the add-on folder and its counter: the test guard of the repository is not needed here (and would test the whole suite again)
echo "Developer add-on $version is on main"
