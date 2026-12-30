#!/bin/sh
# Copyright (C) 2026 Steph Collas (F5NZY) - SPDX-License-Identifier: GPL-3.0-only
# Construit l'installeur sous Linux / builds the installer on Linux.
# Outils / tools: cython, gcc-mingw-w64-x86-64, binutils-mingw-w64-x86-64, nsis, zip
# RUNTIME : le dossier « python » d'une installation / the installed "python" folder
# PYHOME  : Python 3.13 Windows (python-build-standalone), avec include/ et python313.dll
set -e
: "${RUNTIME:?}" "${PYHOME:?}"
SRC=$(cd "$(dirname "$0")" && pwd)
OUT=${OUT:-$SRC/build}
rm -rf "$OUT"; mkdir -p "$OUT/pkg/f5nzyrc28" "$OUT/c" "$OUT/setup"
cp -r "$RUNTIME" "$OUT/pkg/python"
cp "$SRC/f5nzyrc28.pyw" "$OUT/pkg/"
cp "$SRC/f5nzyrc28/__init__.py" "$OUT/pkg/f5nzyrc28/"
for m in control hidwin i18n ui winshell; do
  cython -3 --no-docstrings -o "$OUT/c/$m.c" "$SRC/f5nzyrc28/$m.py"
  x86_64-w64-mingw32-gcc -O2 -w -shared -DMS_WIN64 -I"$PYHOME/include" "$OUT/c/$m.c" \
    "$PYHOME/python313.dll" -o "$OUT/pkg/f5nzyrc28/$m.pyd" -static-libgcc -s
done
( cd "$SRC" && echo '1 ICON "rc28.ico"' > "$OUT/c/app.rc" && x86_64-w64-mingw32-windres -I . "$OUT/c/app.rc" -O coff -o "$OUT/c/app.res" )
x86_64-w64-mingw32-gcc -O2 -municode -mwindows -finput-charset=UTF-8 -s "$SRC/launcher.c" "$OUT/c/app.res" -o "$OUT/pkg/RC-28_Thetis.exe"
( cd "$SRC" && zip -qr "$OUT/setup/source.zip" f5nzyrc28.pyw f5nzyrc28 tests launcher.c setup.nsi build.sh rc28.ico \
    LICENSE.txt LGPL-3.0.txt NOTICE.txt LISEZMOI.txt README-EN.txt CHANGELOG.txt -x '*__pycache__*' )
for f in setup.nsi rc28.ico LISEZMOI.txt README-EN.txt LICENSE.txt LGPL-3.0.txt NOTICE.txt; do cp "$SRC/$f" "$OUT/setup/"; done
( cd "$OUT/setup" && makensis -V2 -INPUTCHARSET UTF8 -DAPP="$OUT/pkg" setup.nsi )
