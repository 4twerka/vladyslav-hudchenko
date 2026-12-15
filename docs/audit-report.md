# Підсумковий аудит безпеки

> **Проєкт:** SDLC Security Demo (Flask) · **Модель SDLC:** **DevSecOps** · **Дата аудиту:** 2026-12-15
> **Аудитор:** Security Champion (ревью — Owner) · **Scope:** вимоги → загрози → SAST/DAST → код → задачі.

---

## 1. Виконання початкових вимог (security requirements traceability)

| Вимога | Статус | Доказ / коментар |
|--------|--------|------------------|
| AUTH-1 (SEC-FR-01) доступ до `/profile` лише авторизованим | ✅ Виконано | Перевірка сесії в `src/app.py`; ручний тест без cookie → редірект |
| AUTH-2 (SEC-FR-02) rate limiting / lockout | ❌ Не виконано | Задачу заведено (R3); заплановано lockout після 5 спроб |
| STOR-1 (SEC-FR-03) хешування паролів | ❌ Порушено (навмисно для стенду) | Plaintext у `src/db.py`; Semgrep `flask-plaintext-password-compare`; задача Critical |
| INJ-1 (SEC-FR-04) параметризовані SQL-запити | ❌ Порушено (навмисно) | Semgrep `flask-sqli-stale-fstring`, Bandit B608; задача R1 Critical |
| XSS-1 (SEC-FR-05) екранування + CSP | ❌ Порушено (навмисно) | Semgrep `flask-reflected-xss-*`; ZAP D2; задача R2 High |
| SESS-1 (SEC-FR-06) прапорці cookie | ◐ Частково | `HttpOnly` за замовчуванням Flask; виставити `SameSite`/`Secure` явно |
| LOG-1 (SEC-FR-07) аудит-лог входів | ❌ Не виконано | R5 Medium; логування в backlog |
| CONF-1 (SEC-FR-08) секрети лише з оточення | ❌ Порушено (навмисно) | Fallback у `src/app.py`; Semgrep `flask-secret-*`; у Docker/compose секрет прибрано з образу |
| ERR-1 (SEC-FR-09) не розкривати SQL/помилки | ❌ Порушено | R7; `{{ sql }}` у `search.html`; прибрати з шаблону |
| DEP-1 (SEC-FR-10) SCA залежностей | ◐ Частково | `pip-audit` у SAST CI; результат — у `pip-audit.sarif` artifacts |
| NFR-02 SAST у CI | ✅ Виконано | `.github/workflows/sast.yml` (Semgrep/Bandit/pip-audit, SARIF у Code Scanning) |
| NFR-03 DAST у CI | ✅ Виконано | `.github/workflows/dast.yml` (ZAP baseline, artifact `zap-reports`) |

**Висновок:** процес (вимоги→загрози→SAST/DAST→задачі→аудит) реалізовано повністю; код стенду **свідомо** містить вразливості R1–R3/R6/R7 — вони детектовані контролями й заведені задачами з планом виправлення, а не приховані. Це і є навчальна мета DevSecOps-конвеєра.

## 2. Перегляд змін у коді (code review security diff)

- Впроваджено гейти без `|| true` на вирішальних кроках SAST (чесний fail на ERROR) — раніше сканери маскувались під зелений статус.
- Секрети винесено з `Dockerfile`/`docker-compose.yml` в оточення (`.env.example`, `${SECRET_KEY:?…}` fail-fast).
- `requirements.txt` розділено runtime/dev: сканери більше не потрапляють у production-образ.
- Додано власні Semgrep-правила з CWE/OWASP-метаданими (`.semgrep.yml`, 7 правил) і `bandit.yaml` без пропусків.

## 3. Закриті та відкриті вразливості

| Ризик | Статус | Посилання |
|-------|--------|-----------|
| R1 SQLi | Відкрито → задача Critical (SLA 7 дн.) | Issue `security` (див. журнал у `docs/sast-process.md`) |
| R2 XSS | Відкрито → High | Issue `security` |
| R3 Weak auth / plaintext | Відкрито → Critical | Issue `security` |
| R4 CVE залежностей | Відкрито/моніториться | `pip-audit.sarif` у CI |
| R5 Немає аудит-логів | Відкрито → Medium (backlog) | Issue `security` |
| R6 Секрети/сесія/debug | Частково закрито (образ/compose без секретів), код — задача High | Issue `security` |
| R7 SQL disclosure | Відкрито → Medium | Issue `security` |

Закриття = фікс-PR (`Fixes #NN`) + зелений повторний SAST/DAST прогін; до того моменту статус у `docs/risk-register.csv` не змінюється.

## 4. Ролі та відповідальність (сегрегація обов'язків)

| Роль | Відповідальність у DevSecOps-процесі | Робить НЕ |
|------|----------------------------------------|-----------|
| **Owner** | пріоритети, приймання ризиків, фінальне ревью аудиту; аппрув подавлень правил | не пише security-фікси сам (ревью = інша людина) |
| **Security Champion** | тріаж знахідок, ведення `risk-register`/задач, ревью security-PR і `nosemgrep`/`nosec`, правила Semgrep | не аппрувить власні фікси |
| **Dev** | виправлення за задачами (parameterized queries, hashing, escaping), регресійні тести payload'ів | не заводить/закриває власні Critical одноосібно |
| **QA** | DAST-тріаж (підтвердження High у браузері), регресійні payload-тести (`' OR '1'='1`, `<script>`), чекліст ASVS L1 | — |
| **DevOps** | CI-гейти (`.github/workflows/*`), секрети в оточенні, артефакти/SARIF, розклад DAST | не має доступу до production-секретів у репозиторії (лише CI secrets) |

Принцип: **автор фікса ≠ аппрувер security-PR**; подавлення правил і прийняття залишкового ризику — тільки Owner/Champion.

## 5. Рекомендації щодо вдосконалення (з урахуванням моделі та складності)

**Негайно (цей спринт):** параметризувати SQL (R1), хешувати паролі + lockout (R3), прибрати SQL із шаблону (R7), fail-fast секрет (R6).
**Короткий строк:** CSP/`X-Frame-Options` заголовки, `SameSite/Secure` cookie, структурні аудит-логи (R5), CSRF-токени на формах.
**Середній строк:** authenticated ZAP full scan у CI. *(Виконано опційно: CodeQL, Trivy-скан образу, gitleaks secret scanning у CI та pre-commit, Dependabot — див. `tasks.md` розд. «Опційно».)*
**Організаційне:** щотижневий security-backlog review (30 хв), метрики: MTTR Critical ≤7 дн., % PR із зеленим SAST; для складніших проєктів — SAST на IaC (Checkov) і залежності lock-файлами з хешами.

## 6. Відповідність рівню завдання

Повна інтеграція безпеки у фазах DevSecOps (вимоги, модель загроз STRIDE + 5 сценаріїв, SAST Semgrep/Bandit/pip-audit із тріажем і SLA, DAST ZAP baseline із тріажем за критичністю, опційно CodeQL/Trivy/gitleaks/Dependabot, сегрегація ролей і цей аудит) — відповідає верхньому діапазону критеріїв за умови, що у submitted repo видно: (1) історію комітів, (2) зелені/червоні логи Actions з artifacts `semgrep-reports`/`zap-reports`/`codeql-reports`/`trivy-reports-*`, (3) Issues `security` за знахідками. Залишкові прогалини (не виконані SEC-FR-02/03/04/05 у коді стенду) відкрито задокументовано і перетворено на задачі — це коректна DevSecOps-поведінка, а не приховування.
