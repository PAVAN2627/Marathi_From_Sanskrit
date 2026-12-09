"""FastAPI backend for the Hybrid Sanskrit-to-Marathi Diachronic Reconstruction Framework."""
import os
from typing import List
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .app.corpus import (
    ANALYTICS_PAYLOAD,
    BENCHMARK_MODELS,
    COGNATE_CORPUS,
    FORMAL_RULES,
    HISTORICAL_STAGES,
    SEMANTIC_PAYLOAD,
)
from .app.mod06_auditor import reconstruct_word
from .app.schemas import (
    AnalyticsPayload,
    HistoricalStageInfo,
    LexicalEntry,
    ModelEvaluation,
    ReconstructionRequest,
    ReconstructionResult,
    SemanticDashboardPayload,
    TransformationRule,
)

_fastapi_app = FastAPI(
    title="Sanskrit-to-Marathi Hybrid Reconstruction API",
    version="1.0.0",
    description="MOD-01 to MOD-06 Diachronic Phonological Reconstruction Service",
)


@_fastapi_app.get("/health")
def health_check():
    return {"status": "ok", "modules": ["MOD-01", "MOD-02", "MOD-06"]}


@_fastapi_app.post("/api/v1/reconstruct", response_model=ReconstructionResult)
def api_reconstruct(req: ReconstructionRequest):
    result = reconstruct_word(req.word)
    if not result:
        raise HTTPException(
            status_code=400,
            detail="Please provide a valid Devanagari Sanskrit word.",
        )
    return result


@_fastapi_app.get("/api/v1/dataset", response_model=List[LexicalEntry])
def api_dataset():
    return COGNATE_CORPUS


@_fastapi_app.get("/api/v1/rules", response_model=List[TransformationRule])
def api_rules():
    return FORMAL_RULES


@_fastapi_app.get("/api/v1/stages", response_model=List[HistoricalStageInfo])
def api_stages():
    return HISTORICAL_STAGES


@_fastapi_app.get("/api/v1/semantic-drift", response_model=SemanticDashboardPayload)
def api_semantic_drift():
    return SEMANTIC_PAYLOAD


@_fastapi_app.get("/api/v1/benchmark", response_model=List[ModelEvaluation])
def api_benchmark():
    return BENCHMARK_MODELS


@_fastapi_app.get("/api/v1/analytics", response_model=AnalyticsPayload)
def api_analytics():
    return ANALYTICS_PAYLOAD


_cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if origin.strip()
]

app = CORSMiddleware(
    _fastapi_app,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
