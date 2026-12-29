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
# It unpacks the archive into a fresh folder under its own home, makes that copy a
# one-commit git repository of its own (B05X: tests that read their checkout, like
# B10's, need one; it has no remote and nothing of the runner's repository), installs
# the commit's dependencies there (uv sync), runs the one command, prints its output,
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
tree="$work/tree"
mkdir "$tree"

clean() {
  env -i PATH="$SAFE_PATH" HOME="$BASE" UV_CACHE_DIR="$BASE/.cache/uv" TZ=UTC LANG=C.UTF-8 "$@"
}

# The archive sits beside the copy, not in it, so it is never committed.
cat > "$work/archive.tar"
commit=$(clean git get-tar-commit-id < "$work/archive.tar" || true)
tar -x -C "$tree" -f "$work/archive.tar"
rm -f "$work/archive.tar"

# B05X: the copy as a one-commit repository of its own. No hook runs.
tester_git() {
  clean git -C "$tree" -c user.name=chronos-tester -c user.email=chronos-tester@example.invalid \
    -c commit.gpgsign=false -c core.hooksPath=/dev/null "$@"
}
tester_git init -q
tester_git add -A
tester_git commit -q --no-verify --allow-empty -m "chronos-test: archive of ${commit:-an unknown commit}"
cd "$tree/v2"

clean uv sync -q --frozen --all-groups
status=0
case "$command" in
  ruff) clean uv run ruff check . || status=$? ;;
  suite) clean uv run pytest -q -p no:cacheprovider || status=$? ;;
  tests) clean uv run pytest -q -p no:cacheprovider "$@" || status=$? ;;
esac
exit "$status"
