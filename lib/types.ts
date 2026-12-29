export type HistoricalStage =
  | 'Sanskrit'
  | 'Prakrit'
  | 'Apabhramsha'
  | 'Old Marathi'
  | 'Modern Marathi';

export type ProvenanceStatus = 'Attested' | 'Rule-Derived' | 'Model-Predicted';

export interface LexicalEntry {
  id: string;
  sanskrit: string;
  prakrit: string;
  apabhramsha: string;
  oldMarathi: string;
  modernMarathi: string;
  ipa: string;
  meaning: string;
  stratum: string;
  source: string;
  validation: ProvenanceStatus;
  prakritSource?: ProvenanceStatus | null;
  apabhramshaSource?: ProvenanceStatus | null;
  oldMarathiSource?: ProvenanceStatus | null;
}

export interface TransformationRule {
  id: string;
  category: string;
  sourceStage: HistoricalStage;
  targetStage: HistoricalStage;
  example: string;
  status: ProvenanceStatus;
  confidence: number;
  description: string;
  input: string;
  output: string;
  evidence: string;
}

export interface ReconstructionCandidate {
  form: string;
  compatibilityScore: number;
  ipa: string;
  notes: string;
}

export interface TransformationStep {
  step: number;
  title: string;
  status: ProvenanceStatus;
  detail: string;
}

export interface PhonologicalFeatureChange {
  feature: string;
  change: string;
}

export interface PhonologicalAnalysis {
  inputPhonemes: string[];
  outputPhonemes: string[];
  editDistance: number;
  phoneticEditDistance: number;
  featureChanges: PhonologicalFeatureChange[];
}

export interface SemanticCategoryScore {
  label: string;
  value: number;
}

export interface SemanticAnalysis {
  sourceWord: string;
  sourceMeaning: string;
  targetWord: string;
  targetMeaning: string;
  similarity: number;
  categories: SemanticCategoryScore[];
}

export interface EvidenceRecord {
  id: number;
  type: string;
  source: string;
  relevance: string;
  detail: string;
}

export interface PathwayStage {
  stage: HistoricalStage;
  form: string;
  ipa: string;
  provenance: ProvenanceStatus;
  ruleId?: string | null;
  ruleCategory?: string | null;
  ruleDescription?: string | null;
}

export interface ReconstructionRequest {
  word: string;
  mode?: 'forward' | 'reverse';
}

export interface ReconstructionResult {
  input: string;
  normalizedInput: string;
  predictedForm: string;
  provenance: ProvenanceStatus;
  confidence: number;
  candidates: ReconstructionCandidate[];
  pathway: PathwayStage[];
  trace: TransformationStep[];
  phonology: PhonologicalAnalysis;
  semantic: SemanticAnalysis;
  evidence: EvidenceRecord[];
  rulePriorMatrix: number[][];
}

export interface ModelEvaluation {
  name: string;
  cer: number;
  ped: number;
  phonemeBleu: number;
  chrfPlusPlus: number;
  explainability: string;
  trainingType: string;
}

export interface AnalyticsMetric {
  label: string;
  value: number;
  unit: string;
  description: string;
}

export interface AnalyticsPayload {
  metrics: AnalyticsMetric[];
  stagePerformance: Array<Record<string, unknown>>;
  errorDistribution: Array<Record<string, unknown>>;
  ruleContribution: Array<Record<string, unknown>>;
  trainingConvergence: Array<Record<string, unknown>>;
}

export interface SemanticDashboardPayload {
  analyses: SemanticAnalysis[];
  driftDistribution: Array<{ range: string; count: number; [key: string]: unknown }>;
  shiftCategories: Array<{ name: string; value: number; color: string }>;
}

export interface HistoricalStageInfo {
  stage: string;
  period: string;
  exampleWords: string[];
  phonological: string;
  morphological: string;
  source: string;
}

