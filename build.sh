#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Jeremy-MW
# Build FREEVERB into build/freeverb-fm1-dock.dock with an fm1-dock checkout's tools/hbmod.py.
#   FM1_DOCK         the fm1-dock checkout (default ../fm1-dock)
#   JIELI_TOOLCHAIN  the JieLi toolchain (default ~/.jieli/toolchain; fm1-dock's tools/get_toolchain.sh fetches it)
# Linux x86-64, or WSL on Windows.
set -e
cd "$(dirname "$0")"
FM1_DOCK="${FM1_DOCK:-$(cd .. && pwd)/fm1-dock}"
export JIELI_TOOLCHAIN="${JIELI_TOOLCHAIN:-$HOME/.jieli/toolchain}"
python3 "$FM1_DOCK/tools/hbmod.py" "$(pwd)"
mkdir -p build
cp "$FM1_DOCK/build/modules/$(basename "$(pwd)").dock" build/
echo "build/$(basename "$(pwd)").dock"
