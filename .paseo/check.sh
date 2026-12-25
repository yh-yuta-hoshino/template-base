#!/bin/sh
set -eu
case "${1:---compact}" in
    --compact) mode=--compact ;;
    --verbose) mode= ;;
    *) echo '使い方: sh .paseo/check.sh [--compact|--verbose]' >&2; exit 2 ;;
esac
git --no-pager diff --check
git --no-pager diff --cached --check
sh .template/scripts/template-check.sh
exec sh .template/scripts/project.sh check "$mode"
