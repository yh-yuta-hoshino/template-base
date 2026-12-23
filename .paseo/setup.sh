#!/bin/sh
set -eu

# 新しい作業ツリーで繰り返し実行しても既存の変更を上書きしないこと。
git rev-parse --show-toplevel
git status --short --branch
sh scripts/project.sh status

# 必要な場合は、ここにプロジェクト固有の初期化処理を追加する。
