#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
usage() { echo '使い方: sh .paseo/check.sh [--compact|--verbose]' >&2; exit 2; }
[ "$#" -le 1 ] || usage
case "${1:---compact}" in
    --compact) set -- --compact ;;
    --verbose) set -- ;;
    *) usage ;;
esac
git --no-pager diff --check
git --no-pager diff --cached --check
sh .template/scripts/template-check.sh
exec sh .template/scripts/project.sh check "$@"
