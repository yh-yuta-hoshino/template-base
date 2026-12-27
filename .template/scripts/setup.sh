#!/bin/sh
set -eu
case "$0" in */*) cd "${0%/*}/../.." ;; *) exit 2 ;; esac
sh .template/scripts/install.sh
sh .template/scripts/doctor.sh
git status --short --branch
sh .template/scripts/project.sh status --state-only
sh .template/scripts/template-check.sh
if [ -L .paseo ] || [ -L .paseo/tmp ]; then
    echo '一時領域のリンクを確認してください' >&2
    exit 1
fi
mkdir -p .paseo/tmp
