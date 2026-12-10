#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Exercise build.sh with fake configure and kBuild commands.
set -eu

source_root=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
root="$work/VBox source"
mkdir -p "$root/host tools"
cp "$source_root/build.sh" "$root/build.sh"
export TEST_LOG="$work/log"
cat > "$root/configure" <<'STUB'
#!/bin/bash
set -e
printf 'configure\n' >> "$TEST_LOG"
printf '<%s>\n' "$@" >> "$TEST_LOG"
[ "${FAIL_CONFIGURE-0}" = 0 ] || exit 17
root=$(pwd -P)
printf 'AUTOCFG=%q\nKBUILD_BIN_PATH=%q\nKBUILD_TARGET=linux\n' \
    "$root/AutoConfig.kmk" "$root/host tools" > env.sh
printf '# test\n' > AutoConfig.kmk
STUB
cat > "$root/host tools/kmk" <<'STUB'
#!/bin/bash
printf 'kmk\n' >> "$TEST_LOG"
printf '<%s>\n' "$@" >> "$TEST_LOG"
exit "${FAIL_KMK-0}"
STUB
chmod +x "$root/configure" "$root/host tools/kmk"
cd "$work"

"$root/build.sh" --build-debug '--with-xcode-path=/Example Space/Xcode.app' -- -j4 'target name'
grep -Fx '<--build-debug>' "$TEST_LOG"
grep -Fx '<--with-xcode-path=/Example Space/Xcode.app>' "$TEST_LOG"
grep -Fx "<--output-file-env=$root/env.sh>" "$TEST_LOG"
grep -Fx "<--output-file-autoconfig=$root/AutoConfig.kmk>" "$TEST_LOG"
grep -Fx '<-j4>' "$TEST_LOG"
grep -Fx '<target name>' "$TEST_LOG"
[ "$(grep -c '^configure$' "$TEST_LOG")" -eq 1 ]
[ "$(grep -c '^kmk$' "$TEST_LOG")" -eq 1 ]

"$root/build.sh" --reuse-config -- -j2
[ "$(grep -c '^configure$' "$TEST_LOG")" -eq 1 ]
[ "$(grep -c '^kmk$' "$TEST_LOG")" -eq 2 ]

rc=0
FAIL_CONFIGURE=1 "$root/build.sh" || rc=$?
[ "$rc" -eq 17 ]
[ "$(grep -c '^kmk$' "$TEST_LOG")" -eq 2 ]

rc=0
FAIL_KMK=23 "$root/build.sh" --reuse-config || rc=$?
[ "$rc" -eq 23 ]

rm "$root/env.sh"
if "$root/build.sh" --reuse-config; then
    echo 'Expected missing configuration to fail' >&2
    exit 1
fi
[ "$(grep -c '^kmk$' "$TEST_LOG")" -eq 3 ]
"$root/build.sh" --help >/dev/null
[ "$(grep -c '^configure$' "$TEST_LOG")" -eq 2 ]
printf '%s\n' 'build.sh smoke tests passed'
