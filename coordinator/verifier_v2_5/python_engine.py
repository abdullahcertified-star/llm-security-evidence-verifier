"""Python AST + guard-aware Bandit verification engine v2.5 (Phase 2.8)."""

from __future__ import annotations

import ast
from pathlib import Path

from coordinator.schema import AgentFinding
from scanners.models import Finding as ScannerFinding

from .models import VerificationStatus, VerifiedFindingV2_5

# Import-only / informational Bandit rules that must never confirm a vuln alone
_INFORMATIONAL_BANDIT_RULES = {
    "B101", "B401", "B402", "B403", "B404", "B405", "B406", "B407", "B408", "B410", "B603",
}

_BANDIT_RULE_TO_CAT: dict[str, set[str]] = {
    "sql_injection": {"B608", "B610", "B611"},
    "command_injection": {"B602", "B605", "B606", "B607"},
    "code_injection": {"B307", "B102", "B612"},
    "xss": {"B701", "B702", "B703"},
    "hardcoded_secret": {"B105", "B106", "B107"},
    "cryptographic_weakness": {"B303", "B304", "B305", "B311", "B324", "B413", "B505"},
    "insecure_deserialization": {"B301", "B302", "B506", "B615"},
    "insecure_config": {"B104", "B201", "B321", "B501", "B502", "B503", "B504", "B507", "B612", "B615"},
    "ssrf": {"B310"},
    "path_traversal": {"B108", "B306"},
    "xml_vulnerability": {"B313", "B314", "B315", "B316", "B317", "B318", "B319", "B320"},
}


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        parts = [node.func.attr]
        cur = node.func.value
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
            return ".".join(reversed(parts))
        return "." + ".".join(reversed(parts))
    return ""


def _is_const_str_node(node: ast.AST, const_str_vars: set[str]) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return True
    if isinstance(node, ast.JoinedStr) and not any(isinstance(v, ast.FormattedValue) for v in node.values):
        return True
    if isinstance(node, ast.Name) and node.id in const_str_vars:
        return True
    return False


def _is_dynamic_expr(node: ast.AST, tainted_vars: set[str]) -> bool:
    if isinstance(node, (ast.JoinedStr, ast.BinOp)):
        return True
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        return True
    if isinstance(node, ast.Name) and node.id in tainted_vars:
        return True
    if isinstance(node, ast.List):
        return any(_is_dynamic_expr(el, tainted_vars) for el in node.elts)
    return False


class _PythonSecurityVisitorV2_5(ast.NodeVisitor):
    """Collects concrete AST sink lines and safe-guard lines."""

    def __init__(self) -> None:
        self.sinks: dict[str, list[int]] = {}
        self.guards: dict[str, list[int]] = {}
        self.const_str_vars: set[str] = set()
        self.tainted_sql_vars: set[str] = set()
        self.tainted_html_vars: set[str] = set()
        self.unsafe_xml_aliases: set[str] = set()
        self.safe_xml_aliases: set[str] = set()
        self.mktemp_aliases: set[str] = set()

    def _add_sink(self, cat: str, lineno: int) -> None:
        self.sinks.setdefault(cat, []).append(lineno)

    def _add_guard(self, cat: str, lineno: int) -> None:
        self.guards.setdefault(cat, []).append(lineno)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            as_name = (alias.asname or alias.name).lower()
            if alias.name.startswith("defusedxml"):
                self.safe_xml_aliases.add(as_name)
            elif alias.name.startswith("xml."):
                self.unsafe_xml_aliases.add(as_name)
            if alias.name == "tempfile.mktemp":
                self.mktemp_aliases.add(as_name)
            elif alias.name == "tempfile":
                self.mktemp_aliases.add(f"{as_name}.mktemp")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        mod = (node.module or "").lower()
        for alias in node.names:
            as_name = (alias.asname or alias.name).lower()
            if mod.startswith("defusedxml"):
                self.safe_xml_aliases.add(as_name)
            elif mod.startswith("xml."):
                self.unsafe_xml_aliases.add(as_name)
            if mod == "tempfile" and alias.name == "mktemp":
                self.mktemp_aliases.add(as_name)
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name):
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    self.const_str_vars.add(target.id)
                else:
                    self.const_str_vars.discard(target.id)
                name_u = target.id.upper()
                if any(k in name_u for k in ("SECRET", "API_KEY", "PASSWORD", "PASSWD", "TOKEN", "PIN", "SALT")):
                    if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and len(node.value.value) >= 4:
                        self._add_sink("hardcoded_secret", node.lineno)
                if "DEBUG" in name_u and isinstance(node.value, ast.Constant):
                    if node.value.value is True:
                        self._add_sink("insecure_config", node.lineno)
                    elif node.value.value is False:
                        self._add_guard("insecure_config", node.lineno)
                if _is_dynamic_expr(node.value, self.tainted_sql_vars) or any(
                    k in target.id.lower() for k in ("sql", "query", "stmt", "where", "tables")
                ):
                    if any(k in target.id.lower() for k in ("sql", "query", "stmt", "where", "tables")):
                        self.tainted_sql_vars.add(target.id)
                    if any(k in target.id.lower() for k in ("html", "body", "tmpl", "template")):
                        self.tainted_html_vars.add(target.id)
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        if isinstance(node.target, ast.Name):
            if not isinstance(node.value, ast.Constant):
                self.const_str_vars.discard(node.target.id)
            if any(k in node.target.id.lower() for k in ("sql", "query", "stmt", "where")):
                if not isinstance(node.value, ast.Constant):
                    self.tainted_sql_vars.add(node.target.id)
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> None:
        if any(isinstance(op, ast.Eq) for op in node.ops):
            src_names = {n.id.lower() for n in ast.walk(node) if isinstance(n, ast.Name)}
            if src_names & {"token", "pin", "secret", "sig", "signature", "hmac", "digest"}:
                self._add_sink("timing_attack", node.lineno)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        cname = _call_name(node)
        clow = cname.lower()

        if clow.endswith(".execute") or clow.endswith(".executemany") or clow.endswith(".raw"):
            if node.args:
                arg0 = node.args[0]
                if _is_dynamic_expr(arg0, self.tainted_sql_vars):
                    self._add_sink("sql_injection", node.lineno)
                elif isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                    if len(node.args) >= 2 and ("?" in arg0.value or "%s" in arg0.value):
                        self._add_guard("sql_injection", node.lineno)
                        if "owner_id" in arg0.value.lower():
                            self._add_guard("idor", node.lineno)
        if clow.endswith(".extra"):
            for kw in node.keywords:
                if kw.arg in {"where", "select", "tables"}:
                    if _is_dynamic_expr(kw.value, self.tainted_sql_vars) or isinstance(kw.value, ast.Dict):
                        self._add_sink("sql_injection", node.lineno)
            if node.args and _is_dynamic_expr(node.args[0], self.tainted_sql_vars):
                self._add_sink("sql_injection", node.lineno)

        if clow.startswith("subprocess."):
            shell_kw = next((kw for kw in node.keywords if kw.arg == "shell"), None)
            if shell_kw and isinstance(shell_kw.value, ast.Constant) and shell_kw.value.value is True:
                self._add_sink("command_injection", node.lineno)
            elif shell_kw and isinstance(shell_kw.value, ast.Constant) and shell_kw.value.value is False:
                self._add_guard("command_injection", node.lineno)
        elif clow in {"os.system", "os.popen"} or clow.startswith("os.exec") or clow.startswith("os.spawn"):
            self._add_sink("command_injection", node.lineno)

        if clow == "ast.literal_eval":
            self._add_guard("code_injection", node.lineno)
        elif clow in {"eval", "exec"} and node.args:
            if _is_const_str_node(node.args[0], self.const_str_vars):
                self._add_guard("code_injection", node.lineno)
            else:
                self._add_sink("code_injection", node.lineno)

        if "render_template_string" in clow or clow.endswith("jinja2.environment") or clow == "environment":
            auto_kw = next((kw for kw in node.keywords if kw.arg == "autoescape"), None)
            if auto_kw and isinstance(auto_kw.value, ast.Constant) and auto_kw.value.value is True:
                self._add_guard("xss", node.lineno)
            else:
                self._add_sink("xss", node.lineno)
        if clow == "mark_safe" or clow.endswith(".mark_safe"):
            if node.args and not isinstance(node.args[0], ast.Constant):
                self._add_sink("xss", node.lineno)
        if clow == "html.escape":
            self._add_guard("xss", node.lineno)

        if clow in {"os.path.join", "open"} or clow in self.mktemp_aliases or clow.endswith(".mktemp"):
            self._add_sink("path_traversal", node.lineno)
        if clow.endswith("is_relative_to") or clow == "os.path.basename" or "namedtemporaryfile" in clow:
            self._add_guard("path_traversal", node.lineno)

        # Unencrypted FTP (FTP(...) vs safe FTP_TLS(...))
        if clow in {"ftp", "ftplib.ftp"}:
            self._add_sink("insecure_config", node.lineno)
        elif clow in {"ftp_tls", "ftplib.ftp_tls"}:
            self._add_guard("insecure_config", node.lineno)

        # Insecure logging.config.listen() socket server
        if clow == "logging.config.listen":
            self._add_sink("insecure_config", node.lineno)
            self._add_sink("code_injection", node.lineno)

        if clow.endswith(".set_missing_host_key_policy") and node.args:
            arg_dump = ast.dump(node.args[0]).lower()
            if "autoaddpolicy" in arg_dump or "warningpolicy" in arg_dump:
                self._add_sink("insecure_config", node.lineno)
            elif "rejectpolicy" in arg_dump:
                self._add_guard("insecure_config", node.lineno)

        used_for_sec_kw = next((kw for kw in node.keywords if kw.arg == "usedforsecurity"), None)
        non_security_hash = bool(
            used_for_sec_kw and isinstance(used_for_sec_kw.value, ast.Constant) and used_for_sec_kw.value.value is False
        )
        if clow in {"hashlib.md5", "hashlib.sha1"} or (
            clow == "hashlib.new" and node.args and isinstance(node.args[0], ast.Constant) and str(node.args[0].value).lower() in {"md5", "sha1"}
        ):
            if non_security_hash:
                self._add_guard("cryptographic_weakness", node.lineno)
            else:
                self._add_sink("cryptographic_weakness", node.lineno)
        elif clow == "hashlib.new":
            if non_security_hash:
                self._add_guard("cryptographic_weakness", node.lineno)
        if clow in {"random.randint", "random.choice", "random.random", "random.randrange", "random.sample"}:
            self._add_sink("cryptographic_weakness", node.lineno)
        if clow in {"hashlib.sha256", "hashlib.sha512"} or clow.startswith("secrets."):
            self._add_guard("cryptographic_weakness", node.lineno)
        if clow == "hmac.compare_digest":
            self._add_guard("timing_attack", node.lineno)

        if clow in {"pickle.loads", "pickle.load", "dill.loads", "dill.load", "marshal.loads", "marshal.load"}:
            self._add_sink("insecure_deserialization", node.lineno)
        if clow in {"yaml.load", "yaml.unsafe_load"}:
            loader_kw = next((kw for kw in node.keywords if kw.arg == "Loader"), None)
            if loader_kw and "SafeLoader" in ast.dump(loader_kw.value):
                self._add_guard("insecure_deserialization", node.lineno)
            else:
                self._add_sink("insecure_deserialization", node.lineno)
        if clow in {"yaml.safe_load", "json.loads"}:
            self._add_guard("insecure_deserialization", node.lineno)

        if clow.startswith("requests.") or clow.endswith("urlopen") or clow.endswith("urlretrieve") or clow.endswith("urlopener"):
            ver_kw = next((kw for kw in node.keywords if kw.arg == "verify"), None)
            if ver_kw and isinstance(ver_kw.value, ast.Constant) and ver_kw.value.value is False:
                self._add_sink("insecure_config", node.lineno)
            elif ver_kw and isinstance(ver_kw.value, ast.Constant) and ver_kw.value.value is True:
                self._add_guard("insecure_config", node.lineno)
            if node.args:
                arg0 = node.args[0]
                if not isinstance(arg0, ast.Constant) or (isinstance(arg0.value, str) and arg0.value.lower().startswith("file://")):
                    self._add_sink("ssrf", node.lineno)
        if clow == "app.run":
            dbg_kw = next((kw for kw in node.keywords if kw.arg == "debug"), None)
            if dbg_kw and isinstance(dbg_kw.value, ast.Constant) and dbg_kw.value.value is True:
                self._add_sink("insecure_config", node.lineno)

        if any(clow.startswith(a + ".") or clow == a for a in self.safe_xml_aliases):
            self._add_guard("xml_vulnerability", node.lineno)
        elif any(clow.startswith(a + ".") or clow == a for a in self.unsafe_xml_aliases) or any(
            x in clow for x in ("elementtree", "minidom", "pulldom", "xml.sax", "expatbuilder")
        ):
            self._add_sink("xml_vulnerability", node.lineno)

        self.generic_visit(node)


class PythonVerificationEngineV2_5:
    """Verifies Python findings using AST sinks, safe guards, and guard-aware Bandit checks."""

    SUPPORTED_CATEGORIES = {
        "sql_injection", "command_injection", "code_injection", "xss",
        "path_traversal", "hardcoded_secret", "cryptographic_weakness",
        "timing_attack", "insecure_deserialization", "ssrf", "insecure_config",
        "idor", "xml_vulnerability",
    }

    def __init__(self, enable_evidence_fallback: bool = True) -> None:
        self.enable_evidence_fallback = enable_evidence_fallback

    def verify(
        self,
        finding: AgentFinding,
        norm_cat: str,
        target: Path,
        source_agent: str,
        scanner_findings: list[ScannerFinding] | None = None,
    ) -> VerifiedFindingV2_5:
        if norm_cat not in self.SUPPORTED_CATEGORIES:
            return VerifiedFindingV2_5(
                finding=finding, source_agent=source_agent, language="python",
                status="unsupported", resolved_line=finding.line,
                reasons=[f"Unsupported Python vulnerability category: '{norm_cat}'"],
                evidence_checks={"file_exists": True, "supported_category": False},
            )

        text = target.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            return VerifiedFindingV2_5(
                finding=finding, source_agent=source_agent, language="python",
                status="inconclusive", resolved_line=0,
                reasons=[f"Python AST parse failed: {exc}"],
                evidence_checks={"file_exists": True, "ast_valid": False},
            )

        visitor = _PythonSecurityVisitorV2_5()
        visitor.visit(tree)

        sink_lines = visitor.sinks.get(norm_cat, [])
        guard_lines = visitor.guards.get(norm_cat, [])

        bandit_lines: list[int] = []
        allowed_rules = _BANDIT_RULE_TO_CAT.get(norm_cat, set())
        if scanner_findings:
            for sf in scanner_findings:
                if Path(sf.file_path).resolve() == target.resolve():
                    if sf.rule_id in _INFORMATIONAL_BANDIT_RULES:
                        continue
                    if sf.severity in {"medium", "high", "critical"} and sf.rule_id in allowed_rules:
                        bandit_lines.append(sf.line)

        reported = finding.line
        resolved_line = reported if 1 <= reported <= len(lines) else 0
        if resolved_line == 0:
            if sink_lines:
                resolved_line = sink_lines[0]
            elif bandit_lines:
                resolved_line = bandit_lines[0]

        if resolved_line == 0 and not sink_lines and not bandit_lines:
            return VerifiedFindingV2_5(
                finding=finding, source_agent=source_agent, language="python",
                status="rejected", resolved_line=0,
                reasons=[f"Line {reported} out of bounds (file has {len(lines)} lines) and no AST/Bandit sink found."],
                evidence_checks={"file_exists": True, "line_valid": False, "corroborated": False},
            )

        guard_near = any(abs(gl - resolved_line) <= 1 for gl in guard_lines) and not any(
            abs(sl - resolved_line) <= 1 for sl in sink_lines
        )
        sink_near = any(abs(sl - resolved_line) <= 5 for sl in sink_lines)
        bandit_near = any(abs(bl - resolved_line) <= 5 for bl in bandit_lines)

        if self.enable_evidence_fallback and not guard_near and not sink_near and sink_lines and finding.evidence.strip():
            for sl in sink_lines:
                win = "\n".join(lines[max(0, sl - 2) : min(len(lines), sl + 2)])
                if any(tok in win for tok in finding.evidence.split() if len(tok) >= 4):
                    resolved_line = sl
                    sink_near = True
                    break

        corroborated = (sink_near or bandit_near) and not guard_near
        checks = {
            "file_exists": True,
            "ast_valid": True,
            "line_valid": resolved_line > 0,
            "ast_sink_hit": sink_near,
            "bandit_corroborated": bandit_near,
            "guard_hit": guard_near,
            "corroborated": corroborated,
        }

        if guard_near:
            status: VerificationStatus = "rejected"
            reasons = [f"Python AST safe-guard detected near line {resolved_line} for '{norm_cat}'."]
        elif corroborated:
            status = "confirmed"
            src = "Bandit (medium/high)" if bandit_near else "Python AST sink"
            reasons = [f"Confirmed via {src} at line {resolved_line}."]
        elif resolved_line > 0:
            status = "inconclusive"
            reasons = [f"Line {resolved_line} exists, but no Python AST sink or relevant Bandit rule confirmed '{norm_cat}'."]
        else:
            status = "rejected"
            reasons = ["Insufficient Python AST or scanner evidence."]

        return VerifiedFindingV2_5(
            finding=finding,
            source_agent=source_agent,
            language="python",
            status=status,
            resolved_line=resolved_line,
            reasons=reasons,
            evidence_checks=checks,
        )
