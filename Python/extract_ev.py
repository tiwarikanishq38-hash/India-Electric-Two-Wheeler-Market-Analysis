"""Run with %run ./extract_ev.py from the project's Python folder."""
from pathlib import Path
from datetime import datetime
import json
import pandas as pd

# Locate the project from this script, even when the notebook starts elsewhere.
root = Path(__file__).resolve().parent.parent
raw = root / "Raw_Data"
files = {
    "competitor": "India_E2W_Competitor_Database.json",
    "geographic": "India_E2W_Geographic_Database.json",
    "commercial": "India_E2W_Commercial_Evidence.json",
}
missing = [name for name in files.values() if not (raw / name).is_file()]
if missing:
    raise FileNotFoundError(f"Check these files in {raw}: {missing}")

# Read the originals without changing them. Every run gets a fresh output folder.
data = {group: json.loads((raw / name).read_text(encoding="utf-8-sig"))
        for group, name in files.items()}
output = root / "Cleaned_Data" / datetime.now().strftime("Extract_%Y%m%d_%H%M%S_%f")
output.mkdir(parents=True)

def export(frame, name):
    frame.to_csv(output / (name + ".csv"), index=False, encoding="utf-8-sig")

# Preserve nested information as JSON text inside CSV cells.
def cell(value):
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value

tables = {}
inventory = []
profile = []
metadata = []
for group, document in data.items():
    for key, rows in document.items():
        if not (isinstance(rows, list) and rows and all(isinstance(x, dict) for x in rows)):
            metadata.append([group, key, json.dumps(rows, ensure_ascii=False)])
            continue
        name = group + "_" + key
        df = pd.DataFrame([{k: cell(v) for k, v in row.items()} for row in rows])
        tables[name] = df
        export(df, name)
        # Phase 5 includes prior-phase data. Do not add these to the original tables.
        reused = group == "commercial" and key.startswith(("II_", "III_"))
        inventory.append([name, files[group], len(df), len(df.columns),
                          df.isna().sum().sum(), df.duplicated().sum(), reused])
        for col in df:
            s = df[col]
            profile.append([name, col, str(s.dtype), s.isna().sum(),
                            round(100 * s.isna().mean(), 2), s.nunique()])

inventory = pd.DataFrame(inventory, columns=["table", "source_file", "rows", "columns",
                          "null_cells", "extra_duplicate_rows", "reused_phase_data"])
export(inventory, "Inventory")
export(pd.DataFrame(profile, columns=["table", "column", "inferred_type", "nulls",
       "null_pct", "distinct_non_null"]), "Column_Audit")
export(pd.DataFrame(metadata, columns=["dataset", "key", "json_value"]), "Metadata")

# Audit keys before joining tables. No rows are removed.
checks = []
for name, keys in {
    "competitor_manufacturers": ["maker_id"],
    "competitor_variants": ["variant_id"],
    "competitor_prices": ["price_id"],
    "competitor_snapshots": ["snapshot_id"],
    "competitor_registrations": ["snapshot_id", "maker_id"],
    "geographic_regions": ["id"],
    "geographic_monthly": ["id", "month"],
}.items():
    df = tables[name]
    checks.append([name, "missing key " + str(keys), df[keys].isna().any(axis=1).sum()])
    checks.append([name, "repeated key " + str(keys), df.duplicated(keys).sum()])

for child, parent, key in [
    ("competitor_prices", "competitor_variants", "variant_id"),
    ("competitor_registrations", "competitor_manufacturers", "maker_id"),
    ("competitor_registrations", "competitor_snapshots", "snapshot_id"),
    ("geographic_monthly", "geographic_regions", "id"),
]:
    unmatched = ~tables[child][key].isin(tables[parent][key])
    checks.append([child, "unmatched " + key + " in " + parent, unmatched.sum()])
checks = pd.DataFrame(checks, columns=["table", "check", "flagged_rows"])
export(checks, "Key_Checks")
print("Extracted tables:", len(tables))
print("Monthly geographic records:", len(tables["geographic_monthly"]))
print("Key checks with issues:", (checks.flagged_rows > 0).sum(), "of", len(checks))
print("Saved to", output)

# First business comparison. Use the FY26 period once and exclude national totals.
periods = tables["geographic_periods"]
states = periods.loc[(periods.period == "FY26") & (periods.id != "IN")]
states = states.merge(tables["geographic_regions"], on="id", validate="one_to_one")
print("\nTop five states and UTs by FY26 electric two-wheeler registrations")
print(states.nlargest(5, "e2w")[["name", "e2w", "penetration_pct"]].round(2).to_string(index=False))
