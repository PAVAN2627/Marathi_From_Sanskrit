import type {
  ReconstructionResult,
  ParagraphResult,
  LexicalEntry,
  TransformationRule,
  SemanticDashboardPayload,
  HistoricalStageInfo,
  ModelEvaluation,
  AnalyticsPayload,
} from '@/lib/types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
const getCache = new Map<string, unknown>();

async function fetchJson<T>(path: string, init?: RequestInit, timeoutMs = 8000): Promise<T> {
  const isGet = !init?.method || init.method === 'GET';
  if (isGet && getCache.has(path)) {
    return getCache.get(path) as T;
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    });
    if (!res.ok) {
      const errText = await res.text().catch(() => res.statusText);
      throw new Error(errText || `API error ${res.status}`);
    }
    const data = (await res.json()) as T;
    if (isGet) {
      getCache.set(path, data);
    }
    return data;
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') {
      throw new Error('Backend API timed out. Make sure FastAPI is running on port 8000.');
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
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

export async function reconstructParagraph(
  text: string,
  useLlm = true
): Promise<ParagraphResult | null> {
  const trimmed = text.trim();
  if (!trimmed) return null;
  return fetchJson<ParagraphResult>(
    '/api/v1/reconstruct-paragraph',
    {
      method: 'POST',
      body: JSON.stringify({ text: trimmed, useLlm }),
    },
    245000
  );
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
  reconstructParagraph,
  getLexicalEntries,
  getTransformationRules,
  getSemanticDashboard,
  getHistoricalStages,
  getModelMetrics,
  getAnalyticsDashboard,
};
