#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sh scripts/doctor.sh
git status --short --branch
sh scripts/project.sh status
sh scripts/template-check.sh
if [ -L .paseo ] || [ -L .paseo/tmp ]; then
    echo '一時領域のリンクを確認してください' >&2
    exit 1
fi
mkdir -p .paseo/tmp
# 派生先で必要な依存準備は、再実行できる形でここに追加する。
