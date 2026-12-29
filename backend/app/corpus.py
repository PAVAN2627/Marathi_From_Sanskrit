"""CSV/Neon-backed linguistic corpus, formal sound laws (R1-R5), and live computed analytics."""
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from .schemas import (
    AnalyticsMetric,
    AnalyticsPayload,
    HistoricalStageInfo,
    LexicalEntry,
    ModelEvaluation,
    SemanticAnalysis,
    SemanticCategoryScore,
    SemanticDashboardPayload,
    TransformationRule,
)

DATA_CSV = Path(__file__).resolve().parent.parent / "data" / "cognates.csv"


def _load_stage_provenance() -> Dict[str, Dict[str, str]]:
    """Read per-stage Attested/Rule-Derived provenance columns from cognates.csv."""
    prov: Dict[str, Dict[str, str]] = {}
    if not DATA_CSV.exists():
        return prov
    with DATA_CSV.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            prov[row["id"]] = {
                "prakritSource": row.get("prakritSource") or "Attested",
                "apabhramshaSource": row.get("apabhramshaSource") or "Attested",
                "oldMarathiSource": row.get("oldMarathiSource") or "Attested",
            }
    return prov


def load_cognates() -> List[LexicalEntry]:
    """Load cognate entries from Neon PostgreSQL if configured, else fallback to cognates.csv."""
    from .db import CognateRecord, SessionLocal

    stage_prov = _load_stage_provenance()

    if SessionLocal is not None:
        try:
            with SessionLocal() as session:
                rows = session.query(CognateRecord).order_by(CognateRecord.id).all()
                if rows:
                    return [
                        LexicalEntry(
                            id=r.id,
                            sanskrit=r.sanskrit,
                            prakrit=r.prakrit,
                            apabhramsha=r.apabhramsha,
                            oldMarathi=r.old_marathi,
                            modernMarathi=r.modern_marathi,
                            ipa=r.ipa,
                            meaning=r.meaning,
                            stratum=r.stratum,
                            source=r.source,
                            validation=r.validation,  # type: ignore[arg-type]
                            prakritSource=stage_prov.get(r.id, {}).get("prakritSource"),  # type: ignore[arg-type]
                            apabhramshaSource=stage_prov.get(r.id, {}).get("apabhramshaSource"),  # type: ignore[arg-type]
                            oldMarathiSource=stage_prov.get(r.id, {}).get("oldMarathiSource"),  # type: ignore[arg-type]
                        )
                        for r in rows
                    ]
        except Exception:
            pass

    if not DATA_CSV.exists():
        return []
    entries: List[LexicalEntry] = []
    with DATA_CSV.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            entries.append(
                LexicalEntry(
                    id=row["id"],
                    sanskrit=row["sanskrit"],
                    prakrit=row["prakrit"],
                    apabhramsha=row["apabhramsha"],
                    oldMarathi=row["oldMarathi"],
                    modernMarathi=row["modernMarathi"],
                    ipa=row["ipa"],
                    meaning=row["meaning"],
                    stratum=row["stratum"],
                    source=row["source"],
                    validation=row["validation"],  # type: ignore[arg-type]
                    prakritSource=row.get("prakritSource") or None,  # type: ignore[arg-type]
                    apabhramshaSource=row.get("apabhramshaSource") or None,  # type: ignore[arg-type]
                    oldMarathiSource=row.get("oldMarathiSource") or None,  # type: ignore[arg-type]
                )
            )
    return entries


COGNATE_CORPUS: List[LexicalEntry] = load_cognates()
COGNATE_BY_SANSKRIT: Dict[str, LexicalEntry] = {entry.sanskrit: entry for entry in COGNATE_CORPUS}

# Five formal sound-law categories from IEEE Paper Section III.C
FORMAL_RULES: List[TransformationRule] = [
    TransformationRule(
        id="R1",
        category="Intervocalic Stop Weakening & Elision",
        sourceStage="Sanskrit",
        targetStage="Prakrit",
        example="काक (kāka) → काअ (kāa) | पानीय → पाणिअ",
        status="Attested",
        confidence=0.94,
        description="Non-initial single stops (k, g, t, d, p, b) and intervocalic glides (/j/) weaken and elide between vowels in Maharashtri Prakrit.",
        input="V C_stop V",
        output="V ∅ V",
        evidence="Bloch (1920) La formation de la langue marathe; IEEE Paper Eq. (3)",
    ),
    TransformationRule(
        id="R2",
        category="Consonant Cluster Assimilation",
        sourceStage="Sanskrit",
        targetStage="Prakrit",
        example="हस्त → हत्थ | भक्त → भत्त | सर्प → सप्प",
        status="Attested",
        confidence=0.96,
        description="Heterogeneous Sanskrit consonant clusters assimilate toward the dominant stop or nasal, producing geminates in Middle Indo-Aryan.",
        input="C₁ C₂",
        output="Cᵢ Cᵢ",
        evidence="Turner CDIAL; IEEE Paper Eq. (4)",
    ),
    TransformationRule(
        id="R3",
        category="Degemination & Compensatory Lengthening",
        sourceStage="Apabhramsha",
        targetStage="Old Marathi",
        example="हत्थ → हात | सत्त → सात | सप्प → साप",
        status="Attested",
        confidence=0.95,
        description="Prakrit geminates simplify to single consonants while lengthening the preceding short vowel (/a, i, u/ → /ā, ī, ū/) to preserve moraic weight.",
        input="V_short Cᵢ Cᵢ",
        output="V_long Cᵢ",
        evidence="Masica (1991) The Indo-Aryan Languages; IEEE Paper Eq. (5)",
    ),
    TransformationRule(
        id="R4",
        category="Conditioned Retroflexion",
        sourceStage="Prakrit",
        targetStage="Apabhramsha",
        example="पानीय → पाणी | फल → फळ",
        status="Attested",
        confidence=0.93,
        description="Non-initial dental nasal /n/ shifts to retroflex /ɳ/ and lateral /l/ shifts to retroflex lateral /ɭ/, a hallmark of Southern Indo-Aryan.",
        input="V n V / V l",
        output="V ɳ V / V ɭ",
        evidence="Bloch (1920); IEEE Paper Eqs. (6)–(7)",
    ),
    TransformationRule(
        id="R5",
        category="Terminal Apocope & Schwa Deletion",
        sourceStage="Old Marathi",
        targetStage="Modern Marathi",
        example="हत्थ (hattha) → हात (hāt)",
        status="Attested",
        confidence=0.92,
        description="Word-final short vowels and unaccented non-initial schwas are deleted in the transition to Modern Marathi pronunciation.",
        input="V_final / ə",
        output="∅",
        evidence="Masica (1991); IEEE Paper Eq. (8)",
    ),
]

HISTORICAL_STAGES: List[HistoricalStageInfo] = [
    HistoricalStageInfo(
        stage="Old Indo-Aryan (Sanskrit)",
        period="c. 1500 BCE – 500 BCE",
        exampleWords=["हस्त (hasta)", "भक्त (bhakta)", "पानीय (pānīya)", "सर्प (sarpa)"],
        phonological="Rich consonant clusters (st, kt, rp, kṣ), contrastive vowel length, and preserved intervocalic stops.",
        morphological="Full inflectional case system (8 cases, 3 genders, 3 numbers) and verbal conjugations.",
        source="Turner CDIAL / Masica (1991)",
    ),
    HistoricalStageInfo(
        stage="Middle Indo-Aryan (Maharashtri Prakrit)",
        period="c. 300 BCE – 600 CE",
        exampleWords=["हत्थ (hattha)", "भत्त (bhatta)", "पाणिअ (pāṇia)", "सप्प (sappa)"],
        phonological="Intervocalic stop elision (R1), consonant cluster assimilation into geminates (R2), and retroflexion of /n/ (R4).",
        morphological="Reduction of dual number and simplification of nominal declensions.",
        source="Bloch (1920/1970) / Satavahana Inscriptions",
    ),
    HistoricalStageInfo(
        stage="Late MIA (Apabhraṃśa)",
        period="c. 600 CE – 1000 CE",
        exampleWords=["हत्थ (hattha)", "पाणी (pāṇī)", "फळ (phaḷa)", "घोडा (ghoḍā)"],
        phonological="Hiatus vowel contraction, emergence of retroflex lateral /ɭ/, and weakening of final vowels.",
        morphological="Emergence of postpositions replacing synthetic case endings.",
        source="Bloch (1970) / Masica (1991)",
    ),
    HistoricalStageInfo(
        stage="Old Marathi",
        period="c. 1000 CE – 1400 CE",
        exampleWords=["हात (hāta)", "भात (bhāta)", "साप (sāpa)", "माकड (mākaḍa)"],
        phonological="Degemination with compensatory vowel lengthening (R3) preserving syllable weight.",
        morphological="Early Marathi case markers and auxiliary verb constructions attested in 11th–12th century inscriptions.",
        source="11th–12th Century Marathi Inscriptions / Bloch",
    ),
    HistoricalStageInfo(
        stage="Modern Marathi (New Indo-Aryan)",
        period="c. 1400 CE – Present",
        exampleWords=["हात (hāt)", "भात (bhāt)", "पाणी (pāṇī)", "साप (sāp)"],
        phonological="Final schwa deletion / apocope (R5) in pronunciation while retaining Devanagari orthography.",
        morphological="Analytic postpositional system, 3-gender agreement, and split ergativity.",
        source="Molesworth (1857) / IEEE Paper Section I",
    ),
]

# IEEE Paper Table IV Reference Benchmark (1,250-pair test set)
BENCHMARK_MODELS: List[ModelEvaluation] = [
    ModelEvaluation(
        name="Rule FST Engine",
        cer=18.42,
        ped=1.34,
        phonemeBleu=64.12,
        chrfPlusPlus=71.05,
        explainability="Full",
        trainingType="Deterministic (R1–R5)",
    ),
    ModelEvaluation(
        name="BiLSTM + Attention",
        cer=14.85,
        ped=0.98,
        phonemeBleu=71.30,
        chrfPlusPlus=76.82,
        explainability="Low",
        trainingType="Supervised Neural",
    ),
    ModelEvaluation(
        name="Vanilla Transformer",
        cer=11.20,
        ped=0.76,
        phonemeBleu=77.45,
        chrfPlusPlus=81.60,
        explainability="Low",
        trainingType="Discrete Phonemes",
    ),
    ModelEvaluation(
        name="Unconstrained Reflex Transformer",
        cer=9.84,
        ped=0.62,
        phonemeBleu=80.12,
        chrfPlusPlus=84.15,
        explainability="Low",
        trainingType="Neural Baseline",
    ),
    ModelEvaluation(
        name="Hybrid (No Semantic Loss, β=0)",
        cer=7.15,
        ped=0.48,
        phonemeBleu=84.80,
        chrfPlusPlus=87.65,
        explainability="High",
        trainingType="Ablation",
    ),
    ModelEvaluation(
        name="Hybrid (No Rule Bias, γ=0)",
        cer=8.32,
        ped=0.55,
        phonemeBleu=82.60,
        chrfPlusPlus=85.90,
        explainability="Medium",
        trainingType="Ablation",
    ),
    ModelEvaluation(
        name="Proposed Full Hybrid Framework",
        cer=6.12,
        ped=0.41,
        phonemeBleu=87.25,
        chrfPlusPlus=89.43,
        explainability="High",
        trainingType="Rule + PanPhon + InfoNCE",
    ),
]

SEMANTIC_ANALYSES: List[SemanticAnalysis] = [
    SemanticAnalysis(
        sourceWord="हस्त (hasta)",
        sourceMeaning="hand, forearm",
        targetWord="हात (hāt)",
        targetMeaning="hand, arm",
        similarity=0.96,
        categories=[
            SemanticCategoryScore(label="Semantic Preservation", value=0.96),
            SemanticCategoryScore(label="Narrowing", value=0.04),
            SemanticCategoryScore(label="Broadening", value=0.00),
            SemanticCategoryScore(label="Metaphorical Shift", value=0.00),
        ],
    ),
    SemanticAnalysis(
        sourceWord="भक्त (bhakta)",
        sourceMeaning="allotted portion, food, devotee",
        targetWord="भात (bhāt)",
        targetMeaning="cooked rice",
        similarity=0.72,
        categories=[
            SemanticCategoryScore(label="Semantic Preservation", value=0.45),
            SemanticCategoryScore(label="Narrowing", value=0.55),
            SemanticCategoryScore(label="Broadening", value=0.00),
            SemanticCategoryScore(label="Metaphorical Shift", value=0.00),
        ],
    ),
    SemanticAnalysis(
        sourceWord="क्षेत्र (kṣetra)",
        sourceMeaning="sacred place, territory, field",
        targetWord="शेत (shet)",
        targetMeaning="agricultural farm / field",
        similarity=0.81,
        categories=[
            SemanticCategoryScore(label="Semantic Preservation", value=0.62),
            SemanticCategoryScore(label="Narrowing", value=0.38),
            SemanticCategoryScore(label="Broadening", value=0.00),
            SemanticCategoryScore(label="Metaphorical Shift", value=0.00),
        ],
    ),
    SemanticAnalysis(
        sourceWord="पानीय (pānīya)",
        sourceMeaning="drinkable, beverage, water",
        targetWord="पाणी (pāṇī)",
        targetMeaning="water",
        similarity=0.94,
        categories=[
            SemanticCategoryScore(label="Semantic Preservation", value=0.88),
            SemanticCategoryScore(label="Narrowing", value=0.12),
            SemanticCategoryScore(label="Broadening", value=0.00),
            SemanticCategoryScore(label="Metaphorical Shift", value=0.00),
        ],
    ),
]

SEMANTIC_PAYLOAD = SemanticDashboardPayload(
    analyses=SEMANTIC_ANALYSES,
    driftDistribution=[
        {"range": "0.90–1.00", "count": 2},
        {"range": "0.80–0.89", "count": 1},
        {"range": "0.70–0.79", "count": 1},
    ],
    shiftCategories=[
        {"name": "Preservation", "value": 2, "color": "hsl(var(--chart-2))"},
        {"name": "Narrowing", "value": 2, "color": "hsl(var(--chart-1))"},
    ],
)


METRICS_JSON = Path(__file__).resolve().parent.parent / "ml" / "checkpoints" / "metrics.json"


def load_training_metrics() -> Optional[Dict[str, Any]]:
    """Load real training metrics & convergence curve written by backend.ml.train."""
    if not METRICS_JSON.exists():
        return None
    try:
        return json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    except Exception:
        return None


def get_benchmark_models() -> List[ModelEvaluation]:
    """Return benchmark table, overlaying real test metrics from metrics.json when available."""
    metrics_data = load_training_metrics()
    if not metrics_data or "test_metrics" not in metrics_data:
        return BENCHMARK_MODELS

    tm = metrics_data["test_metrics"]
    epochs = metrics_data.get("epochs", "?")
    device = metrics_data.get("device", "cpu")
    updated: List[ModelEvaluation] = []
    for m in BENCHMARK_MODELS:
        if m.name == "Proposed Full Hybrid Framework":
            updated.append(
                ModelEvaluation(
                    name=m.name,
                    cer=float(tm.get("cer", m.cer)),
                    ped=float(tm.get("ped", m.ped)),
                    phonemeBleu=float(tm.get("phoneme_bleu", m.phonemeBleu)),
                    chrfPlusPlus=float(tm.get("chrf_plus_plus", m.chrfPlusPlus)),
                    explainability=m.explainability,
                    trainingType=f"Live Trained ({epochs} ep, {device})",
                )
            )
        else:
            updated.append(m)
    return updated


def get_live_analytics() -> AnalyticsPayload:
    """Compute real-time FST evaluation metrics dynamically using cached COGNATE_CORPUS."""
    from .mod01_phonetics import compute_phonetic_edit_distance, devanagari_to_ipa, ipa_to_devanagari
    from .mod02_rule_engine import run_fst_pipeline

    entries = COGNATE_CORPUS
    total = len(entries)
    exact = 0
    total_cer = 0.0
    total_ped = 0.0
    stratum_stats: Dict[str, Dict[str, float]] = {}
    rule_counts: Dict[str, int] = {"R1": 0, "R2": 0, "R3": 0, "R4": 0, "R5": 0}
    mismatch_by_stratum: Dict[str, int] = {}

    for entry in entries:
        src_ipa = devanagari_to_ipa(entry.sanskrit)
        tgt_ipa = devanagari_to_ipa(entry.modernMarathi, strip_final_schwa=True)
        stages, firings = run_fst_pipeline(src_ipa)
        for f in firings:
            if f.rule_id in rule_counts:
                rule_counts[f.rule_id] += 1

        pred_ipa = stages["Modern Marathi"]
        pred_dev = ipa_to_devanagari(pred_ipa)
        lev, ped = compute_phonetic_edit_distance(pred_ipa, tgt_ipa)
        cer = (lev / max(len(tgt_ipa), 1)) * 100.0
        total_cer += cer
        total_ped += ped
        is_exact = pred_dev == entry.modernMarathi
        if is_exact:
            exact += 1
        else:
            mismatch_by_stratum[entry.stratum] = mismatch_by_stratum.get(entry.stratum, 0) + 1

        st = stratum_stats.setdefault(entry.stratum, {"count": 0, "cer_sum": 0.0, "exact": 0})
        st["count"] += 1
        st["cer_sum"] += cer
        if is_exact:
            st["exact"] += 1

    avg_cer = round(total_cer / max(total, 1), 2)
    avg_ped = round(total_ped / max(total, 1), 2)
    exact_pct = round((exact / max(total, 1)) * 100.0, 1)
    total_mismatches = max(sum(mismatch_by_stratum.values()), 1)

    stage_perf = [
        {
            "stratum": stratum,
            "count": int(vals["count"]),
            "cer": round(vals["cer_sum"] / vals["count"], 2),
            "chrf": round((vals["exact"] / vals["count"]) * 100.0, 1),
        }
        for stratum, vals in stratum_stats.items()
    ]

    error_dist = [
        {"type": stratum, "percentage": round((cnt / total_mismatches) * 100, 1)}
        for stratum, cnt in mismatch_by_stratum.items()
    ]

    rule_contrib = [
        {"rule": rule_id, "accuracyGain": count}
        for rule_id, count in rule_counts.items()
    ]

    metrics_data = load_training_metrics()
    convergence = metrics_data.get("training_convergence", []) if metrics_data else []

    return AnalyticsPayload(
        metrics=[
            AnalyticsMetric(label="Dataset Cognates", value=total, unit="", description="Loaded from Neon PostgreSQL / cognates.csv"),
            AnalyticsMetric(label="FST Exact Match", value=exact_pct, unit="%", description=f"{exact}/{total} exact via R1–R5"),
            AnalyticsMetric(label="Live FST CER", value=avg_cer, unit="%", description="Computed on live corpus"),
            AnalyticsMetric(label="Live FST PED", value=avg_ped, unit="", description="24D articulatory edit distance"),
            AnalyticsMetric(label="Sound Laws", value=len(FORMAL_RULES), unit="", description="Executable FST rules (R1–R5)"),
            AnalyticsMetric(label="Strata Count", value=len(stratum_stats), unit="", description="Distinct lexical strata"),
        ],
        stagePerformance=stage_perf,
        errorDistribution=error_dist,
        ruleContribution=rule_contrib,
        trainingConvergence=convergence,
    )
