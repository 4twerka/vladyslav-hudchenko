# SDLC Security Demo Project (Flask) — DevSecOps

Навчальний демонстраційний проєкт для практичної роботи **«Інтеграція безпеки в SDLC»**.
Мета — показати повний цикл **DevSecOps**: вимоги безпеки → модель загроз (STRIDE) → статичне тестування (SAST: Semgrep, Bandit, pip-audit) → динамічне тестування (DAST: OWASP ZAP) → задачі на виправлення → підсумковий аудит.

> ⚠️ Код навчальний і містить **навмисні вразливості** (SQL Injection у `/search`, Reflected XSS у `/echo`, plaintext-паролі у `/login`, захардкодений fallback `SECRET_KEY`, `debug=True`). Запускати лише в ізольованому навчальному середовищі. Саме ці вразливості мають знаходити сканери — це і є предмет роботи.

## Модель розробки

**DevSecOps** — безпека вбудована в кожну фазу: вимоги (`docs/word/requirements-security.docx`), загрози (`docs/word/threat-model.docx`, STRIDE + 5 сценаріїв атак, реєстр ризиків `docs/risk-register.csv`), CI-гейти SAST/DAST, тріаж у GitHub Issues, підсумковий аудит (`docs/word/audit-report.docx`) із сегрегацією ролей.

## Структура репозиторію

```
src/                          Flask-застосунок (навмисно вразливий стенд)
  app.py  db.py  templates/
docs/
  risk-register.csv           Реєстр ризиків R1–R7 (ймовірність/вплив/пріоритет/власник)
  word/
    result-report.docx        Зведений звіт (титульна сторінка + розділи 1–6)
    requirements-security.docx  Вимоги безпеки (функц./нефункц., SEC-FR/NFR) — фаза аналізу
    threat-model.docx         STRIDE, сценарії атак A1–A5, виявлення, SAST/DAST
    sast-process.docx         SAST: правила, тріаж, задачі, SLA за критичністю
    dast-process.docx         DAST: ZAP baseline, звіт за критичністю, тріаж
    audit-report.docx         Підсумковий аудит, ролі (сегрегація), рекомендації
    risk-register.docx        Реєстр ризиків R1–R7 у форматі Word
.github/workflows/
  sast.yml                    Semgrep + Bandit + pip-audit (SARIF -> Code Scanning)
  dast.yml                    OWASP ZAP baseline -> artifact zap-reports
  codeql.yml                  CodeQL (Python, security-extended) -> Code Scanning
  trivy.yml                   Trivy fs + image scan (HIGH/CRITICAL гейт на образі)
  secret-scan.yml             gitleaks secret scanning (allowlist у .gitleaks.toml)
.github/dependabot.yml        Авто-PR оновлень pip + Actions (щотижня)
.gitleaks.toml                Allowlist свідомих демо-значень для gitleaks
.pre-commit-config.yaml       Локальні хуки: gitleaks + Semgrep (pip install pre-commit)
.semgrep.yml                  Власні правила Semgrep (7 шт., CWE/OWASP)
bandit.yaml                   Конфігурація Bandit (без пропусків)
Dockerfile, docker-compose.yml  Контейнери (секрет лише з оточення!)
requirements.txt              Runtime-залежності (у образі)
requirements-dev.txt          Dev-інструменти сканування (не в образі)
Makefile, tasks.md            Команди та покрокові інструкції
.env.example                  Приклад оточення (SECRET_KEY тощо)
reports/                      Локальні звіти сканерів (не комітяться, див. .gitignore)
```

## Швидкий старт (локально)

Потрібен Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# Секрет генеруємо, у коді fallback свідомо слабкий — лише для демо:
export SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
# Windows PowerShell: $env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"

python src/db.py                 # ініціалізація БД (demo.sqlite3)
flask --app src/app.py run       # або: python src/app.py
```

Відкрийте: http://127.0.0.1:5000

Або через Docker (секрет обов'язково з `.env`):

```bash
cp .env.example .env             # вписати свій SECRET_KEY
docker compose up -d --build     # http://127.0.0.1:5000
```

## Сканування безпеки

```bash
make scan     # Semgrep + Bandit + pip-audit (той самий набір, що в CI)
make zap      # OWASP ZAP baseline локально (потрібен запущений застосунок + Docker)
```

У CI: workflow **SAST** (на push/PR), **DAST** (push у `main`, вручну, щотижня), **CodeQL** (push у `main`/PR/щотижня), **Trivy** (fs + образ), **Secret scanning** (gitleaks, push/PR). Звіти — artifacts `semgrep-reports` / `bandit-reports` / `pip-audit-reports` / `zap-reports` / `codeql-reports` / `trivy-reports-fs` / `trivy-reports-image` та вкладка **Security → Code scanning**. Залежності оновлює Dependabot (щотижня, мітки `dependencies`/`security`); локально той самий gitleaks/Semgrep ставлять pre-commit хуки (`pre-commit install`).

## Покрокове виконання завдання

Див. [`tasks.md`](tasks.md) — 6 етапів із посиланнями на документи-результати і критеріями оцінювання.

## Політика безпеки

Див. [`SECURITY.md`](SECURITY.md). Про вразливості повідомляти через Issues із міткою `security` (без експлойт-POC у публічному описі — за потреби через викладача).
