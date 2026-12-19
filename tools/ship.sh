#!/usr/bin/env bash
# Push the current branch AT ONCE and check it twice in parallel - the checks that used to run one after the other (about 10 minutes here, then about 9 on GitHub)
# now run side by side, so a publication takes about 10 minutes instead of 20:
#
#   tools/ship.sh              push HEAD (the push guard is off: it would run the whole suite BEFORE the push), start the CI on GitHub and, at the same time,
#                              the full local check (tools/check_all.sh) in a worktree of its own - this checkout stays free: keep working, commit again
#   tools/ship.sh --publish    the same, and when BOTH are green: tools/publish_dev.sh (the Developer add-on appears in Home Assistant)
#   tools/ship.sh --check-only no push, no CI: just the full local check in a worktree of its own (a tip before a release)
#
# Both results are printed at the end; the exit code is 0 only when everything that ran is green. A green local check writes the "this tree has passed" mark of
# this checkout (the same mark the push guard reads), so the same tree is never tested a second time. A red run is fixed forward: nothing of the checks
# changes the repository. CA_JOBS=n sets the tests that run at the same time (default 6), CA_VENV the virtual environment (see tools/check_all.sh).
set -u
cd "$(dirname "$0")/.." || exit 2
publish=0; push=1
for arg in "$@"; do
  case "$arg" in
    --publish) publish=1 ;;
    --check-only) push=0 ;;
    *) echo "ship.sh: unknown option $arg (--publish, --check-only)"; exit 2 ;;
  esac
done
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then echo "ship.sh: the working tree is not clean - commit first (the check runs on the committed tree)"; exit 2; fi
sha=$(git rev-parse HEAD)
branch=$(git rev-parse --abbrev-ref HEAD)
work=$(mktemp -d "${TMPDIR:-/tmp}/ca-ship-XXXXXX")
wt="$work/tree"
cleanup() { git worktree remove --force "$wt" >/dev/null 2>&1 || true; rm -rf "$work"; }
trap cleanup EXIT
git worktree add -q --detach "$wt" "$sha" || { echo "ship.sh: no worktree"; exit 2; }
started=$(date +%s)
echo "ship.sh: $branch at ${sha:0:8}"

if [ "$push" = 1 ]; then
  git -c core.hooksPath=/dev/null push -q origin "$branch" || { echo "ship.sh: the push failed"; exit 2; }
  echo "ship.sh: pushed - the CI on GitHub is running"
fi

# the full local check in a worktree of its own (its mark lands in the git directory of that worktree)
# dev: only the tests the change touches (the CI on GitHub runs ALL of them at the same time); main: everything. CA_SCOPE=full forces everything.
scope=${CA_SCOPE:-full}; [ "$branch" = dev ] && scope=${CA_SCOPE:-affected}
echo "ship.sh: local check: $scope tests"
# the commit of the last full run is the base of "affected" (it lives in the git directory of THIS checkout; the worktree gets a copy)
full_mark="$(git rev-parse --git-dir)/verified-full"; [ -f "$full_mark" ] && cp "$full_mark" "$wt/.git-verified-full" 2>/dev/null || true
( cd "$wt" && gd=$(git rev-parse --git-dir) && [ -f "$wt/.git-verified-full" ] && mv "$wt/.git-verified-full" "$gd/verified-full"; CA_SCOPE="$scope" CA_JOBS="${CA_JOBS:-6}" tools/check_all.sh > "$work/local.log" 2>&1; echo $? > "$work/local.rc" ) &
local_pid=$!
ci_pid=""
if [ "$push" = 1 ]; then
  ( tools/ci_wait.sh "$sha" > "$work/ci.log" 2>&1; echo $? > "$work/ci.rc" ) &
  ci_pid=$!
fi

wait "$local_pid"
local_rc=$(cat "$work/local.rc" 2>/dev/null || echo 1)
elapsed=$(( $(date +%s) - started ))
if [ "$local_rc" = 0 ]; then
  echo "ship.sh: local check green after $((elapsed / 60)) min $((elapsed % 60)) s"
  # a tree that has passed is remembered by THIS checkout too (the push guard reads the mark of the git directory it runs in)
  mark=$(cd "$wt" && echo "$(git rev-parse --git-dir)/verified-tree")
  case "$mark" in /*) ;; *) mark="$wt/$mark" ;; esac
  [ -f "$mark" ] && [ "$(git rev-parse 'HEAD^{tree}')" = "$(cat "$mark")" ] && cp "$mark" "$(git rev-parse --git-dir)/verified-tree"
  fullm=$(cd "$wt" && echo "$(git rev-parse --git-dir)/verified-full"); case "$fullm" in /*) ;; *) fullm="$wt/$fullm" ;; esac
  [ -f "$fullm" ] && [ "$(cat "$fullm")" = "$sha" ] && cp "$fullm" "$(git rev-parse --git-dir)/verified-full"  # (a full run passed on this commit)
else
  echo "ship.sh: the local check FAILED after $((elapsed / 60)) min:"; tail -n 40 "$work/local.log"
fi

ci_rc=0
if [ -n "$ci_pid" ]; then
  wait "$ci_pid"
  ci_rc=$(cat "$work/ci.rc" 2>/dev/null || echo 2)
  elapsed=$(( $(date +%s) - started ))
  if [ "$ci_rc" = 0 ]; then echo "ship.sh: $(tail -n 1 "$work/ci.log") (after $((elapsed / 60)) min $((elapsed % 60)) s)"
  else echo "ship.sh: the CI is not green (exit $ci_rc):"; tail -n 40 "$work/ci.log"; fi
fi

if [ "$local_rc" = 0 ] && [ "$ci_rc" = 0 ]; then
  if [ "$publish" = 1 ] && [ "$push" = 1 ]; then tools/publish_dev.sh || exit 1; fi
  echo "ship.sh: all green"
  exit 0
fi
exit 1
