#!/bin/sh
# パッケージ管理と権限を隔離し、実際の OS にはインストールしない。
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git clone -q --no-local . "$tmp/repo"
cd "$tmp/repo"
bin=$tmp/bin
mkdir "$bin"
for name in git sh dirname mkdir rmdir; do
    ln -s "$(command -v "$name")" "$bin/$name"
done
export REAL_LN="$(command -v ln)" REAL_PYTHON="$(command -v python3)" LOG="$tmp/commands"
printf '%s\n' '#!/bin/sh' 'echo "${FAKE_UID:-1000}"' > "$bin/id"
cat > "$bin/apt-get" <<'STUB'
#!/bin/sh
set -eu
echo "$*" >> "$LOG"
case "$*" in
    '-q update') exit 0 ;;
    *python3) [ "${NO_CHANGE:-0}" = 1 ] || "$REAL_LN" -s "$REAL_PYTHON" "$PATH/python3" ;;
    *) exit 1 ;;
esac
STUB
chmod +x "$bin/id" "$bin/apt-get"
run_setup() { PATH="$bin" sh .template/scripts/setup.sh; }
# 一時領域を使えない時点で依存導入を始めない。
ln -s "$tmp" .paseo/tmp
if FAKE_UID=0 run_setup; then exit 1; fi
test ! -e "$LOG"
rm .paseo/tmp
echo keep >.paseo/tmp
if FAKE_UID=0 run_setup; then exit 1; fi
test ! -e "$LOG"
grep -Fxq keep .paseo/tmp
rm .paseo/tmp
if run_setup; then exit 1; fi
if FAKE_UID=0 TEMPLATE_ALLOW_SYSTEM_INSTALL=0 run_setup; then exit 1; fi
test ! -e "$LOG"
if FAKE_UID=0 NO_CHANGE=1 run_setup; then exit 1; fi
test ! -d .paseo/tmp
FAKE_UID=0 run_setup
test -d .paseo/tmp
cp "$LOG" "$tmp/before"
run_setup
cmp "$tmp/before" "$LOG"
rm "$bin/python3"
mv "$bin/apt-get" "$bin/apk"
FAKE_UID=0 run_setup
grep -Fxq -- '-q add --no-cache python3' "$LOG"
mkdir -p scripts
cat >scripts/dependencies.sh <<'HOOK'
set -eu
case "$1" in
    install) echo ready > .installed ;;
    check) test -s .installed ;;
    *) exit 1 ;;
esac
HOOK
run_setup
test -s .installed
rmdir .paseo/tmp
echo 'if [ "$1" = install ]; then "$REAL_LN" -s . .paseo/tmp; fi' >>scripts/dependencies.sh
if run_setup; then exit 1; fi
test -L .paseo/tmp
rm .paseo/tmp
echo 'exit 1' >scripts/dependencies.sh
if run_setup; then exit 1; fi
