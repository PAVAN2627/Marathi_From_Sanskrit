"""
Step 3: Validate backend/data/cognates.csv, check zero duplicates & zero root leakage,
generate reproducible root-family-disjoint 80/10/10 splits (train/val/test.csv),
and write backend/data/dataset_stats.json.

Usage:
  python -m backend.scripts.validate_dataset
"""
import argparse
import collections
import csv
import json
import random
import re
import unicodedata
from pathlib import Path
from typing import Dict, List, Set, Tuple

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
COGNATES_CSV = DATA_DIR / "cognates.csv"
SPLITS_DIR = DATA_DIR / "splits"
STATS_JSON = DATA_DIR / "dataset_stats.json"

DEVANAGARI_RE = re.compile(r"^[\u0900-\u097F]+$")
VALID_STRATA = {
    "Tadbhava (regular change)",
    "Tadbhava (complex clusters)",
    "Tatsama (adapted)",
    "Deshya / substrate",
}
VALID_VALIDATION = {"Attested", "Rule-Derived", "Model-Predicted"}


def split_by_root_family(
    rows: List[Dict[str, str]],
    seed: int = 42,
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]], List[Dict[str, str]]]:
    """Leak-free 80/10/10 split grouped by Sanskrit rootId (matches backend/ml/dataset.py)."""
    groups: Dict[str, List[Dict[str, str]]] = {}
    for row in rows:
        key = (row.get("rootId") or "").strip() or (row.get("sanskrit") or "").strip()
        groups.setdefault(key, []).append(row)

    group_keys = sorted(groups.keys())
    rng = random.Random(seed)
    rng.shuffle(group_keys)

    total = len(rows)
    target_train = int(0.8 * total)
    target_val = int(0.1 * total)

    train_rows: List[Dict[str, str]] = []
    val_rows: List[Dict[str, str]] = []
    test_rows: List[Dict[str, str]] = []

    for gk in group_keys:
        bucket = groups[gk]
        if len(train_rows) < target_train:
            train_rows.extend(bucket)
        elif len(val_rows) < target_val:
            val_rows.extend(bucket)
        else:
            test_rows.extend(bucket)

    return train_rows, val_rows, test_rows


def validate_and_split(seed: int = 42) -> None:
    if not COGNATES_CSV.exists():
        raise FileNotFoundError(f"Missing {COGNATES_CSV}")

    with COGNATES_CSV.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    errors: Dict[str, int] = collections.Counter()
    seen_pairs: Set[Tuple[str, str]] = set()
    clean_issues: List[str] = []

    for idx, r in enumerate(rows, start=1):
        skt = r.get("sanskrit", "")
        mar = r.get("modernMarathi", "")
        if not skt or not mar:
            errors["missing_required_word"] += 1
            continue
        if skt != unicodedata.normalize("NFC", skt) or mar != unicodedata.normalize("NFC", mar):
            errors["non_nfc_unicode"] += 1
        if not DEVANAGARI_RE.match(skt) or not DEVANAGARI_RE.match(mar):
            errors["non_devanagari_chars"] += 1
            if len(clean_issues) < 5:
                clean_issues.append(f"{r.get('id')}: skt={skt!r}, mar={mar!r}")
        if not (r.get("ipa") or "").strip("/"):
            errors["missing_ipa"] += 1
        if r.get("stratum") not in VALID_STRATA:
            errors["invalid_stratum"] += 1
        if r.get("validation") not in VALID_VALIDATION:
            errors["invalid_validation"] += 1
        pair = (skt.rstrip("ः्"), mar.rstrip("ः्"))
        if pair in seen_pairs:
            errors["duplicate_pair"] += 1
        seen_pairs.add(pair)

    train_rows, val_rows, test_rows = split_by_root_family(rows, seed=seed)

    # Assert ZERO root-family leakage across splits
    def root_set(subset: List[Dict[str, str]]) -> Set[str]:
        return {(r.get("rootId") or r.get("sanskrit", "")).strip() for r in subset}

    tr_roots, va_roots, te_roots = root_set(train_rows), root_set(val_rows), root_set(test_rows)
    leak_tr_va = len(tr_roots & va_roots)
    leak_tr_te = len(tr_roots & te_roots)
    leak_va_te = len(va_roots & te_roots)

    # Write reproducible split CSVs
    SPLITS_DIR.mkdir(parents=True, exist_ok=True)
    for name, subset in (("train.csv", train_rows), ("val.csv", val_rows), ("test.csv", test_rows)):
        out_path = SPLITS_DIR / name
        with out_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(subset)

    # Build stats JSON
    stats = {
        "total_rows": len(rows),
        "unique_pairs": len(seen_pairs),
        "unique_roots": len(tr_roots | va_roots | te_roots),
        "seed": seed,
        "splits": {
            "train": {"rows": len(train_rows), "roots": len(tr_roots)},
            "val": {"rows": len(val_rows), "roots": len(va_roots)},
            "test": {"rows": len(test_rows), "roots": len(te_roots)},
        },
        "root_leakage": {
            "train_val": leak_tr_va,
            "train_test": leak_tr_te,
            "val_test": leak_va_te,
        },
        "strata": dict(collections.Counter(r["stratum"] for r in rows)),
        "stage_coverage": {
            "sanskrit_attested": sum(1 for r in rows if r.get("sanskrit")),
            "prakrit_attested": sum(1 for r in rows if r.get("prakrit")),
            "apabhramsha_attested": sum(1 for r in rows if r.get("apabhramsha")),
            "old_marathi_attested": sum(1 for r in rows if r.get("oldMarathi")),
            "modern_marathi_attested": sum(1 for r in rows if r.get("modernMarathi")),
        },
        "stage_status_counts": dict(collections.Counter(r.get("stageStatus", "") for r in rows)),
        "validation_counts": dict(collections.Counter(r.get("validation", "") for r in rows)),
        "validation_errors": dict(errors),
        "sample_issues": clean_issues,
    }
    STATS_JSON.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"Validation & split complete!\n"
        f"  Total rows:     {len(rows)} (unique pairs: {len(seen_pairs)}, unique roots: {stats['unique_roots']})\n"
        f"  Splits (seed={seed}): train={len(train_rows)} ({len(tr_roots)} roots) | "
        f"val={len(val_rows)} ({len(va_roots)} roots) | test={len(test_rows)} ({len(te_roots)} roots)\n"
        f"  Root leakage:   train∩val={leak_tr_va}, train∩test={leak_tr_te}, val∩test={leak_va_te}\n"
        f"  Errors found:   {dict(errors) if errors else 'NONE (clean!)'}\n"
        f"  Saved splits:   {SPLITS_DIR}\n"
        f"  Saved stats:    {STATS_JSON}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate cognates.csv and create root-disjoint splits")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    validate_and_split(seed=args.seed)


if __name__ == "__main__":
    main()

