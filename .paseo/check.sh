#!/bin/sh
set -eu

# 一方で失敗しても両方の診断を表示する。
result=0
printf '%s\n' '未ステージの変更'
git --no-pager diff --check || result=1
printf '%s\n' 'ステージ済みの変更'
git --no-pager diff --cached --check || result=1
[ "$result" -eq 0 ] || exit "$result"

# プロジェクトの静的解析やテストはここに追加する。
printf '%s\n' '差分の検査が完了しました。'
