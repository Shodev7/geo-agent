# Установка GEO-агента в Claude Code

Инструкция для того, кто ставит агента у себя: на своей машине, в своём аккаунте,
с его ключами. Занимает 20-30 минут.

---

## 0. Что это

Агент делает две вещи:

1. **Аудит AI-видимости сайта** - меряет живыми запросами, называют ли ChatGPT,
   Perplexity и Gemini бренд, цитируют ли сайт и кого советуют вместо него;
   проверяет техническую готовность к цитированию и собирает отчёт.
2. **Внедрение и замер** - ведёт работы по плану и каждый месяц пересчитывает
   индекс видимости 0-100 по замороженной панели вопросов.

Что это НЕ делает: не ведёт рекламу, не пишет контент пачками без участия человека,
не имеет доступа к CMS сам по себе - код и тексты отдаёт, вставляет человек.

---

## 1. Что поставить на машину

### 1.1 Claude Code

Уже должен быть. Проверка: `claude --version`.

### 1.2 Два MCP-сервера

Оба - сторонние пакеты с открытым кодом, ставятся обычным способом.

**geo-optimizer-skill** - технический аудит: доступ AI-ботов, schema, llms.txt,
46 проверок цитируемости, trust stack.

```bash
python3 -m venv ~/geo-optimizer-skill/.venv
~/geo-optimizer-skill/.venv/bin/pip install geo-optimizer-skill
```

**mcp-geo** - память моделей: знают ли движки бренд без веб-поиска.

```bash
npm install -g @digestseo/mcp-geo
```
Исходники: `github.com/AKzar1el/mcp-geo`

### 1.3 Подключить их к Claude Code

Создать два скрипта-обёртки, которые подхватывают ключи из `.env.local`:

```bash
# ~/geo-optimizer-skill/run-geo-mcp.sh
#!/bin/bash
set -a
[ -f "$HOME/geo-optimizer-skill/.env.local" ] && . "$HOME/geo-optimizer-skill/.env.local"
set +a
exec "$HOME/geo-optimizer-skill/.venv/bin/geo-mcp"
```

```bash
# ~/mcp-geo/run-mcp-geo.sh
#!/bin/bash
set -a
[ -f "$HOME/geo-optimizer-skill/.env.local" ] && . "$HOME/geo-optimizer-skill/.env.local"
set +a
exec node "$(npm root -g)/@digestseo/mcp-geo/dist/cli.js"
```

`chmod +x` на оба, затем прописать в Claude Code как stdio-серверы
с именами `geo-optimizer` и `mcp-geo`.

### 1.4 Ключи API

**Нужны свои.** Чужие ключи не переносить: по ним считается расход и лимиты.

Файл `~/geo-optimizer-skill/.env.local`, права 600:

```
ANTHROPIC_API_KEY=sk-ant-...
PERPLEXITY_API_KEY=pplx-...
GEMINI_API_KEY=...
OPENAI_API_KEY=sk-...
```

Где брать: console.anthropic.com, perplexity.ai/settings/api,
aistudio.google.com, platform.openai.com.

Сколько класть: один полный замер по 15 вопросам на трёх движках стоит
примерно 3-4 доллара. Технический аудит - бесплатно, он не ходит в модели.
На месяц работы хватает $50 на каждый сервис. Включить авто-пополнение,
иначе замер встанет посреди месяца.

Если какого-то ключа нет - агент исключит этот движок из замера и напишет
об этом в отчёте. Не выдумает цифру.

---

## 2. Поставить сам агент

```bash
git clone https://github.com/Shodev7/geo-agent.git
cd geo-agent/agent
mkdir -p ~/.claude/skills ~/.claude/agents
cp -R skills/client-geo-audit ~/.claude/skills/
cp -R skills/commercial-proposal ~/.claude/skills/
cp agents/geo-auditor.md ~/.claude/agents/
```

Проверить, что скопировалось:

```bash
ls ~/.claude/skills/client-geo-audit ~/.claude/agents/geo-auditor.md
```

Проверка: в новой сессии Claude Code написать «проведи GEO-аудит example.com».
Должен подхватиться скилл `client-geo-audit`.

---

## 3. Что внутри

```
agent/agents/geo-auditor.md        субагент: запускается в фоне на 30-60 минут
agent/skills/client-geo-audit/     аудит: плейбук, структура отчёта, CSS, скрипты замера
  SKILL.md                         главный плейбук, его агент читает первым
  references/questions.md          как строить 15 вопросов - ядро всей работы
  references/report_skeleton.md    готовая разметка каждого блока отчёта
  references/checklist.md          проверка перед публикацией
  assets/citations.py              замер цитирования: 3 движка, живые запросы
  assets/competitor_scan.py        разбор конкурентов
  assets/autocomplete.py           карта промптов из автоподсказок Google
  assets/report.css                стиль отчётов
agent/skills/commercial-proposal/  КП на внедрение: структура, разбор эталона, вёрстка A4
agent/tools/                       месячный замер и дашборд
  snapshot.py                      один прогон = одна точка на графике
  dashboard.py                     пересобирает дашборд из истории
  config.example.json              настройки: бренд, домены, веса индекса, цели
  panel.example.json               панель вопросов, замораживается на 3 месяца
  PROTOCOL.md                      правила замера и разбор просадок
```

---

## 4. Первый запуск на своём сайте

Подставь свой путь к распакованному архиву в переменную и выполни целиком:

```bash
PKG=путь/к/geo-agent/agent
mkdir -p ~/geo/<домен>/{tools,data,deploy} && cd ~/geo/<домен>
cp -R ~/.claude/skills/client-geo-audit/assets/. tools/
cp "$PKG"/tools/snapshot.py "$PKG"/tools/dashboard.py "$PKG"/tools/style.css tools/
cp "$PKG"/tools/config.example.json tools/config.json
cp "$PKG"/tools/panel.example.json tools/panel.json
```

Дальше: заполнить `config.json` - бренд, его написания, домены, город и страну
аудитории. Собрать 15 вопросов в `panel.json` строго по продуктам компании
и на языке клиентов - правила в `references/questions.md`. Это главный артефакт,
от него зависит всё остальное.

Снять базовую точку:

```bash
python3 tools/snapshot.py --label M0 --date $(date +%F)
python3 tools/dashboard.py
```

Дальше раз в месяц тот же прогон с меткой M1, M2, M3. Панель не менять:
поменяли вопросы - сравнивать больше не с чем.

---

## 5. Чего делать нельзя

- **Менять панель вопросов между замерами.** Это убивает всю историю.
- **Переносить чужие ключи API.** Каждому свои.
- **Выдумывать цифры, если движок не ответил.** Нет кредитов - движок
  исключается из замера, и об этом пишется в отчёте.
- **Показывать госсайты и медиа как «конкурентов».** В ответах AI много
  gov и новостей, их надо отфильтровывать: в коде это `domain_kind`.
- **Обещать цитирование раньше 4-8 недель.** Техническая часть работает
  сразу, попадание в ответы - через месяц-два.

---

## 6. Куда смотреть дальше

`skills/client-geo-audit/SKILL.md` - весь плейбук: порядок сбора фактов,
как считается оценка 0-10, структура отчёта, частые находки.
`tools/PROTOCOL.md` - как читать замер и что делать, если цифра не растёт.

---

## Что ставится со стороны

Два чужих пакета, оба из публичных реестров, оба MIT. Проверь сам перед установкой,
решение твоё:

| Пакет | Где | Что это | Зависимости |
|---|---|---|---|
| `geo-optimizer-skill` | PyPI, версия 4.34.1, 116 релизов | CLI аудита страницы: разметка, llms.txt, боты, цитируемость | click, requests, beautifulsoup4, lxml, urllib3, rich |
| `@digestseo/mcp-geo` | npm, версия 0.4.0, 31 версия с июля 2026 | MCP-сервер мониторинга упоминаний бренда | zod, MCP SDK |

Зависимости у обоих обычные и широко используемые, ничего экзотического. Сам агент
(скиллы, скрипты в `tools/`) от них не зависит жёстко: без `mcp-geo` работает всё,
кроме трекинга упоминаний, без `geo-optimizer-skill` не считается блок «техника»,
остальной замер идёт.

---

## Проверка установки

В папке `agent/tools` лежит `check.sh`. Она ничего не меняет, только смотрит, что на
месте: программы, CLI, скиллы, ключи, и делает один живой запрос к Perplexity.

```bash
bash путь/к/geo-agent/agent/tools/check.sh
```

Запускать после установки и каждый раз, когда что-то перестало работать. Строки `НЕТ` в
выводе - это то, что надо закрыть, в каждой написано как.

---

## Если не запускается

**«Нет такого файла» или «No such file or directory» на путях вида `/Users/...`**
Значит файл остался с чужой машины. В этом пакете таких путей нет: скрипты ищут ключи и
CLI сами, через `$HOME`, переменные `GEO_ENV_FILE` и `GEO_BIN` или через PATH. Если такое
встретилось - напиши, какой файл и какая строка.

**`geo: command not found` или скрипт не находит CLI**
CLI не установлен или лежит в нестандартном месте. Поставить:

```bash
python3 -m venv ~/geo-optimizer-skill/.venv && ~/geo-optimizer-skill/.venv/bin/pip install geo-optimizer-skill
```

Если он уже стоит в другом месте, укажи путь явно:

```bash
export GEO_BIN=/полный/путь/до/geo
```

**Claude не подхватывает скилл**
Скиллы читаются при старте сессии. Скопировал - перезапусти Claude Code. Проверка:
`ls ~/.claude/skills/client-geo-audit/SKILL.md`.

**Ключи лежат не в `~/geo-optimizer-skill/.env.local`**
Укажи свой путь:

```bash
export GEO_ENV_FILE=/полный/путь/до/.env.local
```

Скрипт также подхватит `.env.local`, если положить его рядом с папкой `tools` проекта.

**`insufficient_quota`, код 429 у OpenAI или 402 у Google**
Это не поломка, а пустой баланс. Скрипт честно пометит движок как неизмеренный и посчитает
по остальным. Для работы хватает одного Perplexity.

**Отчёт собрался без оформления**
Не скопирован `report.css`. Проверка:
`ls ~/.claude/skills/client-geo-audit/assets/report.css`.
