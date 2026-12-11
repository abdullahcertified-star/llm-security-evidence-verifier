# Public Release Exclusions Record

Based on Muhammad Abdullah Rashid's Phase 13.3 approvals (`34` Phase 1 / `demo_app` files **included**; `56` Semgrep files **excluded**), only the items listed below are omitted from `D:\evidence-grounded-vulnerability-detection-public\` while remaining intact inside the private archival repository (`d96a4107ac9f234184a9360fad4785c26ae504eb`).

| Excluded Group | Exact Count | Reason for Exclusion | Preserved Privately? |
| --- | --- | --- | --- |
| **`semgrep/semgrep-rules` Dataset Extracts** (`Phase 2.1`: `14`, `Phase 2.3`: `17`, `Phase 2.5`: `5`, `Phase 2 External`: `20`) | `56` files | Upstream pinned commit `8eb1ac1e` (`2026-12-05`) is licensed under **Semgrep Rules License v1.0** (`https://semgrep.dev/legal/rules-license`), which prohibits redistribution. Phase 2 manifests and raw result logs remain preserved transparently. | **Yes** |
| **Confidential Submission & Reviewer Materials** (`submission/ist/` = `18`, `experiments/research_phase9..12/` = `26`) | `44` files | Contains `6` third-party faculty email addresses (`phase11_reviewer_suggestions.md`), `[AUTHOR TO PROVIDE]` personal contact placeholders, IST cover letter drafts, and pre-submission checklists. | **Yes** |
| **Internal Pre-Release Audit Workspaces** (`experiments/research_phase13/`, `experiments/research_phase13_1/`) | Local audit dirs | Pre-release compliance working directories superseded by root `LICENSE`, `NOTICE`, `THIRD_PARTY_NOTICES.md`, `PUBLIC_RELEASE_*.md`, and manifests. | **Yes** |
| **Original `.git` History & Unmerged Local Branches** (`31` commits across `main` + `feature/two-agent-coordinator`, `remediation/*`) | Complete `.git/` dir | Historical commit objects embed `<REDACTED>@gmail.com` author metadata and committed Semgrep rule files. Fresh Git initialization avoids publishing historical commits/emails. | **Yes** |
| **Runtime Environments, Local Models, Logs & Upstream Clones** (`.venv/`, `tools/`, `experiments/research_phase2_external/sources/`, `logs/`, `reports/`, `__pycache__/`, `.pytest_cache/`) | `7` `.gitignore` groups (`~2.26 GB`) | Local Python virtual env, `llama.cpp` / GGUF binaries, Trivy cache DB (`1.93 GB`), upstream repo clones, runtime logs, and local HTML reports. | **Yes** |

*(Update from Phase 13.2: All `34` Phase 1 / `demo_app` files — `30` `experiments/research_phase1/dataset/*` fixtures + `demo_app/app.py`, `demo_app/ctf_challenge.py`, `demo_app/requirements.txt`, `demo_app/test_app.py` — were moved from Excluded to **Included** per author decision #4.)*
