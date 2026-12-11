# Zenodo Archiving & DOI Integration Guide (`llm-security-evidence-verifier`)

This guide explains how the official **GitHub–Zenodo integration** archives a frozen GitHub release snapshot and mints persistent DOIs for this repository. **No Zenodo account connection, webhook, or DOI minting has been executed.**

---

## 1. Prerequisites Verified in This Repository

- **Public GitHub Repository:** `https://github.com/abdullahcertified-star/llm-security-evidence-verifier` (`Public`)
- **Citation Metadata File:** [`CITATION.cff`](CITATION.cff) (CFF `1.2.0` with `Muhammad Abdullah Rashid`, ORCID `https://orcid.org/0009-0000-7692-7150`, `license: Apache-2.0`, `repository-code`, `version: 1.0.0`)
- **License & Notice Files:** [`LICENSE`](LICENSE) (`Apache-2.0`), [`NOTICE`](NOTICE), and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)

*(Note: Zenodo automatically reads metadata from `CITATION.cff` when creating a release archive unless overridden by a `.zenodo.json` file.)*

---

## 2. Step-by-Step Integration Procedure (Author Action Only)

1. **Sign In to Zenodo via GitHub:**
   - Visit `https://zenodo.org/` and log in using your **GitHub (`abdullahcertified-star`)** account (you may also link your ORCID `0009-0000-7692-7150` in Zenodo account settings).
2. **Enable Archiving for the Public Repository:**
   - Open `https://zenodo.org/account/settings/github/` (Zenodo GitHub integration settings).
   - Locate `abdullahcertified-star/llm-security-evidence-verifier` and toggle the switch **On** (this registers a GitHub release webhook).
3. **Verify Target Release Commit / Branch:**
   - Decide whether to tag `v1.0.0` directly on baseline commit `65f0b177ae40f12bf58157c35a4375106718935c`, OR merge `release/v1.0.0-metadata` (`CITATION.cff`, `RELEASE_NOTES_v1.0.0.md`, etc.) onto `main` first so `CITATION.cff` is included inside the archived Zenodo zip snapshot.
4. **Publish GitHub Release `v1.0.0`:**
   - In GitHub -> **Releases** -> **Draft a new release** -> tag `v1.0.0` -> paste [`RELEASE_NOTES_v1.0.0.md`](RELEASE_NOTES_v1.0.0.md) -> click **Publish release**.
   - Only published releases (not pre-releases or plain tags alone) trigger Zenodo archiving automatically.
5. **Confirm Archive & Record Minted DOIs:**
   - Within minutes, Zenodo downloads a `.zip` snapshot of the repository at tag `v1.0.0`, creates a Zenodo record populated from `CITATION.cff`, and issues **two** DOIs:
     - **Version DOI** (e.g., `10.5281/zenodo.<version_id>`): Permanently resolves to the exact `v1.0.0` snapshot used for citation reproducibility.
     - **Concept DOI** (e.g., `10.5281/zenodo.<concept_id>`): Persistent parent DOI that always resolves to the latest archived version.

---

## 3. Post-Archiving Metadata Practice

- Do **not** invent or pre-fill a DOI before Zenodo mints it.
- Once minted, you may optionally add the **Concept DOI** (not a hardcoded version DOI that would go stale on `v1.0.1`) to `CITATION.cff` (`doi: 10.5281/zenodo.<concept_id>`) and `CITATION.bib` in a subsequent documentation commit.
