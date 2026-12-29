#!/usr/bin/env bash
# The checks of the CI, here on this machine - the ONE entry point for the push guard (tools/hooks/pre-push) and for you:
#
#   tools/check_all.sh              style (ruff format + check) and every test, in parallel and gentle to the machine
#   CA_JOBS=2 tools/check_all.sh    fewer tests at the same time (a small / busy computer; default 6)
#   CA_SCOPE=affected tools/check_all.sh   only the tests the change since the last full run touches (tools/affected_tests.py; ALL when it is too wide). tools/ship.sh
#                                       uses it for dev; main and the CI on GitHub always run everything. An affected run never marks the tree as verified.
#   CA_REAL_HA=1 tools/check_all.sh     ... and then the tests against a REAL Home Assistant (tests/test_real_ha.py: the odometer and the trips from its helpers, the
#                                       live connection, the wallbox): the test Home Assistant of tools/real_ha.py is started when none runs and stopped again
#                                       (one that runs already stays). About three minutes; set up once with `python tools/real_ha.py setup`. Before a release
#                                       and after a change of the Home Assistant connection (habridge.py, halive.py, ha.py) - not at every push.
#   CA_REAL_HA=only tools/check_all.sh  just those tests (without the rest)
#
# A tree that has passed is remembered (.git/verified-tree): the same committed tree is not tested a second time (the push guard asks for the same
# check right after you ran it by hand). Needs a Python with the project's requirements plus pytest, pytest-xdist and ruff - by default the venv
# ~/.venvs/car-assistant (outside iCloud and outside the repository), or the one named in CA_VENV:
#   python3.12 -m venv ~/.venvs/car-assistant && ~/.venvs/car-assistant/bin/pip install -c carassistant/constraints.txt -r carassistant/requirements.txt pytest pytest-xdist ruff httpx2 pyyaml
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
VENV=${CA_VENV:-$HOME/.venvs/car-assistant}
if [ ! -x "$VENV/bin/pytest" ]; then echo "check_all: no venv at $VENV (see the top of this file)"; exit 1; fi
export PYTHONDONTWRITEBYTECODE=1          # no .pyc files into the repository (a folder that iCloud or an indexer watches)
real_ha() {  # the tests against a REAL Home Assistant; the exit code is theirs
  local py="$VENV/bin/python" started=0 rc=0
  if ! "$py" tools/real_ha.py status 2>&1 | grep -q '^running'; then
    "$py" tools/real_ha.py start >/dev/null 2>&1 || { echo "check_all: the test Home Assistant did not start (set it up once: $py tools/real_ha.py setup)"; return 1; }
    started=1
  fi
  nice -n 10 "$VENV/bin/pytest" -q -rs -p no:cacheprovider tests/test_real_ha.py || rc=$?
  if [ "$started" = 1 ]; then "$py" tools/real_ha.py stop >/dev/null 2>&1 || true; fi  # (one that was running before stays running)
  return "$rc"
}
if [ "${CA_REAL_HA:-0}" = only ]; then real_ha; exit $?; fi
tree=$(git rev-parse 'HEAD^{tree}')
mark="$(git rev-parse --git-dir)/verified-tree"
clean=0; [ -z "$(git status --porcelain --untracked-files=no)" ] && clean=1
if [ "$clean" = 1 ] && [ -f "$mark" ] && [ "$(cat "$mark")" = "$tree" ]; then
  echo "check_all: this tree has passed already - nothing to do"
  if [ "${CA_REAL_HA:-0}" = 1 ]; then real_ha; exit $?; fi
  exit 0
fi
"$VENV/bin/ruff" format --check . >/dev/null || { echo "check_all: ruff format --check failed (run: $VENV/bin/ruff format .)"; exit 1; }
"$VENV/bin/ruff" check . >/dev/null || { echo "check_all: ruff check failed"; exit 1; }
targets=""
if [ "${CA_SCOPE:-full}" = affected ]; then
  targets=$("$VENV/bin/python" tools/affected_tests.py)
  if [ "$targets" = ALL ]; then targets=""; echo "check_all: the change is too wide to pick tests - everything runs"
  elif [ -z "$targets" ]; then echo "check_all: no test is touched by this change (style passed)"; exit 0
  else echo "check_all: only the tests the change touches: $(echo "$targets" | wc -w | tr -d ' ') files"; fi
fi
# shellcheck disable=SC2086
log=$(mktemp)
rc=0
nice -n 10 "$VENV/bin/pytest" -q --maxfail=20 -n "${CA_JOBS:-6}" -p no:cacheprovider -rfE $targets 2>&1 | tee "$log" || rc=$?
if [ "$rc" != 0 ]; then  # a test that only failed under load does not throw the whole run away: the failed ones run once more, alone
  failed=$(sed -n -E 's/^(FAILED|ERROR) (tests\/)/\2/p' "$log" | sed 's/ - .*//')  # (ERROR: broken setup or clean-up runs again too; a logged "ERROR ..." line is no test)
  count=$(printf '%s\n' "$failed" | grep -c . || true)
  if [ "$count" = 0 ] || [ "$count" -ge 20 ]; then rm -f "$log"; echo "check_all: the tests failed"; exit 1; fi
  echo "check_all: $count failed - they run once more, one after the other"
  printf '%s\n' "$failed" | tr '\n' '\0' | xargs -0 "$VENV/bin/pytest" -q -p no:cacheprovider -rfE || { rm -f "$log"; echo "check_all: the tests failed"; exit 1; }
  echo "check_all: FLAKY - these failed under load and passed alone (look at them):"
  printf '  %s\n' $failed
fi
rm -f "$log"
if [ -z "$targets" ]; then  # everything ran: this tree (and this commit) is remembered as verified
  [ "$clean" = 1 ] && echo "$tree" > "$mark"
  [ "$clean" = 1 ] && git rev-parse HEAD > "$(git rev-parse --git-dir)/verified-full"
fi
if [ "${CA_REAL_HA:-0}" = 1 ]; then real_ha || { echo "check_all: the tests against the real Home Assistant failed"; exit 1; }; fi
echo "check_all: all green"
