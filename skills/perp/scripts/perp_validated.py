#!/usr/bin/env python3
"""Perp по правилу владельца: ответ Fable 5.2 в режиме Search + валидация GPT-6.2 Astra.

Один прогон тратит ДВА запроса из дневного лимита, поэтому между шагами пауза >= 60 с.

Запуск на web-хосте (~/perp/venv/bin/python3):
  python3 perp_validated.py --ask "вопрос"
  python3 perp_validated.py question.txt

Вывод: путь к ответу, путь к валидации и краткая сводка. Код возврата:
  0 — ответ получен и валидация получена;
  2 — не удалось выбрать модель (сессия/UI);
  3 — не найдено поле ввода;
  4 — валидация не получилась (ответ есть, помечать «без валидации»).
"""
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASK = HERE / "perp_opus_ask.py"
OUT_DIR = Path(os.environ.get("PERP_OUT_DIR", "/tmp"))
PAUSE = int(os.environ.get("PERP_PAUSE", "65"))

ANSWER_MODEL = os.environ.get("PERP_ANSWER_MODEL", "Claude Fable 5.2")
VALIDATOR_MODEL = os.environ.get("PERP_VALIDATOR_MODEL", "GPT-6.2 Astra")

VALIDATION_PROMPT = """Проверь ответ ниже как фактчекер. По каждому утверждению скажи одно из трёх:
ПОДТВЕРЖДЕНО — есть источник и он это говорит;
НЕ ПОДТВЕРЖДЕНО — источника нет или он не проверяется;
ПРОТИВОРЕЧИТ — первоисточник говорит иначе (приведи цитату).
Отдельно назови числа, даты и названия, которые нельзя проверить по источникам.
Не пересказывай ответ, не добавляй своих выводов. Формат: список «утверждение → вердикт → источник».

ОТВЕТ ДЛЯ ПРОВЕРКИ:
"""


def run(model: str, question_file: Path) -> int:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "MODEL": model,
        "PERP_OUT_DIR": str(OUT_DIR),
    }
    r = subprocess.run([sys.executable, str(ASK), str(question_file)], env=env)
    return r.returncode


def main() -> int:
    if "--ask" in sys.argv:
        q = sys.argv[sys.argv.index("--ask") + 1]
        qfile = OUT_DIR / "perp_question.txt"
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        qfile.write_text(q, encoding="utf-8")
    elif len(sys.argv) > 1:
        qfile = Path(sys.argv[1])
    else:
        print(__doc__)
        return 1

    print(f"[1/2] ответ: {ANSWER_MODEL}", flush=True)
    rc = run(ANSWER_MODEL, qfile)
    answer_path = OUT_DIR / "perp_last_answer.txt"
    if rc != 0 or not answer_path.exists():
        print(f"ОШИБКА: ответ не получен (rc={rc})")
        return rc or 3
    answer = answer_path.read_text(encoding="utf-8")
    saved = OUT_DIR / "perp_answer.txt"
    saved.write_text(answer, encoding="utf-8")
    print(f"ОТВЕТ: {len(answer)} знаков → {saved}")

    time.sleep(PAUSE)

    print(f"[2/2] валидация: {VALIDATOR_MODEL}", flush=True)
    vfile = OUT_DIR / "perp_validation_prompt.txt"
    vfile.write_text(VALIDATION_PROMPT + answer, encoding="utf-8")
    rc2 = run(VALIDATOR_MODEL, vfile)
    val_path = OUT_DIR / "perp_last_answer.txt"
    if rc2 != 0 or not val_path.exists():
        print(f"ВАЛИДАЦИЯ НЕ ПОЛУЧЕНА (rc={rc2}) — помечать ответ «без валидации»")
        return 4
    validation = val_path.read_text(encoding="utf-8")
    vsaved = OUT_DIR / "perp_validation.txt"
    vsaved.write_text(validation, encoding="utf-8")
    print(f"ВАЛИДАЦИЯ: {len(validation)} знаков → {vsaved}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
