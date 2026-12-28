"""Repository checks の件名検査と push 時の空白検査。"""
import os
import re
import subprocess
import sys

from pr_title import valid


def push_range(base, head):
    """初回 push や更新前の履歴がないときは先頭コミットに限定する。"""
    if not base.strip("0") or subprocess.run(
        ["git", "cat-file", "-e", base], stderr=subprocess.DEVNULL
    ).returncode:
        subprocess.run(["git", "diff-tree", "--root", "-p", "--check", head], check=True)
        return head + "^!"
    subprocess.run(["git", "diff", "--check", base, head], check=True)
    return base + ".." + head


def invalid_commits(revision):
    log = subprocess.check_output([
        "git", "log", "--no-merges", "-z", "--format=%H %s", revision, "--",
    ])
    for entry in log.decode("utf-8", errors="replace").split("\0"):
        if entry:
            sha, _, subject = entry.partition(" ")
            # git revert の自動生成形式はコミット件名だけで許可する。
            if not valid(subject) and not re.fullmatch(r'Revert ".*\S.*"', subject):
                yield "コミット " + sha[:12]


def main():
    event = os.environ["GITHUB_EVENT_NAME"]
    base, head = os.environ["BASE"], os.environ["HEAD_SHA"]
    failures = []
    if event == "pull_request":
        if not valid(os.environ["TITLE"]):
            failures.append("PR タイトル")
        revision = base + ".." + head
    elif event == "push":
        revision = push_range(base, head)
    else:
        sys.exit("対象外のイベントです")
    failures.extend(invalid_commits(revision))
    for label in failures:
        print(f"::error::{label} は「type(scope): 要約」の形式で記述してください。scope は省略できます。")
    return bool(failures)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
