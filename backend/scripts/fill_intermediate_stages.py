"""
Fill missing intermediate stages (prakrit, apabhramsha, oldMarathi) in
backend/data/cognates.csv using the MOD-02 FST Sound-Law Engine (R1-R5).

IMPORTANT (Honesty & Research Integrity):
- Existing ATTESTED values from CDIAL / Wiktionary / Bloch are NEVER overwritten.
- Only blank intermediate cells are populated, and EVERY filled cell is explicitly
  tagged 'Rule-Derived' in prakritSource / apabhramshaSource / oldMarathiSource
  (and marked with '(R)' in stageStatus, e.g., OIA+MIA+AP(R)+OM(R)+NIA).

Usage:
  python -m backend.scripts.fill_intermediate_stages
"""
import csv
from pathlib import Path
from typing import Dict, List

from backend.app.mod01_phonetics import devanagari_to_ipa, ipa_to_devanagari
from backend.app.mod02_rule_engine import run_fst_pipeline

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
COGNATES_CSV = DATA_DIR / "cognates.csv"

FIELDNAMES = [
    "id", "sanskrit", "prakrit", "apabhramsha", "oldMarathi",
    "modernMarathi", "ipa", "meaning", "stratum", "source",
    "validation", "rootId", "stageStatus",
    "prakritSource", "apabhramshaSource", "oldMarathiSource",
]


def fill_stages() -> None:
    if not COGNATES_CSV.exists():
        raise FileNotFoundError(f"Missing {COGNATES_CSV}")

    with COGNATES_CSV.open("r", encoding="utf-8") as f:
        rows: List[Dict[str, str]] = list(csv.DictReader(f))

    attested_counts = {"prakrit": 0, "apabhramsha": 0, "oldMarathi": 0}
    filled_counts = {"prakrit": 0, "apabhramsha": 0, "oldMarathi": 0}

    for row in rows:
        out = {col: row.get(col, "") for col in FIELDNAMES}

        # Run FST only if at least one middle stage is missing
        needs_pkt = not out["prakrit"].strip()
        needs_ap = not out["apabhramsha"].strip()
        needs_om = not out["oldMarathi"].strip()

        fst_pkt = fst_ap = fst_om = ""
        if needs_pkt or needs_ap or needs_om:
            # If this is a Tatsama borrowing (borrowed intact), middle stages preserve Sanskrit
            if out["stratum"] == "Tatsama (adapted)" and out["sanskrit"] == out["modernMarathi"]:
                fst_pkt = out["sanskrit"]
                fst_ap = out["sanskrit"]
                fst_om = out["sanskrit"]
            else:
                src_ipa = devanagari_to_ipa(out["sanskrit"])
                if src_ipa:
                    stages, _ = run_fst_pipeline(src_ipa)
                    fst_pkt = ipa_to_devanagari(stages["Prakrit"]) or out["sanskrit"]
                    fst_ap = ipa_to_devanagari(stages["Apabhramsha"]) or fst_pkt
                    fst_om = ipa_to_devanagari(stages["Old Marathi"]) or out["modernMarathi"]
                else:
                    fst_pkt = out["sanskrit"]
                    fst_ap = out["sanskrit"]
                    fst_om = out["modernMarathi"]

        # Prakrit
        if not needs_pkt:
            out["prakritSource"] = out["prakritSource"] or "Attested"
            attested_counts["prakrit"] += 1
        else:
            out["prakrit"] = fst_pkt
            out["prakritSource"] = "Rule-Derived"
            filled_counts["prakrit"] += 1

        # Apabhramsha
        if not needs_ap:
            out["apabhramshaSource"] = out["apabhramshaSource"] or "Attested"
            attested_counts["apabhramsha"] += 1
        else:
            out["apabhramsha"] = fst_ap
            out["apabhramshaSource"] = "Rule-Derived"
            filled_counts["apabhramsha"] += 1

        # Old Marathi
        if not needs_om:
            out["oldMarathiSource"] = out["oldMarathiSource"] or "Attested"
            attested_counts["oldMarathi"] += 1
        else:
            out["oldMarathi"] = fst_om
            out["oldMarathiSource"] = "Rule-Derived"
            filled_counts["oldMarathi"] += 1

        # Honest stageStatus: plain code = Attested, '(R)' suffix = Rule-Derived
        s_pkt = "MIA" if out["prakritSource"] == "Attested" else "MIA(R)"
        s_ap = "AP" if out["apabhramshaSource"] == "Attested" else "AP(R)"
        s_om = "OM" if out["oldMarathiSource"] == "Attested" else "OM(R)"
        out["stageStatus"] = f"OIA+{s_pkt}+{s_ap}+{s_om}+NIA"

        row.clear()
        row.update(out)

    with COGNATES_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"Filled intermediate stages across {len(rows)} rows (Attested NEVER overwritten!):\n"
        f"  Prakrit:     {attested_counts['prakrit']} Attested + {filled_counts['prakrit']} Rule-Derived = {len(rows)}\n"
        f"  Apabhramsha: {attested_counts['apabhramsha']} Attested + {filled_counts['apabhramsha']} Rule-Derived = {len(rows)}\n"
        f"  Old Marathi: {attested_counts['oldMarathi']} Attested + {filled_counts['oldMarathi']} Rule-Derived = {len(rows)}"
    )


if __name__ == "__main__":
    fill_stages()

