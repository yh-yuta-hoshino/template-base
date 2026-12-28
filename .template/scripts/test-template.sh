#!/bin/sh
# テンプレート元で実行する。テスト用リポジトリだけを変更する。
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GIT_AUTHOR_NAME=Test GIT_AUTHOR_EMAIL=test@example.org
export GIT_COMMITTER_NAME=Test GIT_COMMITTER_EMAIL=test@example.org
# 基本前提だけを表示し、未記入のまま初期化を完了させない。
(
    mkdir -p "$tmp/context/.template/docs" "$tmp/context/.template/scripts"
    cp .template/scripts/project.sh .template/scripts/project.py "$tmp/context/.template/scripts/"
    cd "$tmp/context"
    record=.template/docs/PROJECT.md
    printf '%s\n' '状態: 初期化中' '## 基本前提' '<!--' '記入例' '状態: 開発中' '-->' > "$record"
    echo '利用方法' > README.md
    if sh .template/scripts/project.sh verify > "$tmp/error" 2>&1; then exit 1; fi
    grep -Fxq '未記入の項目: 基本前提' "$tmp/error"
    printf '%s\n' 'Git Sync で運用' '## 制約と判断' '表示対象外' >> "$record"
    test "$(sh .template/scripts/project.sh status)" = '状態: 初期化中
基本前提:
Git Sync で運用'
    test "$(sh .template/scripts/project.sh status --state-only)" = '状態: 初期化中'
    echo '状態: ' >> "$record"
    if sh .template/scripts/project.sh status 2>/dev/null; then exit 1; fi
    echo '状態: 開発中' > "$record"
    sh .template/scripts/project.sh status > "$tmp/status"
    grep -q '^基本前提: 未記入' "$tmp/status"
    for heading in 基本前提 目的と利用者 最初の完成条件 制約と判断 検証と次の作業; do
        printf '## %s\n本文 <!-- 補足 -->\n' "$heading" >> "$record"
    done
    mkdir scripts
    echo 'exit 1' >scripts/test.sh
    echo 'exit 0' >scripts/test-local.sh
    sh .template/scripts/project.sh verify --compact
)
# 更新依頼時だけ、派生先の別作業ツリーにある main を同期する。
(
    sync=$PWD/.template/scripts/sync_main.py
    upstream="$tmp/upstream"
    main="$tmp/local main"
    git init -q -b main "$upstream"
    echo old > "$upstream/paseo.json"
    git -C "$upstream" add paseo.json
    git -C "$upstream" commit -qm base
    git clone -q -o project "$upstream" "$main"
    git -C "$main" worktree add -q -b feat/update "$tmp/update"
    cd "$tmp/update"
    echo work > paseo.json
    base=$(git rev-parse HEAD)
    echo new > "$upstream/paseo.json"
    git -C "$upstream" commit -qam update

    expect_stop() {
        if python3 "$sync" > "$tmp/reason" 2>&1; then exit 1; fi
        grep -Fq "$1" "$tmp/reason"
        test "$(git rev-parse main)" = "$2"
    }
    echo keep > "$main/other"
    expect_stop '?? other' "$base"
    test "$(cat "$main/other")" = keep
    rm "$main/other"
    echo local > "$main/paseo.json"
    expect_stop ' M paseo.json' "$base"
    git -C "$main" add paseo.json
    expect_stop 'M  paseo.json' "$base"
    test "$(git rev-parse project/main)" = "$base"
    test "$(git -C "$main" show :paseo.json)" = local
    git -C "$main" restore --source=HEAD --staged --worktree paseo.json

    python3 "$sync"
    python3 "$sync"
    test "$(git rev-parse main)" = "$(git -C "$upstream" rev-parse HEAD)"
    test "$(cat "$main/paseo.json")" = new
    test "$(git rev-parse HEAD)" = "$base"
    test "$(cat paseo.json)" = work

    echo mine > "$main/paseo.json"
    git -C "$main" commit -qam local
    ahead=$(git rev-parse main)
    expect_stop 'ローカル固有' "$ahead"
    echo latest > "$upstream/paseo.json"
    git -C "$upstream" commit -qam diverged
    expect_stop 'ローカル固有' "$ahead"
    test "$(cat "$main/paseo.json")" = mine
    git -C "$main" remote set-url project "$tmp/missing"
    expect_stop 'git fetch' "$ahead"
    git -C "$main" config branch.main.merge refs/heads/other
    expect_stop '追跡先' "$ahead"
    git -C "$main" branch --unset-upstream
    expect_stop '追跡先' "$ahead"
    git -C "$main" switch -q --detach
    expect_stop '一意に特定できません' "$ahead"
)
git clone -q --no-local . "$tmp/source"
git clone -q --no-local . "$tmp/project"
src=$tmp/source
dst=$tmp/project
# Paseo 本体なしで、別の Git 作業ツリーから登録した入口を検証する。
git -C "$src" worktree add -q -b feat/check-paseo "$tmp/work"
(
    cd "$tmp/work"
    python3 - <<'PY'
import json
import subprocess
from pathlib import Path

path = Path("paseo.json")
original = path.read_bytes()
config = json.loads(original)
assert not any(line.strip() and not line.lstrip().startswith("#")
               for line in Path(".worktreeinclude").read_text().splitlines())
assert config["worktree"]["setup"] == "sh .paseo/setup.sh"
assert config["worktree"]["teardown"] == "sh .template/scripts/cleanup.sh"
for args in (["sh", ".paseo/setup.sh"], ["python3", ".template/scripts/branch_name.py"],
             ["sh", ".template/scripts/cleanup.sh"]):
    subprocess.run(args, check=True)
    assert Path(".paseo/tmp").is_dir() == ("cleanup" not in args[-1])
branch = ["python3", ".template/scripts/branch_name.py"]
subprocess.run(branch + ["investigate/login-error"], check=True)
subprocess.run(branch + ["--change", "fix/login-error"], check=True)
assert subprocess.run(branch + ["--change", "investigate/login-error"],
                      capture_output=True).returncode == 1
for name in ("investigate/", "investigate/a--b", "main", "feature/a", "feat/A", "fix/a--b", "fix/a/b", "docs/"):
    assert subprocess.run(["python3", ".template/scripts/branch_name.py", name],
                          capture_output=True).returncode == 1
for group, key, value in (
    ("metadataGeneration", "branchName", {"instructions": " "}),
    ("worktree", "setup", ["sh missing.sh"]),
    ("worktree", "teardown", []),
    ("scripts", "check", {"command": " "}),
    ("scripts", "check", {"command": "sh .paseo/missing.sh --compact"}),
    ("scripts", "verify", {"command": "python3 .template/scripts/missing.py verify"}),
    ("scripts", "check", {"command": "sh ../outside.sh"}),
    ("scripts", "dev", {"type": "unknown", "command": "true"}),
    ("scripts", "dev", {"type": "service", "command": "true", "port": 65536}),
):
    data = json.loads(original)
    data[group][key] = value
    path.write_text(json.dumps(data))
    result = subprocess.run(["sh", ".template/scripts/template-check.sh"], capture_output=True)
    assert result.returncode and b"Paseo" in result.stderr, (group, key, result)
path.write_bytes(original)
PY
)
git -C "$src" worktree remove "$tmp/work"
git init -q "$tmp/legacy"
echo '# Existing' > "$tmp/legacy/README.md"
echo 'local' > "$tmp/legacy/AGENTS.md"
ln -s README.md "$tmp/legacy/paseo.json"
sh "$src/.template/scripts/adopt.sh" "$tmp/legacy" > "$tmp/plan"
sh "$src/.template/scripts/adopt.sh" "$tmp/legacy" --compact > "$tmp/short"
grep -Fxq "MERGE AGENTS.md" "$tmp/short"
grep -Fxq "CONFLICT paseo.json" "$tmp/short"
grep -q "^省略件数 " "$tmp/short"
if grep -Eq "^(KEEP|SKIP) " "$tmp/short"; then exit 1; fi
grep -Fxq 'MERGE AGENTS.md' "$tmp/plan"
grep -Fxq 'KEEP README.md' "$tmp/plan"
grep -Fxq 'ADD .template/scripts/project.sh' "$tmp/plan"
grep -Fxq 'CONFLICT paseo.json' "$tmp/plan"
grep -Fxq 'SKIP .github/dependabot.yml' "$tmp/plan"
test "$(cat "$tmp/legacy/AGENTS.md")" = local
test ! -e "$tmp/legacy/scripts"
if sh "$src/.template/scripts/upgrade.sh" "$dst" 2>/dev/null; then exit 1; fi
python3 - "$dst" "$(git rev-parse HEAD)" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
settings = root / "paseo.json"
config = json.loads(settings.read_text())
config["scripts"]["custom"] = {"type": "service", "command": "custom-server"}
settings.write_text(json.dumps(config))
record = root / ".template/state.json"
data = json.loads(record.read_text())
data.update(sourceCommit=sys.argv[2], installationMode="adoption")
record.write_text(json.dumps(data))
project = root / ".template/docs/PROJECT.md"
project.write_text(project.read_text().replace("状態: 未着手", "状態: 移行中"))
PY
sh "$dst/.template/scripts/template-check.sh"
echo 'local' >> "$dst/AGENTS.md"
echo 'local' >> "$dst/README.md"
echo 'local' >> "$dst/.template/docs/SETUP.md"
echo 'remote' >> "$src/AGENTS.md"
echo 'remote' >> "$src/README.md"
echo 'remote' >> "$src/.gitignore"
sed -i '1i remote' "$src/.template/docs/SETUP.md"
git -C "$src" commit -qam 'docs: テスト用の変更を作成する'
git -C "$dst" diff --binary > "$tmp/before"
result=0
sh "$src/.template/scripts/upgrade.sh" "$dst" > "$tmp/plan" || result=$?
test "$result" = 2
result=0
sh "$src/.template/scripts/upgrade.sh" "$dst" --compact > "$tmp/short" || result=$?
test "$result" = 2
grep -Fxq "CONFLICT AGENTS.md" "$tmp/short"
grep -Fxq "UPDATE .gitignore" "$tmp/short"
if grep -Eq "^(KEEP|SKIP) " "$tmp/short"; then exit 1; fi
grep -Fxq 'CONFLICT AGENTS.md' "$tmp/plan"
grep -Fxq 'MERGE .template/docs/SETUP.md' "$tmp/plan"
grep -Fxq 'KEEP README.md' "$tmp/plan"
grep -Fxq 'UPDATE .gitignore' "$tmp/plan"
git -C "$dst" diff --binary > "$tmp/after"
cmp "$tmp/before" "$tmp/after"
cp "$src/AGENTS.md" "$dst/AGENTS.md"
sh "$src/.template/scripts/upgrade.sh" "$dst" > "$tmp/plan"
grep -Fxq 'KEEP AGENTS.md' "$tmp/plan"
grep -q custom-server "$dst/paseo.json"
# 比較は通常表示でも省略表示でも、設定の更新案だけを示す。
if grep -q '^NOTE paseo.json' "$tmp/plan"; then exit 1; fi
cp "$src/paseo.json" "$tmp/original"
cp "$tmp/original" "$dst/paseo.json"
echo >> "$src/paseo.json"
git -C "$src" commit -qam 'test: Paseo 設定の更新を模擬する'
sh "$src/.template/scripts/upgrade.sh" "$dst" --compact > "$tmp/short"
grep -Fxq 'UPDATE paseo.json' "$tmp/short"
if grep -q '^NOTE paseo.json' "$tmp/short"; then exit 1; fi
cmp "$tmp/original" "$dst/paseo.json"
sh "$dst/.template/scripts/template-check.sh"
rm "$dst/paseo.json"
if sh "$dst/.template/scripts/template-check.sh" 2>/dev/null; then exit 1; fi
python3 - "$dst" <<'PY'
import json
import subprocess
import sys
from pathlib import Path
root = Path(sys.argv[1])
state = root / ".template/state.json"
data = json.loads(state.read_text())
data.pop("sourceUrl", None)
for url in [None, "", "file:///tmp/test", "https://user:secret@example.org/a/b",
            "https://example.org/a/b?token=secret", "https://example.org/../b",
            "https://example.org/a/b.git", "git@example.org:a/b.git", "ssh://git@example.org:2222/a/b"]:
    if url is not None:
        data["sourceUrl"] = url
    state.write_text(json.dumps(data))
    result = subprocess.run([sys.executable, ".template/scripts/template.py", "source-url"],
                            cwd=root, capture_output=True, text=True)
    if url in ("https://example.org/a/b.git", "git@example.org:a/b.git", "ssh://git@example.org:2222/a/b"):
        assert result.returncode == 0 and result.stdout.strip() == url
    else:
        assert result.returncode != 0 and not result.stdout and "secret" not in result.stderr
PY

# セットアップと終了処理は再実行でき、他のファイルを巻き込まない。
(
    cd "$src"
    sh .paseo/setup.sh
    sh .paseo/setup.sh
    test -d .paseo/tmp
    echo keep > .paseo/tmp/.keep
    sh .template/scripts/cleanup.sh
    test "$(cat .paseo/tmp/.keep)" = keep
    rm .paseo/tmp/.keep
    sh .template/scripts/cleanup.sh
    sh .template/scripts/cleanup.sh
    test ! -e .paseo/tmp
    ln -s "$tmp/legacy" .paseo/tmp
    if sh .template/scripts/cleanup.sh; then exit 1; fi
    if sh .template/scripts/setup.sh; then exit 1; fi
    test -f "$tmp/legacy/README.md"
)

# テスト出力の短縮は成功時の標準出力だけに適用する。
(
    cd "$src"
    mkdir -p scripts
    cat >scripts/test.sh <<'TEST'
echo BEGIN
python3 -c 'print("x" * 5000)'
echo END
echo diagnostic >&2
exit "${TEST_EXIT:-0}"
TEST
    sh .template/scripts/project.sh check > "$tmp/full" 2>"$tmp/err"
    sh .template/scripts/project.sh check --compact > "$tmp/short" 2>"$tmp/short-err"
    cmp "$tmp/err" "$tmp/short-err"
    grep -Fxq END "$tmp/short"
    if grep -Fx BEGIN "$tmp/short"; then exit 1; fi
    result=0
    TEST_EXIT=17 sh .template/scripts/project.sh check --compact > "$tmp/failed" 2>"$tmp/fail-err" || result=$?
    test "$result" = 17
    cmp "$tmp/full" "$tmp/failed"
    cmp "$tmp/err" "$tmp/fail-err"
)

# 旧版の互換動作は上で検査。短時間の検査を設定したら全体検査と分離する。
(
    cd "$src"
    echo 'echo local >> "$TRACE"' >scripts/test-local.sh
    echo 'echo ci >> "$TRACE"' >scripts/test.sh
    export TRACE="$tmp/trace"
    sh .template/scripts/project.sh check --compact
    sh .template/scripts/project.sh ci
    printf 'local\nci\n' > "$tmp/expected"
    cmp "$tmp/expected" "$TRACE"
    echo 'exit 9' > scripts/test-local.sh
    result=0
    sh .template/scripts/project.sh check --compact || result=$?
    test "$result" = 9
    sh .template/scripts/project.sh ci
    echo 'exit 8' > scripts/test.sh
    result=0
    sh .template/scripts/project.sh ci || result=$?
    test "$result" = 8
    mv scripts/test-local.sh scripts/disabled
    ln -s missing scripts/test-local.sh
    if sh .template/scripts/project.sh check; then exit 1; fi
    rm scripts/test-local.sh
    echo '# empty' >scripts/test-local.sh
    if sh .template/scripts/project.sh check; then exit 1; fi
)

# PR にはマージ・取り消しコミットの例外を適用しない。
for title in 'fix: 入力を検証する' 'feat(api)!: 旧形式を廃止する' 'ci: Bump actions/checkout'; do
    python3 .template/scripts/pr_title.py "$title"
done
for title in '接頭辞なし' 'Merge branch main' 'Revert "fix: test"' 'fix: ' 'fix:missing space'; do
    if python3 .template/scripts/pr_title.py "$title" 2>/dev/null; then exit 1; fi
done

# 同じ履歴でも PR タイトルとコミット件名では例外が異なる。
(
    checker=$PWD/.template/scripts/check_history.py
    git init -q "$tmp/history"
    cd "$tmp/history"
    git commit -q --allow-empty -m '対象外の古い件名'
    export BASE HEAD_SHA TITLE GITHUB_EVENT_NAME
    BASE=$(git rev-parse HEAD)
    git commit -q --allow-empty -m 'Revert "fix: テスト"'
    HEAD_SHA=$(git rev-parse HEAD)
    TITLE='fix: テスト'
    GITHUB_EVENT_NAME=pull_request
    python3 -B "$checker"
    TITLE='Revert "fix: テスト"'
    if python3 -B "$checker" > "$tmp/error"; then exit 1; fi
    grep -q '^::error::PR タイトル' "$tmp/error"
    GITHUB_EVENT_NAME=push
    python3 -B "$checker"
    git checkout -q -b side "$BASE"
    git commit -q --allow-empty -m 'docs: 記録を追記する'
    git checkout -q --detach "$HEAD_SHA"
    git merge -q --no-ff -m 'Merge branch side' side
    HEAD_SHA=$(git rev-parse HEAD)
    python3 -B "$checker"
    git commit -q --allow-empty -m 'Merge と書いただけの通常コミット'
    git commit -q --allow-empty -m 'fix: 新しい件名'
    HEAD_SHA=$(git rev-parse HEAD)
    if python3 -B "$checker" > "$tmp/error"; then exit 1; fi
    grep -q '^::error::コミット ' "$tmp/error"
    BASE=0000000000000000000000000000000000000000
    python3 -B "$checker"
    printf 'trailing space \n' > example
    git add example
    git commit -qm 'test: 末尾空白を追加する'
    HEAD_SHA=$(git rev-parse HEAD)
    if python3 -B "$checker" > "$tmp/error"; then exit 1; fi
    grep -q 'example:1:' "$tmp/error"
)

# 共通スキルの破損は検出し、派生先独自のスキルは保持する。
(
    cd "$tmp/project"
    git show HEAD:paseo.json >paseo.json
    git show HEAD:.template/state.json >.template/state.json
    git show HEAD:.template/docs/PROJECT.md >.template/docs/PROJECT.md
    mkdir -p .agents/skills/custom-check
    printf '%s\n' --- 'name: custom-check' 'description: local' --- 'Local check' >.agents/skills/custom-check/SKILL.md
    sh .template/scripts/template-check.sh
    echo '| 固有の検査 | `$custom-check` | 確認結果 |' >>.template/docs/SKILLS.md
    sh .template/scripts/template-check.sh
    skill=.agents/skills/bootstrap/SKILL.md
    for edit in 's/name: bootstrap/name: other/' 's/^description:.*/description: /' 's/BOOTSTRAP.md/missing.md/'; do
        git show "HEAD:$skill" | sed "$edit" >"$skill"
        if sh .template/scripts/template-check.sh >/dev/null 2>&1; then exit 1; fi
    done
)

# 一括取得がバイト列を保持し、上流のリンクや欠落を見逃さない。
python3 -B - "$tmp" <<'PYTHON'
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

api = runpy.run_path(".template/scripts/template.py")
root = Path(sys.argv[1]) / "snapshot"
subprocess.run(["git", "init", "-q", root], check=True)
values = {"empty": b"", "bytes": b"a\n\x00b", "last": b"no newline"}
for name, data in values.items():
    (root / name).write_bytes(data)
(root / "link").symlink_to("last")
api["git"](root, "add", ".")
api["git"](root, "commit", "-qm", "test: 比較用ファイルを作成する")
assert api["read_files"](root, "HEAD", values) == values
for name in ("link", "missing"):
    try:
        api["read_files"](root, "HEAD", {name: "merge"})
    except ValueError as error:
        assert name in str(error)
    else:
        raise AssertionError(name)
with patch("subprocess.run") as run:
    run.return_value.returncode = 255
    try:
        api["merge_action"](b"a", b"b", b"c")
    except ValueError as error:
        assert "merge-file" in str(error)
    else:
        raise AssertionError("比較エラーを競合として処理")
PYTHON

# 旧版の同名ファイルを扱うのは、旧管理一覧に登録されていた場合に限る。
python3 -B - <<'PY'
import runpy
move = runpy.run_path(".template/scripts/template.py")["relocated"]
old = {"docs/PROJECT.md", "scripts/setup.sh", "CHANGELOG.md", ".paseo/README.md"}
new = {".template/docs/PROJECT.md", ".template/scripts/setup.sh", ".template/CHANGELOG.md",
       ".template/docs/PASEO.md", ".template/scripts/test.sh"}
assert move(old, new) == {
    ".template/docs/PROJECT.md": "docs/PROJECT.md",
    ".template/scripts/setup.sh": "scripts/setup.sh",
    ".template/docs/PASEO.md": ".paseo/README.md",
}
assert not move(new, new)
PY
