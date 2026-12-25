#!/bin/sh
set -eu
case "$0" in */*) cd "${0%/*}/../.." ;; *) exit 2 ;; esac

# 引数はこのファイル内の固定パッケージ名に限定する。
system_install() {
    if command -v apt-get >/dev/null 2>&1; then
        manager=apt-get
    elif command -v apk >/dev/null 2>&1; then
        manager=apk
    else
        echo '自動導入は apt-get / apk 対応です。.template/docs/ENVIRONMENT.md を確認してください。' >&2
        return 1
    fi
    set --
    command -v git >/dev/null 2>&1 || set -- "$@" git
    command -v sed >/dev/null 2>&1 || set -- "$@" sed
    command -v grep >/dev/null 2>&1 || set -- "$@" grep
    if ! command -v awk >/dev/null 2>&1; then
        set -- "$@" gawk
    fi
    for tool in dirname mkdir rmdir; do
        if ! command -v "$tool" >/dev/null 2>&1; then
            set -- "$@" coreutils
            break
        fi
    done
    if ! python3 -c 'import sys; sys.exit(sys.version_info < (3,9))' 2>/dev/null; then
        set -- "$@" python3
    fi
    if [ "$need_venv" = 1 ]; then
        case "$manager" in
            apt-get) set -- "$@" python3-venv ;;
            apk) set -- "$@" py3-pip ;;
        esac
    fi
    [ "$#" -gt 0 ] || return 0
    printf '導入対象 (%s): %s\n' "$manager" "$*"
    if [ "${TEMPLATE_ALLOW_SYSTEM_INSTALL:-1}" != 1 ]; then
        echo 'OS パッケージの導入は無効です。' >&2
        return 1
    fi
    privileged() {
        if [ "$(id -u)" = 0 ]; then
            "$@"
        elif command -v sudo >/dev/null 2>&1; then
            sudo -n "$@"
        else
            echo 'OS の依存導入には管理権限が必要です。管理者に表示されたパッケージの導入を依頼してください。' >&2
            return 1
        fi
    }
    case "$manager" in
        apt-get)
            privileged apt-get -q update
            privileged apt-get -q install -y --no-install-recommends --no-remove "$@" ;;
        apk) privileged apk -q add --no-cache "$@" ;;
    esac
}

need_venv=0
if ! sh .template/scripts/doctor.sh --system >/dev/null 2>&1; then
    system_install
    sh .template/scripts/doctor.sh --system
fi

# 派生先が明示した依存だけを作業ツリー内に導入する。
if [ -s scripts/requirements.txt ]; then
    envdir=.venv-template
    if [ -L "$envdir" ] || { [ -e "$envdir" ] && [ ! -f "$envdir/pyvenv.cfg" ]; }; then
        echo "$envdir は既存の別用途のパスです。上書きしません。" >&2
        exit 1
    fi
    if [ ! -x "$envdir/bin/python" ] || ! "$envdir/bin/python" -m pip --version >/dev/null 2>&1; then
        if ! python3 -c 'import venv, ensurepip' 2>/dev/null; then
            need_venv=1
            system_install
        fi
        python3 -m venv "$envdir"
    fi
    "$envdir/bin/python" -c 'import sys; sys.exit(sys.prefix == sys.base_prefix or sys.version_info < (3,9))'
    "$envdir/bin/python" -m pip --disable-pip-version-check --no-input --require-virtualenv install --quiet --progress-bar off -r scripts/requirements.txt
fi
if [ -f scripts/dependencies.sh ]; then
    sh scripts/dependencies.sh install
fi
