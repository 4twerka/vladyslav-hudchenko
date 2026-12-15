# DAST: динамічне тестування (OWASP ZAP) — процес і звіт

> **Інструмент:** OWASP ZAP baseline (`zaproxy/action-baseline`) · **Де:** GitHub Actions `.github/workflows/dast.yml`, artifact `zap-reports` (HTML + MD + JSON).
> **Об'єкт:** запущений застосунок на `http://127.0.0.1:5000` (Flask + SQLite, тестовий `SECRET_KEY` лише для CI-прогону).

---

## 1. Процедура запуску

**У CI (рекомендовано):**
1. Actions → **DAST (ZAP Baseline)** → Run workflow (або дочекатись push у `main` / понеділкового розкладу).
2. Workflow ініціалізує БД (`python src/db.py`), піднімає Flask, чекає доступності (30 спроб × 2 с), проганяє ZAP baseline і зберігає `report_html.html`, `report_md.md`, `report_json.json` в artifact `zap-reports`.

**Локально:**
```bash
cp .env.example .env        # вписати SECRET_KEY (або export SECRET_KEY=...)
pip install -r requirements.txt && python src/db.py
flask --app src/app.py run --port=5000 &   # або: docker compose up -d --build
make zap                                  # або: docker compose --profile dast up zap
# Звіт: reports/zap/zap.html
```

## 2. Параметри сканування

| Параметр | Значення | Коментар |
|----------|----------|----------|
| Target | `http://127.0.0.1:5000` (локально `http://host.docker.internal:5000` / `http://app:5000`) | Поверхня: `/`, `/login`, `/search`, `/echo`, `/profile` |
| Режим | baseline (passive + spider, `-a` ajax) | Швидка перевірка поверхні без руйнівних атак |
| Обмеження | `-m 3` (макс. 3 хв на активну фазу), `fail_action: false` | Звіт формуємо завжди; гейт — за тріажем нижче |
| Формат | HTML (людина), MD (швидкий огляд), JSON (машинний) | Усі три — в artifact `zap-reports` |

## 3. Короткий звіт за знахідками (таблиця критичності)

Заповнюється за `zap-reports/report_md.md` після запуску. Очікувані класи для цього застосунку:

| # | Проблема (ZAP alert) | Рівень ZAP | CWE / OWASP | Ендпоінт | Пов'язаний ризик | Дія |
|---|----------------------|------------|-------------|----------|------------------|-----|
| D1 | SQL Injection (active) | **High** | CWE-89 / A03 | `/search?q=` | R1 | Задача `security` Critical; параметризувати запит |
| D2 | Cross-Site Scripting (Reflected) | **High** | CWE-79 / A03 | `/echo?msg=` | R2 | Екранування + CSP |
| D3 | Missing Anti-clickjacking Header / CSP | Medium | CWE-1021/693 / A05 | усі сторінки | R6 | Заголовки `X-Frame-Options`, `Content-Security-Policy` |
| D4 | Cookie Without Secure / SameSite Flag (за наявності) | Medium | CWE-614/565 / A07 | `Set-Cookie: session` | R6 | `SESSION_COOKIE_SECURE/SAMESITE/HTTPONLY` |
| D5 | Absence of Anti-CSRF Tokens (форма логіну) | Medium | CWE-352 / A01 | `/login` POST | — | CSRF-токен (Flask-WTF) — backlog |
| D6 | Information Disclosure (SQL/деталі помилок) | Low–Medium | CWE-201/209 / A05 | `/search` | R7 | Прибрати `{{ sql }}` з шаблону |

> ⚠️ Остаточні рівні й перелік — з конкретного `report_md.md` прогону. Якщо ZAP не підтвердив D1/D2 на baseline, це **не** скасовує SAST-знахідок: baseline пасивний; для підтвердження потрібен active/full scan вручну або SAST-подтвердження (Semgrep/Bandit).

## 4. Тріаж після DAST

1. High → задача GitHub Issue `security` (як у `docs/sast-process.md` розд. 4) з лінком на artifact `zap-reports` і прогон.
2. Medium → задача з SLA 30 днів; Low → backlog.
3. Після виправлення — повторний прогін DAST; у задачі лінк на зелений/чистий звіт. False positive — обґрунтування в задачі + запис у цьому файлі.

## 5. Обмеження методу

Baseline не виконує авторизованих сценаріїв (логін+профіль) і не покриває бізнес-логіку — потрібен authenticated scan або ручний пентест-чекліст; це зазначено в підсумковому аудиті як прогалину поточного рівня.

---

### Журнал прогонів

| Дата | Run URL / artifact | High | Medium | Low | Info | Нові задачі |
|------|--------------------|------|--------|-----|------|-------------|
| 2026-12-15 | artifact `zap-reports` (CI) | див. D1/D2 | див. D3–D5 | D6 | — | за результатами тріажу |
