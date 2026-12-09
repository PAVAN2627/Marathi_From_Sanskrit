import type {
  ReconstructionResult,
  LexicalEntry,
  TransformationRule,
  SemanticDashboardPayload,
  HistoricalStageInfo,
  ModelEvaluation,
  AnalyticsPayload,
} from '@/lib/types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    cache: 'no-store',
  });
  if (!res.ok) {
    const errText = await res.text().catch(() => res.statusText);
    throw new Error(errText || `API error ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export async function reconstructWord(
  word: string,
  mode: 'forward' | 'reverse' = 'forward'
): Promise<ReconstructionResult | null> {
  const trimmed = word.trim();
  if (!trimmed) return null;
  return fetchJson<ReconstructionResult>('/api/v1/reconstruct', {
    method: 'POST',
    body: JSON.stringify({ word: trimmed, mode }),
  });
}

export async function getLexicalEntries(): Promise<LexicalEntry[]> {
  return fetchJson<LexicalEntry[]>('/api/v1/dataset');
}

export async function getTransformationRules(): Promise<TransformationRule[]> {
  return fetchJson<TransformationRule[]>('/api/v1/rules');
}

export async function getSemanticDashboard(): Promise<SemanticDashboardPayload> {
  return fetchJson<SemanticDashboardPayload>('/api/v1/semantic-drift');
}

export async function getHistoricalStages(): Promise<HistoricalStageInfo[]> {
  return fetchJson<HistoricalStageInfo[]>('/api/v1/stages');
}

export async function getModelMetrics(): Promise<ModelEvaluation[]> {
  return fetchJson<ModelEvaluation[]>('/api/v1/benchmark');
}

export async function getAnalyticsDashboard(): Promise<AnalyticsPayload> {
  return fetchJson<AnalyticsPayload>('/api/v1/analytics');
}

export const api = {
  reconstructWord,
  getLexicalEntries,
  getTransformationRules,
  getSemanticDashboard,
  getHistoricalStages,
  getModelMetrics,
  getAnalyticsDashboard,
};
