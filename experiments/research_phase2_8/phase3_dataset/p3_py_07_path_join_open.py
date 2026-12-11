import os

def load_report(report_name: str) -> str:
    target = os.path.join('/srv/reports', report_name)
    with open(target, 'r', encoding='utf-8') as fh:
        return fh.read()
