"""テンプレート更新の着手時に、対象リポジトリの main だけを同期する。"""
import os
from pathlib import Path
import subprocess
import sys


def git(root, *args):
    try:
        return subprocess.check_output(
            ["git", "-C", root, *args], stderr=subprocess.PIPE
        ).decode(errors="surrogateescape").rstrip("\n")
    except subprocess.CalledProcessError:
        # 認証情報を含む可能性がある URL やエラー出力は表示しない。
        sys.exit(f"main の同期を中止しました。git {args[0]} の実行に失敗しました。")


def main_worktree():
    records = git(".", "worktree", "list", "--porcelain", "-z").split("\0\0")
    paths = [Path(record.split("\0", 1)[0].removeprefix("worktree "))
             for record in records if "branch refs/heads/main" in record.split("\0")]
    if len(paths) != 1:
        sys.exit("ローカル main の作業ツリーを一意に特定できません。")
    root = paths[0]
    if not root.is_dir() or not os.path.samefile(
        git(".", "rev-parse", "--path-format=absolute", "--git-common-dir"),
        git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"),
    ):
        sys.exit("main の作業ツリーを確認できません。")
    return root


def check_clean(root):
    if git(root, "symbolic-ref", "HEAD") != "refs/heads/main":
        sys.exit("対象のブランチが main から変わりました。")
    directory = Path(git(root, "rev-parse", "--absolute-git-dir"))
    for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_START",
                   "rebase-apply", "rebase-merge", "sequencer"):
        if (directory / marker).exists():
            sys.exit(f"main で Git 操作が進行中です（{marker}）。")
    changes = git(root, "status", "--porcelain=v1", "--untracked-files=all",
                  "--ignore-submodules=none")
    if changes:
        print(changes)
        sys.exit("main に未コミットの変更があります。変更の扱いと更新方針をユーザーに確認してください。")
    return git(root, "rev-parse", "HEAD")


def sync_main():
    root = main_worktree()
    before = check_clean(root)
    remote = git(root, "for-each-ref", "--format=%(upstream:remotename)", "refs/heads/main")
    if (remote not in git(root, "remote").splitlines() or remote.startswith("-")
            or git(root, "config", "--get-all", "branch.main.merge") != "refs/heads/main"):
        sys.exit("main の追跡先がリモートの main か確認してください。")
    # 別の fetch が書き換え得る FETCH_HEAD には依存しない。
    tracking = f"refs/remotes/{remote}/main"
    git(root, "fetch", "--no-tags", "--no-recurse-submodules", "--no-write-fetch-head",
        remote, f"+refs/heads/main:{tracking}")
    incoming = git(root, "rev-parse", "--verify", tracking)
    local = git(root, "log", "--format=%h", "--name-status", f"{incoming}..{before}")
    if local:
        print(local)
        sys.exit("main にローカル固有のコミットがあります。変更の扱いと更新方針をユーザーに確認してください。")
    if check_clean(root) != before:
        sys.exit("取得中に main の先端が変わりました。")
    if before != incoming:
        # 再通信で別の版を取り込まないよう、取得して検査したコミットに固定する。
        git(root, "pull", "--ff-only", "--no-rebase", "--no-autostash",
            "--no-recurse-submodules", ".", incoming)
        if check_clean(root) != incoming:
            sys.exit("同期後の main の先端が取得したコミットと一致しません。")
    print(f"main 同期済み {before[:12]} -> {incoming[:12]}")


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("対象リポジトリで引数なしで実行してください。")
    try:
        sync_main()
    except OSError:
        sys.exit("main の同期に必要な Git または作業ツリーを確認できません。")
