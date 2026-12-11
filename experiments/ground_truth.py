"""Verified ground-truth vulnerabilities and evaluation metrics for demo_app/app.py."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GroundTruthVuln:
    category: str
    line: int
    severity: str
    cwe: str
    description: str


DEMO_APP_GROUND_TRUTH: list[GroundTruthVuln] = [
    GroundTruthVuln("hardcoded_secret", 10, "low", "CWE-798", "Hardcoded API_SECRET_KEY"),
    GroundTruthVuln("insecure_config", 11, "low", "CWE-489", "DEBUG_MODE = True"),
    GroundTruthVuln("sql_injection", 31, "high", "CWE-89", "SQLite f-string query in find_user_by_name"),
    GroundTruthVuln("xss", 39, "medium", "CWE-79", "Unescaped HTML in render_greeting"),
    GroundTruthVuln("idor", 44, "high", "CWE-639", "Missing ownership check in get_record_idor"),
    GroundTruthVuln("path_traversal", 55, "high", "CWE-22", "Unsanitized filename in save_uploaded_file"),
    GroundTruthVuln("command_injection", 63, "high", "CWE-78", "subprocess.check_output with shell=True"),
]

# Known non-vulnerable categories used to compute False Positive Rate over candidate classes
ALL_EVALUATED_CATEGORIES: set[str] = {
    "hardcoded_secret",
    "insecure_config",
    "sql_injection",
    "xss",
    "idor",
    "path_traversal",
    "command_injection",
    "ssrf",
    "deserialization",
    "xxe",
}


def normalize_category(raw: str) -> str:
    """Normalize minor naming variants from LLM outputs into canonical ground-truth labels."""
    s = raw.strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "sqli": "sql_injection",
        "sql": "sql_injection",
        "cross_site_scripting": "xss",
        "reflected_xss": "xss",
        "broken_access_control": "idor",
        "insecure_direct_object_reference": "idor",
        "arbitrary_file_upload": "path_traversal",
        "insecure_file_upload": "path_traversal",
        "os_command_injection": "command_injection",
        "shell_injection": "command_injection",
        "sensitive_information_exposure": "hardcoded_secret",
        "hardcoded_password": "hardcoded_secret",
        "hardcoded_credentials": "hardcoded_secret",
        "security_misconfiguration": "insecure_config",
    }
    return aliases.get(s, s)


def compute_metrics(predicted_raw: set[str], ground_truth: list[GroundTruthVuln] = DEMO_APP_GROUND_TRUTH) -> dict[str, float | int]:
    """Compute precision, recall, F1, and false-positive rate over evaluated categories."""
    gt_cats = {g.category for g in ground_truth}
    pred_cats = {normalize_category(p) for p in predicted_raw}

    tp = len(pred_cats & gt_cats)
    fp = len(pred_cats - gt_cats)
    fn = len(gt_cats - pred_cats)
    negatives = len(ALL_EVALUATED_CATEGORIES - gt_cats)

    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 0.0
    f1 = round(2 * precision * recall / (precision + recall), 4) if (precision + recall) > 0 else 0.0
    fpr = round(fp / negatives, 4) if negatives > 0 else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_rate": fpr,
    }
