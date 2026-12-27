"""現在のブランチまたは指定された作業ブランチ名を検査する。"""
import re
import subprocess
import sys

PATTERN = re.compile(
    r"(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert|investigate)/"
    r"[a-z0-9]+(?:-[a-z0-9]+)*"
)

if __name__ == "__main__":
    args = sys.argv[1:]
    change = args[:1] == ["--change"]
    if change:
        args = args[1:]
    if len(args) > 1:
        sys.exit("使い方: python3 .template/scripts/branch_name.py [--change] [作業ブランチ名]")
    name = args[0] if args else subprocess.check_output(
        ["git", "branch", "--show-current"], text=True
    ).rstrip("\n")
    if not name:
        sys.exit("ブランチ未指定または detached HEAD です。")
    if change and name.startswith("investigate/"):
        sys.exit("調査専用ブランチです。変更目的に合わせて改名してください。")
    if not PATTERN.fullmatch(name):
        sys.exit("作業ブランチは type/short-description 形式です。例: fix/login-error")
    print(name)
