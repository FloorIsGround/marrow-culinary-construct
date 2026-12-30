#!/usr/bin/env bash
# Blood expects a workspace around both the game SDK and its consumers.
# Put that workspace in scratch storage, leaving the installed SDK alone.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
: "${MARROW_SDK:?Set MARROW_SDK to the Marrow 0.3.26 SDK directory}"
[[ "$(blood --version)" == 'blood 0.0.26 '* ]] || { echo 'Use Blood 0.0.26' >&2; exit 1; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R "$MARROW_SDK" "$work/sdk"
cp -R "$root/mod" "$work/sdk/mod"
cd "$work/sdk"
sed -i '/members: \[/a\        "mod",' workspace.blood
sed -i 's|"marrow.blood"|"mod/marrow.blood"|' mod/package.blood
db="$work/db"
blood check --db "$db" mod
blood lint --db "$db" mod
blood test --db "$db" mod "$@"
