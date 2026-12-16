# SECURITY POLICY

## Supported Versions

| Версія | Підтримка |
|--------|-----------|
| main (навчальний стенд) | ✅ лише для навчальних цілей |

> ⚠️ Проєкт містить навмисні вразливості (SQLi, XSS, plaintext-паролі) для тренування SAST/DAST. **Не розгортати у production і не тримати відкритим в інтернеті.**

## Reporting a Vulnerability

- GitHub Issues із міткою `security` (без публічного експлойт-POC — або через викладача приватно).
- В описі: компонент (`file:line`/ендпоінт), клас (CWE/OWASP), вплив, пропозиція фікса.

## Process

Звіти й тріаж: `docs/word/sast-process.docx` (SAST) та `docs/word/dast-process.docx` (DAST). SLA: Critical 7 днів, High 14 днів.
Після виправлення вразливість публічно описують у `docs/word/audit-report.docx`.
