"""Illustrative AUD fixtures. Pass a production export to compare independently."""
import json
import sys
from pathlib import Path

def reference(row):
    accommodation = min(row["cap"], max(0, row["displaced_cost"] - row["other_accom"])) if row["eligible"] else 0
    shortfall = max(0, row["loan"] - row["net_sale"] - row["other_recovery"]) if row["exit"] else 0
    return dict(tenara_accom=accommodation, shortfall=shortfall,
                insurer_debt=shortfall if row["payer"] == "insurer" else 0,
                waiver=shortfall if row["payer"] == "lender" else 0,
                borrower_residual=shortfall if row["payer"] == "household" else 0)

rows = json.loads(Path(__file__).with_name("oracle.json").read_text())
if len(sys.argv) > 1:
    export = json.loads(Path(sys.argv[1]).read_text())
    actual = {r["id"]: {k: v for k, v in r.items() if k != "id"} for r in export}
    if len(actual) != len(export) or set(actual) != {r["id"] for r in rows}:
        sys.exit("Unexpected, duplicate or missing household case")
else:
    actual = {r["id"]: reference(r) for r in rows}
for row in rows:
    if actual[row["id"]] != row["expected"]:
        sys.exit(f"Mismatch: {row['id']} {actual[row['id']]} expected {row['expected']}")
print(f"PASS: {len(rows)} household arithmetic cases")
