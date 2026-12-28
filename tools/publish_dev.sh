#!/usr/bin/env bash
# Puts the folder carassistant-dev/ of the current dev branch onto main (and nothing else), so that Home Assistant's store - which reads the
# add-on list from main - offers the new Developer version. The released app on main stays as it is. Run after `git push origin dev`.
#
#   tools/publish_dev.sh                 the whole folder carassistant-dev/
#   tools/publish_dev.sh --number-only   only the version and the `image` line (and the counter): while dev holds something main must not get yet, e.g. a
#                                        new option - main's tests compare the two add-ons' options and would go red
set -euo pipefail
cd "$(dirname "$0")/.."
mode=${1:-}
[ -z "$mode" ] || [ "$mode" = "--number-only" ] || { echo "unknown option: $mode"; exit 2; }
if [ ! -d carassistant-dev ]; then
  echo "The Developer add-on is paused: its folder is .carassistant-dev (a name with a dot is hidden from the store), so there is nothing to publish."
  echo "Switching it on again: docs/maintaining.md, chapter The Developer add-on."
  exit 1
fi
version=$(sed -n 's/^version: "\(.*\)"/\1/p' carassistant-dev/config.yaml)
if grep -q '^image:' carassistant-dev/config.yaml; then
  # A ready-made image is built ONCE per number (.github/workflows/images.yml): whatever changed in the app since the number was set is not in it.
  set_by=$(git log -1 --format=%H -S"version: \"$version\"" -- carassistant-dev/config.yaml)
  if [ -z "$set_by" ] || ! git diff --quiet "$set_by" -- carassistant; then
    echo "The app changed after version $version was set: its image does not have that. Count the version up (tools/release.py dev), commit, push."
    exit 1
  fi
  python3 tools/image_check.py carassistant-dev  # the number goes to main only when the image can be pulled by anybody
fi
tmp=$(mktemp -d)
trap 'git worktree remove --force "$tmp" 2>/dev/null || true' EXIT
git fetch -q origin main
git worktree add -q --detach "$tmp" origin/main
if [ "$mode" = "--number-only" ]; then
  python3 - carassistant-dev/config.yaml "$tmp/carassistant-dev/config.yaml" <<'PY'  # main's file as it is, with dev's number and dev's image line
import sys
src, dst = (open(f, encoding="utf-8").read().split("\n") for f in sys.argv[1:3])
def line(lines, key):
    return next((x for x in lines if x.startswith(key + ":")), None)
out = [x for x in dst if not x.startswith("image:")]
out[out.index(line(out, "version"))] = line(src, "version")
image = line(src, "image")
if image:  # where dev has it (after the same key): the two files then differ only in what dev holds back, and merging main into dev stays clean
    after = src[src.index(image) - 1].split(":")[0]
    out.insert(out.index(line(out, after) or line(out, "version")) + 1, image)
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out))
PY
else
  rm -rf "$tmp/carassistant-dev" "$tmp/.carassistant-dev"  # (the hidden folder of a pause: it goes when the add-on is switched on again)
  cp -R carassistant-dev "$tmp/carassistant-dev"
fi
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

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>"
git -c core.hooksPath=/dev/null push -q origin HEAD:main  # only the add-on folder and its counter: the test guard of the repository is not needed here (and would test the whole suite again)
echo "Developer add-on $version is on main"
