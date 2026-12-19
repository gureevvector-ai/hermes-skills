---
name: tech-claim-verification
description: "Check a tech announcement against its primary source."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [verification, fact-check, github, npm, huggingface, arxiv, claims]
    category: research
    related_skills: [grounded-citations, spike, binary-provenance-verification]
---

# Tech Claim Verification

A link, a promo post, or a forwarded announcement arrives with numbers attached.
The job is not to summarize it and not to repeat it — it is to say which parts
are real, which are modeled or marketing, and whether the thing is worth adopting
here. Almost every claim is checkable in one API call; do that before writing a
single sentence about it.

## When to Use

- A repo / model / paper link is dropped, with or without a question
- A post with bold figures ("+5 п.п.", "−49 %", "0 % отказов", "в 100 раз")
  is forwarded, especially before it gets published or quoted
- "нужно ли нам это", "стоит ли брать", "что думаешь" about someone else's tool
- Before typesetting any third-party number into a poster or channel post

## Procedure

### 1. Find the primary artifact

Identify the thing itself, not the article about it: GitHub repo, npm package,
Hugging Face model, arXiv id, vendor doc. The post's links are the map; if a link
is missing, search the exact product name plus the vendor domain.

Forwarded posts are readable without an account: `t.me/s/<channel>/<id>` returns
the post text with its neighbours and timestamps, `t.me/<channel>/<id>` the single
post, and an `x.com/<user>/status/<id>` URL usually comes through `web_extract`
with the text and view count. Quote the post's own wording before checking it —
most discrepancies sit between the post and its sources, not between the sources
and reality.

### 2. Hit the API, not the landing page

| Question | Command |
|---|---|
| Repo real? maturity? | `curl -s https://api.github.com/repos/O/R` → `created_at`, `pushed_at`, `stargazers_count`, `open_issues_count`, `license.spdx_id` |
| Shipped, or just announced? | `curl -s .../repos/O/R/contents` — README + PDF only means nothing runnable; code/weights live elsewhere or nowhere |
| Shipped releases? | `curl -s .../repos/O/R/releases` — `[]` means source-only |
| Real history? | `.../commits?per_page=3` → count distinct dates |
| Package size of use? | `curl -s https://registry.npmjs.org/<pkg>/latest` (version, deps); `curl -s https://api.npmjs.org/downloads/point/last-month/<pkg>` |
| Model weights? | `curl -s https://huggingface.co/api/models/<id>` → `safetensors.total`, `pipeline_tag`, `tags` (`base_model:`) |
| Weights licence vs code licence? | same call → `cardData.license`; if it says `other`, fetch raw `LICENSE` and read it |
| Real file sizes? | `curl -s 'https://huggingface.co/api/models/<id>?blobs=true'` → per-file `size` |
| Vendor's own metrics? | `.../api/datasets/<id>` then raw `results.jsonl` |
| Paper exists? | `curl -sL https://export.arxiv.org/abs/<id>` → title, authors, submission date |
| CVE real? exploited? mandated? | NVD + MSRC + CISA KEV — порядок и поля в `references/security-advisories.md` |

### 3. Read the evidence section of the README

Fetch the raw README and search for `Evidence`, `Limits`, `Caveat`, `Tier`,
`benchmark`, `not production ready`, `modeled`. Serious projects publish an honest
tier table next to the headline number; that table is where the real figure lives
and it is usually one to two orders of magnitude smaller than the banner.

### 4. Reconcile three layers

- **Exists** — repo, package, paper, download counts, licence, last push.
- **Measured** — numbers with a methodology, sample size, hardware, repeat runs.
- **Modeled / marketing** — "token amplification", "X % качества", "0 % отказов",
  projections from an internal cost model. READMEs often label these explicitly;
  quote the label when you report the number.

Check sample sizes. "0 % отказов" from 20 prompts is 0/20; a repeat run on other
hardware frequently shows 2–3/20. "−49 % cost" may hold only on frontier models —
look for the weaker-model caveat, it is usually in the same paragraph.

### 5. Decide fit for *this* stack

Answer four questions in one line each: does it add a capability we lack; what
does it cost on our hosts (RAM, a daemon, a toolchain); what is the supply-chain
and maintenance exposure (age, bus factor, install scripts, auto-closed PRs); and
what would it replace. A tool that duplicates an existing capability is a no
regardless of its star count.

### 6. Report in four blocks

`Что подтвердилось` / `Что не сходится` / `Что это по сути` / `Нужно ли нам`.
Numbers verbatim with their source label (`данные прогона: @handle`,
`внутренняя модель затрат`), and a plain verdict — usually "не в бой, вот почему".
When the honest number is still interesting, say so; do not flatten a real project
into "маркетинг".

If the owner replies «ничего не понимаю, объясни просто» — the four blocks were
written in the industry's vocabulary, not his. Re-answer in plain words: one
analogy per thing (what it is, what it does for a person, who pays, what differs
from the previous one), no protocol or architecture names, 150–200 words, no
bullets-with-terms. Then, and only then, the verdict in one sentence.

### 7. Подбор аналогов по звёздам (когда просят «топ репозиториев»)

Запрос «какие есть аналоги X / топ по звёздам / под Windows» — это поиск, а не
пересказ поста и не память.

1. **Search API, несколько формулировок, дедуп по `full_name`:**
   `GET /search/repositories?q=<имя>+in:name,description&sort=stars&per_page=30`
   и то же для `<имя> alternative`, `<категория> agent`, `<категория> windows`.
   Между запросами — пауза (без токена лимит 10 запросов/минуту). Складывать в
   словарь по `full_name` (один репо приходит под разными запросами).
2. **Платформа — только из README**, не из description: тянуть raw `README.md`,
   считать вхождения `windows`/`linux`/`macos` и вытаскивать строки установки
   (PowerShell-команда, MSI/NSIS, `cargo install`). Description «for macOS» может
   врать в обе стороны: превью под Windows бывает, но в README — «preview,
   unsigned». Такие пометки писать явно.
3. **Разделять классы:** прямой аналог-приложение (голос/экран → управление),
   драйвер/MCP-субстрат для своих агентов (`cua`, MCP-серверы), исследовательский
   код. В одном рейтинге звёзд они несравнимы — давать разными списками,
   с подписью «не ассистент, а драйвер».
4. **Звёзды + дата + возраст:** для каждого — `stargazers_count`, `created_at`,
   `pushed_at`, `license.spdx_id`. Если все кандидаты созданы за последние дни —
   сказать, что звёзды набежали на волне хайпа, и предупредить про безопасность
   (задачи без почты/банков/2FA).
5. **Вердикт — «что взять на нужную ОС»** по принципу «звёзды + готовность», а не
   просто «самый звёздный»: готовый Windows-релиз важнее лишних тысяч звёзд.

## Pitfalls

- **Full npm packument does not survive `terminal`.** The document exceeds the
  output cap and `json.loads` dies on a truncated string — fetch
  `registry.npmjs.org/<pkg>/latest` or set an abbreviated `Accept` header instead
  of parsing the whole registry response.
- **Stars are not maturity.** A repo with 8 k stars, one commit, no releases and
  a three-day-old `created_at` is a demo, whatever the badge says. Check
  `created_at`, `pushed_at`, releases and open issues together.
- **The headline multiplier is a model, not a measurement.** Projects often say
  so themselves in the same README; the measured tier usually shows a 2–4× effect
  where the banner claims 100×+.
- **One vendor page can carry two multipliers for the same thing.** A launch post
  headlines «over 10× faster», while its own benchmark paragraph further down
  reports «2 minutes per task versus 11 minutes before — over 5× faster», and the
  17×/26× belongs to a narrower metric (time from seeing a change to clicking).
  Quote the benchmark's own two numbers and name the metric the banner used; never
  repeat only the banner figure.
- **«Бесплатно» проверяется по странице поддержки, а не по анонсу.** Блог пишет
  «at no cost to eligible users», а кто такой eligible и где лимиты — только в
  help-статье: 18+, личный аккаунт, выключенные регионы, общие compute-лимиты,
  потолок параллельных задач и одновременно отслеживаемых обязательств. Прежде
  чем писать «бесплатно», прочитать разделы «What you need» и «Limits» и назвать
  их условия рядом.
- **The vendor's own metrics file can contradict the vendor's card.** Read
  `results.jsonl` (or equivalent) before repeating a "99,7 %" style claim.
- **Vendor-reported and independently-run scores for the same benchmark are two
  different numbers.** A card's Terminal-Bench figure can sit 15 points above a
  third-party run (Vals AI and similar publish their own leaderboards). Report the
  independent number, name the gap, and never average the two — the vendor number
  is a claim, the independent run is evidence.
- **Leaderboard ranks are not facts.** Two aggregators rank the same category
  differently because each scores its own weighted composite over different boards.
  Cite the named index and its date ("#1 on <Index> as of <date>"), prefer rows
  that name who ran each benchmark, and never write "лучшая модель" — write
  "лучшая по индексу X". A model missing a board is not a zero; it is a gap.
- **Names lie about size.** "35B" in a model name can be a 56B checkpoint; take
  `safetensors.total`, and derive weight size from the real file listing. Ratios
  built on the rounded name are off by a few points: 671B against "14B" reads as
  48×, against 14.77B it is 45×. Recompute every "в N раз" from the exact figure.
- **Do not execute the artifact to evaluate it.** `npx -y`, `curl | sh`, and
  installers run third-party code with the host's rights. Read `package.json`
  scripts and the install path first; if a run is genuinely needed, do it in a
  throwaway directory on a machine the owner has cleared, and say so.
- **Do not restate the promo in your own voice.** Anything you repeat becomes
  your claim; attribute or correct it.
- **"Released a model" needs weights, not a repository.** A repo holding only
  README + a tech report is an announcement: say "объявили, весов нет, запустить
  нельзя". Check `contents` before writing the word "выпустила".
- **Code licence and weights licence are two different documents.** A repo under
  Apache-2.0 can ship weights under a custom community licence: `cardData.license`
  returns `other`, and the LICENSE adds an attribution line in any product, a revenue
  threshold that forces a commercial deal, and a ban on training other models on its
  outputs. Read the weights LICENSE before writing "open source"; when they differ,
  the honest phrasing is "код открыт, веса — под своей лицензией".
- **Считайте то, что считает пост, по дереву репозитория.** «630 стилей»,
  «16 переносов», «15 фильмов» проверяются одним вызовом:
  `GET /repos/O/R/git/trees/main?recursive=1`, затем подсчёт уникальных
  каталогов по сегменту пути. README может округлять, а медиа часто лежит не
  в git: «630 видео» при двух превью в репозитории — это про сайт, а не про клон.
- **Promo video proves what it shows, not what it omits.** When a claim is about a
  specific button or flow, extract frames (`ffmpeg -ss N -i v.mp4 -frames:v 1`,
  tile them into one montage) and report "в кадрах этого шага нет" — absence in a
  30-second clip is not evidence the feature is missing.
- **Числа с видео берутся из первоисточника, а не из vision по кадру.** Vision на
  мелком HUD-тексте ошибается и путает модели: по одному кадру он выдавал «AMD EPYC»
  вместо Xeon, «180.9» вместо «108.9 tok/s», «Qwen2.5-3B» вместо «Qwen3.5-9B». Кадры —
  для крупного (BIOS, сообщения загрузки, есть ли шаг), а tok/s, модель, VRAM, CPU — из
  коммит-сообщения (`GET /repos/O/R/commits/<sha>` — там автор пишет стенд: плата, BIOS,
  CPU, GPU, скорость), README или поста автора. Если цифра есть только в кадре — кроп +
  LANCZOS-апскейл 4–8× и OCR (`rapidocr_onnxruntime` в tools-python, его `pip`;
  `opencv-python-headless` вместо opencv-python, иначе `ImportError: libGL.so.1`), но
  и после OCR писать «по кадру, не проверено».
- **BIOS-меню показывает установленную систему, а не стенд демо.** Запись `proxmox` в
  Boot Override значит лишь, что на диске стоит Proxmox, — прогон мог идти с USB в обход
  него. Обратное тоже неверно: «та же машина, что была хостом» из списка загрузки не
  следует. Аппаратуру брать из коммита: `Tested on physical <плата> (<BIOS>, <CPU>)`.
- **Ссылка «проект тут» может вести на ветку — в ней отчёты честнее поста.**
  `GET /repos/O/R/branches/<branch>` → sha → `/git/trees/<sha>?recursive=1`, затем искать
  `*REPORT*.md` и `docs/`. Там написано то, чего нет в посте: «three UEFI guests on one
  Linux KVM host … via VFIO» («голое железо» = гости без ОС, но хост Linux), «the fault
  was staged» (баг постановочный), «film … pauses shortened» (ролик смонтирован), «one
  passing take in two attempts» (прогон не серийный), а на ранних этапах — CPU-симулятор
  с синтетическим tok/s. Цитировать отчёт, а не пост.
- **«Это уязвимость» — проверять новизну.** Загрузочная USB-флешка = произвольный код до ОС
  и без этого демо (Live USB с Linux + CUDA). Демо не создаёт нового вектора: риск
  определяют разрешённая загрузка с USB, Secure Boot и физический доступ. Так и писать
  вместо повтора «огромная уязвимость».
- **"За последние 24 часа" starts from `date -u`, not from the digest page date.**
  A page dated today collects items from the last 1–3 days; take each item's own
  timestamp and drop anything older than the window before ranking.
- **A security post can be right about the CVE and wrong about everything around it.**
  The score and the vulnerability check out, while the affected-product list is the
  author's extrapolation, the exploitation timeline is off by a day, and the
  ransomware flag from KEV is omitted. Verify the CVE itself, then verify each
  surrounding sentence separately — see `references/security-advisories.md`.
- **Expert quadrants and vendor scorecards are coordinates, not measurements.**
  They are usually labelled as expert estimates in their own footnote. Cross-check
  against adoption data before repeating them: a company placed among "leaders" can
  sit below 3 % usage, and an "open platform" in the niche quadrant can outrank
  commercial tools. When two such artifacts disagree with each other about the same
  company's name, they were generated rather than researched — say so and use the
  measured survey instead.
- **Multi-select survey percentages sum above 100 %.** Report them as "share of
  respondents who ticked it", never as market share or paid seats; name the sample
  size and the audience bias (a developer-survey sample over-represents its own users).
- **Post date is not artifact date.** A "released / trained / shipped" story is often
  about a model or paper published months earlier that just won an award or got press.
  Check Hugging Face `createdAt`, arXiv `published`/`updated`, the repo's first commit
  and the vendor's changelog before repeating the tense; a year-old checkpoint
  announced as today's release changes what the news means.
- **The baseline may be the model's own teacher.** Distilled models get compared with
  the model they were distilled from: the post says "обошла DeepSeek", the paper says
  "outperforms its SFT teacher". Name the relationship, then open the full results
  table — the tasks where the subject loses (agentic SWE, long-horizon repo work) are
  usually missing from the promo list of wins, and that omission is the story.
- **"Officially released" must match the vendor's own label.** Search the vendor's
  support or docs page for "Experimental", "Beta", "Early access". A client can be
  opt-in beta for paying subscribers while the post calls it a release; report the
  label, the gate (which plan, which platforms) and the known bugs, not the framing.
- **A vendor's "nothing changes" can hide a widened base.** An announcement saying
  "royalties don't change" sat next to a changelog line "expands the revenue included
  in the royalty calculation, including revenue earned through a licensee's hosted
  environment". Rates staying the same is not the terms staying the same: for licensing,
  pricing and ToS claims read the changelog or the agreement itself, not the summary.
- **A vendor's "fraction of the memory" is not a number.** When the post says "much
  less RAM", the vendor page usually refuses figures and the only number comes from a
  hands-on outlet ("290 MB early build vs 500–600 MB old client"). Report that figure
  with its source and its real magnitude — roughly 2×, not "в разы".
- **Ops/s and FLOPS are different units until the vendor proves otherwise.** A photonic
  "10¹⁷ operations per second" set against a CPU's GFLOPS or a GPU's TFLOPS is not a
  comparison: the operation type (analog multiply-accumulate vs FP32 FMA), precision,
  measurement method and power draw are usually unpublished, and a trade outlet may say
  so outright. Quote the ratio only against the vendor's own baseline at the same
  precision; a GPU's FP32 number is its weakest, tensor FP8 is 20–30× higher, which turns
  "1500×" into double digits.
- **A wave of breaches is not "one attack".** Before repeating "крупнейшая кибератака в
  истории", check whether the coverage describes a single event or a series: the
  incidents usually have different actors, vendors and dates, and attribution is
  unconfirmed (the prime minister saying "no state hand" is a fact worth quoting).
  Empty shelves in some regions and downed online services are local outages, not a
  paralysed country — take the outlet's own framing ("worst month for cyber attacks").
- **Vendor course claims: duration comes from the course page, not the post.** "9+
  hours" is often the whole learning path (course + prep module + practice exam),
  while the course itself is 6–7 h with a stated module count; "OpenAI API" may be
  the Agents SDK. If the certification page is down, exam format and pass score may
  exist only in third-party guides — label them secondary rather than quoting as
  vendor-confirmed.
- **Headline seconds are batched throughput or time-to-first-audio, not one song.**
  The results table carries the conditions — batch of N, quant, backend, card.
  "24 s per track" can be four songs at once on a 5090, while a single song takes
  55 s and first audio arrives in 4.4 s. Quote the row with its conditions and say
  which of the three numbers the post used.
- **Minimum-hardware bullets contradict the install table.** "Runs on a 16 GB Mac"
  falls apart against the memory row: 7.9 GB language model plus 17 GB DiT/decoder
  is ~25 GB, measured on a 48 GB machine. A staged 8 GB mode on CUDA does not imply
  the same on Apple silicon. Check the install/memory table, not the bullet list.
- **A leaderboard placement can belong to another variant.** "First on <leaderboard>"
  may be the hosted full model while the open release is the "Flash" edition; the
  only head-to-head is the vendor's own benchmark, where the margin can be under
  1.5 points out of 100. Name the variant, the bench and the margin.
- **First-person essays are self-reported, institutional facts are not.** A story
  of the form "my agents won a grant / did X" is the creator's account: verify the
  program on the funder's own site (amount, split, criteria, whether the recipient
  is listed at all) and label the rest as his words. A grant paid in tokens is not
  cash — quote the split ($5k memecoin + $5k USDC + $5k SOL) and ask who holds the
  keys; "first in the world" is usually the claimant's own slogan, not a checked
  fact.
- **«Сделано за полчаса» проверяется по `created_at`, коммитам и объёму кода.** Репо,
  созданный через несколько часов после анонса, за первые сутки имеет десятки коммитов,
  десяток контрибьюторов и мегабайты кода — это не полчаса. Сверять `created_at` со
  временем анонса, длину `commits?per_page=100`, `/contributors` и `languages`.
- **Звёзды/форки на скриншоте — снимок на момент скриншота.** Перезапросить
  `stargazers_count`/`forks_count` из API: за часы они меняются в разы (1k на картинке →
  5k в момент проверки), и в ответе называть цифру с датой.
- **Пост отстаёт от репозитория на сутки.** README к моменту проверки может
  заявлять уже другую модель и цифры, чем разбор прошлого дня (9B/105 tok/s →
  35B-A3B/194–226 tok/s): сверять `pushed_at` и README на дату ответа, писать
  «пост устарел», а не пересказывать его цифры как текущие.
- **Одноимённые репозитории — разные проекты.** У «аналога» может быть тёзка: сверять
  `full_name` и автора из API, а не имя из поста; лицензию тоже брать из API
  (`license.spdx_id`).
- **Битые ссылки в пересылке — ищите рабочую по названию, а не цитируйте 404.** Ссылки вида
  `…/hub/blog/<slug>` и `…/<имя>.pdf` к моменту разбора отвечают 404: искать страницу поиском по
  точному заголовку («<название> <сайт вендора>»), а техотчёт — по имени PDF из найденной статьи
  (имя в посте бывает с лишним суффиксом). В ответе называть обе: «ссылка в посте 404, рабочая — …».
- **Числа читать в теле отчёта, а не в блоге.** Блог сокращает и округляет: «до 2 000 GPU» в
  посте оказывается 1 000 GB300 в разделе про обучение, а «менее 20 % цены» — это «at high
  effort … under a fifth of its cost». Скачанный PDF разбирать `pypdf` (в системном python его
  может не быть — `~/.hermes/tools/python-*/bin/python3 -m pip install -q pypdf`; `pdftotext`
  на хосте может отсутствовать) → `"\n".join(p.extract_text() for p in reader.pages)` → grep по
  цифрам и оговоркам; цитировать предложение с условиями (effort, команда, модель, K), а не
  только число. Одна неподтверждённая цифра (число GPU, потолок команды) — повод написать
  «в отчёте этого нет», а не подгонять её под ближайшее похожее число.
