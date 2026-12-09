"""MOD-01: Normalizer, IPA Tokenizer, and 24-Dimensional Articulatory Feature Extractor."""
import unicodedata
from typing import Dict, List, Tuple

VIRAMA = "\u094d"
ANUSVARA = "\u0902"
VISARGA = "\u0903"

INDEPENDENT_VOWELS: Dict[str, str] = {
    "अ": "a",
    "आ": "aː",
    "इ": "i",
    "ई": "iː",
    "उ": "u",
    "ऊ": "uː",
    "ऋ": "r̩",
    "ए": "eː",
    "ऐ": "aɪ",
    "ओ": "oː",
    "औ": "aʊ",
}

VOWEL_SIGNS: Dict[str, str] = {
    "ा": "aː",
    "ि": "i",
    "ी": "iː",
    "ु": "u",
    "ू": "uː",
    "ृ": "r̩",
    "े": "eː",
    "ै": "aɪ",
    "ो": "oː",
    "ौ": "aʊ",
}

CONSONANTS: Dict[str, str] = {
    "क": "k",
    "ख": "kʰ",
    "ग": "ɡ",
    "घ": "ɡʱ",
    "ङ": "ŋ",
    "च": "tʃ",
    "छ": "tʃʰ",
    "ज": "dʒ",
    "झ": "dʒʱ",
    "ञ": "ɲ",
    "ट": "ʈ",
    "ठ": "ʈʰ",
    "ड": "ɖ",
    "ढ": "ɖʱ",
    "ण": "ɳ",
    "त": "t̪",
    "थ": "t̪ʰ",
    "द": "d̪",
    "ध": "d̪ʱ",
    "न": "n",
    "प": "p",
    "फ": "pʰ",
    "ब": "b",
    "भ": "bʱ",
    "म": "m",
    "य": "j",
    "र": "r",
    "ल": "l",
    "ळ": "ɭ",
    "व": "ʋ",
    "श": "ʃ",
    "ष": "ʂ",
    "स": "s",
    "ह": "ɦ",
}

IPA_TO_DEV_CONSONANT: Dict[str, str] = {v: k for k, v in CONSONANTS.items()}
IPA_TO_DEV_INDEP_VOWEL: Dict[str, str] = {v: k for k, v in INDEPENDENT_VOWELS.items()}
IPA_TO_DEV_MATRA: Dict[str, str] = {v: k for k, v in VOWEL_SIGNS.items()}

# Homorganic nasal resolution for Anusvara before stops
NASAL_BY_PLACE: Dict[str, str] = {
    "क": "ङ्", "ख": "ङ्", "ग": "ङ्", "घ": "ङ्",
    "च": "ञ्", "छ": "ञ्", "ज": "ञ्", "झ": "ञ्",
    "ट": "ण्", "ठ": "ण्", "ड": "ण्", "ढ": "ण्",
    "त": "न्", "थ": "न्", "द": "न्", "ध": "न्",
    "प": "म्", "फ": "म्", "ब": "म्", "भ": "म्",
}

# 24-dimensional PanPhon-compatible articulatory feature labels
PANPHON_FEATURES = [
    "syl", "son", "cons", "cont", "delrel", "lat", "nas", "voi",
    "cgr", "vgr", "ant", "cor", "distr", "lab", "hi", "lo",
    "back", "round", "velaric", "tense", "long", "hitone", "hireg", "retroflex",
]

# Compact articulatory feature profiles (+1, -1, 0) for core Indo-Aryan IPA segments
# Subset of key distinguishing features used to compute articulatory distance (PED)
ARTICULATORY_MAP: Dict[str, Dict[str, int]] = {
    "a":   {"syl": 1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "lo": 1, "back": 1, "long": -1},
    "aː":  {"syl": 1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "lo": 1, "back": 1, "long": 1},
    "i":   {"syl": 1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "hi": 1, "back": -1, "long": -1},
    "iː":  {"syl": 1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "hi": 1, "back": -1, "long": 1},
    "u":   {"syl": 1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "hi": 1, "back": 1, "round": 1, "long": -1},
    "uː":  {"syl": 1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "hi": 1, "back": 1, "round": 1, "long": 1},
    "eː":  {"syl": 1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "back": -1, "tense": 1, "long": 1},
    "oː":  {"syl": 1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "back": 1, "round": 1, "tense": 1, "long": 1},
    "k":   {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": -1, "hi": 1, "back": 1},
    "kʰ":  {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": -1, "cgr": 1, "hi": 1, "back": 1},
    "ɡ":   {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": 1, "hi": 1, "back": 1},
    "ɡʱ":  {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": 1, "cgr": 1, "hi": 1, "back": 1},
    "tʃ":  {"syl": -1, "son": -1, "cons": 1, "cont": -1, "delrel": 1, "voi": -1, "cor": 1, "hi": 1},
    "dʒ":  {"syl": -1, "son": -1, "cons": 1, "cont": -1, "delrel": 1, "voi": 1, "cor": 1, "hi": 1},
    "ʈ":   {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": -1, "cor": 1, "ant": -1, "retroflex": 1},
    "ɖ":   {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": 1, "cor": 1, "ant": -1, "retroflex": 1},
    "ɳ":   {"syl": -1, "son": 1, "cons": 1, "cont": -1, "nas": 1, "voi": 1, "cor": 1, "ant": -1, "retroflex": 1},
    "t̪":   {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": -1, "cor": 1, "ant": 1},
    "t̪ʰ":  {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": -1, "cgr": 1, "cor": 1, "ant": 1},
    "d̪":   {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": 1, "cor": 1, "ant": 1},
    "d̪ʱ":  {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": 1, "cgr": 1, "cor": 1, "ant": 1},
    "n":   {"syl": -1, "son": 1, "cons": 1, "cont": -1, "nas": 1, "voi": 1, "cor": 1, "ant": 1},
    "p":   {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": -1, "lab": 1, "ant": 1},
    "pʰ":  {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": -1, "cgr": 1, "lab": 1, "ant": 1},
    "b":   {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": 1, "lab": 1, "ant": 1},
    "bʱ":  {"syl": -1, "son": -1, "cons": 1, "cont": -1, "voi": 1, "cgr": 1, "lab": 1, "ant": 1},
    "m":   {"syl": -1, "son": 1, "cons": 1, "cont": -1, "nas": 1, "voi": 1, "lab": 1, "ant": 1},
    "j":   {"syl": -1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "hi": 1},
    "r":   {"syl": -1, "son": 1, "cons": 1, "cont": 1, "voi": 1, "cor": 1, "ant": 1},
    "l":   {"syl": -1, "son": 1, "cons": 1, "cont": 1, "lat": 1, "voi": 1, "cor": 1, "ant": 1},
    "ɭ":   {"syl": -1, "son": 1, "cons": 1, "cont": 1, "lat": 1, "voi": 1, "cor": 1, "ant": -1, "retroflex": 1},
    "ʋ":   {"syl": -1, "son": 1, "cons": -1, "cont": 1, "voi": 1, "lab": 1},
    "ʃ":   {"syl": -1, "son": -1, "cons": 1, "cont": 1, "voi": -1, "cor": 1, "hi": 1},
    "ʂ":   {"syl": -1, "son": -1, "cons": 1, "cont": 1, "voi": -1, "cor": 1, "ant": -1, "retroflex": 1},
    "s":   {"syl": -1, "son": -1, "cons": 1, "cont": 1, "voi": -1, "cor": 1, "ant": 1},
    "ɦ":   {"syl": -1, "son": -1, "cons": -1, "cont": 1, "voi": 1, "cgr": 1},
}


def normalize_devanagari(text: str) -> str:
    """Apply Unicode NFC normalization, strip ZWJ/ZWNJ, isolate bare root, and resolve anusvara."""
    cleaned = unicodedata.normalize("NFC", text.strip())
    cleaned = cleaned.replace("\u200d", "").replace("\u200c", "")
    # Strip common Sanskrit nominal inflectional endings (-म्, -ः) per Paper Section V.C
    if cleaned.endswith("म्") and len(cleaned) > 2:
        cleaned = cleaned[:-2]
    elif cleaned.endswith(VISARGA) and len(cleaned) > 1:
        cleaned = cleaned[:-1]
    chars = list(cleaned)
    resolved: List[str] = []
    for idx, ch in enumerate(chars):
        if ch == ANUSVARA and idx + 1 < len(chars) and chars[idx + 1] in NASAL_BY_PLACE:
            resolved.append(NASAL_BY_PLACE[chars[idx + 1]])
        elif ch == ANUSVARA:
            resolved.append("म्")
        else:
            resolved.append(ch)
    return "".join(resolved)


def devanagari_to_ipa(word: str, strip_final_schwa: bool = False) -> List[str]:
    """Convert normalized Devanagari word into a sequence of IPA phonemes."""
    norm = normalize_devanagari(word)
    phonemes: List[str] = []
    i = 0
    n = len(norm)
    while i < n:
        ch = norm[i]
        if ch in INDEPENDENT_VOWELS:
            phonemes.append(INDEPENDENT_VOWELS[ch])
            i += 1
        elif ch in CONSONANTS:
            phonemes.append(CONSONANTS[ch])
            if i + 1 < n and norm[i + 1] == VIRAMA:
                i += 2
            elif i + 1 < n and norm[i + 1] in VOWEL_SIGNS:
                phonemes.append(VOWEL_SIGNS[norm[i + 1]])
                i += 2
            else:
                phonemes.append("a")
                i += 1
        elif ch == VISARGA:
            phonemes.append("ɦ")
            i += 1
        else:
            i += 1
    if strip_final_schwa and len(phonemes) >= 2 and phonemes[-1] == "a" and is_consonant(phonemes[-2]):
        phonemes.pop()
    return phonemes


def ipa_to_devanagari(phonemes: List[str]) -> str:
    """Convert an IPA phoneme list back to Devanagari orthography."""
    if not phonemes:
        return ""
    out: List[str] = []
    i = 0
    n = len(phonemes)
    while i < n:
        p = phonemes[i]
        if p in IPA_TO_DEV_CONSONANT:
            dev_c = IPA_TO_DEV_CONSONANT[p]
            if i + 1 < n and phonemes[i + 1] in IPA_TO_DEV_MATRA:
                out.append(dev_c + IPA_TO_DEV_MATRA[phonemes[i + 1]])
                i += 2
            elif i + 1 < n and phonemes[i + 1] == "a":
                out.append(dev_c)
                i += 2
            else:
                # Word-final consonant without trailing schwa in Modern Marathi
                if i == n - 1:
                    out.append(dev_c)
                else:
                    out.append(dev_c + VIRAMA)
                i += 1
        elif p in IPA_TO_DEV_INDEP_VOWEL:
            out.append(IPA_TO_DEV_INDEP_VOWEL[p])
            i += 1
        else:
            i += 1
    return "".join(out)


def get_feature_vector(phoneme: str) -> List[int]:
    """Return a 24-dimensional PanPhon-compatible feature vector for an IPA phoneme."""
    profile = ARTICULATORY_MAP.get(phoneme, {})
    return [profile.get(feat, 0) for feat in PANPHON_FEATURES]


def compute_phonetic_edit_distance(seq_a: List[str], seq_b: List[str]) -> Tuple[int, float]:
    """Compute Levenshtein phoneme edit distance and normalized articulatory PED."""
    m, n = len(seq_a), len(seq_b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if seq_a[i - 1] == seq_b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    lev = dp[m][n]

    # Articulatory distance averaged across aligned positions
    max_len = max(m, n, 1)
    feat_diff_sum = 0.0
    for idx in range(max_len):
        va = get_feature_vector(seq_a[idx]) if idx < m else [0] * 24
        vb = get_feature_vector(seq_b[idx]) if idx < n else [0] * 24
        diff = sum(abs(a - b) for a, b in zip(va, vb)) / 24.0
        feat_diff_sum += diff
    ped = round(feat_diff_sum / max_len, 2)
    return lev, ped


def is_vowel(phoneme: str) -> bool:
    return phoneme in {"a", "aː", "i", "iː", "u", "uː", "eː", "oː", "aɪ", "aʊ", "r̩"}


def is_consonant(phoneme: str) -> bool:
    return phoneme in IPA_TO_DEV_CONSONANT
