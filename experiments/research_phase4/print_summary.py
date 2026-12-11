import json
from pathlib import Path
p4 = Path(__file__).resolve().parent
d = json.loads((p4 / "phase4_metric_recalculation.json").read_text(encoding="utf-8"))
print("=== CASE LEVEL CIS ===")
print(json.dumps(d["case_level_cis"], indent=2))
print("=== PER LANGUAGE ===")
print((p4 / "phase4_per_language_metrics.json").read_text(encoding="utf-8"))
print("=== PER REPO (C_qwen_v2_5) ===")
print(json.dumps(json.loads((p4 / "phase4_per_repository_metrics.json").read_text(encoding="utf-8"))["C_qwen_v2_5"], indent=2))
print("=== C FPs ===")
print(json.dumps(d["c_false_positives"], indent=2))
print("=== C FNs ===")
for x in d["c_false_negatives"]:
    print(x["case_id"], x["language"], x["repo"], "gt=", x["gt"], "B=", x["b_hits"], "C=", x["c_hits"], "b_preds=", x["b_preds"])
