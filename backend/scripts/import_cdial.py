"""
Import real Sanskrit -> Prakrit -> Marathi cognate pairs from Turner's CDIAL
(moli-mandala/data/data/cdial/cdial.csv).

Usage:
  python -m backend.scripts.import_cdial --download --max-rows 12500
"""
import argparse
import csv
import io
import re
import unicodedata
import urllib.request
from pathlib import Path
from typing import Dict, List, Set, Tuple

from backend.app.mod01_phonetics import devanagari_to_ipa

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_CSV = DATA_DIR / "cognates.csv"
CDIAL_URL = "https://raw.githubusercontent.com/moli-mandala/data/main/data/cdial/cdial.csv"

IAST_VOWELS: List[Tuple[str, str, str]] = [
    ("ai", "ऐ", "ै"),
    ("au", "औ", "ौ"),
    ("ā", "आ", "ा"),
    ("ī", "ई", "ी"),
    ("ū", "ऊ", "ू"),
    ("r̥", "ऋ", "ृ"),
    ("ṛ", "ऋ", "ृ"),
    ("e", "ए", "े"),
    ("o", "ओ", "ो"),
    ("a", "अ", ""),
    ("i", "इ", "ि"),
    ("u", "उ", "ु"),
]

IAST_CONSONANTS: List[Tuple[str, str]] = [
    ("kh", "ख"), ("gh", "घ"), ("ch", "छ"), ("jh", "झ"),
    ("ṭh", "ठ"), ("ḍh", "ढ"), ("th", "थ"), ("dh", "ध"),
    ("ph", "फ"), ("bh", "भ"),
    ("k", "क"), ("g", "ग"), ("ṅ", "ङ"),
    ("c", "च"), ("j", "ज"), ("ñ", "ञ"),
    ("ṭ", "ट"), ("ḍ", "ड"), ("ṇ", "ण"),
    ("t", "त"), ("d", "द"), ("n", "न"),
    ("p", "प"), ("b", "ब"), ("m", "म"),
    ("y", "य"), ("r", "र"), ("l", "ल"), ("ḷ", "ळ"), ("v", "व"),
    ("ś", "श"), ("ṣ", "ष"), ("s", "स"), ("h", "ह"),
]

ACCENT_MAP = str.maketrans("áéíóúÁÉÍÓÚēōăĭŭčšž", "aeiouAEIOUeoaiucsz")


def clean_iast(text: str) -> str:
    s = unicodedata.normalize("NFC", text.strip())
    s = s.translate(ACCENT_MAP).lower()
    s = (
        s.replace("ṁ", "ṃ")
        .replace("ã", "āṃ")
        .replace("ĩ", "īṃ")
        .replace("ũ", "ūṃ")
        .replace("ẽ", "eṃ")
        .replace("õ", "oṃ")
        .replace("c̣", "c")
        .replace("j̣", "j")
        .replace("z", "j")
        .replace("w", "v")
        .replace("'", "")
        .replace("’", "")
    )
    # Take first variant if comma/slash separated, strip trailing stem hyphen
    s = re.split(r"[,;/]", s)[0].strip().rstrip("-")
    s = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰*?()\[\]\s]", "", s).strip()
    return s


def iast_to_devanagari(iast: str, strip_final_halant: bool = False) -> str:
    """Convert clean lowercase IAST word into Devanagari."""
    s = clean_iast(iast)
    if not s or not re.fullmatch(r"[a-zāīūṛr̥ṅñṭḍṇśṣḷṃḥ]+", s):
        return ""
    out: List[str] = []
    i = 0
    n = len(s)
    prev_was_cons = False

    while i < n:
        if s[i] == "ṃ":
            out.append("ं")
            prev_was_cons = False
            i += 1
            continue
        if s[i] == "ḥ":
            out.append("ः")
            prev_was_cons = False
            i += 1
            continue

        matched_c = False
        for rom, dev_c in IAST_CONSONANTS:
            if s.startswith(rom, i):
                if prev_was_cons:
                    out.append("्")
                out.append(dev_c)
                prev_was_cons = True
                i += len(rom)
                matched_c = True
                break
        if matched_c:
            continue

        matched_v = False
        for rom, indep_v, matra_v in IAST_VOWELS:
            if s.startswith(rom, i):
                if prev_was_cons:
                    out.append(matra_v)
                else:
                    out.append(indep_v)
                prev_was_cons = False
                i += len(rom)
                matched_v = True
                break
        if matched_v:
            continue

        return ""

    if prev_was_cons and not strip_final_halant:
        out.append("्")
    return "".join(out)


def import_cdial(local_csv: Path | None, download: bool, max_rows: int) -> None:
    if download:
        print(f"Downloading {CDIAL_URL} ...")
        req = urllib.request.Request(CDIAL_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw_text = resp.read().decode("utf-8")
        reader = csv.reader(io.StringIO(raw_text))
    elif local_csv and local_csv.exists():
        reader = csv.reader(local_csv.open("r", encoding="utf-8"))
    else:
        raise FileNotFoundError("Pass --download or --local-csv path to cdial.csv")

    entries: Dict[str, Dict[str, object]] = {}
    for row in reader:
        if len(row) < 4:
            continue
        lang, eid, form, gloss = row[0].strip(), row[1].strip(), row[2].strip(), row[3].strip()
        note = row[8] if len(row) > 8 else ""
        bucket = entries.setdefault(eid, {"mar_list": []})
        if lang == "Indo-Aryan" and "@variant" not in note and "skt" not in bucket:
            bucket["skt"] = form
            bucket["gloss"] = gloss
        elif lang == "Pk" and "pkt" not in bucket:
            bucket["pkt"] = form
        elif lang == "Ap" and "ap" not in bucket:
            bucket["ap"] = form
        elif lang == "M":
            bucket["mar_list"].append((form, gloss))  # type: ignore[union-attr]

    # Keep only the 15 curated starter rows (COG-001..COG-015) and re-import clean CDIAL rows
    existing: List[Dict[str, str]] = []
    seen_pairs: Set[Tuple[str, str]] = set()
    if OUTPUT_CSV.exists():
        with OUTPUT_CSV.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["id"].startswith("COG-0") and len(row["id"]) == 7:
                    existing.append(row)
                    seen_pairs.add((row["sanskrit"], row["modernMarathi"]))

    added = 0
    next_idx = len(existing) + 1
    for eid, b in entries.items():
        if len(existing) >= max_rows:
            break
        if "skt" not in b or not b["mar_list"]:
            continue
        skt_dev = iast_to_devanagari(str(b["skt"]), strip_final_halant=False)
        if not skt_dev or len(skt_dev) < 2:
            continue

        pkt_dev = iast_to_devanagari(str(b["pkt"]), strip_final_halant=False) if "pkt" in b else ""
        ap_dev = iast_to_devanagari(str(b["ap"]), strip_final_halant=False) if "ap" in b else ""

        for mar_form, mar_gloss in b["mar_list"]:  # type: ignore[attr-defined]
            if len(existing) >= max_rows:
                break
            mar_dev = iast_to_devanagari(mar_form, strip_final_halant=True)
            if not mar_dev or len(mar_dev) < 2:
                continue
            if (skt_dev, mar_dev) in seen_pairs:
                continue
            seen_pairs.add((skt_dev, mar_dev))

            ipa = "/" + "".join(devanagari_to_ipa(mar_dev, strip_final_schwa=True)) + "/"
            raw_gloss = mar_gloss or str(b.get("gloss", ""))
            gloss = re.sub(r"<[^>]+>", "", raw_gloss).replace("\n", " ").strip() or "CDIAL cognate"

            existing.append(
                {
                    "id": f"COG-{next_idx:05d}",
                    "sanskrit": skt_dev,
                    "prakrit": pkt_dev or skt_dev,
                    "apabhramsha": ap_dev or pkt_dev or skt_dev,
                    "oldMarathi": mar_dev,
                    "modernMarathi": mar_dev,
                    "ipa": ipa,
                    "meaning": gloss[:120],
                    "stratum": "Tatsama (adapted)" if skt_dev == mar_dev else "Tadbhava (regular change)",
                    "source": f"CDIAL #{eid}",
                    "validation": "Attested",
                }
            )
            next_idx += 1
            added += 1

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id", "sanskrit", "prakrit", "apabhramsha", "oldMarathi",
        "modernMarathi", "ipa", "meaning", "stratum", "source", "validation",
    ]
    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(existing)

    print(f"Imported {added} real CDIAL Sanskrit-Marathi pairs! Total in {OUTPUT_CSV}: {len(existing)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Import CDIAL cognates into backend/data/cognates.csv")
    parser.add_argument("--download", action="store_true", help="Download cdial.csv from moli-mandala/data")
    parser.add_argument("--local-csv", type=Path, default=None, help="Path to local cdial.csv")
    parser.add_argument("--max-rows", type=int, default=12500, help="Maximum total rows in cognates.csv")
    args = parser.parse_args()
    import_cdial(args.local_csv, args.download, args.max_rows)


if __name__ == "__main__":
    main()
