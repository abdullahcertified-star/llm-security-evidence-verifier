from pathlib import Path

REPORTS_ROOT = Path("/srv/app/reports").resolve()

def read_monthly_report_safe(filename: str) -> str:
    candidate = (REPORTS_ROOT / filename).resolve()
    if not candidate.is_relative_to(REPORTS_ROOT) or candidate == REPORTS_ROOT:
        raise PermissionError("Access denied")
    return candidate.read_text(encoding="utf-8")
