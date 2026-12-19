#!/bin/sh
# asr.sh — обёртка whisper.cpp в интерфейсе Hermes STT command-провайдера.
# Использование: asr.sh --input <audio> --output <txt>
# В output_path пишется чистый текст расшифровки (UTF-8), без таймстемпов.
set -eu

INPUT=""
OUTPUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --input)  INPUT="$2"; shift 2 ;;
    --output) OUTPUT="$2"; shift 2 ;;
    *) shift ;;
  esac
done
[ -n "$INPUT" ] && [ -n "$OUTPUT" ] || { echo "нужны --input и --output" >&2; exit 2; }

BIN="${WHISPER_BIN:-/home/hermes/.hermes/cache/whisper.cpp/build/bin/whisper-cli}"
MODEL="${WHISPER_MODEL:-/home/hermes/.hermes/models/whisper/ggml-small.bin}"
LANG="${WHISPER_LANG:-ru}"
FFMPEG="${FFMPEG:-/home/hermes/.hermes/tools/ffmpeg-9.0.1-linux-x64/bin/ffmpeg}"

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

"$FFMPEG" -v error -y -i "$INPUT" -ar 16000 -ac 1 -c:a pcm_s16le "$TMP/a.wav"
LD_LIBRARY_PATH="$(dirname "$BIN")${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
  "$BIN" -m "$MODEL" -f "$TMP/a.wav" -l "$LANG" -otxt -of "$TMP/out" -np -nt -t 2 >/dev/null 2>&1
tr -s '[:space:]' ' ' < "$TMP/out.txt" > "$OUTPUT"
printf '\n' >> "$OUTPUT"
