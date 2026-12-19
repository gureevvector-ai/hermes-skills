#!/usr/bin/env python3
"""Perplexity: выбрать модель, задать вопрос, дождаться ПОЛНОГО ответа.

Запуск на web-хосте (Chromium уже поднят, CDP 9223):
  ./venv/bin/python3 perp_opus_ask.py /path/question.txt
  MODEL="GPT-6.2 Astra" ./venv/bin/python3 perp_opus_ask.py q.txt

Печатает подтверждение выбора модели, длину ответа и путь с сырым текстом.
Не вызывает browser.close(): по CDP это убивает Chromium владельца.
"""
import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

CDP = os.environ.get("PERP_CDP", "http://127.0.0.1:9223")
MODEL = os.environ.get("MODEL", "Claude Fable 5.2")
OUT_DIR = Path(os.environ.get("PERP_OUT_DIR", "/tmp"))
SPINNERS = ("\u280f", "\u28bc", "\u280b", "\u2819", "\u2834", "\u283c")


def page_of(ctx):
    for p in ctx.pages:
        if "perplexity" in (p.url or ""):
            return p
    p = ctx.pages[0] if ctx.pages else ctx.new_page()
    if "perplexity" not in (p.url or ""):
        p.goto("https://www.perplexity.ai/", wait_until="domcontentloaded", timeout=60000)
    return p


def current_model(page):
    """aria-label кнопки композера = имя текущей модели, а не слово «Модель»."""
    for b in page.locator("button").all():
        try:
            al = b.get_attribute("aria-label") or ""
            if any(k in al for k in ("Opus", "Sonnet", "GPT", "Gemini", "Neutron",
                                     "Kimi", "Grok", "GLM", "Лучший")):
                return al
        except Exception:
            pass
    return ""


def select_model(page):
    try:
        page.keyboard.press("Escape")
        time.sleep(0.5)
    except Exception:
        pass
    cur = current_model(page)
    if cur and MODEL in cur:
        return True, f"уже выбрана: {cur}"
    if not cur:
        return False, "кнопка модели не найдена"
    try:
        page.locator(f"button[aria-label='{cur}']").first.click(timeout=5000)
        time.sleep(1.5)
    except Exception as e:
        return False, f"кнопка модели не нажалась: {type(e).__name__}"
    try:
        page.get_by_text(MODEL, exact=True).first.click(timeout=6000)
    except Exception:
        try:
            page.get_by_text(MODEL, exact=False).first.click(timeout=6000)
        except Exception as e:
            return False, f"пункт {MODEL} не найден: {type(e).__name__}"
    time.sleep(2.5)
    now = current_model(page)
    return (MODEL in now), f"после выбора: {now!r}"


def find_input(page):
    for sel in ("div[contenteditable='true']", "textarea[placeholder]", "textarea", "[role='textbox']"):
        loc = page.locator(sel).first
        try:
            if loc.count():
                return loc
        except Exception:
            pass
    return None


def ask(page, question):
    inp = find_input(page)
    if inp is None:
        return None
    inp.click(timeout=5000)
    try:
        inp.fill(question)
    except Exception:
        page.keyboard.insert_text(question)
    time.sleep(1)
    page.keyboard.press("Enter")
    # Ждём новое «Завершено» ИМЕННО ПОСЛЕ своего вопроса: на странице висят маркеры прошлых ответов.
    q40 = question[:40]
    for _ in range(100):
        time.sleep(3)
        body = page.inner_text("body")
        i = body.rfind(q40)
        tail = body[i:] if i >= 0 else ""
        done = ("Завершено" in tail) or ("Finished" in tail)
        spinning = any(s in tail for s in SPINNERS)
        if done and not spinning:
            break
    time.sleep(4)
    return page.inner_text("body")


def clean_answer(body, question):
    """Оставить только ответ: обрезать по вопросу, апселлу и чипам источников."""
    i = body.rfind(question[:40])
    tail = body[i:] if i >= 0 else body
    j = tail.find("Завершено")
    if j < 0:
        j = tail.find("Finished")
    if j >= 0:
        nl = tail.find("\n", tail.find("\u0441", j))
        tail = tail[nl + 1:] if nl > 0 else tail[j:]
    for marker in ("Используйте Computer", "Задайте уточняющий вопрос"):
        k = tail.find(marker)
        if k > 0:
            tail = tail[:k]
    noise = {"consultant", "mos", "tiflocentre", "stroyinf", "mintrud", "base.garant",
             "budgetnik", "+1", "+2", "Подробнее"}
    lines = []
    for line in tail.splitlines():
        s = line.strip()
        if s in noise or re.fullmatch(r"\+\d+", s) or any(ch in s for ch in SPINNERS):
            continue
        lines.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


if __name__ == "__main__":
    question = open(sys.argv[1], encoding="utf-8").read().strip()
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(CDP)
        page = page_of(browser.contexts[0])
        ok, why = select_model(page)
        print("МОДЕЛЬ:", ok, why)
        if not ok:
            sys.exit(2)
        body = ask(page, question)
        if body is None:
            print("ОШИБКА: поле ввода не найдено")
            sys.exit(3)
        answer = clean_answer(body, question)
        try:
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            (OUT_DIR / "perp_last_body.txt").write_text(body, encoding="utf-8")
            (OUT_DIR / "perp_last_answer.txt").write_text(answer, encoding="utf-8")
            print(f"ОТВЕТ: {len(answer)} знаков; {OUT_DIR / 'perp_last_answer.txt'}")
        except OSError as e:
            print(f"ПРЕДУПРЕЖДЕНИЕ: не удалось сохранить файлы: {e}")
            print("---ОТВЕТ---")
            print(answer)
