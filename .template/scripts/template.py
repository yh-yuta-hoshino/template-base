"""テンプレートの比較と検査。対象リポジトリには書き込まない。"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ".template/manifest.json"
STATE = ".template/state.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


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


def source(root):
    require(not git(root, "status", "--porcelain"), "変更のないテンプレートを指定してください")
    rev = git(root, "rev-parse", "HEAD").decode().strip()
    config = manifest(git(root, "show", rev + ":" + MANIFEST))
    url = source_url(json.loads(git(root, "show", rev + ":" + STATE)))
    print("sourceUrl:", url or "未設定")
    print("templateVersion:", config["templateVersion"], "sourceCommit:", rev)
    return rev, config


def report(args, action, name):
    if args.compact and action in ("KEEP", "SKIP"):
        args.omitted[action] += 1
    else:
        print(action, name)


def adopt(args):
    target = target_root(args.target)
    require(target != ROOT, "テンプレート自身には導入できません")
    rev, config = source(ROOT)
    for name, policy in config["files"].items():
        try:
            current = local(target, name)
        except ValueError:
            print("CONFLICT", name)
            continue
        incoming = git(ROOT, "show", rev + ":" + name)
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
            # 単純なリポジトリ内のシェル参照だけを検査し、任意のコマンドを実行しない。
            match = re.fullmatch(r"(?:sh\s+)?(?:\./)?([\w./-]+\.sh)", command.strip())
            if match:
                path = match[1]
                require(not path.startswith("/") and ".." not in path.split("/")
                        and local(ROOT, path), "Paseo の参照先を確認: " + path)
    scripts = config["scripts"]
    for name in ("check", "verify", "project-status", "template-check", "doctor", "setup",
                 "cleanup", "branch-check", "check-verbose"):
        require(name in scripts, "Paseo の項目が不足: " + name)
    for name, item in scripts.items():
        require(isinstance(item, dict) and text(item.get("command"))
                and item.get("type", "script") in ("script", "service"),
                "Paseo のコマンドまたは種別を確認: " + name)
        if item.get("type") == "service" and "port" in item:
            require(type(item["port"]) is int and 1 <= item["port"] <= 65535,
                    "Paseo のサービスのポートを確認: " + name)


def check(args):
    config = manifest(local(ROOT, MANIFEST))
    missing = [name for name, policy in config["files"].items()
               if policy != "optional" and not local(ROOT, name)]
    require(not missing, "不足または空: " + ", ".join(missing))
    for path in (".template/scripts/project.sh", ".template/docs/PROJECT.md"):
        require(path in config["files"], "現行の管理対象に不足: " + path)
    check_skills(config)
    data = installation(ROOT, config)
    text = local(ROOT, ".template/docs/PROJECT.md").decode()
    states = re.findall(r"^状態: (.*)$", text, re.M)
    require(len(states) == 1 and states[0] in ("未着手", "初期化中", "移行中", "開発中"),
            "開発状態が不正です")
    if states[0] == "移行中":
        require(data["installationMode"] == "adoption", "移行中は adoption を記録してください")
    if states[0] == "開発中":
        require(local(ROOT, "scripts/test.sh"), "scripts/test.sh が必要です")
    check_paseo()
    print("管理設定と必須ファイルを確認しました。状態:", states[0])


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


def upgrade(args):
    from tempfile import TemporaryDirectory

    target = target_root(args.target)
    require(target != ROOT, "派生先を指定してください")
    head, new = source(ROOT)
    installed = manifest(local(target, MANIFEST))
    record = installation(target, installed)
    incoming_url = source_url(json.loads(git(ROOT, "show", head + ":" + STATE)))
    if incoming_url != source_url(record):
        print("REVIEW-SOURCE テンプレート元の URL が異なります。取得先を確認してください")
    base = record["sourceCommit"]
    require(base, "先にテンプレート元の導入コミットを特定してください")
    require(subprocess.call(["git", "-C", str(ROOT), "merge-base", "--is-ancestor",
                             base, head]) == 0, "導入元を含む履歴を取得し、更新方向を確認してください")
    old = manifest(git(ROOT, "show", base + ":" + MANIFEST))
    require(old["templateVersion"] == record["templateVersion"], "導入元の版と記録が不一致です")
    conflicts = False
    moves = relocated(old["files"], new["files"])
    paths = (old["files"].keys() | new["files"].keys()) - set(moves.values())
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
        policy = new["files"].get(name)
        if policy is None:
            print("REVIEW-HISTORY" if name == "CHANGELOG.md" else "REVIEW-REMOVED", name)
            continue
        if policy == "local":
            report(args, "KEEP" if current else "REVIEW-LOCAL", name)
            continue
        incoming = git(ROOT, "show", head + ":" + name)
        before = git(ROOT, "show", base + ":" + previous) if previous in old["files"] else None
        if current == incoming:
            action = "KEEP"
        elif current is None:
            action = "SKIP" if policy == "optional" else ("ADD" if before is None else "REVIEW-MISSING")
        elif old["files"].get(previous) in (None, "local"):
            action = "MERGE"
        elif current == before:
            action = "UPDATE"
        elif incoming == before:
            action = "KEEP"
        else:
            with TemporaryDirectory() as tmp:
                files = [Path(tmp) / k for k in ("local", "base", "new")]
                for path, content in zip(files, (current, before, incoming)):
                    path.write_bytes(content)
                result = subprocess.run(["git", "merge-file", "-p", *files], stdout=subprocess.PIPE)
                action = "MERGE" if result.returncode == 0 else "CONFLICT"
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
    cmd = commands.add_parser("adopt")
    cmd.add_argument("target")
    cmd.add_argument("--compact", action="store_true", help="KEEP と SKIP は件数のみ表示")
    cmd.set_defaults(run=adopt)
    commands.add_parser("source-url").set_defaults(run=show_source)
    commands.add_parser("check").set_defaults(run=check)
    cmd = commands.add_parser("upgrade")
    cmd.add_argument("target")
    cmd.add_argument("--compact", action="store_true", help="KEEP と SKIP は件数のみ表示")
    cmd.set_defaults(run=upgrade)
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
