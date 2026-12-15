# SAST: процедура керування звітами та тріаж

> **Інструменти:** Semgrep (власні правила + `config auto`), Bandit, pip-audit (SCA залежностей); опційно CodeQL, Trivy (образ), gitleaks (секрети).
> **Де:** GitHub Actions `.github/workflows/sast.yml` (jobs `semgrep` / `bandit` / `pip-audit`), `codeql.yml`, `trivy.yml`, `secret-scan.yml` + локально `make scan`.

---

## 1. Що запускається і коли

| Тригер | Jobs | Гейт |
|--------|------|------|
| `pull_request` | Semgrep (локальні правила + `auto`), Bandit `-ll`, pip-audit | **Блокуючий:** ERROR Semgrep / Bandit ≥MEDIUM / pip-audit CVE валять job → PR не зливається, доки знахідку не виправлено або не заведено задачу з обґрунтуванням |
| `push` | ті самі | Те саме (червоний статус видно в коміті) |

Локально той самий набір: `make semgrep` / `make bandit` / `make audit` (або `make scan`).

## 2. Правила (базовий набір)

- **Semgrep, власні** (`.semgrep.yml`, 7 правил): SQLi f-string (ERROR), порівняння plaintext-пароля (ERROR), захардкодені секрети/fallback (ERROR ×2), XSS f-string у відповіді (WARNING), `debug=True` (WARNING), SQL у шаблоні (WARNING). Кожне правило має `metadata.cwe` і `owasp`.
- **Semgrep `auto`:** стандартні паки OWASP Top 10 / `p/python` — ширше покриття (десеріалізація, слабка криптографія тощо).
- **Bandit** (`bandit.yaml`, skips порожній): B608 (SQLi), B201 (`debug=True`), B104 (`0.0.0.0`), B106/B107/B105 (хардкод-паролі/секрети). Поріг `-ll` — ігноруємо лише LOW-шум.
- **pip-audit:** відомі CVE у `requirements.txt` (і транзитивні) → SARIF.
- **CodeQL** (`.github/workflows/codeql.yml`): Python `security-extended`, щотижневий повний скан; taint-трекинг source→sink; artifact `codeql-reports`.
- **Trivy** (`.github/workflows/trivy.yml`): fs-скан репозиторію + скан зібраного Docker-образу; HIGH/CRITICAL в образі валять job; artifacts `trivy-reports-fs`/`trivy-reports-image`.
- **gitleaks** (`.github/workflows/secret-scan.yml`, `.gitleaks.toml`): секрети в історії комітів; свідомі демо-значення стенду — allowlist із коментарями, будь-який новий секрет валить PR. Локально: `.pre-commit-config.yaml` (`pre-commit install`).

## 3. Як читати результати (Security таб → Code Scanning)

1. Відкрити прогон SAST → **artifacts** `semgrep-reports` / `bandit-reports` / `pip-audit-reports` (SARIF) та **Security → Code scanning alerts**.
2. Кожна знахідка: файл:рядок, правило, CWE/CVSS-орієнтир, сніпет коду.
3. **False positive** — коментар `# nosemgrep: <rule-id> — обґрунтування` (Semgrep) або `# nosec B608 — ...` (Bandit) **обов'язково з причиною**; обґрунтування ревьюить Security Champion. Мовчазні `|| true`/подавлення без причини заборонені.

## 4. Як формувати задачі (система відстеження)

Кожна знахідка **High/Critical** (Semgrep ERROR, Bandit MEDIUM+, CVE з CVSS ≥7) → **GitHub Issue** з міткою `security`:

```
Title:    [SEC][R1] SQL Injection у /search (CWE-89)
Labels:   security, severity:critical, source:sast
Body:
  - Вимога: SEC-FR-04 · Ризик: R1 · Сценарій: A1 (docs/threat-model.md)
  - Файл: src/app.py:<line> · Правило: flask-sqli-stale-fstring (Semgrep) / B608 (Bandit)
  - Доказ: посилання на артефакт semgrep.sarif у прогоні <run-url>
  - Виправлення: параметризовані запити; тест payload "' OR '1'='1"
  - SLA: Critical 7 дн. / High 14 дн. (див. розд. 5)
Assignee: Security Champion (тріаж) → Dev (fix) · Reviewer: Security Champion
```

Виправлення — окремий PR, у якому Issue згадується (`Fixes #NN`); після merge SAST має позеленіти, а Issue закривається з лінком на зелений прогон CI. Усі задачі — у **GitHub Issues** цього репозиторію (фільтр `label:security is:open` = робочий беклог безпеки).

## 5. Пріоритезація та SLA за критичністю

| Рівень | Критерій | SLA виправлення | Хто |
|--------|----------|-----------------|-----|
| **Critical** | ERROR-правила: SQLi, plaintext-паролі, хардкод-секрети; CVE CVSS ≥9 | 7 днів | Dev + Security Champion ревью |
| **High** | Bandit MEDIUM (B201 debug), Semgrep секрети-конфіг, CVE 7–8.9 | 14 днів | Dev |
| **Medium** | WARNING (XSS без екранування — підвищувати до High, якщо експлуатовано), CVE 4–6.9 | 30 днів / наступний спринт | Dev |
| **Low** | Шум/`-ll` відсікає; backlog | За можливості | Backlog |

Пріоритет = (CVSS-подібна критичність правила) × (експлуатованість у цьому коді) × (бізнес-цінність активу). Поточний порядок у проєкті: **R1 (SQLi) = R3 (auth) → R6 (секрети) → R2 (XSS) → R4 (CVE) → R5 (логи) → R7 (info disclosure)**.

## 6. Сегрегація обов'язків у тріажі

Автор фікса не аппрувить власний security-PR (ревью — Security Champion/Owner); подавлення правила (`nosemgrep`/`nosec`) теж ревьюить не автор.

---

### Журнал прогонів (заповнювати після кожного прогону)

| Дата | Коміт | Semgrep | Bandit | pip-audit | Нові Issue |
|------|-------|---------|--------|-----------|------------|
| 2026-12-15 | (INIT) |див. artifacts CI `semgrep-reports`|див. `bandit-reports`|див. `pip-audit-reports`|#1–#4 (R1,R3,R2,R6) |
| 2026-12-16 | (hardening) |ті самі + CodeQL `codeql-reports`|—|Trivy `trivy-reports-*`; gitleaks (secret-scan)|— |
