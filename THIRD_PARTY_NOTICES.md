# Third-Party Notices & Attributions

This public repository ([`https://github.com/abdullahcertified-star/llm-security-evidence-verifier`](https://github.com/abdullahcertified-star/llm-security-evidence-verifier)) distributes original research software under **Apache License, Version 2.0** ([`LICENSE`](LICENSE)) while preserving all third-party and curated dataset license terms in [`NOTICE`](NOTICE).

---

## 1. `PyCQA/bandit` Security Example Fixtures (`Apache-2.0`) — `51` Files

- **Upstream Project:** PyCQA Bandit (`https://github.com/PyCQA/bandit`)
- **Attribution (`setup.cfg`):** Copyright / Authorship by **PyCQA (`code-quality@python.org`) and Bandit Contributors**
- **Upstream Commit Verified:** `cc4f8e86a50b6c9b7ca45d94125830e2d8432633` (`2026-11-30`)
- **License:** Apache License, Version 2.0 ([`LICENSE`](LICENSE), [`licenses/Apache-2.0.txt`](licenses/Apache-2.0.txt))
- **Upstream `NOTICE` File:** None present in `PyCQA/bandit` at commit `cc4f8e86`.

### A. Unmodified Verbatim Examples (`47` Files)

The following `47` files remain verbatim copies of upstream `bandit/examples/*.py`:
- **Phase 2 External (`10`):** `ext_py_01_django_sqli_raw.py` (`django_sql_injection_raw.py`), `ext_py_02_sql_statements.py` (`sql_statements.py`), `ext_py_03_subprocess_shell.py` (`subprocess_shell.py`), `ext_py_05_jinja2_xss.py` (`jinja2_templating.py`), `ext_py_06_flask_debug.py` (`flask_debug.py`), `ext_py_07_requests_ssl_verify.py` (`requests-ssl-verify-disabled.py`), `ext_py_08_hardcoded_passwords.py` (`hardcoded-passwords.py`), `ext_py_09_crypto_md5.py` (`crypto-md5.py`), `ext_py_11_pickle_deserialize.py` (`pickle_deserialize.py`), `ext_py_12_yaml_load.py` (`yaml_load.py`)
- **Phase 2.1 (`8`):** `p21_clean_py_02_new_candidates_none.py` (`new_candidates-none.py`), `p21_py_02_django_sqli_extra.py` (`django_sql_injection_extra.py`), `p21_py_03_os_popen.py` (`os-popen.py`), `p21_py_04_eval.py` (`eval.py`), `p21_py_05_dill_deser.py` (`dill.py`), `p21_py_06_random_module.py` (`random_module.py`), `p21_py_07_xml_etree.py` (`xml_etree_elementtree.py`), `p21_py_08_urlopen_ssrf.py` (`urlopen.py`)
- **Phase 2.3 (`5`):** `p23_clean_py_01_okay.py` (`okay.py`), `p23_py_01_exec.py` (`exec.py`), `p23_py_02_hashlib_insecure.py` (`hashlib_new_insecure_functions.py`), `p23_py_03_marshal_deser.py` (`marshal_deserialize.py`), `p23_py_05_binding_all_if.py` (`binding.py`)
- **Phase 2.5 (`5`):** `p25_py_01_ciphers.py` (`ciphers.py`), `p25_py_02_cipher_modes.py` (`cipher-modes.py`), `p25_py_03_mako_xss.py` (`mako_templating.py`), `p25_py_04_mktemp.py` (`mktemp.py`), `p25_py_05_no_host_key.py` (`no_host_key_verification.py`)
- **Phase 2.6 / 2.7 (`5`):** `p26_py_01_ftplib.py` (`ftplib.py`), `p26_py_02_hardcoded_tmp.py` (`hardcoded-tmp.py`), `p26_py_03_hf_download.py` (`huggingface_unsafe_download.py`), `p26_py_04_jsonpickle.py` (`jsonpickle.py`), `p26_py_05_logging_listen.py` (`logging_config_insecure_listen.py`)
- **Phase 3 (`2`):** `p3_py_01_os_chmod.py` (`os-chmod.py`), `p3_py_02_httpoxy_cgi.py` (`httpoxy_cgihandler.py`)
- **Phase 4 (`12`):** `p4_py_01_os_spawn.py` (`os-spawn.py`), `p4_py_02_os_system.py` (`os_system.py`), `p4_py_03_pandas_pickle.py` (`pandas_read_pickle.py`), `p4_py_04_popen_wrap.py` (`popen_wrappers.py`), `p4_py_05_pycrypto.py` (`pycrypto.py`), `p4_py_06_pytorch_load.py` (`pytorch_load.py`), `p4_py_07_shelve_open.py` (`shelve_open.py`), `p4_py_08_ssl_ver.py` (`ssl-insecure-version.py`), `p4_py_09_telnetlib.py` (`telnetlib.py`), `p4_py_10_unverified_ctx.py` (`unverified_context.py`), `p4_py_11_xml_celem.py` (`xml_etree_celementtree.py`), `p4_py_12_xml_minidom.py` (`xml_minidom.py`)

### B. Modified Files (`4` Files — Inline Apache-2.0 §4(b) Notices Added in Public Export Only)

Per author approval, the `4` modified Bandit files below carry **inline header notices directly inside the exported `.py` files** (see also [`notices/BANDIT_4B_MODIFICATION_NOTICES.txt`](notices/BANDIT_4B_MODIFICATION_NOTICES.txt)) while keeping all frozen originals untouched inside the private archival repository:
1. **`experiments/research_phase2_1/dataset/p21_py_01_sql_multiline.py`** (from `bandit/examples/sql_multiline_statements.py`): Removed `# nosec` and `# nosec B608` inline suppression comments; inline Apache-2.0 §4(b) header prepended.
2. **`experiments/research_phase2_1/dataset/p21_clean_py_01_mark_safe_secure.py`** (from `bandit/examples/mark_safe_secure.py`): Removed `# nosec TODO` inline suppression comments; inline Apache-2.0 §4(b) header prepended.
3. **`experiments/research_phase2_3/dataset/p23_py_04_mark_safe_xss.py`** (from `bandit/examples/mark_safe_insecure.py`): Removed `# nosec` inline suppression comments; inline Apache-2.0 §4(b) header prepended in this public export (see [`PUBLIC_RELEASE_LICENSE_AUDIT.md`](PUBLIC_RELEASE_LICENSE_AUDIT.md) regarding export hash delta vs. frozen Phase 2.3 manifest).
4. **`experiments/research_phase2_3/dataset/p23_py_06_os_exec.py`** (from `bandit/examples/os-exec.py`): Normalized trailing blank line; inline Apache-2.0 §4(b) header prepended in this public export.

---

## 2. Preserved `MIT` Curated Dataset Terms (`163` Files) & Author Phase 1 / `demo_app` (`34` Files)

- **`163` Curated Dataset Files (Phases 2.5 clean `6`, Phase 2.6 `11`, Phase 3 `38`, Phase 4 `108`):** Retain their original **`MIT`** permission terms recorded in frozen manifests and preserved verbatim in [`NOTICE`](NOTICE).
- **`34` Phase 1 / `demo_app` Files (`30` `research_phase1/dataset/*` + `4` `demo_app/*`):** Included under Muhammad Abdullah Rashid's confirmed authorship and covered by the root **Apache-2.0** license (`LICENSE`, `NOTICE`).

---

## 3. Excluded Third-Party Source Collection (`semgrep/semgrep-rules` — `56` Files)

This public export **excludes `56` historical files** from Phases 2.1 (`14`), 2.3 (`17`), 2.5 (`5`), and Phase 2 External (`20`) sourced from `semgrep/semgrep-rules` commit `8eb1ac1eaf0926a8b0434a68552f74edcda40db4` (`2026-12-05`) because upstream uses **Semgrep Rules License v1.0** (`https://semgrep.dev/legal/rules-license`), which prohibits redistribution. Original experimental logs and private audit records remain intact inside the private archive without modifying findings.

---

## 4. Runtime PyPI Dependencies (`requirements.txt`, Installed via `pip`)

- `bandit==1.9.4` (`Apache-2.0`), `esprima==4.0.1` (`BSD-2-Clause`), `httpx==0.29.0` (`BSD-3-Clause`), `pydantic==2.14.4` (`MIT`), `PyYAML==6.0.4` (`MIT`), `requests==2.34.2` (`Apache-2.0`), `uvicorn==0.55.0` (`BSD-3-Clause`), and remaining pinned runtime dependencies.
