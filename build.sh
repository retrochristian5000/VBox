#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Configure and build VirtualBox using the existing host build tools.
set -e

usage()
{
    cat <<'USAGE'
Usage: ./build.sh [configure options] [-- kmk options/targets]
       ./build.sh --reuse-config [-- kmk options/targets]

Examples:
  ./build.sh
  ./build.sh --build-debug -- -j4
  ./build.sh --reuse-config -- -j4

Run ./configure --help for configuration options.
USAGE
}

fail()
{
    printf 'build.sh: %s\n' "$*" >&2
    exit 1
}

case "$(uname -s)" in
    Darwin|Linux) ;;
    *) fail 'This wrapper supports macOS and Linux hosts.' ;;
esac

cd -- "$(dirname -- "$0")"
root=$(pwd -P)
reuse=0
case "${1-}" in
    -h|--help) usage; exit 0 ;;
    --reuse-config) reuse=1; shift ;;
esac

configure_args=()
while [ "$#" -gt 0 ] && [ "$1" != -- ]; do
    [ "$reuse" -eq 0 ] || fail 'Use -- before kmk arguments when reusing configuration.'
    case "$1" in
        -h|--help|-V|--version|selftest)
            fail 'Run configure directly for help, version or self-tests.' ;;
        --output-file-env|--output-file-env=*|--output-file-autoconfig|--output-file-autoconfig=*)
            fail 'build.sh manages env.sh and AutoConfig.kmk in the source root.' ;;
    esac
    configure_args+=("$1")
    shift
done
if [ "$#" -gt 0 ]; then
    shift
fi

if [ "$reuse" -eq 0 ]; then
    printf '%s\n' '==> Configuring VirtualBox'
    ./configure "${configure_args[@]}" \
        --output-file-env="$root/env.sh" \
        --output-file-autoconfig="$root/AutoConfig.kmk"
else
    printf '%s\n' '==> Reusing existing configuration'
fi

[ -s "$root/env.sh" ] && [ -s "$root/AutoConfig.kmk" ] \
    || fail 'Missing env.sh or AutoConfig.kmk; run ./build.sh without --reuse-config.'

printf '%s\n' '==> Loading build environment'
unset AUTOCFG KBUILD_BIN_PATH
. "$root/env.sh"
[ "${AUTOCFG-}" = "$root/AutoConfig.kmk" ] || fail 'Unexpected AutoConfig.kmk path.'
[ "${KBUILD_TARGET-}" != win ] || fail 'Windows targets require their native build environment.'
[ -n "${KBUILD_BIN_PATH-}" ] || fail 'Missing KBUILD_BIN_PATH; reconfigure the tree.'
kmk="$KBUILD_BIN_PATH/kmk"
[ -x "$kmk" ] || fail "kBuild executable not found: $kmk"

printf '%s\n' '==> Building VirtualBox'
exec "$kmk" "$@"
