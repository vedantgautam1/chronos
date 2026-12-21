#!/usr/bin/env bash
# B05T: run Codex's code as chronos-tester, the user with nothing worth stealing.
#
# Installed root-owned as /usr/local/bin/chronos-test (HANDBOOK §2A), from v2-build,
# so a Codex branch can't change the installed copy. chronos-runner may run it, and
# only it, as chronos-tester (sudo, env_reset). chronos-tester has no push token, no
# ChatGPT sign-in, and no access to /var/lib/chronos-codex.
#
#   git archive <commit> | sudo -n -u chronos-tester -- /usr/local/bin/chronos-test ruff
#                                                                       ... suite
#                                                                       ... tests <path>...
#
# It unpacks the archive into a fresh folder under its own home, installs the
# commit's dependencies there (uv sync), runs the one command, prints its output,
# exits with its code, and always deletes the folder. It never reads the environment
# it was given: every command runs under `env -i` with the values below.
set -euo pipefail
umask 077

BASE=/var/lib/chronos-tester
SAFE_PATH=/usr/local/bin:/usr/bin:/bin

refuse() {
  echo "chronos-test: $1 (use: ruff | suite | tests <path under tests/>...)" >&2
  exit 2
}

[ "$#" -ge 1 ] || refuse "no command"
command=$1
shift
case "$command" in
  ruff | suite)
    [ "$#" -eq 0 ] || refuse "$command takes no arguments"
    ;;
  tests)
    [ "$#" -ge 1 ] || refuse "tests needs at least one path"
    for path in "$@"; do
      case "$path" in tests/*) ;; *) refuse "not under tests/: $path" ;; esac
      case "/$path/" in */../*) refuse "no .. in a path: $path" ;; esac
    done
    ;;
  *)
    refuse "unknown command: $command"
    ;;
esac

work=$(mktemp -d "$BASE/work.XXXXXX")
trap 'rm -rf "$work"' EXIT
tar -x -C "$work" -f -
cd "$work/v2"

clean() {
  env -i PATH="$SAFE_PATH" HOME="$BASE" UV_CACHE_DIR="$BASE/.cache/uv" TZ=UTC LANG=C.UTF-8 "$@"
}

clean uv sync -q --frozen --all-groups
status=0
case "$command" in
  ruff) clean uv run ruff check . || status=$? ;;
  suite) clean uv run pytest -q -p no:cacheprovider || status=$? ;;
  tests) clean uv run pytest -q -p no:cacheprovider "$@" || status=$? ;;
esac
exit "$status"
