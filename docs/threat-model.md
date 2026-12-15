# Модель загроз (Threat Model)

> **Проєкт:** SDLC Security Demo (Flask) · **Модель:** DevSecOps · **Метод:** STRIDE-per-component + сценарії атак
> **Дата:** 2026-12-15 · **Версія:** 1.0
> Пов'язано з: `docs/requirements-security.md` (вимоги SEC-FR/NFR), `docs/risk-register.csv` (R1–R7).

---

## 1. Контекст і архітектура

Публічний Flask-вебдодаток (`src/app.py`), SQLite БД (`demo.sqlite3` через `src/db.py`), сесійна автентифікація, CI/CD — GitHub Actions (SAST + DAST, див. розд. 6–7).

```
Користувач/атакер ──HTTP──► Flask app ──SQL (sqlite3)──► demo.sqlite3
                         │  ├─ /login (перевірка пароля)     users, posts
                         │  ├─ /search (LIKE-пошук)         SECRET_KEY -> підпис сесії
                         │  └─ /echo (відлуння msg)
                         └─► Заголовки/cookie (HttpOnly?, SameSite?)
```

**Межі довіри:** (а) HTTP-ввід користувача; (б) запит → БД; (в) дані → HTML-відповідь; (г) секретний ключ сесії.
**Актори:** легітимний користувач (alice/bob), неавторизований відвідувач, зовнішній атакер.
**Припущення:** HTTPS термінується поза застосунком (флаги `Secure` — на майбутнє); БД однофайлова.

---

## 2. STRIDE-матриця

| STRIDE | Загроза в цьому застосунку | Компонент | Ризик | Контролі (вимоги → інструменти) |
|--------|---------------------------|-----------|-------|---------------------------------|
| **S**poofing | Підробка/вгадання облікових даних; слабкий захардкодений `SECRET_KEY` → підробка сесії | `/login`, сесія Flask | R3, R6 | SEC-FR-02/03/08 · Semgrep `flask-secret-*`, `flask-plaintext-password-compare` |
| **T**ampering | SQLi змінює вибірку/дані; XSS підмінює вміст сторінки | `/search`, `/echo` | R1, R2 | SEC-FR-04/05 · Semgrep `flask-sqli-stale-fstring`, Bandit B608, ZAP active |
| **R**epudiation | Немає журналу логінів → неможливо довести дії | `/login` | R5 | SEC-FR-07 · ручне ревью, майбутнє логування |
| **I**nformation disclosure | XSS краде cookie; сирий SQL у відповіді; debug-сторінки помилок | `/echo`, `search.html`, debug | R2, R6, R7 | SEC-FR-05/08/09 · ZAP (cookie/CSP/errors), Semgrep `flask-sql-disclosed-*` |
| **D**enial of service | Дорогі/смертельні запити в `/search`; DAST може «покласти» dev-сервер | `/search` | — (низький) | SEC-NFR-04 · обмеження темпу ZAP (`-m 3`), таймаути |
| **E**levation of privilege | Доступ до `/profile` без сесії; передбачувані ролі | `/profile` | R3 | SEC-FR-01 · тест «без cookie → 302» |

---

## 3. Сценарії атак (мінімум три — тут п'ять)

### Сценарій A1. SQL Injection у `/search` (R1, SEC-FR-04)
- **Вектор:** `GET /search?q=' OR '1'='1` — параметр `q` вставляється в SQL f-string'ом: `SELECT ... LIKE '%{q}%'`. Атакер розширює вибірку, через `UNION SELECT` може витягнути `users` (логіни + plaintext-паролі).
- **Виявлення:** SAST — Semgrep `flask-sqli-stale-fstring` (ERROR), Bandit **B608**; DAST — OWASP ZAP active scan (SQLi на `/search`); ручний payload-тест.
- **Пом'якшення:** параметризований запит `execute("... LIKE ?", (f"%{q}%",))`; принцип найменших прав (окрема read-only роль для БД); тест на `' OR '1'='1` у регресії.

### Сценарій A2. Reflected XSS у `/echo` (R2, SEC-FR-05)
- **Вектор:** `GET /echo?msg=<script>alert(document.cookie)</script>` — значення повертається як HTML без екранування. Жертва клікає підроблене посилання → скрипт у її браузері краде сесію.
- **Виявлення:** SAST — Semgrep `flask-reflected-xss-return-fstring` (WARNING); DAST — ZAP passive/active XSS-правила; ручна перевірка браузером.
- **Пом'якшення:** `render_template` (Jinja-автоекранування) або `html.escape(msg)`; заголовок CSP `default-src 'self'`; `HttpOnly` на сесійній cookie як другий рубіж.

### Сценарій A3. Слабка автентифікація /login + plaintext-паролі (R3, SEC-FR-02/03)
- **Вектор:** (а) витік БД/бекапу → всі паролі відкритим текстом; (б) без rate limiting — словникова атака/credential stuffing на `/login` необмежено.
- **Виявлення:** SAST — Semgrep `flask-plaintext-password-compare` (ERROR); ручний аудит `src/db.py` (seed-паролі у відкритому вигляді); DAST — ZAP (відсутність lockout зафіксувати вручну в звіті).
- **Пом'якшення:** `generate_password_hash`/`check_password_hash` (PBKDF2, сіль автоматично); lockout/rate-limit (напр. 5 спроб → 5 хв); журналювання фейлів (SEC-FR-07).

### Сценарій A4. Підробка сесії через слабкий `SECRET_KEY` (R6, SEC-FR-08/06)
- **Вектор:** fallback `"hardcoded-dev-secret"` відомий з репозиторію → атакер підписує власну сесію (`user_id=1`) без пароля. Плюс `debug=True` — у разі витоку PIN відлагоджувача можливе виконання коду.
- **Виявлення:** SAST — Semgrep `flask-secret-with-hardcoded-fallback`, `flask-hardcoded-secret-key-literal`, `flask-debug-mode-enabled`; DAST — ZAP перевірки cookie/set-cookie і debug-сторінок.
- **Пом'якшення:** секрет лише з оточення, fail-fast без нього; `SESSION_COOKIE_HTTPONLY=True`, `SAMESITE='Lax'` (+`SECURE` на HTTPS); debug — лише локально.

### Сценарій A5. Інформаційне розкриття через `/search` (R7, SEC-FR-09)
- **Вектор:** виконаний SQL відображається на сторінці пошуку (`{{ sql }}`) — атакер бачить схему БД і спрощує A1; помилкові запити дають traceback Flask.
- **Виявлення:** SAST — Semgrep `flask-sql-disclosed-to-template` (WARNING); DAST — ZAP «information disclosure».
- **Пом'якшення:** не передавати `sql=` у шаблон; нейтральні сторінки помилок; `PROPAGATE_EXCEPTIONS=False` поза локальною розробкою.

---

## 4. Початковий аналіз вразливостей (архітектура/дані) — інструментарій і висновки

**Інструментарій (усі — безкоштовні, запускаються локально та в CI):**
1. **Semgrep** — власні правила `.semgrep.yml` (7 правил під очевидно помилкові патерни цього проєкту) + `--config auto` (OWASP Top 10 для Python).
2. **Bandit** — SAST для Python (`bandit -r src -ll`, конфіг `bandit.yaml` без skips).
3. **pip-audit** — SCA-аналіз залежностей (`requirements.txt`) на відомі CVE.
4. **OWASP ZAP baseline** — DAST проти запущеного застосунку (деталі — `docs/dast-process.md`).

**Висновки початкового аналізу** (код на момент аудиту; запускати `make scan` / дивитись артефакти CI `semgrep-reports`, `bandit-reports`, `pip-audit-reports`):

- [x] **R1 SQLi підтверджено** — обидва SAST (Semgrep/Bandit B608) вказують на `src/app.py:/search`; DAST має підтвердити активним сканом.
- [x] **R2 XSS підтверджено** — Semgrep `flask-reflected-xss-return-fstring` на `/echo`; ZAP — у звіті DAST.
- [x] **R3 Weak auth** — Semgrep `flask-plaintext-password-compare` + ручна знахідка plaintext-паролів у `src/db.py`; rate limiting відсутній (зафіксовано як задачу).
- [x] **R6 Секрети/конфіг** — Semgrep: fallback-секрет, `debug=True`; налаштувати `SECRET_KEY` лише з оточення.
- [x] **R4 Залежності** — pip-audit у CI (`pip-audit.sarif`); результат залежить від поточної бази CVE.
- [x] **R5/R7 Процесні** — немає аудит-логів і SQL розкривається в UI (ручні знахідки + Semgrep-правило для R7).

> Точні рядки/ідентифікатори знахідок — у SARIF-артефактах CI та локальних звітах `reports/`. Цей розділ фіксує сам факт і критичність; тріаж — у `docs/sast-process.md`.

---

## 5. Залишкові припущення та межі моделі

- SQLite у цьому demo — вихідна точка DAST; у production очікується окрема БД і міграції.
- Аутентифікація одна факторна; 2FA — backlog (SEC-FR-02 розширення), не блокер навчального обсягу.
- Мережевий периметр/HTTPS — поза кодом застосунку; модель припускає термінацію TLS перед Flask.

## 6. SAST-інтеграція (коротко; повна процедура — `docs/sast-process.md`)

GitHub Actions workflow `.github/workflows/sast.yml`: окремі jobs **Semgrep** (власні правила + `auto`, SARIF у Code Scanning), **Bandit** (`-ll`), **pip-audit**. Тригер: push і Pull Request. ERROR-знахідки валять job (немає `|| true` на вирішальному кроці) — це і є гейт якості в DevSecOps.

## 7. DAST-інтеграція (коротко; повна процедура — `docs/dast-process.md`)

Workflow `.github/workflows/dast.yml`: піднімає застосунок (Flask + тестовий `SECRET_KEY`), проганяє **OWASP ZAP baseline** (`zaproxy/action-baseline`) і зберігає HTML/MD/JSON-звіт у артефакти `zap-reports`. Тригери: вручну, push у `main` зі змінами `src/**`, щотижневий розклад.
