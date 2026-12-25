"""現在のブランチまたは指定された作業ブランチ名を検査する。"""
import re
import subprocess
import sys

PATTERN = re.compile(
    r"(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)/"
    r"[a-z0-9]+(?:-[a-z0-9]+)*"
)

if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("使い方: python3 .template/scripts/branch_name.py [作業ブランチ名]")
    name = sys.argv[1] if len(sys.argv) == 2 else subprocess.check_output(
        ["git", "branch", "--show-current"], text=True
    ).rstrip("\n")
    if not name:
        sys.exit("ブランチ未指定または detached HEAD です。")
    if not PATTERN.fullmatch(name):
        sys.exit("作業ブランチは type/short-description 形式です。例: fix/login-error")
    print(name)
