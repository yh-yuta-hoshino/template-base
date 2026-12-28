"""プロジェクト記録の読み取りと、ローカル・CI のテスト選択。"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RECORD = Path(".template/docs/PROJECT.md")
SECTIONS = ("基本前提", "目的と利用者", "最初の完成条件", "制約と判断", "検証と次の作業")
FULL = Path("scripts/test.sh")
LOCAL = Path("scripts/test-local.sh")
LOG_LIMIT = 1200


def parse_record(text):
    """コメントを取り除き、状態と各見出しの有効な行を一度に集める。"""
    sections = {}
    states = []
    current = None
    for line in re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S).splitlines():
        if line.startswith("状態: "):
            states.append(line.removeprefix("状態: "))
        elif line.startswith("## "):
            current = sections.setdefault(line[3:].strip(), [])
        elif current is not None and line.strip():
            current.append(line)
    if len(states) != 1 or states[0] not in ("未着手", "初期化中", "移行中", "開発中"):
        raise ValueError(f"{RECORD} の状態行を一つだけ正しく指定してください。")
    return states[0], sections


def check_completion(sections):
    readme = Path("README.md")
    if not readme.is_file() or not readme.stat().st_size:
        raise ValueError("README.md が必要です。")
    if "# 個人開発用テンプレート" in readme.read_text(encoding="utf-8").splitlines():
        raise ValueError("README.md を派生先の手順に更新してください。")
    for heading in SECTIONS:
        if not sections.get(heading):
            raise ValueError("未記入の項目: " + heading)


def has_commands(path):
    if not path.is_file():
        return False
    with path.open("rb") as script:
        return any(line.strip() and not line.lstrip().startswith(b"#") for line in script)


def select_suite(command, state, sections):
    if state == "開発中" or command == "verify":
        check_completion(sections)
    elif not any(path.exists() or path.is_symlink() for path in (FULL, LOCAL)):
        return None
    if not has_commands(FULL):
        raise ValueError("scripts/test.sh に実際のテストコマンドを設定してください。")
    if command == "ci":
        return FULL
    if LOCAL.exists() or LOCAL.is_symlink():
        if not has_commands(LOCAL):
            raise ValueError("ローカル検査が空か読み込めません")
        return LOCAL
    print("互換動作: test-local.sh 未設定のため test.sh を実行", file=sys.stderr)
    return FULL


def run_compact(suite):
    # 標準入力と標準エラーは継承し、失敗時は標準出力も全件返す。
    with tempfile.TemporaryFile() as log:
        code = subprocess.run(["sh", suite], stdout=log).returncode
        size = log.seek(0, os.SEEK_END)
        start = max(0, size - LOG_LIMIT) if code == 0 else 0
        log.seek(start)
        if start:
            print(f"テスト終了コード 0。標準出力の先頭 {start} バイトを省略", flush=True)
            sys.stdout.buffer.write(log.read().decode("utf-8", "replace").encode("utf-8"))
        else:
            shutil.copyfileobj(log, sys.stdout.buffer)
    return code if code >= 0 else 128 - code


def main():
    parser = argparse.ArgumentParser(prog="sh .template/scripts/project.sh", allow_abbrev=False)
    parser.add_argument("command", choices=("status", "check", "verify", "ci"),
                        nargs="?", default="status")
    parser.add_argument("--state-only", action="store_true")
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args()
    if args.state_only and args.command != "status":
        parser.error("--state-only は status 専用です")

    state, sections = parse_record(RECORD.read_text(encoding="utf-8"))
    print("状態:", state, flush=True)
    if args.command == "status":
        if not args.state_only:
            lines = sections.get("基本前提")
            if lines:
                print("基本前提:", *lines, sep="\n")
            else:
                print("基本前提: 未記入（PROJECT.md と運用設定を確認してください）")
        return 0

    suite = select_suite(args.command, state, sections)
    if suite is None:
        print("プロジェクトのテストは未設定です。初期化は完了していません。")
        return 0
    print("実行:", suite, flush=True)
    if args.compact:
        return run_compact(suite)
    os.execlp("sh", "sh", str(suite))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
