#!/bin/sh
set -eu
case "$0" in */*) cd "${0%/*}/.." ;; *) exit 2 ;; esac
failed=0
for tool in git python3 sh sed awk grep dirname mkdir rmdir; do
    if command -v "$tool" >/dev/null 2>&1; then
        printf 'OK %s\n' "$tool"
    else
        printf '不足: %s\n' "$tool" >&2
        failed=1
    fi
done
if command -v python3 >/dev/null 2>&1; then
    if ! python3 -c 'import sys; print(sys.version.split()[0]); sys.exit(sys.version_info < (3,9))'; then
        echo 'Python 3.9 以上が必要です' >&2
        failed=1
    fi
fi
if command -v git >/dev/null 2>&1; then
    git --version
    if [ "$(git rev-parse --is-inside-work-tree 2>/dev/null)" != true ]; then
        echo 'Git の作業ツリー内で実行してください' >&2
        failed=1
    fi
    if ! git var GIT_AUTHOR_IDENT >/dev/null 2>&1 || ! git var GIT_COMMITTER_IDENT >/dev/null 2>&1; then
        echo '注意: コミットする場合は Git の作者・コミッター設定を確認してください' >&2
    fi
fi
for tool in gh ruby; do
    command -v "$tool" >/dev/null 2>&1 || printf '任意ツール未検出: %s\n' "$tool"
done
exit "$failed"
