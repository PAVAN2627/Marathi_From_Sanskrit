"""
Step 2: Import structured Sanskrit -> Prakrit -> Apabhramsha -> Old Marathi -> Modern Marathi
etymologies from Kaikki.org (English Wiktionary Marathi JSONL dump) and merge into
backend/data/cognates.csv with ZERO duplicacy and conflict logging.

Strictly uses only the 5 stages: Sanskrit, Prakrit, Apabhramsha, Old Marathi, Modern Marathi.

Usage:
  python -m backend.scripts.import_wiktionary --download
"""
import argparse
import csv
import gzip
import json
import re
import unicodedata
import urllib.request
from pathlib import Path
from typing import Dict, List, Set, Tuple

from backend.app.mod01_phonetics import devanagari_to_ipa
from backend.scripts.import_cdial import classify_stratum

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RAW_DIR = DATA_DIR / "raw"
RAW_WIKT_GZ = RAW_DIR / "kaikki_marathi.jsonl.gz"
COGNATES_CSV = DATA_DIR / "cognates.csv"
CONFLICTS_CSV = DATA_DIR / "conflicts.csv"
KAIKKI_URL = "https://kaikki.org/dictionary/Marathi/kaikki.org-dictionary-Marathi.jsonl.gz"

DEVANAGARI_RE = re.compile(r"^[\u0900-\u097F]+$")

# Exact 1-to-1 Unicode transliteration tables: Modi (Old Marathi) & Brahmi (Prakrit) -> Devanagari
MODI_TO_DEV = {
    "\U00011600": "अ", "\U00011601": "आ", "\U00011602": "इ", "\U00011603": "ई",
    "\U00011604": "उ", "\U00011605": "ऊ", "\U00011606": "ऋ", "\U00011607": "ॠ",
    "\U00011608": "ऌ", "\U00011609": "ॡ", "\U0001160A": "ए", "\U0001160B": "ऐ",
    "\U0001160C": "ओ", "\U0001160D": "औ",
    "\U0001160E": "क", "\U0001160F": "ख", "\U00011610": "ग", "\U00011611": "घ", "\U00011612": "ङ",
    "\U00011613": "च", "\U00011614": "छ", "\U00011615": "ज", "\U00011616": "झ", "\U00011617": "ञ",
    "\U00011618": "ट", "\U00011619": "ठ", "\U0001161A": "ड", "\U0001161B": "ढ", "\U0001161C": "ण",
    "\U0001161D": "त", "\U0001161E": "थ", "\U0001161F": "द", "\U00011620": "ध", "\U00011621": "न",
    "\U00011622": "प", "\U00011623": "फ", "\U00011624": "ब", "\U00011625": "भ", "\U00011626": "म",
    "\U00011627": "य", "\U00011628": "र", "\U00011629": "ल", "\U0001162A": "व",
    "\U0001162B": "श", "\U0001162C": "ष", "\U0001162D": "स", "\U0001162E": "ह", "\U0001162F": "ळ",
    "\U00011630": "ा", "\U00011631": "ि", "\U00011632": "ी", "\U00011633": "ु", "\U00011634": "ू",
    "\U00011635": "ृ", "\U00011636": "ॄ", "\U00011637": "ॢ", "\U00011638": "ॣ",
    "\U00011639": "े", "\U0001163A": "ै", "\U0001163B": "ो", "\U0001163C": "ौ",
    "\U0001163D": "ं", "\U0001163E": "ः", "\U0001163F": "्", "\U00011640": "ॅ",
}

BRAHMI_TO_DEV = {
    "\U00011000": "ँ", "\U00011001": "ं", "\U00011002": "ः",
    "\U00011005": "अ", "\U00011006": "आ", "\U00011007": "इ", "\U00011008": "ई",
    "\U00011009": "उ", "\U0001100A": "ऊ", "\U0001100B": "ऋ", "\U0001100C": "ॠ",
    "\U0001100D": "ऌ", "\U0001100E": "ॡ", "\U0001100F": "ए", "\U00011010": "ऐ",
    "\U00011011": "ओ", "\U00011012": "औ",
    "\U00011013": "क", "\U00011014": "ख", "\U00011015": "ग", "\U00011016": "घ", "\U00011017": "ङ",
    "\U00011018": "च", "\U00011019": "छ", "\U0001101A": "ज", "\U0001101B": "झ", "\U0001101C": "ञ",
    "\U0001101D": "ट", "\U0001101E": "ठ", "\U0001101F": "ड", "\U00011020": "ढ", "\U00011021": "ण",
    "\U00011022": "त", "\U00011023": "थ", "\U00011024": "द", "\U00011025": "ध", "\U00011026": "न",
    "\U00011027": "प", "\U00011028": "फ", "\U00011029": "ब", "\U0001102A": "भ", "\U0001102B": "म",
    "\U0001102C": "य", "\U0001102D": "र", "\U0001102E": "ल", "\U0001102F": "व",
    "\U00011030": "श", "\U00011031": "ष", "\U00011032": "स", "\U00011033": "ह", "\U00011034": "ळ",
    "\U00011038": "ा", "\U00011039": "ा", "\U0001103A": "ि", "\U0001103B": "ी",
    "\U0001103C": "ु", "\U0001103D": "ू", "\U0001103E": "ृ", "\U0001103F": "ॄ",
    "\U00011040": "ॢ", "\U00011041": "ॣ", "\U00011042": "े", "\U00011043": "ै",
    "\U00011044": "ो", "\U00011045": "ौ", "\U00011046": "्",
}

_SCRIPT_TRANS = str.maketrans({**MODI_TO_DEV, **BRAHMI_TO_DEV})


def to_devanagari(text: str) -> str:
    """Convert Modi (Old Marathi) or Brahmi (Prakrit) script to Devanagari; leave Devanagari intact."""
    if not text:
        return ""
    return normalize_dev(text.translate(_SCRIPT_TRANS))
FIELDNAMES = [
    "id", "sanskrit", "prakrit", "apabhramsha", "oldMarathi",
    "modernMarathi", "ipa", "meaning", "stratum", "source",
    "validation", "rootId", "stageStatus",
]


def normalize_dev(text: str) -> str:
    """Strict Devanagari cleanup for canonical deduplication."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", text.strip())
    # Remove zero-width joiners/non-joiners, spaces, hyphens, dandas, Vedic accent marks
    s = re.sub(r"[\u200c\u200d\s\-–—।॥*?()\[\]0-9०-९'\u0951-\u0954]", "", s)
    # Strip trailing halant/visarga variants only if comparing keys
    return s


def canonical_key(skt: str, mar: str) -> Tuple[str, str]:
    s = normalize_dev(skt).rstrip("ः्")
    m = normalize_dev(mar).rstrip("ः्")
    return (s, m)


def is_valid_dev(word: str) -> bool:
    return bool(word) and len(word) >= 2 and bool(DEVANAGARI_RE.match(word))


def compute_stage_status(row: Dict[str, str]) -> str:
    stages = ["OIA"]
    if row.get("prakrit"):
        stages.append("MIA")
    if row.get("apabhramsha"):
        stages.append("AP")
    if row.get("oldMarathi"):
        stages.append("OM")
    stages.append("NIA")
    return "+".join(stages)


def extract_term_from_template(tmpl: dict) -> str:
    args = tmpl.get("args") or {}
    # Wiktionary inh/bor/lbor/der templates put the form in arg '3'
    term = str(args.get("3") or "").strip()
    if not term or term == "-":
        return ""
    return to_devanagari(term)


def parse_wiktionary_entry(entry: dict) -> Dict[str, object] | None:
    """Extract a 5-stage Sanskrit->Marathi etymology record if present."""
    word = normalize_dev(str(entry.get("word") or ""))
    if not is_valid_dev(word):
        return None

    templates = entry.get("etymology_templates") or []
    if not templates:
        return None

    skt = ""
    pkt = ""
    ap = ""
    om = ""
    is_borrowing = False

    for tmpl in templates:
        name = str(tmpl.get("name") or "")
        if name not in ("inh", "inh+", "bor", "bor+", "lbor", "slbor", "obor", "der"):
            continue
        args = tmpl.get("args") or {}
        lang = str(args.get("2") or "")
        term = extract_term_from_template(tmpl)
        if not is_valid_dev(term):
            continue

        if lang == "sa" and not skt:
            skt = term
            if name in ("bor", "bor+", "lbor", "slbor", "obor"):
                is_borrowing = True
        elif lang in ("pra-mah", "pra") and not pkt:
            pkt = term
        elif lang in ("inc-apa", "apa") and not ap:
            ap = term
        elif lang == "omr" and not om:
            om = term

    if not skt:
        return None

    senses = entry.get("senses") or []
    gloss = ""
    for sense in senses:
        glosses = sense.get("glosses") or []
        if glosses:
            gloss = str(glosses[0]).strip()
            break
    gloss = re.sub(r"\s+", " ", gloss)[:120] or "Wiktionary cognate"

    return {
        "sanskrit": skt,
        "prakrit": pkt,
        "apabhramsha": ap,
        "oldMarathi": om,
        "modernMarathi": word,
        "meaning": gloss,
        "is_borrowing": is_borrowing,
    }


def merge_wiktionary(download: bool) -> None:
    if download or not RAW_WIKT_GZ.exists():
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {KAIKKI_URL} -> {RAW_WIKT_GZ} ...")
        req = urllib.request.Request(KAIKKI_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            RAW_WIKT_GZ.write_bytes(resp.read())

    if not COGNATES_CSV.exists():
        raise FileNotFoundError(f"Expected base dataset at {COGNATES_CSV}. Run import_cdial.py first.")

    # Load existing base dataset (Curated Starter + CDIAL has higher priority than Wiktionary)
    rows: List[Dict[str, str]] = []
    by_key: Dict[Tuple[str, str], Dict[str, str]] = {}
    root_by_skt: Dict[str, str] = {}
    max_num = 0

    with COGNATES_CSV.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            # Ensure all schema columns exist
            clean_row = {col: r.get(col, "") for col in FIELDNAMES}
            clean_row["stageStatus"] = compute_stage_status(clean_row)
            key = canonical_key(clean_row["sanskrit"], clean_row["modernMarathi"])
            if key in by_key:
                # Defensive dedup if base CSV ever had duplicates
                continue
            rows.append(clean_row)
            by_key[key] = clean_row
            skt_k = key[0]
            if skt_k and clean_row.get("rootId") and skt_k not in root_by_skt:
                root_by_skt[skt_k] = clean_row["rootId"]
            m = re.search(r"(\d+)$", clean_row["id"])
            if m:
                max_num = max(max_num, int(m.group(1)))

    base_count = len(rows)
    added = 0
    enriched = 0
    conflicts: List[Dict[str, str]] = []
    seen_wikt: Set[Tuple[str, str]] = set()
    next_id = max_num + 1

    with gzip.open(RAW_WIKT_GZ, "rt", encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            rec = parse_wiktionary_entry(entry)
            if not rec:
                continue

            skt = str(rec["sanskrit"])
            mar = str(rec["modernMarathi"])
            pkt = str(rec["prakrit"])
            ap = str(rec["apabhramsha"])
            om = str(rec["oldMarathi"])
            meaning = str(rec["meaning"])
            is_borrowing = bool(rec["is_borrowing"])

            key = canonical_key(skt, mar)
            if key in by_key:
                # MERGE & ENRICH existing row (no duplicate row!)
                target = by_key[key]
                changed = False
                for field, new_val in (("prakrit", pkt), ("apabhramsha", ap), ("oldMarathi", om)):
                    if not new_val:
                        continue
                    cur_val = target.get(field, "").strip()
                    if not cur_val:
                        target[field] = new_val
                        changed = True
                    elif normalize_dev(cur_val) != normalize_dev(new_val):
                        conflicts.append({
                            "id": target["id"],
                            "sanskrit": target["sanskrit"],
                            "modernMarathi": target["modernMarathi"],
                            "field": field,
                            "existing_value": cur_val,
                            "existing_source": target["source"],
                            "wiktionary_value": new_val,
                        })
                if (not target.get("meaning") or target["meaning"] == "CDIAL cognate") and meaning != "Wiktionary cognate":
                    target["meaning"] = meaning
                    changed = True
                if changed:
                    if "Wiktionary" not in target["source"]:
                        target["source"] = f"{target['source']}; Wiktionary"
                    target["stageStatus"] = compute_stage_status(target)
                    enriched += 1
                continue

            # Guard against duplicate pairs within Wiktionary itself
            if key in seen_wikt:
                continue
            seen_wikt.add(key)

            skt_k = key[0]
            root_id = root_by_skt.get(skt_k) or f"WIKT-{skt_k}"
            root_by_skt.setdefault(skt_k, root_id)

            stratum = "Tatsama (adapted)" if is_borrowing else classify_stratum(skt, mar)
            ipa = "/" + "".join(devanagari_to_ipa(mar, strip_final_schwa=True)) + "/"

            new_row = {
                "id": f"COG-{next_id:05d}",
                "sanskrit": skt,
                "prakrit": pkt,
                "apabhramsha": ap,
                "oldMarathi": om,
                "modernMarathi": mar,
                "ipa": ipa,
                "meaning": meaning,
                "stratum": stratum,
                "source": "Wiktionary (Kaikki)",
                "validation": "Attested",
                "rootId": root_id,
                "stageStatus": "",
            }
            new_row["stageStatus"] = compute_stage_status(new_row)
            rows.append(new_row)
            by_key[key] = new_row
            next_id += 1
            added += 1

    # Pass 2: Safe stage-enrichment for entries that link Modern Marathi -> Old Marathi/Prakrit/Apabhramsha
    # without repeating the Sanskrit 'sa' tag on the same Wiktionary page.
    # Guardrail: ONLY auto-fill when modernMarathi maps unambiguously to exactly 1 row in cognates.csv.
    by_mar: Dict[str, List[Dict[str, str]]] = {}
    for r in rows:
        by_mar.setdefault(normalize_dev(r["modernMarathi"]), []).append(r)

    stage_enriched = {"prakrit": 0, "apabhramsha": 0, "oldMarathi": 0}
    ambiguous_skipped = 0
    with gzip.open(RAW_WIKT_GZ, "rt", encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            word = normalize_dev(str(entry.get("word") or ""))
            if not is_valid_dev(word):
                continue
            matches = by_mar.get(word)
            if not matches:
                continue
            templates = entry.get("etymology_templates") or []
            if not templates:
                continue

            pkt = ap = om = ""
            for tmpl in templates:
                name = str(tmpl.get("name") or "")
                if name not in ("inh", "inh+", "bor", "bor+", "lbor", "slbor", "obor", "der"):
                    continue
                args = tmpl.get("args") or {}
                lang = str(args.get("2") or "")
                term = extract_term_from_template(tmpl)
                if not is_valid_dev(term):
                    continue
                if lang in ("pra-mah", "pra") and not pkt:
                    pkt = term
                elif lang in ("inc-apa", "apa") and not ap:
                    ap = term
                elif lang == "omr" and not om:
                    om = term

            if not (pkt or ap or om):
                continue
            if len(matches) != 1:
                ambiguous_skipped += 1
                continue

            target = matches[0]
            changed = False
            for field, new_val in (("prakrit", pkt), ("apabhramsha", ap), ("oldMarathi", om)):
                if not new_val:
                    continue
                cur_val = target.get(field, "").strip()
                if not cur_val:
                    target[field] = new_val
                    stage_enriched[field] += 1
                    changed = True
                elif normalize_dev(cur_val) != normalize_dev(new_val):
                    conflicts.append({
                        "id": target["id"],
                        "sanskrit": target["sanskrit"],
                        "modernMarathi": target["modernMarathi"],
                        "field": field,
                        "existing_value": cur_val,
                        "existing_source": target["source"],
                        "wiktionary_value": new_val,
                    })
            if changed:
                if "Wiktionary" not in target["source"]:
                    target["source"] = f"{target['source']}; Wiktionary"
                target["stageStatus"] = compute_stage_status(target)

    with COGNATES_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    with CONFLICTS_CSV.open("w", encoding="utf-8", newline="") as f:
        c_fields = [
            "id", "sanskrit", "modernMarathi", "field",
            "existing_value", "existing_source", "wiktionary_value",
        ]
        writer = csv.DictWriter(f, fieldnames=c_fields)
        writer.writeheader()
        writer.writerows(conflicts)

    print(
        f"Merge complete!\n"
        f"  Base rows:                  {base_count}\n"
        f"  Pass 1 enriched (exact):    {enriched}\n"
        f"  Pass 1 new unique rows:     {added}\n"
        f"  Pass 2 filled oldMarathi:   +{stage_enriched['oldMarathi']}\n"
        f"  Pass 2 filled prakrit:      +{stage_enriched['prakrit']}\n"
        f"  Pass 2 filled apabhramsha:  +{stage_enriched['apabhramsha']}\n"
        f"  Ambiguous homonyms skipped: {ambiguous_skipped}\n"
        f"  Total unique rows now:      {len(rows)}\n"
        f"  Conflicts logged:          {len(conflicts)} -> {CONFLICTS_CSV}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge Wiktionary/Kaikki Marathi etymologies into cognates.csv")
    parser.add_argument("--download", action="store_true", help="Force re-download of Kaikki Marathi JSONL.gz")
    args = parser.parse_args()
    merge_wiktionary(args.download)


if __name__ == "__main__":
    main()

