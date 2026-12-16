# Інтеграція безпеки в SDLC — зведений звіт

## Титульна сторінка

```
КАФЕДРА ІНФОРМАЦІЙНОЇ ТА КІБЕРНЕТИЧНОЇ БЕЗПЕКИ ІМЕНІ
ПРОФЕСОРА ВОЛОДИМИРА БУРЯЧКА
Семінар №7
на тему ІДЕНТИФІКАЦІЯ ТА МІНІМІЗАЦІЯ РИЗИКІВ В ПІДПРИЄМНИЦЬКІЙ ДІЯЛЬНОСТІ
з навчальної дисципліни «Засади відкриття власного бізнесу»
Виконав:
студент групи БІКС612340д.
Худченко Владислав Вікторович
Київ 2026
```

## Опис проєкту

SDLC Security Demo — навчальний Flask-застосунок із навмисно вразливим кодом для практичної роботи «Інтеграція безпеки в SDLC». Застосунок складається з одного модуля маршрутів `src/app.py` (сторінки `/`, `/login`, `/search`, `/echo`, `/profile` і сесійна автентифікація), ініціалізації бази даних `src/db.py` (SQLite, таблиці `users` і `posts`) та шаблонів Jinja у `src/templates/`.

Вразливості закладені свідомо: SQL-ін'єкція у `/search`, reflected XSS у `/echo`, паролі у відкритому вигляді й відсутність обмеження спроб входу в `/login`, захардкодений fallback для `SECRET_KEY`, `debug=True` і вивід виконаного SQL на сторінці пошуку. Вони потрібні, щоб сканери мали реальні знахідки, а цикл «вимоги → модель загроз → SAST/DAST → тріаж → аудит» можна було пройти від початку до кінця. Код не призначений для розгортання поза навчальним середовищем.

У репозиторії налаштовані перевірки безпеки в GitHub Actions: SAST (Semgrep із власними правилами `.semgrep.yml` і `config auto`, Bandit, pip-audit), CodeQL для Python (`security-extended`), Trivy для файлової системи й Docker-образу, gitleaks для пошуку секретів, OWASP ZAP baseline для запущеного застосунку. Додатково підключені Dependabot і локальні pre-commit хуки.

---

## 1. Старт проєкту і репозиторій

- Репозиторій: <https://github.com/4twerka/vladyslav-hudchenko>
- Застосунок: `src/app.py`, `src/db.py`, `src/templates/`.
- Модель розробки: DevSecOps (обґрунтування — `docs/requirements-security.md`, розд. 7).
- Початкові вимоги й ризики: `docs/requirements-security.md`, `docs/risk-register.csv` (R1–R7).
- Документація: `README.md`, `tasks.md`, `SECURITY.md`.

## 2. Аналіз вимог до безпеки

- Функціональні вимоги SEC-FR-01…10 і нефункціональні SEC-NFR-01…07: `docs/requirements-security.md`, розд. 2–3.
- Загрози, цілі безпеки (C/I/A) і відповідність ASVS: `docs/requirements-security.md`, розд. 4–5.
- Зв'язок вимог із контролями: `docs/requirements-security.md`, розд. 8.

## 3. Модель загроз і початковий аналіз

- STRIDE-матриця і п'ять сценаріїв атак A1–A5: `docs/threat-model.md`.
- Реєстр ризиків R1–R7 із ймовірністю, впливом, критичністю та власниками: `docs/risk-register.csv`.
- Початковий аналіз інструментами й висновки: `docs/threat-model.md`, розд. 4.

## 4. Автоматизований SAST у CI

Workflow `.github/workflows/sast.yml` (jobs Semgrep, Bandit, pip-audit) запускається на `push` і `pull_request`. Додаткові конвеєри: `.github/workflows/codeql.yml`, `trivy.yml`, `secret-scan.yml`.

### 4.1. Прогони від 2026-12-16 (коміт `c8be912`)

| Конвеєр | Прогін | Статус | Що показав | Артефакти |
|---------|--------|--------|------------|-----------|
| SAST — Semgrep | [run 49691681724](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681724) | failure (очікувано) | `config auto`: 43 знахідки, серед них ERROR у `src/app.py` (SQLi, XSS, debug); власні правила: 4 знахідки | [`semgrep-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681724/artifacts/16951031956) |
| SAST — Bandit | [run 49691681724](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681724) | failure (очікувано) | B608 (SQLi, `src/app.py:32`), B201 (`debug=True`, `src/app.py:63`), B104 (`0.0.0.0`, `src/app.py:63`) | [`bandit-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681724/artifacts/16950542693) |
| SAST — pip-audit | [run 49691681724](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681724) | failure (очікувано) | `flask==3.0.3`: PYSEC-2026-2151 / CVE-2026-27205, виправлено у 3.1.3 | [`pip-audit-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681724/artifacts/16951365668) |
| CodeQL | [run 49691681810](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681810) | success | `py/sql-injection` (`src/app.py:33`), `py/reflective-xss` (`src/app.py:24`), `py/flask-debug` (`src/app.py:63`) | [`codeql-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681810/artifacts/16951695325) |
| Trivy fs | [run 49691681722](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681722) | success | `requirements.txt`: CVE-2026-27205 (LOW) | [`trivy-reports-fs`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681722/artifacts/16951701307) |
| Trivy image | [run 49691681722](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681722) | failure (гейт HIGH/CRITICAL) | 11 HIGH-знахідок у базовому образі (openssl/libssl3t64, libzstd1, libc6/libc-bin, jaraco.context, wheel) | [`trivy-reports-image`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681722/artifacts/16948874731) |
| Secret scanning (gitleaks) | [run 49691681698](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681698) | success | витоків не знайдено (0 результатів) | [`gitleaks-results.sarif`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681698/artifacts/16951450725) |

Червоний статус SAST і Trivy image — коректний результат: сканери знайшли навмисні вразливості стенду й HIGH-знахідки в образі, гейти спрацювали.

### 4.2. Виправлення workflow перед прогоном

Коміт `a36ee01`: CodeQL переведено на `build-mode: none` (Python не підтримує autobuild) і `github/codeql-action@v4`; для Bandit додано `bandit-sarif-formatter`; для pip-audit додано конвертер `scripts/pip_audit_to_sarif.py` (JSON → SARIF); виправлено тег `aquasecurity/trivy-action@v0.36.0`; ZAP action оновлено до `v0.15.0` з вимкненим автоматичним створенням Issues.

### 4.3. Скріншоти

![SAST run — список jobs](screenshots/sast-run.png)

*Місце для скріншота прогону SAST: <https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681724>*

![CodeQL run](screenshots/codeql-run.png)

*Місце для скріншота прогону CodeQL: <https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681810>*

![Trivy run](screenshots/trivy-run.png)

*Місце для скріншота прогону Trivy: <https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681722>*

![gitleaks run](screenshots/gitleaks-run.png)

*Місце для скріншота прогону gitleaks: <https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681698>*

## 5. DAST (OWASP ZAP baseline)

Workflow `.github/workflows/dast.yml` піднімає Flask-застосунок, виконує ZAP baseline і зберігає звіти в артефакт `zap-reports`.

| Прогін | Тип | Статус | Артефакт |
|--------|-----|--------|----------|
| [run 49691681669](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681669) | push у `main` | success | [`zap-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681669/artifacts/16949674161) |
| [run 49691696093](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691696093) | `workflow_dispatch` (вручну) | success | [`zap-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691696093/artifacts/16950713799) |

Підсумок за `report_md.md` ручного прогону: High — 0, Medium — 4, Low — 6, Informational — 8.

| Рівень | Знахідка | CWE | Ендпоінт | Ризик / дія |
|--------|----------|-----|----------|-------------|
| Medium | Absence of Anti-CSRF Tokens (2) | CWE-352 | `/login` | Backlog: CSRF-токен |
| Medium | Content Security Policy (CSP) Header Not Set (Systemic) | CWE-693 | усі сторінки | R6, Issue [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11) |
| Medium | Missing Anti-clickjacking Header (5) | CWE-1021 | `/`, `/echo`, `/login`, `/search` | R6, Issue [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11) |
| Medium | Source Code Disclosure - SQL (1) | CWE-540 | `/search?q=test` | R7, Issue [#12](https://github.com/4twerka/vladyslav-hudchenko/issues/12) |
| Low | COEP / COOP / CORP headers missing, Permissions Policy missing, Server version leak, X-Content-Type-Options missing | CWE-693, CWE-497 | різні | Backlog |
| Info | 8 алертів, зокрема User Controllable HTML Element Attribute (Potential XSS) на `/search?q=test` | CWE-20 | `/search` | Інформаційно |

ZAP baseline не підтвердив SQL Injection (R1) і Reflected XSS (R2): High-алертів 0. Baseline переважно пасивний, тому відсутність алерту не скасовує знахідок SAST (Issues [#6](https://github.com/4twerka/vladyslav-hudchenko/issues/6), [#8](https://github.com/4twerka/vladyslav-hudchenko/issues/8)); для активного підтвердження потрібен ZAP active/full scan або ручний payload-тест. Деталі — `docs/dast-process.md`, розд. 3.

![DAST run](screenshots/dast-run.png)

*Місце для скріншота ручного прогону DAST: <https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691696093>*

## 6. Тріаж, задачі та підсумковий аудит

### 6.1. GitHub Issues за шаблоном `docs/sast-process.md` (розд. 4)

| Ризик | Issue | Пріоритет | Джерело | Короткий зміст |
|-------|-------|-----------|---------|----------------|
| R1 | [#6](https://github.com/4twerka/vladyslav-hudchenko/issues/6) | Critical | SAST | SQL Injection у `/search` (CWE-89) |
| R3 | [#7](https://github.com/4twerka/vladyslav-hudchenko/issues/7) | Critical | SAST | Plaintext-паролі та відсутній rate limiting (CWE-327 / OWASP A07) |
| R2 | [#8](https://github.com/4twerka/vladyslav-hudchenko/issues/8) | High | SAST | Reflected XSS у `/echo` (CWE-79) |
| R4 | [#9](https://github.com/4twerka/vladyslav-hudchenko/issues/9) | High | SAST / SCA | Вразливі залежності: Flask 3.0.3 (CVE-2026-27205) і HIGH-пакети в образі |
| R5 | [#10](https://github.com/4twerka/vladyslav-hudchenko/issues/10) | Medium | Ручний рев'ю | Відсутні аудит-логи автентифікації (OWASP A09) |
| R6 | [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11) | High | SAST / DAST | Hardcoded fallback `SECRET_KEY`, `debug=True`, прапорці cookie, CSP і `X-Frame-Options` |
| R7 | [#12](https://github.com/4twerka/vladyslav-hudchenko/issues/12) | Medium | SAST / DAST | Розкриття SQL користувачу в `/search` (CWE-201/209) |

### 6.2. Документи в `docs/`

- `docs/requirements-security.md` — вимоги безпеки SEC-FR/SEC-NFR.
- `docs/threat-model.md` — STRIDE, сценарії атак A1–A5.
- `docs/risk-register.csv` — реєстр ризиків R1–R7.
- `docs/sast-process.md` — процедура SAST, тріаж, SLA, журнал прогонів.
- `docs/dast-process.md` — процедура DAST, звіт за критичністю, журнал прогонів.
- `docs/audit-report.md` — підсумковий аудит, ролі та рекомендації.
- `docs/word/*.docx` — Word-версії документів (`result-report.docx` з титульною сторінкою, `requirements-security.docx`, `threat-model.docx`, `sast-process.docx`, `dast-process.docx`, `audit-report.docx`, `risk-register.docx`); збірка: `python scripts/build_docx.py`.

### 6.3. Висновки

- Процес DevSecOps налаштований і підтверджений прогонами: SAST, CodeQL, Trivy, gitleaks і DAST.
- SAST і Trivy image завершилися `failure` через реальні знахідки й робочі гейти; CodeQL, gitleaks і DAST — `success`.
- Усі сім ризиків R1–R7 заведені як GitHub Issues з мітками `security`, `severity:*`, `source:*` і посиланнями на прогони та артефакти.
- Вразливості стенду залишаються відкритими: це навчальний код, а закриття задач передбачає окремі PR із посиланням `Fixes #NN` і повторний зелений прогін.
