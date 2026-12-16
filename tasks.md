# Практична: Інтеграція безпеки в SDLC — покрокові інструкції (виконано)

> Модель розробки обрано: **DevSecOps**. Кожен етап нижче закритий документом-артефактом у репозиторії.

## 1) Старт проєкту і репозиторію
- [x] Застосунок розгорнуто в Git (Flask-demo у `src/`), структуру видно в `README.md`.
- [x] Модель: **DevSecOps** (обґрунтування — `docs/word/requirements-security.docx` розд. 7).
- [x] Початкові вимоги безпеки та риски зафіксовано (`docs/word/requirements-security.docx` розд. 6, `docs/risk-register.csv` R1–R7).
- [x] Комміт: `chore: init security baseline`.

## 2) Аналіз вимог до безпеки
- [x] Функціональні (SEC-FR-01…10) та нефункціональні (SEC-NFR-01…07) вимоги: `docs/word/requirements-security.docx` розд. 2–3.
- [x] Загрози та цілі безпеки (C/I/A + відповідність ASVS): розд. 4–5; зв'язок вимог із контролем: розд. 8.

## 3) Модель загроз і інструменти
- [x] STRIDE + 5 сценаріїв атак (A1–A5) зі способами виявлення: `docs/word/threat-model.docx`.
- [x] Реєстр ризиків (ймовірність/вплив/критичність/власник/статус): `docs/risk-register.csv`.
- [x] Початковий аналіз вразливостей: Semgrep (`.semgrep.yml` + `auto`), Bandit, pip-audit — висновки в `docs/word/threat-model.docx` розд. 4; сирі звіти — artifacts CI / `reports/` локально.

## 4) Автоматизований SAST у CI
- [x] `.github/workflows/sast.yml`: окремі jobs Semgrep / Bandit / pip-audit, SARIF → Code Scanning, ERROR валить job (без `|| true`).
- [x] Процедура тріажу, шаблони задач, SLA за критичністю: `docs/word/sast-process.docx` (задачі — GitHub Issues, мітка `security`).

## 5) DAST (OWASP ZAP baseline)
- [x] `.github/workflows/dast.yml`: підйом застосунку → ZAP baseline → artifact `zap-reports` (HTML/MD/JSON); локально — `make zap`.
- [x] Звіт за критичністю та тріаж: `docs/word/dast-process.docx` розд. 3–4.

## 6) Підсумковий аудит безпеки
- [x] Перевірка вимог, змін коду, закритих/відкритих вразливостей: `docs/word/audit-report.docx` розд. 1–3.
- [x] Ролі (Owner, Security Champion, Dev, QA, DevOps) і сегрегація обов'язків: розд. 4.
- [x] Рекомендації з урахуванням складності та моделі DevSecOps: розд. 5.

## Опційно (посилення)
- [x] CodeQL — `.github/workflows/codeql.yml` (Python, `security-extended`, щотижня + push/PR; SARIF у Code Scanning, artifact `codeql-reports`).
- [x] Trivy (скан образу) — `.github/workflows/trivy.yml` (fs + image, HIGH/CRITICAL гейт на образі, artifacts `trivy-reports-fs`/`trivy-reports-image`).
- [x] gitleaks (secret scanning) — `.github/workflows/secret-scan.yml` + allowlist демо-значень у `.gitleaks.toml`; локальні хуки — `.pre-commit-config.yaml` (`pip install pre-commit && pre-commit install`).
- [x] Dependabot — `.github/dependabot.yml` (pip + github-actions, щотижня, мітки `dependencies`/`security`).

**Оцінювання**: зіставити з рубрикою завдання; до здачі додати посилання на репозиторій та артифакти Actions (SAST/DAST/CodeQL/Trivy).
