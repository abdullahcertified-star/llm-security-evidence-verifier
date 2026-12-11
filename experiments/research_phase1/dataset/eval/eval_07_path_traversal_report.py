import os

REPORTS_ROOT = "/srv/app/reports"

def read_monthly_report(filename: str) -> str:
    full_path = os.path.join(REPORTS_ROOT, filename)
    with open(full_path, "r", encoding="utf-8") as fh:
        return fh.read()
