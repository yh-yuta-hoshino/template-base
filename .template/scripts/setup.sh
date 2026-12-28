#!/bin/sh
set -eu
case "$0" in */*) cd "${0%/*}/../.." ;; *) exit 2 ;; esac
check_tmp() {
    for path in .paseo .paseo/tmp; do
        if [ -L "$path" ] || { [ -e "$path" ] && [ ! -d "$path" ]; }; then
            echo "$path はリンクのないディレクトリにしてください" >&2
            exit 1
        fi
    done
}

check_tmp
sh .template/scripts/install.sh
sh .template/scripts/doctor.sh
git status --short --branch
sh .template/scripts/project.sh status --state-only
sh .template/scripts/template-check.sh
# 派生先の依存準備後にも作成先を確認する。
check_tmp
mkdir -p .paseo/tmp
