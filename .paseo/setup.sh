#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec sh .template/scripts/setup.sh
