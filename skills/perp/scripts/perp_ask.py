#!/usr/bin/env python3
"""Drive the logged-in Perplexity session over CDP (playwright connect_over_cdp).

Run ON the web host (193.227.240.67) as root/hermes, chromium CDP at localhost:9223:
  /home/hermes/perp/venv/bin/python3 perp_ask.py --ask "вопрос"
  /home/hermes/perp/venv/bin/python3 perp_ask.py --dump
  /home/hermes/perp/venv/bin/python3 perp_ask.py --screenshot /tmp/perp.png

ВАЖНО: не вызывать browser.close() — для connect_over_cdp это Browser.close,
он убивает сам Chromium. Соединение просто обрывается при выходе процесса.
"""
import argparse
import json
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

CDP = "http://localhost:9223"
SITE = "https://www.perplexity.ai/"


def cdp_json(path, method="GET"):
    req = urllib.request.Request(CDP + path, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


def ensure_tab():
    """Вернуть id вкладки perplexity (создать через CDP PUT, если нет ни одной)."""
    tabs = cdp_json("/json/list")
    for t in tabs:
        if t.get("type") == "page" and "perplexity" in t.get("url", ""):
            return t["id"]
    if not tabs:
        cdp_json("/json/new?about:blank", method="PUT")
        tabs = cdp_json("/json/list")
    for t in tabs:
        if t.get("type") == "page":
            return t["id"]
    return None


def get_page(pw):
    browser = pw.chromium.connect_over_cdp(CDP)
    ctx = browser.contexts[0] if browser.contexts else browser.new_context()
    page = None
    for p in ctx.pages:
        if "perplexity" in (p.url or ""):
            page = p
            break
    if page is None and ctx.pages:
        page = ctx.pages[0]
        page.goto(SITE, wait_until="domcontentloaded", timeout=60000)
    return browser, page


def dismiss_popups(page):
    """Закрыть cookie-баннеры/диалоги, которые перехватывают клики."""
    for label in ("Got it", "Decline optional", "Accept all", "Принять", "Отклонить"):
        try:
            btn = page.get_by_text(label, exact=False).first
            btn.click(timeout=2500)
            time.sleep(0.8)
        except Exception:
            pass


def find_input(page):
    """Perplexity input: textarea in older layouts, div[contenteditable] in the current one;
    try several because the markup changes. Returns locator or None."""
    for sel in [
        "textarea[placeholder]",
        "textarea",
        "input[placeholder*='Ask']",
        "div[contenteditable='true']",
        "[role='textbox']",
    ]:
        try:
            loc = page.locator(sel).first
            if loc.count() > 0:
                return loc
        except Exception:
            pass
    return None


def dump(page):
    print("URL:", page.url)
    print("--- первые 3000 симв. страницы ---")
    print(page.inner_text("body")[:3000])


def _done_count(text):
    """Маркеры завершения ответа: английский и русский интерфейс."""
    return text.count("Finished") + text.count("Завершено")


def ask(page, question):
    dismiss_popups(page)
    inp = find_input(page)
    if inp is None:
        print("ERROR: поле ввода не найдено — селекторы изменились, смотреть --dump")
        return None
    try:
        inp.click(timeout=5000)
    except Exception:
        pass  # поле может быть уже в фокусе
    try:
        inp.fill(question)
    except Exception:
        inp.click(timeout=5000)
        page.keyboard.insert_text(question)
    # СНАПШОТ до отправки: маркер завершения из старых тредов уже есть на странице,
    # поэтому считать разницу, а не факт наличия. Интерфейс бывает русским и английским.
    before_finished = _done_count(page.inner_text("body"))
    before_len = len(page.inner_text("body"))
    page.keyboard.press("Enter")
    for _ in range(60):
        time.sleep(3)
        try:
            body = page.inner_text("body")
            if _done_count(body) > before_finished and len(body) > before_len + 300:
                break
        except Exception:
            pass
    time.sleep(5)
    body = page.inner_text("body")
    # ответ — хвост страницы после последнего вопроса; грубо: всё после последнего
    # вхождения вопроса, до блока Related/Follow-up. Уточнять по --dump при поломке.
    i = body.rfind(question[:40])
    tail = body[i:] if i >= 0 else body[-6000:]
    cut = tail
    for marker in ("Related", "Похожие", "Follow-up", "Ask anything", "Sources", "Источники",
                   "Связанные", "Похожие вопросы"):
        j = cut.find(marker)
        if j > 100:
            cut = cut[:j]
            break
    open("/tmp/perp_last_body.txt", "w", encoding="utf-8").write(body)
    print(cut.strip()[:12000])
    return cut


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ask", type=str)
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--screenshot", type=str)
    args = ap.parse_args()

    with sync_playwright() as pw:
        ensure_tab()
        browser, page = get_page(pw)
        if args.dump:
            dump(page)
        elif args.screenshot:
            page.screenshot(path=args.screenshot, full_page=False)
            print("screenshot:", args.screenshot)
        elif args.ask:
            ask(page, args.ask)
        else:
            ap.print_help()
        # не вызывать browser.close(): это убьёт Chromium по CDP


if __name__ == "__main__":
    sys.exit(main())
