#!/usr/bin/env bash
# Render one style of petergpt/cpp-3d-styles on a CPU-only host.
# usage: render_cpp_style.sh <style-number> <out.mp4> [width=1024]
set -euo pipefail

STYLE="${1:?usage: render_cpp_style.sh <style-number> <out.mp4> [width]}"
OUT_DIR="$(dirname "${2:?output .mp4 path}")"
mkdir -p "$OUT_DIR"
OUT="$(cd "$OUT_DIR" && pwd)/$(basename "$2")"
W="${3:-1024}"
REPO="${CPP3D_REPO:-$HOME/cpp3d}"

if [ ! -d "$REPO/skills/code-to-video-cpp" ]; then
  git clone --depth 1 https://github.com/petergpt/cpp-3d-styles.git "$REPO"
fi
SK="$REPO/skills/code-to-video-cpp"

WORK="$(mktemp -d)"
( cd "$SK" && python3 scripts/styles.py extract "$STYLE" "$WORK" >/dev/null )
STUDY="$(grep -oE '[0-9]{2,3}[a-d]' "$WORK/run.sh" | head -1)"
if [ -z "$STUDY" ]; then
  echo "cannot read study code from $WORK/run.sh" >&2
  exit 1
fi

# build.sh calls clang++; fall back to g++ when clang is absent.
if ! command -v clang++ >/dev/null 2>&1; then
  find "$WORK/src" -name build.sh -exec sed -i 's/clang++/g++/g' {} +
fi

python3 "$WORK/tools/render.py" "$STUDY" --width "$W" --output "$OUT"
echo "OK $OUT"
