#!/bin/sh
# Rebuilds lib/hUGEDriver.lib from the source here: vendor/hUGEDriver/build.sh [folder for the library]
# RGBASM names an rgbasm of RGBDS 0.7.0, and GBDK_HOME is GBDK-2020 4.5.0. Any other version may give other bytes.
set -e
cd "$(dirname "$0")"
out=$(mkdir -p "${1:-lib}" && cd "${1:-lib}" && pwd)
rgbasm=${RGBASM:-rgbasm}
"$rgbasm" --version | grep -q ' v0\.7\.0$' || { echo "RGBASM has to be RGBDS 0.7.0: $("$rgbasm" --version)" >&2; exit 1; }
at=$(mktemp -d)
trap 'rm -rf "$at"' EXIT
"$rgbasm" -DGBDK -o "$at/hUGEDriver.obj" -I. -Iinclude hUGEDriver.asm
python3 tools/rgb2sdas.py -o "$at/hUGEDriver.o" "$at/hUGEDriver.obj"
"${GBDK_HOME:-/opt/gbdk/}bin/sdar" -rcD "$at/hUGEDriver.lib" "$at/hUGEDriver.o"
cp "$at/hUGEDriver.lib" "$out/hUGEDriver.lib"
