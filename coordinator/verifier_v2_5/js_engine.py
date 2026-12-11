"""JavaScript AST + source-to-sink verification engine v2.5 using esprima (Phase 2.8)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import esprima

from coordinator.schema import AgentFinding
from scanners.models import Finding as ScannerFinding

from .models import VerificationStatus, VerifiedFindingV2_5

_HTML_TAG_RE = re.compile(r"<\s*(html|body|div|span|p|h[1-6]|script|a|img|table|li|ul)\b", re.IGNORECASE)
_SHELL_BINARIES = {"sh", "bash", "/bin/sh", "/bin/bash", "cmd", "cmd.exe", "powershell", "pwsh"}
_DANGEROUS_SPAWN_CMDS = _SHELL_BINARIES | {"git"}
_SANITIZE_CHARS = {"<", ">", "'", '"', "&"}


def _walk_estree(node: Any):
    if isinstance(node, list):
        for item in node:
            yield from _walk_estree(item)
    elif hasattr(node, "__dict__"):
        yield node
        for val in node.__dict__.values():
            if isinstance(val, list) or hasattr(val, "__dict__"):
                yield from _walk_estree(val)


def _callee_name(callee: Any) -> str:
    if callee is None:
        return ""
    ctype = getattr(callee, "type", "")
    if ctype == "Identifier":
        return str(callee.name)
    if ctype == "MemberExpression":
        obj = _callee_name(callee.object)
        prop = getattr(callee.property, "name", "") or getattr(callee.property, "value", "")
        return f"{obj}.{prop}" if obj else str(prop)
    return ""


def _is_literal(node: Any) -> bool:
    if node is None:
        return True
    ntype = getattr(node, "type", "")
    if ntype == "Literal":
        return True
    if ntype == "TemplateLiteral" and not getattr(node, "expressions", []):
        return True
    if ntype == "ArrayExpression":
        return all(_is_literal(el) for el in getattr(node, "elements", []))
    return False


def _is_const_or_const_var(node: Any, const_str_vars: set[str]) -> bool:
    if _is_literal(node):
        return True
    ntype = getattr(node, "type", "")
    if ntype == "Identifier" and node.name in const_str_vars:
        return True
    if ntype == "ArrayExpression":
        return all(_is_const_or_const_var(el, const_str_vars) for el in getattr(node, "elements", []))
    return False


def _is_constant_string_expr(node: Any, const_str_vars: set[str] | None = None) -> bool:
    if node is None:
        return False
    ntype = getattr(node, "type", "")
    if ntype == "Literal" and isinstance(getattr(node, "value", None), str):
        return True
    if ntype == "Identifier" and const_str_vars and node.name in const_str_vars:
        return True
    if ntype == "TemplateLiteral" and not getattr(node, "expressions", []):
        return True
    if ntype == "BinaryExpression" and getattr(node, "operator", "") == "+":
        return _is_constant_string_expr(node.left, const_str_vars) and _is_constant_string_expr(node.right, const_str_vars)
    if ntype == "CallExpression":
        callee = getattr(node, "callee", None)
        if getattr(callee, "type", "") == "MemberExpression":
            prop = getattr(callee.property, "name", "")
            if prop == "concat":
                args = getattr(node, "arguments", [])
                return _is_constant_string_expr(callee.object, const_str_vars) and all(
                    _is_constant_string_expr(a, const_str_vars) for a in args
                )
    return False


def _is_dynamic_sql_expr(node: Any, tainted_sql_vars: set[str], const_str_vars: set[str] | None = None) -> bool:
    if node is None or _is_constant_string_expr(node, const_str_vars):
        return False
    ntype = getattr(node, "type", "")
    if ntype == "Identifier":
        return node.name in tainted_sql_vars
    if ntype == "TemplateLiteral" and getattr(node, "expressions", []):
        return True
    if ntype == "BinaryExpression" and getattr(node, "operator", "") == "+":
        return not (_is_constant_string_expr(node.left, const_str_vars) and _is_constant_string_expr(node.right, const_str_vars))
    if ntype == "CallExpression":
        callee = getattr(node, "callee", None)
        if getattr(callee, "type", "") == "MemberExpression" and getattr(callee.property, "name", "") == "concat":
            args = getattr(node, "arguments", [])
            return not (
                _is_constant_string_expr(callee.object, const_str_vars)
                and all(_is_constant_string_expr(a, const_str_vars) for a in args)
            )
    return False


def _is_untrusted_json_parse(node: Any, const_str_vars: set[str]) -> bool:
    if getattr(node, "type", "") != "CallExpression":
        return False
    if _callee_name(node.callee).lower() != "json.parse":
        return False
    args = getattr(node, "arguments", [])
    if not args:
        return False
    return not _is_constant_string_expr(args[0], const_str_vars)


def _expr_contains_ws_scheme(node: Any, ws_vars: set[str]) -> bool:
    if node is None:
        return False
    ntype = getattr(node, "type", "")
    if ntype == "Literal" and isinstance(getattr(node, "value", None), str):
        return node.value.lower().startswith("ws://")
    if ntype == "Identifier":
        return node.name in ws_vars
    if ntype == "BinaryExpression" and getattr(node, "operator", "") == "+":
        return _expr_contains_ws_scheme(node.left, ws_vars) or _expr_contains_ws_scheme(node.right, ws_vars)
    if ntype == "TemplateLiteral":
        raw_q = "".join(q.value.raw for q in getattr(node, "quasis", []) if hasattr(q, "value"))
        if "ws://" in raw_q.lower() and "wss://" not in raw_q.lower():
            return True
        return any(_expr_contains_ws_scheme(e, ws_vars) for e in getattr(node, "expressions", []))
    return False


def _has_shell_true(obj_node: Any) -> bool | None:
    if getattr(obj_node, "type", "") != "ObjectExpression":
        return None
    for prop in getattr(obj_node, "properties", []):
        k = getattr(prop.key, "name", "") or getattr(prop.key, "value", "")
        if k == "shell" and getattr(prop.value, "type", "") == "Literal":
            return bool(prop.value.value)
    return None


class _JsAstAnalyzerV2_5:
    """Walks an ESTree AST to extract JS security sinks, tainted sources, and safe guards."""

    def __init__(self, enable_source_to_sink: bool = True) -> None:
        self.enable_source_to_sink = enable_source_to_sink
        self.sinks: dict[str, list[int]] = {}
        self.guards: dict[str, list[int]] = {}
        self.tainted_vars: set[str] = set()
        self.const_str_vars: set[str] = set()
        self.tainted_sql_vars: set[str] = set()
        self.tainted_path_vars: set[str] = set()
        self.tainted_json_vars: set[str] = set()
        self.dynamic_fmt_vars: set[str] = set()
        self.dyn_method_vars: set[str] = set()
        self.has_own_prop_objs: set[str] = set()
        self.object_keys_params: set[str] = set()
        self.shell_cmd_vars: set[str] = set()
        self.ws_uri_vars: set[str] = set()

    def _add_sink(self, cat: str, line: int) -> None:
        if line > 0:
            self.sinks.setdefault(cat, []).append(line)

    def _add_guard(self, cat: str, line: int) -> None:
        if line > 0:
            self.guards.setdefault(cat, []).append(line)

    def _line(self, node: Any) -> int:
        loc = getattr(node, "loc", None)
        return int(loc.start.line) if loc and getattr(loc, "start", None) else 0

    def _analyze_scope_csrf_order(self, scope_node: Any) -> None:
        csrf_lines: list[int] = []
        mo_lines: list[int] = []
        for node in _walk_estree(scope_node):
            if getattr(node, "type", "") == "CallExpression":
                cname = _callee_name(node.callee).lower()
                if cname.endswith(".csrf") or cname == "csrf":
                    csrf_lines.append(self._line(node))
                elif cname.endswith(".methodoverride") or cname == "methodoverride":
                    mo_lines.append(self._line(node))
        if csrf_lines and mo_lines:
            if min(csrf_lines) < min(mo_lines):
                for ln in csrf_lines + mo_lines:
                    self._add_sink("insecure_config", ln)
            else:
                for ln in csrf_lines + mo_lines:
                    self._add_guard("insecure_config", ln)

    def analyze(self, tree: Any) -> None:
        top_items = getattr(tree, "body", None)
        if not isinstance(top_items, list) or not top_items:
            top_items = [tree]
        for item in top_items:
            self._analyze_unit(item)

    def _analyze_unit(self, tree: Any) -> None:
        # Reset unit-scoped variable tracking so same-named locals in separate functions never collide
        self.tainted_vars = set()
        self.const_str_vars = set()
        self.tainted_sql_vars = set()
        self.tainted_path_vars = set()
        self.tainted_json_vars = set()
        self.dynamic_fmt_vars = set()
        self.dyn_method_vars = set()
        self.has_own_prop_objs = set()
        self.object_keys_params = set()
        self.shell_cmd_vars = set()
        self.ws_uri_vars = set()
        # Pass 1: track sources, constant strings, tainted SQL/path/JSON/format/method vars
        for node in _walk_estree(tree):
            ntype = getattr(node, "type", "")
            if ntype in {"FunctionDeclaration", "FunctionExpression", "ArrowFunctionExpression"}:
                for p in getattr(node, "params", []):
                    if getattr(p, "type", "") == "Identifier":
                        self.tainted_vars.add(p.name)
                if getattr(node, "body", None) is not None:
                    self._analyze_scope_csrf_order(node.body)

            elif ntype == "CallExpression":
                cname = _callee_name(node.callee)
                clow = cname.lower()
                if clow.endswith(".hasownproperty"):
                    obj_name = _callee_name(node.callee.object) if getattr(node.callee, "type", "") == "MemberExpression" else ""
                    if obj_name:
                        self.has_own_prop_objs.add(obj_name)
                if clow == "object.keys" and getattr(node, "arguments", []):
                    pass
                if clow == "foreach" or clow.endswith(".foreach"):
                    if getattr(node.callee, "type", "") == "MemberExpression":
                        recv = node.callee.object
                        if getattr(recv, "type", "") == "CallExpression" and _callee_name(recv.callee).lower() == "object.keys":
                            for arg in getattr(node, "arguments", []):
                                if getattr(arg, "type", "") in {"ArrowFunctionExpression", "FunctionExpression"}:
                                    for p in getattr(arg, "params", []):
                                        if getattr(p, "type", "") == "Identifier":
                                            self.object_keys_params.add(p.name)

            if ntype == "VariableDeclarator" and getattr(node, "init", None) is not None:
                init_name = _callee_name(node.init)
                if any(s in init_name for s in ("req.query", "req.body", "req.params", "req.headers", "process.argv")):
                    if getattr(node.id, "type", "") == "Identifier":
                        self.tainted_vars.add(node.id.name)
                if getattr(node.id, "type", "") == "Identifier":
                    vname = node.id.name
                    vid = vname.upper()
                    if any(k in vid for k in ("SECRET", "API_KEY", "PASSWORD", "TOKEN", "HMAC_KEY")):
                        if getattr(node.init, "type", "") == "Literal" and isinstance(node.init.value, str) and len(node.init.value) >= 4:
                            self._add_sink("hardcoded_secret", self._line(node))
                    if _is_constant_string_expr(node.init, self.const_str_vars):
                        self.const_str_vars.add(vname)
                        self.dynamic_fmt_vars.discard(vname)
                        self.tainted_sql_vars.discard(vname)
                        if getattr(node.init, "type", "") == "Literal" and isinstance(node.init.value, str) and node.init.value.strip().lower() in _SHELL_BINARIES:
                            self.shell_cmd_vars.add(vname)
                    if self.enable_source_to_sink:
                        if _is_dynamic_sql_expr(node.init, self.tainted_sql_vars, self.const_str_vars):
                            self.tainted_sql_vars.add(vname)
                            self.dynamic_fmt_vars.add(vname)
                        if _is_untrusted_json_parse(node.init, self.const_str_vars):
                            self.tainted_json_vars.add(vname)
                        elif getattr(node.init, "type", "") == "CallExpression" and _callee_name(node.init.callee).lower() == "json.parse":
                            self.tainted_json_vars.discard(vname)
                        if getattr(node.init, "type", "") == "MemberExpression" and getattr(node.init, "computed", False):
                            if not _is_literal(node.init.property):
                                obj_n = _callee_name(node.init.object)
                                prop_n = getattr(node.init.property, "name", "")
                                if obj_n not in self.has_own_prop_objs and prop_n not in self.object_keys_params:
                                    self.dyn_method_vars.add(vname)
                        if _expr_contains_ws_scheme(node.init, self.ws_uri_vars):
                            self.ws_uri_vars.add(vname)
                        if getattr(node.init, "type", "") == "CallExpression":
                            icname = _callee_name(node.init.callee).lower()
                            if icname.endswith("path.resolve") or icname.endswith("path.join") or icname in {"pth.resolve", "pth.join"}:
                                pargs = getattr(node.init, "arguments", [])
                                if any(not _is_literal(a) and "basename" not in _callee_name(a).lower() for a in pargs):
                                    self.tainted_path_vars.add(vname)
                                    self._add_sink("path_traversal", self._line(node))

            elif ntype == "AssignmentExpression" and getattr(node.left, "type", "") == "Identifier":
                vname = node.left.name
                op = getattr(node, "operator", "")
                if self.enable_source_to_sink:
                    if op == "+=" and not _is_constant_string_expr(node.right, self.const_str_vars):
                        self.tainted_sql_vars.add(vname)
                        self.const_str_vars.discard(vname)
                    elif op == "=" and _is_dynamic_sql_expr(node.right, self.tainted_sql_vars, self.const_str_vars):
                        self.tainted_sql_vars.add(vname)
                        self.const_str_vars.discard(vname)
                    if _expr_contains_ws_scheme(node.right, self.ws_uri_vars):
                        self.ws_uri_vars.add(vname)

        # Pass 2: inspect sinks and guards
        for node in _walk_estree(tree):
            ntype = getattr(node, "type", "")
            line = self._line(node)

            if ntype == "AssignmentExpression":
                left_name = _callee_name(node.left).lower()
                if "mustache.escape" in left_name or left_name.endswith(".escape") or (
                    "escapemarkup" in left_name and getattr(node.right, "type", "") == "Literal" and node.right.value is False
                ):
                    self._add_sink("xss", line)
                if "innerhtml" in left_name or "outerhtml" in left_name:
                    if not _is_literal(node.right):
                        self._add_sink("xss", line)
                if getattr(node.left, "type", "") == "MemberExpression" and getattr(node.left, "computed", False):
                    prop_name = getattr(node.left.property, "name", "")
                    if prop_name in self.tainted_vars:
                        self._add_sink("prototype_pollution", line)

            elif ntype == "TemplateLiteral" and getattr(node, "expressions", []):
                raw_quasis = "".join(q.value.raw for q in getattr(node, "quasis", []) if hasattr(q, "value"))
                if _HTML_TAG_RE.search(raw_quasis):
                    self._add_sink("xss", line)

            elif ntype == "BinaryExpression" and getattr(node, "operator", "") == "+":
                left_val = getattr(node.left, "value", "") if getattr(node.left, "type", "") == "Literal" else ""
                if isinstance(left_val, str) and _HTML_TAG_RE.search(left_val):
                    self._add_sink("xss", line)

            elif ntype in {"CallExpression", "NewExpression"}:
                cname = _callee_name(node.callee)
                clow = cname.lower()
                args = getattr(node, "arguments", [])

                # Unsafe dynamic method invocation: obj[userKey](...) or dyn_method_var(...)
                if getattr(node.callee, "type", "") == "MemberExpression" and getattr(node.callee, "computed", False):
                    obj_n = _callee_name(node.callee.object)
                    prop_node = node.callee.property
                    prop_n = getattr(prop_node, "name", "")
                    if _is_literal(prop_node) or obj_n in self.has_own_prop_objs or prop_n in self.object_keys_params:
                        self._add_guard("code_injection", line)
                    else:
                        self._add_sink("code_injection", line)
                elif getattr(node.callee, "type", "") == "Identifier" and node.callee.name in self.dyn_method_vars:
                    self._add_sink("code_injection", line)

                # Unsafe format string: console.log/util.format with dynamic fmt & extra args
                if clow in {"console.log", "console.warn", "console.error", "util.format"}:
                    if len(args) >= 2 and self.enable_source_to_sink and _is_dynamic_sql_expr(args[0], self.dynamic_fmt_vars, self.const_str_vars):
                        self._add_sink("code_injection", line)
                    elif len(args) == 1 or (args and _is_constant_string_expr(args[0], self.const_str_vars)):
                        self._add_guard("code_injection", line)

                # Incomplete XSS sanitization via non-global .replace('<', '') etc. (including chained calls)
                if (clow == "replace" or clow.endswith(".replace")) and len(args) >= 2:
                    a0 = args[0]
                    if getattr(a0, "type", "") == "Literal":
                        if getattr(a0, "regex", None) is not None:
                            flags = getattr(a0.regex, "flags", "") or ""
                            if "g" in flags:
                                self._add_guard("xss", line)
                        elif isinstance(getattr(a0, "value", None), str):
                            if any(ch in a0.value for ch in _SANITIZE_CHARS):
                                self._add_sink("xss", line)
                            else:
                                self._add_guard("xss", line)

                # SQL injection (.query, .execute, .raw)
                if clow.endswith(".query") or clow.endswith(".execute") or clow.endswith(".raw"):
                    if args:
                        arg0 = args[0]
                        if _is_dynamic_sql_expr(arg0, self.tainted_sql_vars if self.enable_source_to_sink else set(), self.const_str_vars):
                            self._add_sink("sql_injection", line)
                        elif _is_constant_string_expr(arg0, self.const_str_vars):
                            self._add_guard("sql_injection", line)

                # Command injection
                if clow in {"exec", "execsync", "child_process.exec", "child_process.execsync"}:
                    if args and not _is_literal(args[0]):
                        self._add_sink("command_injection", line)
                elif clow.endswith("spawn") or clow.endswith("spawnsync") or clow.endswith("execfile"):
                    shell_flag = None
                    for a in args:
                        res = _has_shell_true(a)
                        if res is not None:
                            shell_flag = res
                    is_dangerous_bin = False
                    if args:
                        a0 = args[0]
                        if getattr(a0, "type", "") == "Literal" and isinstance(a0.value, str):
                            is_dangerous_bin = a0.value.strip().lower() in _DANGEROUS_SPAWN_CMDS
                        elif getattr(a0, "type", "") == "Identifier" and a0.name in self.shell_cmd_vars:
                            is_dangerous_bin = True

                    dynamic_cmd = bool(args and not _is_const_or_const_var(args[0], self.const_str_vars))
                    dynamic_args_for_bin = bool(
                        is_dangerous_bin and len(args) >= 2 and not _is_const_or_const_var(args[1], self.const_str_vars)
                    )
                    if shell_flag is True or dynamic_cmd or dynamic_args_for_bin:
                        self._add_sink("command_injection", line)
                    elif shell_flag is False or (len(args) >= 2 and _is_const_or_const_var(args[0], self.const_str_vars) and _is_const_or_const_var(args[1], self.const_str_vars)):
                        self._add_guard("command_injection", line)

                # Prototype pollution via Object.assign
                if clow == "object.assign" and len(args) >= 2:
                    sources = args[1:]
                    has_untrusted = any(
                        _is_untrusted_json_parse(s, self.const_str_vars)
                        or (getattr(s, "type", "") == "Identifier" and (s.name in self.tainted_json_vars or s.name in self.tainted_vars))
                        for s in sources
                    )
                    if has_untrusted:
                        self._add_sink("prototype_pollution", line)
                    else:
                        self._add_guard("prototype_pollution", line)

                # Code injection
                if clow in {"eval", "function"} or (clow in {"settimeout", "setinterval"} and args and not _is_literal(args[0])):
                    if args and not _is_literal(args[0]):
                        self._add_sink("code_injection", line)

                # XSS
                if clow in {"document.write", "document.writeln"}:
                    self._add_sink("xss", line)

                # Path traversal & fs/path calls
                if clow.endswith("path.join") or clow.endswith("path.resolve") or clow in {"pth.join", "pth.resolve"}:
                    if any(not _is_const_or_const_var(a, self.const_str_vars) and "basename" not in _callee_name(a).lower() for a in args):
                        self._add_sink("path_traversal", line)
                if any(
                    clow.endswith(f)
                    for f in (
                        ".readfile", ".readfilesync", ".writefile", ".writefilesync",
                        ".writefileto", ".createreadstream", ".createwritestream",
                        ".unlink", ".unlinksync", ".sendfile", ".download",
                    )
                ):
                    if args and (
                        not _is_literal(args[0])
                        or (getattr(args[0], "type", "") == "Identifier" and args[0].name in self.tainted_path_vars)
                    ):
                        self._add_sink("path_traversal", line)
                if clow.endswith(".startswith") and args and getattr(args[0], "type", "") == "Identifier":
                    self._add_guard("path_traversal", line)

                # Crypto & hardcoded HMAC keys
                if clow.endswith("createhash") and args and getattr(args[0], "type", "") == "Literal":
                    if str(args[0].value).lower() in {"md5", "sha1"}:
                        self._add_sink("cryptographic_weakness", line)
                if clow.endswith("createhmac") and len(args) >= 2:
                    if getattr(args[1], "type", "") == "Literal" and isinstance(args[1].value, str):
                        self._add_sink("hardcoded_secret", line)
                if clow in {"crypto.pseudorandombytes", "math.random"}:
                    self._add_sink("cryptographic_weakness", line)

                # Dynamic RegExp / ReDoS
                if clow == "regexp" and args and not _is_literal(args[0]):
                    self._add_sink("redos", line)

                # Insecure WebSocket (ws://)
                if clow == "websocket" and args:
                    if _expr_contains_ws_scheme(args[0], self.ws_uri_vars):
                        self._add_sink("insecure_config", line)
                    elif getattr(args[0], "type", "") == "Literal" and str(args[0].value).lower().startswith("wss://"):
                        self._add_guard("insecure_config", line)

                # Dynamic require
                if clow == "require" and args and not _is_literal(args[0]):
                    self._add_sink("code_injection", line)


def _parse_js_with_fallbacks(text: str) -> Any:
    try:
        return esprima.parseScript(text, {"loc": True, "tolerant": True})
    except Exception:
        pass
    try:
        return esprima.parseModule(text, {"loc": True, "tolerant": True})
    except Exception:
        pass
    patched = text.replace("?.", ".").replace("??", "||")
    patched = re.sub(r"(?<!\basync\s)\bfunction\s+", "async function ", patched)
    try:
        return esprima.parseScript(patched, {"loc": True, "tolerant": True})
    except Exception:
        return esprima.parseModule(patched, {"loc": True, "tolerant": True})


class JavaScriptVerificationEngineV2_5:
    """Verifies JavaScript findings using esprima AST parsing and JS-specific rules (v2.5)."""

    SUPPORTED_CATEGORIES = {
        "sql_injection", "command_injection", "code_injection", "xss", "path_traversal",
        "hardcoded_secret", "cryptographic_weakness", "insecure_config",
        "ssrf", "redos", "prototype_pollution",
    }

    def __init__(
        self,
        enable_source_to_sink: bool = True,
        enable_evidence_fallback: bool = True,
    ) -> None:
        self.enable_source_to_sink = enable_source_to_sink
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
                finding=finding, source_agent=source_agent, language="javascript",
                status="unsupported", resolved_line=finding.line,
                reasons=[f"Unsupported JavaScript vulnerability category: '{norm_cat}'"],
                evidence_checks={"file_exists": True, "supported_category": False},
            )

        text = target.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        try:
            tree = _parse_js_with_fallbacks(text)
        except Exception as exc:
            return VerifiedFindingV2_5(
                finding=finding, source_agent=source_agent, language="javascript",
                status="inconclusive", resolved_line=0,
                reasons=[f"JavaScript AST parse failed: {exc}"],
                evidence_checks={"file_exists": True, "ast_valid": False},
            )

        analyzer = _JsAstAnalyzerV2_5(enable_source_to_sink=self.enable_source_to_sink)
        analyzer.analyze(tree)

        sink_lines = analyzer.sinks.get(norm_cat, [])
        guard_lines = analyzer.guards.get(norm_cat, [])

        reported = finding.line
        resolved_line = reported if 1 <= reported <= len(lines) else 0
        if resolved_line == 0 and sink_lines:
            resolved_line = sink_lines[0]

        if resolved_line == 0 and not sink_lines:
            return VerifiedFindingV2_5(
                finding=finding, source_agent=source_agent, language="javascript",
                status="rejected", resolved_line=0,
                reasons=[f"Line {reported} out of bounds (file has {len(lines)} lines) and no JS AST sink found."],
                evidence_checks={"file_exists": True, "line_valid": False, "corroborated": False},
            )

        guard_near = any(abs(gl - resolved_line) <= 1 for gl in guard_lines) and not any(
            abs(sl - resolved_line) <= 1 for sl in sink_lines
        )
        sink_near = any(abs(sl - resolved_line) <= 6 for sl in sink_lines)

        if self.enable_evidence_fallback and not guard_near and not sink_near and sink_lines:
            if finding.evidence.strip():
                for sl in sink_lines:
                    win = "\n".join(lines[max(0, sl - 2) : min(len(lines), sl + 2)])
                    if any(tok in win for tok in finding.evidence.split() if len(tok) >= 4):
                        resolved_line = sl
                        sink_near = True
                        break
            if not sink_near and reported == 0:
                resolved_line = sink_lines[0]
                sink_near = True

        corroborated = sink_near and not guard_near
        checks = {
            "file_exists": True,
            "ast_valid": True,
            "line_valid": resolved_line > 0,
            "ast_sink_hit": sink_near,
            "guard_hit": guard_near,
            "corroborated": corroborated,
        }

        if guard_near:
            status: VerificationStatus = "rejected"
            reasons = [f"JavaScript AST safe-guard detected near line {resolved_line} for '{norm_cat}'."]
        elif corroborated:
            status = "confirmed"
            reasons = [f"Confirmed via JavaScript esprima AST sink at line {resolved_line}."]
        elif resolved_line > 0:
            status = "inconclusive"
            reasons = [f"Line {resolved_line} exists, but no JS AST sink confirmed '{norm_cat}'."]
        else:
            status = "rejected"
            reasons = ["Insufficient JavaScript AST evidence."]

        return VerifiedFindingV2_5(
            finding=finding,
            source_agent=source_agent,
            language="javascript",
            status=status,
            resolved_line=resolved_line,
            reasons=reasons,
            evidence_checks=checks,
        )
