"""テンプレートの比較と検査。対象リポジトリには書き込まない。"""
import argparse
import json
import re
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ".template/manifest.json"
STATE = ".template/state.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(root, *args, data=None):
    return subprocess.check_output(["git", "-C", str(root), *args], input=data)


def manifest(data):
    obj = json.loads(data)
    require(obj["schema"] == 1 and re.fullmatch(r"\d+\.\d+\.\d+", obj["templateVersion"]),
            "管理設定の形式または版が不正です")
    for name, policy in obj["files"].items():
        require(re.fullmatch(r"[A-Za-z0-9_./-]+", name)
                and not set(name.split("/")) & {"", ".", "..", ".git"}
                and policy in ("merge", "optional", "local"), "管理対象が不正です")
    for name in (MANIFEST, STATE, "AGENTS.md"):
        require(name in obj["files"], "管理対象に不足: " + name)
    require(any(k in obj["files"] for k in ("scripts/project.sh", ".template/scripts/project.sh")), "管理対象に project.sh がありません")
    require(any(k in obj["files"] for k in ("docs/PROJECT.md", ".template/docs/PROJECT.md")), "管理対象に PROJECT.md がありません")
    return obj


def target_root(path):
    root = Path(path).resolve(strict=True)
    require(Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve() == root,
            "対象リポジトリのルートを指定してください")
    return root


def local(root, name):
    path = root
    for item in name.split("/"):
        path = path / item
        require(not path.is_symlink(), "シンボリックリンクを確認: " + name)
        if not path.exists():
            return None
        if path != root / name:
            require(path.is_dir(), "親パスがディレクトリではありません: " + name)
    require(path.is_file(), "通常ファイルではありません: " + name)
    return path.read_bytes()


def source_url(record):
    """旧版の記録と、未設定のテンプレートも受け付ける。"""
    value = record.get("sourceUrl")
    if value is None:
        return None
    message = "sourceUrl は認証情報を含まない HTTPS または Git SSH の URL にしてください"
    require(isinstance(value, str), message)
    match = re.fullmatch(
        r"(?:(?:https://|ssh://git@)([A-Za-z0-9.-]+)(?::([0-9]{1,5}))?/"
        r"|git@([A-Za-z0-9.-]+):)([A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)+)/?", value)
    require(match, message)
    host, port, ssh_host, path = match.groups()
    require(all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?", part)
                for part in (host or ssh_host).split(".")), message)
    require(port is None or 0 < int(port) <= 65535, message)
    require(not {".", ".."} & set(path.split("/")), message)
    return value


def show_source(args):
    url = source_url(json.loads(local(ROOT, STATE)))
    require(url, "テンプレート元の sourceUrl が未設定です")
    print(url)


def read_files(root, rev, names):
    """管理対象の通常ファイルを Git からまとめて取得する。"""
    entries = git(root, "ls-tree", "-z", rev, "--", *names)
    objects = {}
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        info, path = entry.split(b"\t", 1)
        mode, kind, oid = info.split()
        name = path.decode()
        require(mode in (b"100644", b"100755") and kind == b"blob",
                "テンプレート元の通常ファイルを確認: " + name)
        objects[name] = oid
    missing = names.keys() - objects.keys()
    require(not missing, "テンプレート元に不足: " + ", ".join(sorted(missing)))

    # 改行を含む内容もバイト長で区切り、取得失敗と空ファイルを区別する。
    request = b"".join(objects[name] + b"\n" for name in names)
    stream = BytesIO(git(root, "cat-file", "--batch", data=request))
    contents = {}
    for name in names:
        header = stream.readline().split()
        require(len(header) == 3 and header[:2] == [objects[name], b"blob"],
                "テンプレート元の読み込み失敗: " + name)
        contents[name] = stream.read(int(header[2]))
        require(stream.read(1) == b"\n", "テンプレート元の内容が不完全: " + name)
    return contents


class Snapshot:
    def __init__(self, root, rev):
        config = manifest(git(root, "show", rev + ":" + MANIFEST))
        self.rev = rev
        self.version = config["templateVersion"]
        self.policies = config["files"]
        self.contents = read_files(root, rev, self.policies)

    @property
    def url(self):
        return source_url(json.loads(self.contents[STATE]))


def source(root):
    require(not git(root, "status", "--porcelain"), "変更のないテンプレートを指定してください")
    rev = git(root, "rev-parse", "HEAD").decode().strip()
    current = Snapshot(root, rev)
    print("sourceUrl:", current.url or "未設定")
    print("templateVersion:", current.version, "sourceCommit:", rev)
    return current


def report(args, action, name):
    if args.compact and action in ("KEEP", "SKIP"):
        args.omitted[action] += 1
    else:
        print(action, name)


def adopt(args):
    target = target_root(args.target)
    require(target != ROOT, "テンプレート自身には導入できません")
    new = source(ROOT)
    for name, policy in new.policies.items():
        try:
            current = local(target, name)
        except ValueError:
            print("CONFLICT", name)
            continue
        incoming = new.contents[name]
        if current is None:
            action = "SKIP" if policy == "optional" else "ADD"
        elif current == incoming or policy == "local":
            action = "KEEP"
        else:
            action = "MERGE"
        report(args, action, name)


def installation(root, config):
    data = json.loads(local(root, STATE))
    require(data["templateVersion"] == config["templateVersion"], "導入版と管理設定が不一致です")
    require(data["installationMode"] in ("bootstrap", "adoption"), "導入方法が不正です")
    if not source_url(data):
        print("注意: テンプレート元の sourceUrl が未設定です")
    rev = data["sourceCommit"]
    if rev is None:
        require(data["installationMode"] == "bootstrap", "既存への導入元が未記録です")
        print("注意: 導入元が未確定のため三者比較はできません")
    else:
        require(re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", rev), "導入元の ID が不正です")
    return data


def check_skills(config):
    # 共通スキルの書式だけを検査する。任意の YAML を解析・実行しない。
    catalog = local(ROOT, ".template/docs/SKILLS.md").decode()
    _, start, rest = catalog.partition("<!-- common-skills -->")
    table, end, _ = rest.partition("<!-- /common-skills -->")
    require(start and end, "共通スキル一覧の区切りを確認してください")
    names = set(re.findall(r"^\| .*? \| \x60\$([a-z0-9-]+)\b", table, re.M))
    require(names, "スキル一覧に呼び出し例がありません")
    for name in names:
        path = f".agents/skills/{name}/SKILL.md"
        require(config["files"].get(path) == "merge", "共通スキルの登録漏れ: " + name)
    for path in config["files"]:
        if not path.startswith(".agents/skills/") or not path.endswith("/SKILL.md"):
            continue
        name = path.split("/")[2]
        require(name in names and len(name) <= 64 and
                re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name), "一覧または名前を確認: " + path)
        lines = local(ROOT, path).decode().splitlines()
        require(len(lines) >= 5 and lines[0] == "---" and lines[1] == "name: " + name
                and lines[2].startswith("description: ") and lines[2][13:].strip()
                and lines[3] == "---" and any(line.strip() for line in lines[4:]),
                "共通スキルの名前、説明、本文を確認: " + path)
        for link in re.findall(r"\]\(([^)]+)\)", "\n".join(lines[4:])):
            target = link.split("#", 1)[0]
            if target and not target.startswith(("https://", "http://")):
                dest = (ROOT / path).parent.joinpath(target).resolve()
                require(ROOT in dest.parents and dest.is_file(), "参照先を確認: " + path)


def check_command(command, *, hook=False):
    """単純なスクリプト呼び出しだけを静的に確認する。"""
    match = re.fullmatch(
        r"(?:(sh|python3)\s+)?([\w./-]+\.(?:sh|py))(?:\s+[\w./-]+)*", command.strip())
    if not match:
        return
    interpreter, path = match.groups()
    # 派生先の scripts には PATH 上のツールや絶対パスの指定もある。
    if not hook and (path.startswith("/") or (not interpreter and "/" not in path)):
        return
    require(not path.startswith("/") and ".." not in path.split("/")
            and local(ROOT, path), "Paseo の参照先を確認: " + path)


def check_paseo():
    raw = local(ROOT, "paseo.json")
    require(raw and len(raw) <= 262144, "paseo.json は空でない 256 KiB 以下のファイルにしてください")
    config = json.loads(raw)

    def text(value):
        return isinstance(value, str) and value.strip()

    for key in ("title", "branchName", "commitMessage", "pullRequest"):
        require(text(config["metadataGeneration"][key]["instructions"]),
                "Paseo の生成指示が空です: " + key)
    for key in ("setup", "teardown"):
        commands = config["worktree"][key]
        if isinstance(commands, str):
            commands = [commands]
        require(isinstance(commands, list) and commands and all(map(text, commands)),
                "Paseo の処理を確認: " + key)
        for command in commands:
            check_command(command, hook=True)
    scripts = config.get("scripts")
    require(isinstance(scripts, dict), "Paseo の scripts を確認してください")
    for name in ("check", "verify", "project-status", "template-check", "doctor", "setup",
                 "cleanup", "branch-check", "check-verbose"):
        require(name in scripts, "Paseo の項目が不足: " + name)
    for name, item in scripts.items():
        require(isinstance(item, dict) and text(item.get("command"))
                and item.get("type", "script") in ("script", "service"),
                "Paseo のコマンドまたは種別を確認: " + name)
        check_command(item["command"])
        if item.get("type") == "service" and "port" in item:
            require(type(item["port"]) is int and 1 <= item["port"] <= 65535,
                    "Paseo のサービスのポートを確認: " + name)


def check(args):
    config = manifest(local(ROOT, MANIFEST))
    missing = [name for name, policy in config["files"].items()
               if policy != "optional" and not local(ROOT, name)]
    require(not missing, "不足または空: " + ", ".join(missing))
    for path in (".template/scripts/project.sh", ".template/scripts/project.py",
                 ".template/docs/PROJECT.md"):
        require(path in config["files"], "現行の管理対象に不足: " + path)
    check_skills(config)
    data = installation(ROOT, config)
    text = local(ROOT, ".template/docs/PROJECT.md").decode()
    from project import parse_record
    state, _ = parse_record(text)
    if state == "移行中":
        require(data["installationMode"] == "adoption", "移行中は adoption を記録してください")
    if state == "開発中":
        require(local(ROOT, "scripts/test.sh"), "scripts/test.sh が必要です")
    check_paseo()
    print("管理設定と必須ファイルを確認しました。状態:", state)


def relocated(old, new):
    """旧版で管理していたパスに限り、新しい管理先と対応付ける。"""
    result = {}
    for path in old:
        if path in new or path == "CHANGELOG.md":
            continue
        if path == ".paseo/README.md":
            dest = ".template/docs/PASEO.md"
        elif path.startswith(("docs/", "scripts/")):
            dest = ".template/" + path
        else:
            continue
        if dest in new and dest not in old:
            result[dest] = path
    return result


def merge_action(current, before, incoming):
    with TemporaryDirectory() as tmp:
        files = [Path(tmp) / key for key in ("local", "base", "new")]
        for path, content in zip(files, (current, before, incoming)):
            path.write_bytes(content)
        result = subprocess.run(["git", "merge-file", "-p", *files], stdout=subprocess.DEVNULL)
    # git merge-file は競合数を最大 127 で返す。実行エラーは比較失敗。
    require(0 <= result.returncode <= 127, "git merge-file による比較に失敗しました")
    return "CONFLICT" if result.returncode else "MERGE"


def upgrade_action(policy, old_policy, current, before, incoming):
    if policy == "local":
        return "KEEP" if current else "REVIEW-LOCAL"
    if current == incoming:
        return "KEEP"
    if current is None:
        if policy == "optional":
            return "SKIP"
        return "ADD" if before is None else "REVIEW-MISSING"
    if old_policy in (None, "local"):
        return "MERGE"
    if current == before:
        return "UPDATE"
    if incoming == before:
        return "KEEP"
    return merge_action(current, before, incoming)


def upgrade(args):
    target = target_root(args.target)
    require(target != ROOT, "派生先を指定してください")
    new = source(ROOT)
    installed = manifest(local(target, MANIFEST))
    record = installation(target, installed)
    if new.url != source_url(record):
        print("REVIEW-SOURCE テンプレート元の URL が異なります。取得先を確認してください")
    base = record["sourceCommit"]
    require(base, "先にテンプレート元の導入コミットを特定してください")
    require(subprocess.call(["git", "-C", str(ROOT), "merge-base", "--is-ancestor",
                             base, new.rev]) == 0, "導入元を含む履歴を取得し、更新方向を確認してください")
    old = Snapshot(ROOT, base)
    require(old.version == record["templateVersion"], "導入元の版と記録が不一致です")
    conflicts = False
    moves = relocated(old.policies, new.policies)
    paths = (old.policies.keys() | new.policies.keys()) - set(moves.values())
    for name in sorted(paths):
        previous = moves.get(name, name)
        try:
            current = local(target, name)
            if previous != name:
                legacy = local(target, previous)
                if legacy is not None:
                    require(current is None, "移動先が存在します")
                    current = legacy
                    print("MOVE", previous, "->", name)
        except ValueError:
            print("CONFLICT", name, "旧パス", previous)
            conflicts = True
            continue
        policy = new.policies.get(name)
        if policy is None:
            print("REVIEW-HISTORY" if name == "CHANGELOG.md" else "REVIEW-REMOVED", name)
            continue
        action = upgrade_action(policy, old.policies.get(previous), current,
                                old.contents.get(previous), new.contents[name])
        if action == "CONFLICT":
            conflicts = True
        report(args, action, name)
        if name == "paseo.json" and action not in ("KEEP", "SKIP"):
            print("NOTE paseo.json を変更したら、Paseo の登録先にも反映してください。"
                  "別の作業ツリーで更新した場合は登録先を手動で更新してください。"
                  "（.template/docs/PASEO.md）")
    if conflicts:
        sys.exit(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for name, handler in (("adopt", adopt), ("upgrade", upgrade)):
        cmd = commands.add_parser(name)
        cmd.add_argument("target")
        cmd.add_argument("--compact", action="store_true", help="KEEP と SKIP は件数のみ表示")
        cmd.set_defaults(run=handler)
    commands.add_parser("source-url").set_defaults(run=show_source)
    commands.add_parser("check").set_defaults(run=check)
    args = parser.parse_args()
    args.omitted = {"KEEP": 0, "SKIP": 0}
    try:
        args.run(args)
    finally:
        if any(args.omitted.values()):
            print("省略件数", *[f"{key}={count}" for key, count in args.omitted.items()])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as error:
        sys.exit("検査失敗: " + str(error))
