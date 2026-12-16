#!/usr/bin/env python3
"""Конвертує JSON-звіт pip-audit у SARIF 2.1.0 для GitHub Code Scanning.

pip-audit не має вбудованого SARIF-форматера, тому CI запускає
`pip-audit -f json -o pip-audit.json` і потім цей скрипт.
Використання: python scripts/pip_audit_to_sarif.py pip-audit.json pip-audit.sarif
"""
import json
import sys
from pathlib import Path

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"


def find_line(requirements_path: Path, package: str) -> int:
    if not requirements_path.is_file():
        return 1
    needle = package.lower()
    for i, line in enumerate(requirements_path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip().lower()
        if stripped.startswith(needle) and (
            len(stripped) == len(needle) or stripped[len(needle)] in "=<>!~[ ;#"
        ):
            return i
    return 1


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: pip_audit_to_sarif.py <pip-audit.json> <out.sarif>", file=sys.stderr)
        return 2
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    data = json.loads(src.read_text(encoding="utf-8"))

    rules = {}
    results = []
    req_path = Path("requirements.txt")

    for dep in data.get("dependencies", []):
        name = dep.get("name", "")
        version = dep.get("version", "")
        seen = set()
        for vuln in dep.get("vulns", []):
            vid = vuln.get("id", "")
            if vid in seen:
                continue
            seen.add(vid)
            aliases = vuln.get("aliases", []) or []
            fixes = vuln.get("fix_versions", []) or []
            rule_id = vid or "PIP-AUDIT"
            if rule_id not in rules:
                rules[rule_id] = {
                    "id": rule_id,
                    "name": "VulnerableDependency",
                    "shortDescription": {"text": f"Відома вразливість у залежності ({rule_id})"},
                    "help": {"text": "; ".join(aliases) or "Див. pip-audit / OSV"},
                    "properties": {"tags": ["security", "dependencies"] + aliases},
                }
            message = (
                f"{name} {version}: {rule_id}"
                + (f" ({', '.join(aliases)})" if aliases else "")
                + (f". Виправлено у: {', '.join(fixes)}" if fixes else ". Виправленої версії немає")
            )
            results.append(
                {
                    "ruleId": rule_id,
                    "level": "warning",
                    "message": {"text": message},
                    "locations": [
                        {
                            "physicalLocation": {
                                "artifactLocation": {"uri": "requirements.txt"},
                                "region": {"startLine": find_line(req_path, name)},
                            }
                        }
                    ],
                }
            )

    sarif = {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "pip-audit",
                        "informationUri": "https://pypi.org/project/pip-audit/",
                        "rules": list(rules.values()),
                    }
                },
                "results": results,
            }
        ],
    }
    dst.write_text(json.dumps(sarif, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"pip-audit -> SARIF: {len(results)} result(s) written to {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
