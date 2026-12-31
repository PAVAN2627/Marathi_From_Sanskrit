"""MOD-02: Finite-State Historical Sound Law Engine (R1-R5) & Transition Prior Matrix M_rule."""
from dataclasses import dataclass
from typing import Dict, List, Tuple
from .mod01_phonetics import is_consonant, is_vowel, ipa_to_devanagari

SHORT_TO_LONG: Dict[str, str] = {"a": "aː", "i": "iː", "u": "uː"}

CLUSTER_ASSIMILATIONS: Dict[Tuple[str, str], Tuple[str, str]] = {
    ("s", "t̪"): ("t̪", "t̪ʰ"),
    ("ʂ", "ʈ"): ("ʈ", "ʈʰ"),
    ("ʂ", "ʈʰ"): ("ʈ", "ʈʰ"),
    ("k", "t̪"): ("t̪", "t̪"),
    ("p", "t̪"): ("t̪", "t̪"),
    ("t̪", "r"): ("t̪", "t̪"),
    ("m", "r"): ("m", "b"),
    ("r", "p"): ("p", "p"),
    ("r", "m"): ("m", "m"),
    ("r", "k"): ("k", "k"),
    ("r", "t̪"): ("t̪", "t̪"),
    ("r", "ʋ"): ("ʋ", "ʋ"),
    ("r", "d̪"): ("d̪", "d̪"),
    ("r", "j"): ("dʒ", "dʒ"),
    ("r", "s"): ("s", "s"),
    ("r", "ʂ"): ("s", "s"),
    ("r", "ɡ"): ("ɡ", "ɡ"),
    ("r", "ɳ"): ("ɳ", "ɳ"),
    ("ɡ", "n"): ("ɡ", "ɡ"),
    ("d̪", "j"): ("dʒ", "dʒ"),
    ("t̪", "j"): ("tʃ", "tʃ"),
    ("t̪ʰ", "j"): ("tʃ", "tʃʰ"),
    ("d̪ʱ", "j"): ("dʒ", "dʒʱ"),
    ("n", "j"): ("ɳ", "ɳ"),
    ("k", "ʂ"): ("k", "kʰ"),
    ("ɡ", "d̪ʱ"): ("d̪", "d̪ʱ"),
    ("n", "t̪"): ("n", "t̪"),
}

GEMINATE_SIMPLIFICATIONS: Dict[Tuple[str, str], str] = {
    ("t̪", "t̪ʰ"): "t̪",
    ("ʈ", "ʈʰ"): "ʈʰ",
    ("t̪", "t̪"): "t̪",
    ("p", "p"): "p",
    ("m", "m"): "m",
    ("k", "k"): "k",
    ("ɡ", "ɡ"): "ɡ",
    ("k", "kʰ"): "kʰ",
    ("dʒ", "dʒ"): "dʒ",
    ("tʃ", "tʃ"): "tʃ",
    ("tʃ", "tʃʰ"): "tʃʰ",
    ("dʒ", "dʒʱ"): "dʒʱ",
    ("ɳ", "ɳ"): "ɳ",
    ("d̪", "d̪ʱ"): "d̪ʱ",
    ("ʋ", "ʋ"): "ʋ",
    ("d̪", "d̪"): "d̪",
    ("s", "s"): "s",
}

INTERVOCALIC_ELIDED_STOPS = {"k", "ɡ", "t̪", "d̪", "p", "b", "j"}


@dataclass
class RuleFiring:
    rule_id: str
    category: str
    stage_from: str
    stage_to: str
    before_ipa: str
    after_ipa: str
    before_dev: str
    after_dev: str
    description: str


def apply_r2_cluster_assimilation(ipa: List[str]) -> Tuple[List[str], bool]:
    """R2: Heterogeneous consonant clusters assimilate into geminates."""
    out: List[str] = []
    fired = False
    i = 0
    while i < len(ipa):
        if i + 1 < len(ipa) and (ipa[i], ipa[i + 1]) in CLUSTER_ASSIMILATIONS:
            c1, c2 = CLUSTER_ASSIMILATIONS[(ipa[i], ipa[i + 1])]
            out.extend([c1, c2])
            fired = True
            i += 2
        else:
            out.append(ipa[i])
            i += 1
    return out, fired


def apply_r1_intervocalic_elision(ipa: List[str]) -> Tuple[List[str], bool]:
    """R1: Non-initial single stops/glides between vowels weaken and elide."""
    if len(ipa) < 3:
        return list(ipa), False
    out: List[str] = [ipa[0]]
    fired = False
    i = 1
    while i < len(ipa):
        if (
            i + 1 < len(ipa)
            and is_vowel(ipa[i - 1])
            and ipa[i] in INTERVOCALIC_ELIDED_STOPS
            and is_vowel(ipa[i + 1])
        ):
            fired = True
            i += 1
            continue
        out.append(ipa[i])
        i += 1
    return out, fired


def apply_r4_retroflexion(ipa: List[str]) -> Tuple[List[str], bool]:
    """R4: Non-initial dental nasal /n/ -> /ɳ/ and lateral /l/ -> /ɭ/."""
    out: List[str] = []
    fired = False
    for idx, p in enumerate(ipa):
        if idx > 0 and p == "n" and (idx + 1 < len(ipa) and is_vowel(ipa[idx + 1])):
            out.append("ɳ")
            fired = True
        elif idx > 0 and p == "l":
            out.append("ɭ")
            fired = True
        else:
            out.append(p)
    return out, fired


def apply_r3_degemination(ipa: List[str]) -> Tuple[List[str], bool]:
    """R3: Short vowel + geminate simplifies to long vowel + single consonant."""
    out: List[str] = []
    fired = False
    i = 0
    while i < len(ipa):
        if (
            i + 2 < len(ipa)
            and ipa[i] in SHORT_TO_LONG
            and (ipa[i + 1], ipa[i + 2]) in GEMINATE_SIMPLIFICATIONS
        ):
            out.append(SHORT_TO_LONG[ipa[i]])
            out.append(GEMINATE_SIMPLIFICATIONS[(ipa[i + 1], ipa[i + 2])])
            fired = True
            i += 3
        elif i + 1 < len(ipa) and (ipa[i], ipa[i + 1]) in GEMINATE_SIMPLIFICATIONS:
            out.append(GEMINATE_SIMPLIFICATIONS[(ipa[i], ipa[i + 1])])
            fired = True
            i += 2
        else:
            out.append(ipa[i])
            i += 1
    return out, fired


def apply_pre_prakrit_normalization(ipa: List[str]) -> Tuple[List[str], bool]:
    """
    Pre-Prakrit normalization:
    - Initial C+r clusters (e.g. bʱr -> bʱ, ɡr -> ɡ, pr -> p) simplify
    - Initial ʃʋ / sʋ (श्व / स्व) -> s
    - Vocalic ऋ (r̩) -> i
    """
    if not ipa:
        return [], False
    out: List[str] = []
    fired = False
    i = 0
    # Word-initial C+r or ʃʋ/sʋ simplification
    if len(ipa) >= 2 and is_consonant(ipa[0]) and ipa[1] == "r":
        out.append(ipa[0])
        fired = True
        i = 2
    elif len(ipa) >= 2 and ipa[0] in {"ʃ", "s"} and ipa[1] == "ʋ":
        out.append("s")
        fired = True
        i = 2

    while i < len(ipa):
        if ipa[i] == "r̩":
            out.append("i")
            fired = True
        else:
            out.append(ipa[i])
        i += 1
    return out, fired


def apply_sibilant_merger(ipa: List[str]) -> Tuple[List[str], bool]:
    """Merge palatal/retroflex sibilants (ʃ, ʂ) into dental /s/ in Maharashtri Prakrit."""
    out: List[str] = []
    fired = False
    for p in ipa:
        if p in {"ʃ", "ʂ"}:
            out.append("s")
            fired = True
        else:
            out.append(p)
    return out, fired


def apply_r5_apocope(ipa: List[str]) -> Tuple[List[str], bool]:
    """R5: Word-final short vowel deletion in Modern Marathi."""
    if len(ipa) >= 2 and ipa[-1] in {"a", "i", "u"} and is_consonant(ipa[-2]):
        return ipa[:-1], True
    return list(ipa), False


def build_rule_prior_matrix(source_ipa: List[str], target_ipa: List[str]) -> List[List[float]]:
    """
    Construct M_rule[m, n]: 0.0 if target[m] is a valid historical reflex of source[n]
    or shares core articulatory manner; -9.21 (ln 1e-4) otherwise.
    """
    matrix: List[List[float]] = []
    for t in target_ipa:
        row: List[float] = []
        for s in source_ipa:
            licensed = (
                t == s
                or (is_vowel(t) and is_vowel(s))
                or (s in {"s", "t̪", "p", "k", "m", "n", "l"} and t in {"t̪", "t̪ʰ", "p", "k", "kʰ", "m", "ɳ", "ɭ"})
                or (is_consonant(t) and is_consonant(s) and t[0] == s[0])
            )
            row.append(0.0 if licensed else -9.21)
        matrix.append(row)
    return matrix


def run_fst_pipeline(source_ipa: List[str]) -> Tuple[Dict[str, List[str]], List[RuleFiring]]:
    """Execute R1-R5 across historical stages and log all rule firings."""
    firings: List[RuleFiring] = []
    current = list(source_ipa)

    # Pre-Prakrit normalization (initial Cr/Cv simplification & vocalic r̩ -> i)
    after_pre, pre_fired = apply_pre_prakrit_normalization(current)
    if pre_fired:
        firings.append(
            RuleFiring(
                rule_id="R2",
                category="Pre-Prakrit Cluster & Vocalic-ṛ Normalization",
                stage_from="Sanskrit",
                stage_to="Prakrit",
                before_ipa="".join(current),
                after_ipa="".join(after_pre),
                before_dev=ipa_to_devanagari(current),
                after_dev=ipa_to_devanagari(after_pre),
                description="Initial Cr/Cv clusters simplify and vocalic /r̩/ shifts in Maharashtri Prakrit.",
            )
        )
        current = after_pre

    # Sanskrit -> Prakrit (R2 cluster assimilation, sibilant merger, R1 intervocalic weakening)
    after_r2, r2_fired = apply_r2_cluster_assimilation(current)
    if r2_fired:
        firings.append(
            RuleFiring(
                rule_id="R2",
                category="Consonant Cluster Assimilation",
                stage_from="Sanskrit",
                stage_to="Prakrit",
                before_ipa="".join(current),
                after_ipa="".join(after_r2),
                before_dev=ipa_to_devanagari(current),
                after_dev=ipa_to_devanagari(after_r2),
                description="Heterogeneous consonant clusters assimilate into geminate stops/nasals in Maharashtri Prakrit.",
            )
        )
        current = after_r2

    after_sib, sib_fired = apply_sibilant_merger(current)
    if sib_fired:
        current = after_sib

    after_r1, r1_fired = apply_r1_intervocalic_elision(current)
    if r1_fired:
        firings.append(
            RuleFiring(
                rule_id="R1",
                category="Intervocalic Stop Weakening & Elision",
                stage_from="Sanskrit",
                stage_to="Prakrit",
                before_ipa="".join(current),
                after_ipa="".join(after_r1),
                before_dev=ipa_to_devanagari(current),
                after_dev=ipa_to_devanagari(after_r1),
                description="Non-initial single stops or glides between vowels weaken and elide in Middle Indo-Aryan.",
            )
        )
        current = after_r1

    prakrit_ipa = list(current)

    # Prakrit -> Apabhramsha (R4 conditioned retroflexion)
    after_r4, r4_fired = apply_r4_retroflexion(current)
    if r4_fired:
        firings.append(
            RuleFiring(
                rule_id="R4",
                category="Conditioned Retroflexion",
                stage_from="Prakrit",
                stage_to="Apabhramsha",
                before_ipa="".join(current),
                after_ipa="".join(after_r4),
                before_dev=ipa_to_devanagari(current),
                after_dev=ipa_to_devanagari(after_r4),
                description="Non-initial dental /n/ and /l/ shift to retroflex /ɳ/ and /ɭ/.",
            )
        )
        current = after_r4

    apabhramsha_ipa = list(current)

    # Apabhramsha -> Old Marathi (R3 degemination + compensatory lengthening)
    after_r3, r3_fired = apply_r3_degemination(current)
    if r3_fired:
        firings.append(
            RuleFiring(
                rule_id="R3",
                category="Degemination & Compensatory Lengthening",
                stage_from="Apabhramsha",
                stage_to="Old Marathi",
                before_ipa="".join(current),
                after_ipa="".join(after_r3),
                before_dev=ipa_to_devanagari(current),
                after_dev=ipa_to_devanagari(after_r3),
                description="Geminate consonants simplify while lengthening the preceding short vowel to preserve syllable weight.",
            )
        )
        current = after_r3

    old_marathi_ipa = list(current)

    # Old Marathi -> Modern Marathi (R5 terminal apocope & schwa deletion)
    after_r5, r5_fired = apply_r5_apocope(current)
    if r5_fired:
        firings.append(
            RuleFiring(
                rule_id="R5",
                category="Terminal Apocope & Schwa Deletion",
                stage_from="Old Marathi",
                stage_to="Modern Marathi",
                before_ipa="".join(current),
                after_ipa="".join(after_r5),
                before_dev=ipa_to_devanagari(current),
                after_dev=ipa_to_devanagari(after_r5),
                description="Word-final short vowels and unaccented schwas are deleted in Modern Marathi pronunciation.",
            )
        )
        current = after_r5

    modern_marathi_ipa = list(current)

    stages = {
        "Sanskrit": source_ipa,
        "Prakrit": prakrit_ipa,
        "Apabhramsha": apabhramsha_ipa,
        "Old Marathi": old_marathi_ipa,
        "Modern Marathi": modern_marathi_ipa,
    }
    return stages, firings
