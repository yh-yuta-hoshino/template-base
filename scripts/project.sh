#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
fail() { printf '%s\n' "$1" >&2; exit 1; }
state=$(sed -n 's/^状態: //p' docs/PROJECT.md)
case "$state" in
  未着手|初期化中|移行中|開発中) ;;
  *) fail 'docs/PROJECT.md の状態行を一つだけ指定してください。' ;;
esac
printf '状態: %s\n' "$state"
case "${1:-status}" in
  status) exit 0 ;;
  check)
    if [ "$state" != 開発中 ] && [ ! -f scripts/test.sh ]; then
      printf '%s\n' 'プロジェクトのテストは未設定です。初期化は完了していません。'
      exit 0
    fi ;;
  verify) ;;
  *) fail '使い方: sh scripts/project.sh [status|check|verify] [--compact]' ;;
esac
if [ "$state" = 開発中 ] || [ "$1" = verify ]; then
  [ -s README.md ] || fail 'README.md が必要です。'
  if grep -q '^# 個人開発用テンプレート$' README.md; then
    fail 'README.md を派生先の手順に更新してください。'
  fi
  for section in '目的と利用者' '最初の完成条件' '制約と判断' '検証と次の作業'; do
    awk -v heading="## $section" '
      /^## / { active = ($0 == heading); next }
      active && !/^[[:space:]]*(<!--|$)/ { found = 1 }
      END { exit !found }
    ' docs/PROJECT.md || fail "未記入の項目: $section"
  done
fi
[ -s scripts/test.sh ] && grep -Eq '^[[:space:]]*[^#[:space:]]' scripts/test.sh ||
  fail 'scripts/test.sh に実際のテストコマンドを設定してください。'
if [ "${2:-}" = --compact ]; then
    # 標準エラーと標準入力はそのまま渡し、失敗時は標準出力も全件返す。
    exec python3 -c '
import shutil
import subprocess
import sys
import tempfile

with tempfile.TemporaryFile() as log:
    result = subprocess.run(["sh", "scripts/test.sh"], stdout=log)
    size = log.tell()
    start = max(0, size - 1200) if result.returncode == 0 else 0
    log.seek(start)
    if start:
        print(f"テスト終了コード 0。標準出力の先頭 {start} バイトを省略", flush=True)
        sys.stdout.buffer.write(log.read().decode("utf-8", "replace").encode("utf-8"))
    else:
        shutil.copyfileobj(log, sys.stdout.buffer)
    sys.exit(result.returncode if result.returncode >= 0 else 128 - result.returncode)
'
fi
exec sh scripts/test.sh
