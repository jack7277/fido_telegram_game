# 📚 Индекс документации FIDO Telegram Bot

**Обновлено:** 2026-12-13
**Расположение:** документы лежат в каталоге `wiki/`; `CLAUDE.md` остался в
корне репозитория — его автоматически подхватывает AI-harness.
**Статус проекта:** игровая логика — 100% паритет с C++ FIDO v1.8
(HEADLESS_AUDIT.md); UI — Telegram-бот с кнопками; 101 тест, покрытие ~30%.

---

## 🎯 Начало работы

### Для пользователей
1. **[README_TELEGRAM.md](README_TELEGRAM.md)** — описание проекта, установка, как играть
2. **[ENV_SETUP.md](ENV_SETUP.md)** — настройка токена (`.env` / `.env.example`)

### Для разработчиков
3. **[CLAUDE.md](../CLAUDE.md)** — инструкции для AI-агента: архитектура, системы, частые задачи
4. **[TESTING.md](TESTING.md)** — руководство по тестированию (pytest, покрытие, headless-аудит)
5. **[TECHNICAL_NOTES.md](TECHNICAL_NOTES.md)** — технические решения (изоляция, автосохранение, сетевой слой, дат)

---

## 📊 Статус проекта (актуальные документы)

6. **[НЕРЕАЛИЗОВАННЫЙ_ФУНКЦИОНАЛ.md](НЕРЕАЛИЗОВАННЫЙ_ФУНКЦИОНАЛ.md)** ⭐ — что реализовано, что сознательно
   не перенесено из C++, реальный остаток (сверено с кодом 2026-12-12)
7. **[HEADLESS_AUDIT.md](HEADLESS_AUDIT.md)** ⭐ — аудит паритета с C++ FIDO v1.8
   (агент-симулятор `headless_sim.py`, 2026-12-07): OK=52, FAIL=0, WARN=0
8. **[CHANGELOG.md](CHANGELOG.md)** — история изменений (от 0.1 alpha до Эхо-UI)
9. **[PROJECT_COMPLETE.md](PROJECT_COMPLETE.md)** — отчёт о завершении v3.0 (2025-11-08)
   + сводка изменений декабря 2026

---

## 🔬 Исторические отчёты (не редактировать под текущий код)

10. **[CRITICAL_BUGS_SUMMARY.md](CRITICAL_BUGS_SUMMARY.md)** — 10 «критических» ошибок
    сравнения C++/Python; все исправлены (коммиты 1.0/1.0.1), статус 2026-12-12
11. **[COMPARISON_REPORT.md](COMPARISON_REPORT.md)** — черновик построчного сравнения
    (устарел; замещён HEADLESS_AUDIT.md и CRITICAL_BUGS_SUMMARY.md)
12. **[POINTS_SYSTEM_IMPLEMENTATION.md](POINTS_SYSTEM_IMPLEMENTATION.md)** — отчёт о
    системе поинтов (v3.0, 2025-11-08)
13. **[SPECIAL_OFFERS_IMPLEMENTATION.md](SPECIAL_OFFERS_IMPLEMENTATION.md)** — отчёт о
    спецпредложениях работы (v2.2, 2025-11-08)

---

## 🗂️ Не-документация (код и инфраструктура)

- `models.py`, `game_logic.py`, `telegram_bot.py` — основные модули (см. CLAUDE.md)
- `tg_net.py` — сетевой слой (IP-пиннинг, ретраи, `PROXY`)
- `headless_sim.py` — агент-симулятор аудита паритета с C++
- `c_src/` — оригинальный C++ FIDO v1.8 (FIDO.CPP, DATE.CPP, WNDS.C + расшифровки)
- `Dockerfile`, `docker-compose.yml`, `docker-compose.dev.yml` — запуск в контейнере
- `tests/` — pytest: unit (models, game_logic, tg_net) + integration (сценарии)
- `1.BBS`–`10.BBS` — ASCII-арт заставок BBS (CP866)

---

## 🎯 С чего начать?

### Новый пользователь
1. README_TELEGRAM.md → 2. ENV_SETUP.md → запускай `python run_bot.py`

### Разработчик
1. CLAUDE.md (архитектура и системы)
2. НЕРЕАЛИЗОВАННЫЙ_ФУНКЦИОНАЛ.md (текущий статус и остаток)
3. HEADLESS_AUDIT.md (что и как проверялось против C++)
4. Тесты: `python -m pytest tests -q`; паритет: `python headless_sim.py --games 5 --days 60`

### AI-помощник
1. CLAUDE.md — основные инструкции
2. НЕРЕАЛИЗОВАННЫЙ_ФУНКЦИОНАЛ.md — статус проекта
3. CHANGELOG.md — история

---

## 📌 Удалённые файлы (устаревшие)

- ❌ `FINAL_STATUS.md` — заменён на PROJECT_COMPLETE.md
- ❌ `CODE_READINESS_REPORT.md` — устаревший промежуточный отчёт
- ❌ `TEST_REPORT.md` / `FINAL_TEST_REPORT.md` — отчёты о тестировании удалены;
  актуальные цифры — в TESTING.md и CHANGELOG.md
- ❌ `BUGFIX_MARKDOWN_ESCAPE.md`, `USER_ISOLATION_ANALYSIS.md`, `AUTOSAVE_FEATURE.md` —
  включены в TECHNICAL_NOTES.md

---

**Последнее обновление:** 2026-12-13