"""PR の送信前と CI で共用する Conventional Commits の件名検査。"""
import re
import sys

PATTERN = re.compile(
    r'(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)'
    r'(?:\([^()\s]+\))?!?: \S[^\r\n]*'
)


def valid(title):
    return PATTERN.fullmatch(title) is not None


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('使い方: python3 .template/scripts/pr_title.py "type(scope): 要約"')
    if not valid(sys.argv[1]):
        sys.exit('PR タイトルは「fix(parser): 空入力を扱う」の形式にしてください。scope は任意です。')
