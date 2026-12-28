#!/bin/bash
# Проверка, что агент установлен и готов к работе.
# Запуск:  bash check.sh
# Ничего не меняет, только смотрит.

ok(){ printf "  \033[32mОК\033[0m   %s\n" "$1"; }
no(){ printf "  \033[31mНЕТ\033[0m  %s\n" "$1"; FAIL=1; }
warn(){ printf "  \033[33m~\033[0m    %s\n" "$1"; }
FAIL=0

echo
echo "1. Программы"
command -v claude >/dev/null && ok "claude есть: $(claude --version 2>/dev/null | head -1)" || no "claude не найден. Поставить Claude Code"
command -v python3 >/dev/null && ok "python3 есть: $(python3 --version)" || no "python3 не найден"
command -v node >/dev/null && ok "node есть: $(node --version)" || warn "node не найден. Нужен только для mcp-geo и публикации на Vercel"

echo
echo "2. CLI geo-optimizer"
GEO=""
for c in "$GEO_BIN" "$HOME/geo-optimizer-skill/.venv/bin/geo" "$HOME/.venvs/geo-optimizer-skill/bin/geo" "$(command -v geo 2>/dev/null)"; do
  [ -n "$c" ] && [ -x "$c" ] && GEO="$c" && break
done
if [ -n "$GEO" ]; then ok "найден: $GEO"
else no "не найден. Установка: python3 -m venv ~/geo-optimizer-skill/.venv && ~/geo-optimizer-skill/.venv/bin/pip install geo-optimizer-skill"; fi

echo
echo "3. Скиллы и агент в Claude Code"
[ -f "$HOME/.claude/skills/client-geo-audit/SKILL.md" ] && ok "скилл client-geo-audit" || no "скилл client-geo-audit не скопирован, см. INSTALL.md шаг 2"
[ -f "$HOME/.claude/skills/client-geo-audit/assets/report.css" ] && ok "стиль отчётов report.css" || no "report.css не скопирован, отчёт соберётся без оформления"
[ -f "$HOME/.claude/skills/commercial-proposal/SKILL.md" ] && ok "скилл commercial-proposal" || warn "скилл commercial-proposal не скопирован, КП собрать не получится"
[ -f "$HOME/.claude/agents/geo-auditor.md" ] && ok "субагент geo-auditor" || warn "субагент не скопирован, аудит можно гонять и без него"

echo
echo "4. Ключи"
ENVF="${GEO_ENV_FILE:-$HOME/geo-optimizer-skill/.env.local}"
if [ -f "$ENVF" ]; then
  ok "файл ключей: $ENVF"
  for k in PERPLEXITY_API_KEY OPENAI_API_KEY GEMINI_API_KEY; do
    v=$(grep -E "^$k=" "$ENVF" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'"'"' ')
    case "$v" in
      ""|*...) [ "$k" = "PERPLEXITY_API_KEY" ] && no "$k не заполнен. Это минимум, без него замер не пойдёт" || warn "$k не заполнен. Этот движок мерить не получится" ;;
      *) ok "$k заполнен (${#v} символов)" ;;
    esac
  done
else
  no "файла ключей нет: $ENVF. Создать по образцу из INSTALL.md шаг 1.4"
fi

echo
echo "5. Живая проверка Perplexity"
if [ -f "$ENVF" ]; then
  KEY=$(grep -E "^PERPLEXITY_API_KEY=" "$ENVF" | head -1 | cut -d= -f2- | tr -d '"'"'"' ')
  if [ -n "$KEY" ] && [ "${KEY%...}" = "$KEY" ]; then
    CODE=$(curl -s -o /tmp/_pplx.json -w "%{http_code}" https://api.perplexity.ai/chat/completions \
      -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
      -d '{"model":"sonar","max_tokens":16,"messages":[{"role":"user","content":"ping"}]}')
    case "$CODE" in
      200) ok "ключ рабочий, ответ получен" ;;
      401) no "ключ не принят (401). Проверить, что скопирован целиком" ;;
      402|429) no "кредиты на Perplexity закончились (код $CODE). Пополнить баланс" ;;
      *) warn "неожиданный ответ: код $CODE" ;;
    esac
  else warn "пропущено: ключ Perplexity не заполнен"; fi
fi

echo
if [ "$FAIL" = "1" ]; then
  echo "Есть незакрытые пункты - смотри строки НЕТ выше."
else
  echo "Всё на месте. Можно запускать первый аудит на своём сайте."
fi
echo
