"""Pydantic v2 schemas matching the Next.js frontend and IEEE paper specification."""
from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel


HistoricalStage = Literal[
    "Sanskrit",
    "Prakrit",
    "Apabhramsha",
    "Old Marathi",
    "Modern Marathi",
]

ProvenanceStatus = Literal["Attested", "Rule-Derived", "Model-Predicted"]


class LexicalEntry(BaseModel):
    id: str
    sanskrit: str
    prakrit: str
    apabhramsha: str
    oldMarathi: str
    modernMarathi: str
    ipa: str
    meaning: str
    stratum: str
    source: str
    validation: ProvenanceStatus


class TransformationRule(BaseModel):
    id: str
    category: str
    sourceStage: HistoricalStage
    targetStage: HistoricalStage
    example: str
    status: ProvenanceStatus
    confidence: float
    description: str
    input: str
    output: str
    evidence: str


class ReconstructionCandidate(BaseModel):
    form: str
    compatibilityScore: float
    ipa: str
    notes: str


class TransformationStep(BaseModel):
    step: int
    title: str
    status: ProvenanceStatus
    detail: str


class PhonologicalFeatureChange(BaseModel):
    feature: str
    change: str


class PhonologicalAnalysis(BaseModel):
    inputPhonemes: List[str]
    outputPhonemes: List[str]
    editDistance: int
    phoneticEditDistance: float
    featureChanges: List[PhonologicalFeatureChange]


class SemanticCategoryScore(BaseModel):
    label: str
    value: float


class SemanticAnalysis(BaseModel):
    sourceWord: str
    sourceMeaning: str
    targetWord: str
    targetMeaning: str
    similarity: float
    categories: List[SemanticCategoryScore]


class EvidenceRecord(BaseModel):
    id: int
    type: str
    source: str
    relevance: str
    detail: str


class PathwayStage(BaseModel):
    stage: HistoricalStage
    form: str
    ipa: str
    provenance: ProvenanceStatus
    ruleId: Optional[str] = None
    ruleCategory: Optional[str] = None
    ruleDescription: Optional[str] = None


class ReconstructionRequest(BaseModel):
    word: str
    mode: Literal["forward", "reverse"] = "forward"


class ReconstructionResult(BaseModel):
    input: str
    normalizedInput: str
    predictedForm: str
    provenance: ProvenanceStatus
    confidence: float
    candidates: List[ReconstructionCandidate]
    pathway: List[PathwayStage]
    trace: List[TransformationStep]
    phonology: PhonologicalAnalysis
    semantic: SemanticAnalysis
    evidence: List[EvidenceRecord]
    rulePriorMatrix: List[List[float]]


class ModelEvaluation(BaseModel):
    name: str
    cer: float
    ped: float
    phonemeBleu: float
    chrfPlusPlus: float
    explainability: str
    trainingType: str


class AnalyticsMetric(BaseModel):
    label: str
    value: float
    unit: str
    description: str


class AnalyticsPayload(BaseModel):
    metrics: List[AnalyticsMetric]
    stagePerformance: List[Dict[str, Any]]
    errorDistribution: List[Dict[str, Any]]
    ruleContribution: List[Dict[str, Any]]
    trainingConvergence: List[Dict[str, Any]]


class SemanticDashboardPayload(BaseModel):
    analyses: List[SemanticAnalysis]
    driftDistribution: List[Dict[str, Any]]
    shiftCategories: List[Dict[str, Any]]


class HistoricalStageInfo(BaseModel):
    stage: str
    period: str
    exampleWords: List[str]
    phonological: str
    morphological: str
    source: str


class ParagraphRequest(BaseModel):
    text: str
    useLlm: bool = True


class ParagraphWordResult(BaseModel):
    sanskrit: str
    normalized: str
    prakrit: str
    apabhramsha: str
    oldMarathi: str
    modernMarathi: str
    rulesFired: List[str]
    provenance: ProvenanceStatus


class ParagraphResult(BaseModel):
    inputText: str
    prakritParagraph: str
    apabhramshaParagraph: str
    oldMarathiParagraph: str
    literalMarathiParagraph: str
    fluentMarathiParagraph: str
    llmUsed: bool
    llmModel: Optional[str] = None
    words: List[ParagraphWordResult]
