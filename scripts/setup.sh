#!/bin/sh
set -eu
case "$0" in */*) cd "${0%/*}/.." ;; *) exit 2 ;; esac
sh scripts/install.sh
sh scripts/doctor.sh
git status --short --branch
sh scripts/project.sh status
sh scripts/template-check.sh
if [ -L .paseo ] || [ -L .paseo/tmp ]; then
    echo '一時領域のリンクを確認してください' >&2
    exit 1
fi
mkdir -p .paseo/tmp
