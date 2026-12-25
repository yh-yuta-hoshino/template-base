#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
# 派生先では、この作業ツリーが起動したリソースだけをここで停止する。
if [ -L .paseo ] || [ -L .paseo/tmp ]; then
    echo 'リンク先には触れません' >&2
    exit 1
fi
if [ -d .paseo/tmp ]; then
    if ! rmdir .paseo/tmp 2>/dev/null; then
        echo '空でないか削除できないため .paseo/tmp を保持しました' >&2
    fi
fi
