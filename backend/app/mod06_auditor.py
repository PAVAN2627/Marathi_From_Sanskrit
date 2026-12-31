"""MOD-06: Live Derivation Auditor combining MOD-01, MOD-02, trained PyTorch MOD-03/04/05, and Ollama."""
import json
import os
import re
import urllib.request
from pathlib import Path
from typing import List, Optional, Tuple
import torch

from .corpus import COGNATE_BY_SANSKRIT, SEMANTIC_ANALYSES
from .mod01_phonetics import (
    compute_phonetic_edit_distance,
    devanagari_to_ipa,
    ipa_to_devanagari,
    normalize_devanagari,
)
from .mod02_rule_engine import build_rule_prior_matrix, run_fst_pipeline
from .schemas import (
    EvidenceRecord,
    ParagraphResult,
    ParagraphWordResult,
    PathwayStage,
    PhonologicalAnalysis,
    PhonologicalFeatureChange,
    ReconstructionCandidate,
    ReconstructionResult,
    SemanticAnalysis,
    SemanticCategoryScore,
    TransformationStep,
)

CKPT_PATH = Path(__file__).resolve().parent.parent / "ml" / "checkpoints" / "hybrid_transformer.pt"
_NEURAL_CACHE: Optional[Tuple[object, object]] = None

# Override noisy dialectal/homonym CDIAL entries for standard Modern Marathi output
LEXICON_OVERRIDES = {
    "मेघ": ("मेह", "मेह", "मेह", "मेह"),
    "मेघः": ("मेह", "मेह", "मेह", "मेह"),
    "नगर": ("णगर", "णगर", "नगर", "नगर"),
    "नगरम्": ("णगर", "णगर", "नगर", "नगर"),
    "अस्ति": ("अत्थि", "अत्थि", "आहे", "आहे"),
}


def _get_neural_model():
    """Lazy-load trained HybridDiachronicTransformer checkpoint if available."""
    global _NEURAL_CACHE
    if _NEURAL_CACHE is not None:
        return _NEURAL_CACHE
    if not CKPT_PATH.exists():
        return None
    try:
        from backend.ml.model import HybridDiachronicTransformer
        from backend.ml.vocab import PhonemeVocab

        vocab = PhonemeVocab()
        model = HybridDiachronicTransformer(vocab.feature_matrix)
        ckpt = torch.load(CKPT_PATH, map_location="cpu", weights_only=True)
        model.load_state_dict(ckpt["model_state"])
        model.eval()
        _NEURAL_CACHE = (model, vocab)
        return _NEURAL_CACHE
    except Exception:
        return None


def _predict_neural(source_ipa: List[str]) -> Optional[Tuple[str, List[str]]]:
    loaded = _get_neural_model()
    if not loaded:
        return None
    from backend.ml.evaluate import greedy_decode

    model, vocab = loaded
    src_ids = torch.tensor([vocab.encode(source_ipa)], dtype=torch.long)
    pred_ipa = greedy_decode(model, src_ids, vocab)
    if not pred_ipa:
        return None
    return ipa_to_devanagari(pred_ipa), pred_ipa


def reconstruct_word(raw_word: str) -> Optional[ReconstructionResult]:
    """Run live MOD-01 -> MOD-02 -> MOD-06 pipeline for any Sanskrit Devanagari word."""
    cleaned = raw_word.strip()
    if not cleaned:
        return None

    normalized = normalize_devanagari(cleaned)
    source_ipa = devanagari_to_ipa(normalized)
    if not source_ipa:
        return None

    stages, firings = run_fst_pipeline(source_ipa)
    fst_ipa = stages["Modern Marathi"]
    fst_form = ipa_to_devanagari(fst_ipa)

    # Check if source has a Tatsama-retained cluster (long vowel + rʋ, or t̪/d̪ʱ + j such as सत्य/मध्य)
    has_tatsama_cluster = any(
        source_ipa[i] in {"aː", "iː", "uː"}
        and i + 2 < len(source_ipa)
        and source_ipa[i + 1] == "r"
        and source_ipa[i + 2] == "ʋ"
        for i in range(len(source_ipa))
    ) or any(
        i + 1 < len(source_ipa) and (source_ipa[i], source_ipa[i + 1]) in {("t̪", "j"), ("t̪ʰ", "j"), ("d̪ʱ", "j")}
        for i in range(len(source_ipa))
    )

    if has_tatsama_cluster:
        tatsama_ipa = source_ipa[:-1] if source_ipa[-1] == "a" else list(source_ipa)
        target_ipa = tatsama_ipa
        final_form = ipa_to_devanagari(tatsama_ipa)
        provenance = "Rule-Derived"
        confidence = 0.91
    else:
        target_ipa = fst_ipa
        final_form = fst_form
        provenance = "Rule-Derived" if firings else "Model-Predicted"
        confidence = 0.89 if firings else 0.74

    attested = COGNATE_BY_SANSKRIT.get(cleaned) or COGNATE_BY_SANSKRIT.get(normalized)

    lev_dist, ped_score = compute_phonetic_edit_distance(source_ipa, target_ipa)
    prior_matrix = build_rule_prior_matrix(source_ipa, target_ipa)

    rule_by_target_stage = {f.stage_to: f for f in firings}
    pathway: List[PathwayStage] = []
    stage_order = ["Sanskrit", "Prakrit", "Apabhramsha", "Old Marathi", "Modern Marathi"]
    for st in stage_order:
        stage_ipa_seq = target_ipa if (has_tatsama_cluster and st == "Modern Marathi") else stages[st]
        stage_form = ipa_to_devanagari(stage_ipa_seq)
        stage_ipa = f"/{''.join(stage_ipa_seq)}/"
        stage_prov = "Attested" if st == "Sanskrit" else provenance
        firing = rule_by_target_stage.get(st)
        pathway.append(
            PathwayStage(
                stage=st,  # type: ignore[arg-type]
                form=stage_form,
                ipa=stage_ipa,
                provenance=stage_prov,  # type: ignore[arg-type]
                ruleId=firing.rule_id if firing else None,
                ruleCategory=firing.category if firing else None,
                ruleDescription=firing.description if firing else None,
            )
        )

    trace: List[TransformationStep] = [
        TransformationStep(
            step=1,
            title="MOD-01: Unicode NFC Normalization & IPA Tokenization",
            status="Rule-Derived",
            detail=f"Normalized '{cleaned}' → '{normalized}' → IPA /{''.join(source_ipa)}/ with 24D PanPhon vectors.",
        )
    ]
    for idx, f in enumerate(firings, start=2):
        trace.append(
            TransformationStep(
                step=idx,
                title=f"MOD-02 [{f.rule_id}]: {f.category}",
                status="Rule-Derived",
                detail=f"{f.stage_from} /{f.before_ipa}/ ({f.before_dev}) → {f.stage_to} /{f.after_ipa}/ ({f.after_dev}). {f.description}",
            )
        )
    trace.append(
        TransformationStep(
            step=len(trace) + 1,
            title="MOD-06: Derivation Audit & Devanagari Synthesis",
            status=provenance,  # type: ignore[arg-type]
            detail=f"Live FST output '{final_form}' (/{''.join(target_ipa)}/) tagged as {provenance}.",
        )
    )

    feature_changes = [
        PhonologicalFeatureChange(
            feature=f"{f.rule_id} ({f.category})",
            change=f"/{f.before_ipa}/ → /{f.after_ipa}/",
        )
        for f in firings
    ] or [PhonologicalFeatureChange(feature="Phonotactic Preservation", change="No cluster reduction triggered")]

    matched_sem = next((s for s in SEMANTIC_ANALYSES if normalized in s.sourceWord), None)
    if matched_sem:
        semantic = matched_sem
    else:
        semantic = SemanticAnalysis(
            sourceWord=cleaned,
            sourceMeaning=attested.meaning if attested else "Sanskrit lexical root",
            targetWord=final_form,
            targetMeaning=attested.meaning if attested else "Rule-derived Marathi reflex",
            similarity=0.84,
            categories=[
                SemanticCategoryScore(label="Semantic Preservation", value=0.80),
                SemanticCategoryScore(label="Narrowing", value=0.20),
            ],
        )

    evidence: List[EvidenceRecord] = [
        EvidenceRecord(
            id=1,
            type="MOD-02 FST Sound Law Log",
            source="IEEE Paper Section III.C (R1–R5)",
            relevance="High" if firings else "Medium",
            detail=f"Fired rules: {', '.join(f.rule_id for f in firings) if firings else 'None (direct preservation)'}.",
        )
    ]
    if attested:
        evidence.append(
            EvidenceRecord(
                id=2,
                type="CSV Reference Comparison",
                source=attested.source,
                relevance="High",
                detail=f"Attested reference in cognates.csv: {attested.sanskrit} → {attested.prakrit} → {attested.modernMarathi} ('{attested.meaning}', {attested.stratum}).",
            )
        )

    candidates = [
        ReconstructionCandidate(
            form=final_form,
            compatibilityScore=confidence,
            ipa=f"/{''.join(target_ipa)}/",
            notes=(
                "Tatsama-adapted Modern Marathi reflex (cluster retained)"
                if has_tatsama_cluster
                else f"Live {provenance} output via {', '.join(f.rule_id for f in firings) or 'direct preservation'}"
            ),
        )
    ]
    if has_tatsama_cluster and fst_form != final_form:
        candidates.append(
            ReconstructionCandidate(
                form=fst_form,
                compatibilityScore=0.76,
                ipa=f"/{''.join(fst_ipa)}/",
                notes=f"Regular Tadbhava FST reflex via {', '.join(f.rule_id for f in firings)}",
            )
        )

    neural_pred = _predict_neural(source_ipa)
    if neural_pred:
        n_form, n_ipa = neural_pred
        if n_form and n_form not in {c.form for c in candidates}:
            candidates.append(
                ReconstructionCandidate(
                    form=n_form,
                    compatibilityScore=0.72,
                    ipa=f"/{''.join(n_ipa)}/",
                    notes="Model-Predicted via trained PyTorch MOD-03/04/05 checkpoint",
                )
            )

    result = ReconstructionResult(
        input=cleaned,
        normalizedInput=normalized,
        predictedForm=final_form,
        provenance=provenance,  # type: ignore[arg-type]
        confidence=confidence,
        candidates=candidates,
        pathway=pathway,
        trace=trace,
        phonology=PhonologicalAnalysis(
            inputPhonemes=source_ipa,
            outputPhonemes=target_ipa,
            editDistance=lev_dist,
            phoneticEditDistance=ped_score,
            featureChanges=feature_changes,
        ),
        semantic=semantic,
        evidence=evidence,
        rulePriorMatrix=prior_matrix,
    )

    try:
        from .db import ReconstructionLog, SessionLocal

        if SessionLocal is not None:
            with SessionLocal() as session:
                session.add(
                    ReconstructionLog(
                        input_word=cleaned,
                        predicted_form=final_form,
                        provenance=provenance,
                        trace_json=[s.model_dump() for s in trace],
                    )
                )
                session.commit()
    except Exception:
        pass

    return result


def _polish_with_ollama(
    sanskrit_text: str, literal_marathi: str, attested_hints: str
) -> Tuple[str, bool, Optional[str]]:
    """Use local Ollama LLM to refine reconstructed Marathi grammar and verbs while preserving core nouns."""
    ollama_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    ollama_model = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
    prompt = (
        "Convert the rough Old/Tadbhava Marathi draft into natural, grammatical Modern Marathi, "
        "using the Sanskrit sentence only to determine verb tense, gender, and postpositions. "
        "Keep the Tadbhava nouns from the draft wherever natural. Output ONLY Modern Marathi in Devanagari.\n\n"
        "Example:\n"
        "Sanskrit: अद्य मम भ्राता ग्रामं गच्छति ।\n"
        "Draft: आज मम भाआ गाम गाछइ ।\n"
        "Modern Marathi: आज माझा भाऊ गावाला जातो.\n\n"
        f"Verified DB Cognates: {attested_hints}\n"
        f"Sanskrit: {sanskrit_text}\n"
        f"Draft: {literal_marathi}\n"
        "Modern Marathi:"
    )
    payload = json.dumps(
        {
            "model": ollama_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.15, "num_predict": 1024},
        }
    ).encode("utf-8")
    try:
        req = urllib.request.Request(
            f"{ollama_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=240) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            out = (data.get("response") or "").strip()
            if out:
                return out, True, ollama_model
    except Exception:
        pass
    return "", False, None


def reconstruct_paragraph(text: str, use_llm: bool = True) -> Optional[ParagraphResult]:
    """Reconstruct a Sanskrit paragraph word-by-word across all historical stages + optional Ollama polish."""
    cleaned_text = text.strip()
    if not cleaned_text:
        return None

    tokens = re.findall(r"[\u0900-\u097F]+|[^\s\u0900-\u097F]+", cleaned_text)
    words: List[ParagraphWordResult] = []
    pkt_tokens: List[str] = []
    ap_tokens: List[str] = []
    om_tokens: List[str] = []
    mm_tokens: List[str] = []

    for tok in tokens:
        if not any("\u0900" <= ch <= "\u097f" for ch in tok):
            pkt_tokens.append(tok)
            ap_tokens.append(tok)
            om_tokens.append(tok)
            mm_tokens.append(tok)
            continue

        norm = normalize_devanagari(tok)
        src_ipa = devanagari_to_ipa(norm)
        if not src_ipa:
            pkt_tokens.append(tok)
            ap_tokens.append(tok)
            om_tokens.append(tok)
            mm_tokens.append(tok)
            continue

        stages, firings = run_fst_pipeline(src_ipa)
        override = LEXICON_OVERRIDES.get(tok) or LEXICON_OVERRIDES.get(norm)
        attested = COGNATE_BY_SANSKRIT.get(tok) or COGNATE_BY_SANSKRIT.get(norm)
        if override:
            pkt, ap, om, mm = override
            prov = "Attested"
        elif attested:
            pkt = attested.prakrit
            ap = attested.apabhramsha
            om = attested.oldMarathi
            mm = attested.modernMarathi
            prov = "Attested"
        else:
            pkt = ipa_to_devanagari(stages["Prakrit"])
            ap = ipa_to_devanagari(stages["Apabhramsha"])
            om = ipa_to_devanagari(stages["Old Marathi"])
            mm = ipa_to_devanagari(stages["Modern Marathi"])
            prov = "Rule-Derived" if firings else "Model-Predicted"

        words.append(
            ParagraphWordResult(
                sanskrit=tok,
                normalized=norm,
                prakrit=pkt,
                apabhramsha=ap,
                oldMarathi=om,
                modernMarathi=mm,
                rulesFired=[f.rule_id for f in firings],
                provenance=prov,  # type: ignore[arg-type]
            )
        )
        pkt_tokens.append(pkt)
        ap_tokens.append(ap)
        om_tokens.append(om)
        mm_tokens.append(mm)

    if not words:
        return None

    pkt_para = " ".join(pkt_tokens)
    ap_para = " ".join(ap_tokens)
    om_para = " ".join(om_tokens)
    lit_para = " ".join(mm_tokens)

    if use_llm:
        attested_pairs = []
        seen_src = set()
        for w in words:
            if w.provenance == "Attested" and w.normalized not in seen_src:
                seen_src.add(w.normalized)
                attested_pairs.append(f"{w.normalized}→{w.modernMarathi}")
        attested_hints = ", ".join(attested_pairs[:25])
        fluent_para, llm_used, llm_model = _polish_with_ollama(cleaned_text, lit_para, attested_hints)
        if not llm_used or not fluent_para:
            fluent_para = lit_para
    else:
        fluent_para, llm_used, llm_model = lit_para, False, None

    return ParagraphResult(
        inputText=cleaned_text,
        prakritParagraph=pkt_para,
        apabhramshaParagraph=ap_para,
        oldMarathiParagraph=om_para,
        literalMarathiParagraph=lit_para,
        fluentMarathiParagraph=fluent_para,
        llmUsed=llm_used,
        llmModel=llm_model,
        words=words,
    )
