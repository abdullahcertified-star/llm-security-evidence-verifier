# Public Release Privacy, Credentials & Path Audit (Phase 13.3)

**Target Tree Audited:** `D:\evidence-grounded-vulnerability-detection-public\`  
**Coverage:** Full recursive scan across all exported files (including the newly added `LICENSE`, `NOTICE`, `PUBLIC_RELEASE_GIT_PREPARATION.md`, `4` modified Bandit §4(b) files, and `34` Phase 1 / `demo_app` files).

---

## 1. Automated Scan Summary

| Audit Check | Observed Matches | Classification & Disposition |
| --- | ---: | --- |
| **Original `.git` History Directory** | **Absent (`False`)** | `0` historical commits, `0` commit-author personal Gmail headers |
| **Live API Keys / Tokens / Private Certs / `.env` Files** | **`0` real secrets** | Clean. *(Two intentional synthetic test fixtures in author-confirmed / Bandit security suites carry clear test labels: `demo_app/app.py` line `10` `API_SECRET_KEY = "sk-demo-..."` and `demo_app/ctf_challenge.py` line `9` `SECRET_SALT = "ctf-local-salt"`, alongside `ext_py_08_hardcoded_passwords.py` dummy passwords.)* |
| **Personal Email Addresses & Reviewer Faculty Emails** | **`0`** | Only email anywhere in the export is `PyCQA`'s official public attribution contact (`code-quality@python.org`) required for upstream `PyCQA/bandit` attribution in `NOTICE` and `THIRD_PARTY_NOTICES.md` |
| **Windows User Profile Paths (`C:\Users\...`) & Username (`Abdullah_`)** | **`0` real profile paths** | Only prose placeholder mentions (`C:\Users\...`) explaining scan patterns in audit docs |
| **Hardcoded Local Paths (`D:\qwen`, `D:\ollama`) in Executable Scripts & Reproduction Docs** | **`0`** | All executable scripts & docs use portable relative paths / env vars |
| **Remaining Integrity-Locked Archival Records** | `2` protected files (`14` lines) | Preserved byte-identical solely to keep `16 / 16` SHA-256 verification against `phase7_file_integrity_report.json`: `experiments/research_phase4/phase4_run_manifest.json` (`1` hardware note) and `experiments/research_phase6/phase6_manuscript_revision_plan.md` (`13` workspace doc links) |

---

## 2. Git Author Email Protection

- Public GitHub lookup confirmed user account `abdullahcertified-star` (`id: 272915070`, `public_email: null`, `name: Muhammad Abdullah Rashid`).
- Author confirmed exact GitHub noreply commit email: `272915070+abdullahcertified-star@users.noreply.github.com`.
- Global `.gitconfig` on this workstation currently retains `<REDACTED>@gmail.com`; `.git` inside `D:\evidence-grounded-vulnerability-detection-public\` is intentionally uninitialized pending final authorization, after which `git config --local` applies `272915070+abdullahcertified-star@users.noreply.github.com`. Remote `origin` (`llm-security-evidence-verifier`) was verified empty (`0` commits, `0` branches).
