# DAST: динамічне тестування (OWASP ZAP) — процес і звіт

> **Автор:** Владислав Худченко
> **Проєкт:** SDLC Security Demo (Flask) — практична робота «Інтеграція безпеки в SDLC», модель DevSecOps
> **Призначення документа:** процедура запуску DAST, звіт про знахідки OWASP ZAP baseline і журнал прогонів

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

Джерело: `zap-reports/report_md.md` прогону **workflow_dispatch** від 2026-12-16 (run [49691696093](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691696093), artifact [`zap-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691696093/artifacts/16950713799); локальна копія — `reports/ci/zap-reports/report_md.md`).

**Підсумок алертів ZAP:** High — **0**, Medium — **4**, Low — **6**, Informational — **8**.

### 3.1. Medium (4 алерти)

| # | Проблема (ZAP alert) | Рівень ZAP | CWE | Ендпоінт / інстанси | Пов'язаний ризик | Дія |
|---|----------------------|------------|-----|---------------------|------------------|-----|
| D1 | Absence of Anti-CSRF Tokens | **Medium** | CWE-352 | `/login` (GET і POST), 2 інстанси | — (поза R1–R7) | Backlog: CSRF-токен (Flask-WTF) |
| D2 | Content Security Policy (CSP) Header Not Set | **Medium** | CWE-693 | `/`, `/login`, `/search`, `/robots.txt`, `/sitemap.xml` (Systemic) | R6 | Issue [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11): заголовок `Content-Security-Policy` |
| D3 | Missing Anti-clickjacking Header | **Medium** | CWE-1021 | `/`, `/echo`, `/login` (GET/POST), `/search` — 5 інстансів | R6 | Issue [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11): `X-Frame-Options` або CSP `frame-ancestors` |
| D4 | Source Code Disclosure - SQL | **Medium** | CWE-540 | `/search?q=test` — 1 інстанс; evidence: `SELECT id, title, body FROM posts WHERE title LIKE ` | R7 | Issue [#12](https://github.com/4twerka/vladyslav-hudchenko/issues/12): прибрати `{{ sql }}` з шаблону |

### 3.2. Low (6 алертів)

| Проблема (ZAP alert) | Рівень ZAP | CWE | Інстанси | Дія |
|----------------------|------------|-----|----------|-----|
| Cross-Origin-Embedder-Policy Header Missing or Invalid | Low | CWE-693 | 5 | Backlog (заголовки безпеки) |
| Cross-Origin-Opener-Policy Header Missing or Invalid | Low | CWE-693 | 5 | Backlog (заголовки безпеки) |
| Cross-Origin-Resource-Policy Header Missing or Invalid | Low | CWE-693 | 5 | Backlog (заголовки безпеки) |
| Permissions Policy Header Not Set | Low | CWE-693 | Systemic | Backlog (заголовки безпеки) |
| Server Leaks Version Information via "Server" HTTP Response Header Field | Low | CWE-497 | Systemic; evidence `Werkzeug/3.1.9 Python/3.11.18` | Backlog: приховати версію сервера |
| X-Content-Type-Options Header Missing | Low | CWE-693 | 5 | Backlog: `X-Content-Type-Options: nosniff` |

### 3.3. Informational (8 алертів)

`Authentication Request Identified` (1), `Modern Web Application` (1), `Sec-Fetch-Dest Header is Missing` (3), `Sec-Fetch-Mode Header is Missing` (3), `Sec-Fetch-Site Header is Missing` (2), `Sec-Fetch-User Header is Missing` (3), `Storable and Cacheable Content` (Systemic), `User Controllable HTML Element Attribute (Potential XSS)` (1, `/search?q=test`, параметр `q`).

### 3.4. Що ZAP baseline **не** підтвердив

- **SQL Injection (R1) не підтверджено:** High-алертів 0, активного алерту SQLi у `report_md.md` немає.
- **Reflected XSS (R2) не підтверджено:** High-алертів 0; є лише інформаційний `User Controllable HTML Element Attribute (Potential XSS)` на `/search?q=test`, який не є підтвердженням XSS.
- **Cookie Without Secure / SameSite Flag (R6) не зафіксовано:** пасивний baseline не виконував успішного логіну, тому `Set-Cookie` сесії не спостерігалась; прапорці cookie перевіряються окремо (Issue [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11)).

> ⚠️ Це **не** скасовує SAST-знахідок R1 і R2: baseline переважно пасивний (spider + passive-правила та обмежений набір активних перевірок, `-m 3`), тому не виконує повноцінних ін'єкційних атак. R1 підтверджено Semgrep/Bandit/CodeQL (Issue [#6](https://github.com/4twerka/vladyslav-hudchenko/issues/6)), R2 — Semgrep/CodeQL (Issue [#8](https://github.com/4twerka/vladyslav-hudchenko/issues/8)). Для активного підтвердження потрібен ZAP active/full scan вручну або ручний payload-тест (`' OR '1'='1`, `<script>alert(1)</script>`).

## 4. Тріаж після DAST

1. High → задача GitHub Issue `security` (як у `docs/sast-process.md` розд. 4) з лінком на artifact `zap-reports` і прогон. У цьому прогоні High-знахідок немає.
2. Medium → задача з SLA 30 днів; Low → backlog. Заведено: Issue [#12](https://github.com/4twerka/vladyslav-hudchenko/issues/12) (Source Code Disclosure - SQL, R7) і Issue [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11) (CSP, anti-clickjacking, R6); CSRF і Low-заголовки — у backlog.
3. Після виправлення — повторний прогін DAST; у задачі лінк на зелений/чистий звіт. False positive — обґрунтування в задачі + запис у цьому файлі.

## 5. Обмеження методу

Baseline не виконує авторизованих сценаріїв (логін+профіль) і не покриває бізнес-логіку — потрібен authenticated scan або ручний пентест-чекліст; це зазначено в підсумковому аудиті як прогалину поточного рівня.

---

### Журнал прогонів

| Дата | Коміт | Run URL / artifact | High | Medium | Low | Info | Нові задачі |
|------|-------|--------------------|------|--------|-----|------|-------------|
| 2026-12-15 | (INIT) | Прогін не виконувався (workflow не запускався, артефакту немає) | — | — | — | — | — |
| 2026-12-16 | `c8be912` (push у `main`) | [run 49691681669](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681669) · [artifact `zap-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691681669/artifacts/16949674161) | 0 | 4 | 6 | 8 | [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11), [#12](https://github.com/4twerka/vladyslav-hudchenko/issues/12); CSRF/Low — backlog |
| 2026-12-16 | `c8be912` (`workflow_dispatch`, вручну) | [run 49691696093](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691696093) · [artifact `zap-reports`](https://github.com/4twerka/vladyslav-hudchenko/actions/runs/49691696093/artifacts/16950713799) · локально `reports/ci/zap-reports/report_md.md` | 0 | 4 | 6 | 8 | ті самі [#11](https://github.com/4twerka/vladyslav-hudchenko/issues/11), [#12](https://github.com/4twerka/vladyslav-hudchenko/issues/12) |
