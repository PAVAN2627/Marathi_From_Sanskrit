"""MOD-06: Derivation Auditor combining MOD-01, MOD-02, and verified corpus provenance."""
from typing import List, Optional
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
    PathwayStage,
    PhonologicalAnalysis,
    PhonologicalFeatureChange,
    ReconstructionCandidate,
    ReconstructionResult,
    SemanticAnalysis,
    SemanticCategoryScore,
    TransformationStep,
)


def reconstruct_word(raw_word: str) -> Optional[ReconstructionResult]:
    """Run MOD-01 -> MOD-02 -> MOD-06 pipeline for any Sanskrit Devanagari word."""
    cleaned = raw_word.strip()
    if not cleaned:
        return None

    normalized = normalize_devanagari(cleaned)
    source_ipa = devanagari_to_ipa(normalized)
    if not source_ipa:
        return None

    stages, firings = run_fst_pipeline(source_ipa)
    attested = COGNATE_BY_SANSKRIT.get(cleaned) or COGNATE_BY_SANSKRIT.get(normalized)

    # Determine output form & provenance (FR-09 / FR-11)
    fst_modern_ipa = stages["Modern Marathi"]
    fst_modern_dev = ipa_to_devanagari(fst_modern_ipa)

    if attested:
        final_form = attested.modernMarathi
        target_ipa = devanagari_to_ipa(attested.modernMarathi)
        provenance = "Attested"
        confidence = 0.96
    else:
        final_form = fst_modern_dev
        target_ipa = fst_modern_ipa
        provenance = "Rule-Derived" if firings else "Model-Predicted"
        confidence = 0.89 if firings else 0.74

    lev_dist, ped_score = compute_phonetic_edit_distance(source_ipa, target_ipa)
    prior_matrix = build_rule_prior_matrix(source_ipa, target_ipa)

    # Build historical pathway stages
    rule_by_target_stage = {f.stage_to: f for f in firings}
    pathway: List[PathwayStage] = []
    stage_order = ["Sanskrit", "Prakrit", "Apabhramsha", "Old Marathi", "Modern Marathi"]
    for st in stage_order:
        if attested:
            form_map = {
                "Sanskrit": attested.sanskrit,
                "Prakrit": attested.prakrit,
                "Apabhramsha": attested.apabhramsha,
                "Old Marathi": attested.oldMarathi,
                "Modern Marathi": attested.modernMarathi,
            }
            stage_form = form_map[st]
            stage_ipa = f"/{''.join(devanagari_to_ipa(stage_form))}/"
            stage_prov = "Attested"
        else:
            stage_form = ipa_to_devanagari(stages[st])
            stage_ipa = f"/{''.join(stages[st])}/"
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

    # Build step-by-step derivation trace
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
                status="Attested" if attested else "Rule-Derived",
                detail=f"{f.stage_from} /{f.before_ipa}/ ({f.before_dev}) → {f.stage_to} /{f.after_ipa}/ ({f.after_dev}). {f.description}",
            )
        )
    trace.append(
        TransformationStep(
            step=len(trace) + 1,
            title="MOD-06: Derivation Audit & Devanagari Synthesis",
            status=provenance,  # type: ignore[arg-type]
            detail=f"Output '{final_form}' (/{''.join(target_ipa)}/) tagged as {provenance}.",
        )
    )

    feature_changes = [
        PhonologicalFeatureChange(
            feature=f"{f.rule_id} ({f.category})",
            change=f"/{f.before_ipa}/ → /{f.after_ipa}/",
        )
        for f in firings
    ] or [PhonologicalFeatureChange(feature="Phonotactic Preservation", change="No cluster reduction triggered")]

    # Semantic info
    matched_sem = next((s for s in SEMANTIC_ANALYSES if cleaned in s.sourceWord), None)
    if matched_sem:
        semantic = matched_sem
    else:
        semantic = SemanticAnalysis(
            sourceWord=cleaned,
            sourceMeaning=attested.meaning if attested else "Sanskrit lexical root",
            targetWord=final_form,
            targetMeaning=attested.meaning if attested else "Derived Marathi reflex",
            similarity=0.92 if attested else 0.84,
            categories=[
                SemanticCategoryScore(label="Semantic Preservation", value=0.88 if attested else 0.80),
                SemanticCategoryScore(label="Narrowing", value=0.12 if attested else 0.20),
            ],
        )

    evidence: List[EvidenceRecord] = []
    if attested:
        evidence.append(
            EvidenceRecord(
                id=1,
                type="Primary Philological Corpus",
                source=attested.source,
                relevance="High",
                detail=f"Attested cognate pair: {attested.sanskrit} → {attested.prakrit} → {attested.modernMarathi} ('{attested.meaning}'). Stratum: {attested.stratum}.",
            )
        )
    evidence.append(
        EvidenceRecord(
            id=len(evidence) + 1,
            type="MOD-02 FST Sound Law Log",
            source="IEEE Paper Section III.C (R1–R5)",
            relevance="High" if firings else "Medium",
            detail=f"Fired rules: {', '.join(f.rule_id for f in firings) if firings else 'None (Tatsama/Direct preservation)'}.",
        )
    )

    candidates = [
        ReconstructionCandidate(
            form=final_form,
            compatibilityScore=confidence,
            ipa=f"/{''.join(target_ipa)}/",
            notes=f"{provenance} reflex via {', '.join(f.rule_id for f in firings) or 'direct preservation'}",
        )
    ]
    if attested and fst_modern_dev != attested.modernMarathi:
        candidates.append(
            ReconstructionCandidate(
                form=fst_modern_dev,
                compatibilityScore=0.78,
                ipa=f"/{''.join(fst_modern_ipa)}/",
                notes="Pure FST hypothesis (before neural/lexical disambiguation)",
            )
        )

    return ReconstructionResult(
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
