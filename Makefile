# Корисні команди проєкту. На Windows працює у Git Bash / PowerShell (make потрібен окремо).
# Якщо make немає — команди нижче можна виконати вручну (див. README та tasks.md).

.PHONY: init run semgrep bandit audit scan sast up down zap docker-build secrets trivy precommit

init:
	python -m venv .venv
	. .venv/bin/activate && pip install -r requirements-dev.txt

run:
	python src/db.py && flask --app src/app.py run --port=5000

# Локальний SAST (ті самі інструменти, що й у CI)
semgrep:
	semgrep scan --config .semgrep.yml --config auto src || true

bandit:
	bandit -r src -ll || true

audit:
	pip-audit -r requirements.txt || true

scan: semgrep bandit audit

sast: scan

# Docker
up:
	docker compose up -d --build

down:
	docker compose down

docker-build:
	docker build -t sdlc-security-demo .

# Опційне посилення: secret scanning, Trivy, pre-commit
# (ті самі інструменти, що в CI: secret-scan.yml / trivy.yml / codeql.yml)
secrets:
	docker run --rm -v $$PWD:/path ghcr.io/gitleaks/gitleaks:latest detect --source /path --config /path/.gitleaks.toml || true

trivy:
	mkdir -p reports && docker run --rm -v $$PWD:/work aquasecurity/trivy:latest fs --format sarif --output /work/reports/trivy-fs.sarif --severity HIGH,CRITICAL /work || true
	docker build -t sdlc-security-demo .
	docker run --rm aquasecurity/trivy:latest image --format sarif --output /work/reports/trivy-image.sarif --severity HIGH,CRITICAL sdlc-security-demo || true

precommit:
	pre-commit run --all-files || true

# DAST локально: підняти застосунок (make up), потім:
#   docker compose --profile dast up zap
# Звіт: reports/zap/zap.html
zap:
	mkdir -p reports/zap && docker run --rm -v $$PWD/reports/zap:/zap/wrk owasp/zap2docker-stable zap-baseline.py -t http://host.docker.internal:5000 -r zap.html -x zap.xml -J zap.json -m 3 || true
