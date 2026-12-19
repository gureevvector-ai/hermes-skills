---
name: voice-message-pipeline
description: "Голосовое → текст → ответ: локальный STT на хосте Hermes."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [voice, stt, whisper, telegram, speech]
    category: productivity
    related_skills: [hermes-agent, fleet-file-publishing]
---

# Голосовые сообщения: распознавание и ответ

Сценарий «владелец говорит голосовым — агент отвечает результатом» без облачных
STT-ключей. Локальный whisper.cpp, обёртка под интерфейс Hermes, полный цикл
через Telegram и проверка доставки.

## When to Use

- «Собери сценарий: голос → текст → задача → ответ».
- Входящие голосовые в Telegram не распознаются, а облачный ключ ставить не хотят.
- Нужен офлайн-STT или пакетная расшифровка аудиофайлов на хосте.

## Procedure

1. **Проверить базу:** `ffmpeg`, `cmake`, `g++`, `python3` (на хостах Hermes ffmpeg
   лежит в `~/.hermes/tools/ffmpeg-*/bin/ffmpeg`).
2. **Собрать whisper.cpp:**
   ```
   git clone --depth 1 https://github.com/ggml-org/whisper.cpp ~/.hermes/cache/whisper.cpp
   cd ~/.hermes/cache/whisper.cpp
   cmake -B build -DCMAKE_BUILD_TYPE=Release -DWHISPER_BUILD_TESTS=OFF -DWHISPER_BUILD_EXAMPLES=ON
   cmake --build build -j2 --target whisper-cli
   ```
   На 2 vCPU сборка ~3–4 минуты.
3. **Скачать модель:** `ggml-small.bin` (466 МБ) из `huggingface.co/ggerganov/whisper.cpp`
   в `~/.hermes/models/whisper/`. `small` — компромисс для русского; `base` быстрее,
   но хуже на именах и числах.
4. **Поставить обёртку** `scripts/asr.sh` (`chmod +x`, интерфейс `--input`/`--output`), проверить
   на коротком ogg: текст должен совпасть с речью дословно, включая числа.
5. **Подключить к Hermes нативно** (входящие голосовые) — блок в `~/.hermes/config.yaml`:
   ```yaml
   stt:
     enabled: true
     provider: "whisper-cpp"
     language: "ru"
     providers:
       whisper-cpp:
         type: "command"
         command: "/home/hermes/voice-agent/asr.sh --input {input_path} --output {output_path}"
         normalize: true
   ```
   Правка применяется только после перезапуска гейтвея, а он обрывает текущую
   сессию — делать по явной команде владельца.
6. **Отдельный процесс/бот** — только со своим токеном. Для теста полного цикла
   без поллинга: отправить аудио ботом (`sendAudio`), взять `file_id` из ответа и
   прогнать `voice_agent.py --file-id ... --chat ... --message-id ...`.

## Pitfalls

- **Не запускать `getUpdates` на токене гейтвея.** Второй поллер забирает апдейты
  у гейтвея, и чат замолкает; отдельный бот — единственный безопасный вариант.
- **`stt.local` — это faster-whisper, а не whisper.cpp.** На Python 3.14 колёс
  `faster-whisper`/`ctranslate2` нет, локальный провайдер молча не работает.
  Решение — command-провайдер с whisper.cpp, а не борьба с установкой.
- **Бот не может отправить голосовое пользователю с `VOICE_MESSAGES_FORBIDDEN`.**
  Это настройка приватности получателя, входящие при этом работают; для теста
  отправлять `sendAudio` и использовать его `file_id`.
- **Скорость:** на 2 vCPU `small` идёт примерно 1:1 к длительности речи (13,6 с →
  14–15 с). На 4 vCPU вдвое быстрее; `medium` втрое медленнее и 1,5 ГБ.
- **Проверять доставку, а не «ok» в консоли:** `sendMessage` возвращает `message_id`;
  существование сообщения подтверждает `editMessageText` по этому id.
- **whisper-cli ищет `libggml*.so` рядом с бинарником** — при вызове из другого
  каталога задавать `LD_LIBRARY_PATH=$(dirname $BIN)`.
- **Ошибки входа не должны выглядеть как traceback:** нечитаемый файл → внятное
  сообщение и код 3, иначе поллер будет присылать в чат стектрейсы.

## Files

- `scripts/asr.sh` — обёртка whisper.cpp под Hermes STT.
- Полный пример пайплайна с Telegram: `/home/hermes/voice-agent/voice_agent.py`.
