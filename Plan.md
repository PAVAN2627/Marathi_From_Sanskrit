# A Hybrid Rule-Constrained Transformer Framework for Reconstructing the Diachronic Phonological Evolution of Marathi from Sanskrit
## Aligned Blueprint, Architecture, and Implementation Plan (IEEE Paper + SPPU BE IT Report)

**Team**: Omkar Mahajan (BI40), Pavan Damdhar (BI11), Pavan Mali (BI41), Vishal Farade (BI18)  
**Guide**: Prof. S. S. Sonwane — Department of Information Technology, MMCOE, Pune (SPPU)

---

## 1. Executive Summary & Research Alignment

This project implements an **Explainable Hybrid Artificial Intelligence Framework** (`MAR-EVO-XAI`) aligned with:
1. **Final IEEE Research Paper** (*A Hybrid Rule-Constrained Transformer Framework for Reconstructing the Diachronic Phonological Evolution of Marathi from Sanskrit*)
2. **BE Project Sem-I Report** (*SPPU B.E. IT — Functional Requirements `FR-01`–`FR-15`, Testing Plan `Ch. 6`, and Results `Ch. 7`*)

### Core Research Contributions
1. **Rule-Constrained Cross-Attention ($M_{\text{rule}}$)**: Softly penalizes historically impermissible phoneme transitions using a finite log-prior ($\ln \varepsilon$) rather than hard $-\infty$, allowing irregular forms, Tatsama borrowings, and substrate exceptions when evidence is strong.
2. **Articulatory Feature Grounding (PanPhon 24D)**: Concatenates 64-dim learned phoneme embeddings with 24-dim PanPhon articulatory vectors ($88 \to d_{\text{model}} = 256$).
3. **Semantic Consistency Objective (InfoNCE)**: Dual-encoder projection trained with contrastive loss ($\tau$ learnable) to keep Sanskrit etyma and Marathi reflexes semantically aligned.
4. **Provenance-Aware Derivation Auditor (`MOD-06`)**: Outputs intermediate Maharashtri Prakrit and Apabhraṃśa stages, fired sound-law IDs (`R1`–`R5`), and explicit provenance tags (`Attested`, `Rule-Derived`, `Model-Predicted`) per `FR-09` and `FR-11`.

---

## 2. Clean Repository & Deployment Structure

```text
├── app/                         # Next.js 13 App Router (8 core modules, no mock data)
│   ├── page.tsx                 # Live Dashboard (fetched from FastAPI /api/v1/analytics)
│   ├── reconstruction/          # Interactive Sanskrit -> Marathi reconstruction & trace
│   ├── transformation-rules/    # Formal sound-law browser (R1–R5)
│   ├── lexical-dataset/         # Cognate dataset browser + CSV export
│   ├── historical-explorer/     # 5-stage diachronic timeline (OIA -> MIA -> NIA)
│   ├── semantic-drift/          # MOD-05 semantic similarity & shift visualizer
│   ├── model-comparison/        # IEEE Table IV benchmark & ablation radar
│   └── research-analytics/      # Stratum CER, error breakdown, convergence charts
├── backend/                     # Python 3.11+ FastAPI Service
│   ├── app/
│   │   ├── mod01_phonetics.py   # MOD-01: Unicode NFC, Devanagari<->IPA G2P, 24D features
│   │   ├── mod02_rule_engine.py # MOD-02: FST Sound Laws (R1–R5) & M_rule matrix
│   │   ├── mod06_auditor.py     # MOD-06: Derivation Auditor & provenance tagging
│   │   ├── corpus.py            # Verified cognates & IEEE Table IV benchmarks
│   │   └── schemas.py           # Pydantic v2 models
│   ├── main.py                  # FastAPI entrypoint with env-configured CORS
│   ├── Dockerfile               # Container image for Render / Railway / Cloud Run
│   └── requirements.txt
├── components/                  # Shared UI, AppShell (live API health), Graph & Charts
├── lib/                         # TypeScript types & utilities
├── services/api.ts              # Typed REST client connected to FastAPI
├── .env.example / .env.local    # Frontend API URL configuration
├── backend/.env.example / .env  # Backend CORS & port configuration
└── Viva_External_QnA.txt        # 26 Technical, Reference & Viva Q&As
```

---

## 3. Six-Module Architecture (`MOD-01` to `MOD-06`)

| Module | Role | Core Processing & Equations | Status |
| :--- | :--- | :--- | :---: |
| **MOD-01** | Normalizer & IPA Tokenizer | Unicode NFC, ZWJ removal, anusvara resolution, G2P, 24D PanPhon vectors ($e(x_i) = W_p[e_{\text{cat}} \parallel f_{\text{panphon}}] + P_i$) | Implemented |
| **MOD-02** | FST Rule Engine | Executable sound laws **R1–R5**, Prakrit/Apabhraṃśa hypotheses, soft log-prior matrix $M_{\text{rule}}$ | Implemented |
| **MOD-03** | Transformer Encoder | 4-layer bidirectional encoder ($d_{\text{model}}=256$, $d_{\text{ff}}=1024$, 8 heads, dropout $0.15$) | Planned (Training) |
| **MOD-04** | Rule-Guided Decoder | 4-layer autoregressive decoder with cross-attention biased by $\gamma M_{\text{rule}}$ | Planned (Training) |
| **MOD-05** | Semantic Projector | Dual-encoder fastText/IndicCorp projections with InfoNCE contrastive loss ($\beta = 0.2$) | Planned (Training) |
| **MOD-06** | Derivation Auditor | Aligns fired rules with output phonemes, synthesizes Marathi Devanagari, tags provenance | Implemented |

### Historical Sound Laws (`R1`–`R5`)
1. **R1 — Intervocalic Stop Weakening & Elision**: $V C_{\text{stop}} V \to V \emptyset V$ (*kāka* → *kāa*; *pānīya* → *pāṇia*).
2. **R2 — Consonant Cluster Assimilation**: $C_1 C_2 \to C_i C_i$ (*bhakta* → *bhatta*; *hasta* → *hattha*; *sarpa* → *sappa*).
3. **R3 — Degemination & Compensatory Lengthening**: $V_{\text{short}} C_i C_i \to V_{\text{long}} C_i$ (*hattha* → *hāt*; *satta* → *sāt*).
4. **R4 — Conditioned Retroflexion**: $n \to ṇ$, $l \to ḷ$ (*pānīya* → *pāṇī*; *phala* → *phaḷ*).
5. **R5 — Terminal Apocope & Schwa Deletion**: $V_{\text{final}} \to \emptyset$ (*hattha* → *hāt*).

### Composite Training Loss
$$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{CE}} + 0.3\,\mathcal{L}_{\text{feature}} + 0.2\,\mathcal{L}_{\text{semantic}}$$

---

## 4. Benchmark Dataset & Target Metrics (IEEE Paper Tables III & IV)

### 4.1 Dataset Specification (12,500 Aligned Cognate Pairs — 80/10/10 Split)
| Lexical Stratum | Total | Train (80%) | Val (10%) | Test (10%) |
| :--- | :---: | :---: | :---: | :---: |
| **Tadbhava (regular change)** | 8,250 | 6,600 | 825 | 825 |
| **Tadbhava (complex clusters)** | 2,450 | 1,960 | 245 | 245 |
| **Tatsama (adapted)** | 1,200 | 960 | 120 | 120 |
| **Deshya / substrate** | 600 | 480 | 60 | 60 |
| **Total Corpus** | **12,500** | **10,000** | **1,250** | **1,250** |

*Sources*: R. L. Turner (*CDIAL*), Jules Bloch (*La formation de la langue marathe*), J. T. Molesworth (*Marathi–English Dictionary*), AI4Bharat (*Aksharantar* / *IndicCorp*).

### 4.2 Target Quantitative Results (Test Set = 1,250 Pairs)
| Model Architecture | CER (%) ↓ | PED ↓ | P-BLEU ↑ | chrF++ ↑ |
| :--- | :---: | :---: | :---: | :---: |
| Rule FST Engine | 18.42 | 1.34 | 64.12 | 71.05 |
| BiLSTM + Attention | 14.85 | 0.98 | 71.30 | 76.82 |
| Vanilla Transformer | 11.20 | 0.76 | 77.45 | 81.60 |
| Unconstrained Reflex Transformer | 9.84 | 0.62 | 80.12 | 84.15 |
| Hybrid (No Semantic Loss, $\beta=0$) | 7.15 | 0.48 | 84.80 | 87.65 |
| Hybrid (No Rule Bias, $\gamma=0$) | 8.32 | 0.55 | 82.60 | 85.90 |
| **Proposed Full Hybrid Framework** | **6.12** | **0.41** | **87.25** | **89.43** |

---

## 5. Implementation Checklist & Progress Tracker (~45% Done)

### Completed (Frontend + Deterministic Backend Core)
- [x] **Clean Frontend & Mock Removal**: Removed all `data/mock*.ts` files, `"Mock"`/`"Simulated"` badges, and unused pages (`/about`, `/architecture`).
- [x] **FastAPI Backend (`MOD-01`, `MOD-02`, `MOD-06`)**: Live Unicode NFC normalizer, Devanagari↔IPA G2P, 24D PanPhon feature vectors, executable FST rules (`R1`–`R5`), $M_{\text{rule}}$ prior matrix, and provenance-tagged derivation traces.
- [x] **Full-Stack Integration**: Wired Next.js `services/api.ts` and live Dashboard to FastAPI with `.env` files, `.gitignore`, `Dockerfile`, and `README.md`.
- [x] **Viva & Report Alignment**: Created `Viva_External_QnA.txt` (26 Q&As) and verified TypeScript (`tsc --noEmit`) + Python core modules.

### Remaining (Dataset Scaling, Neural Training & BE Report Completion)
- [ ] **Phase A — Full 12,500-Pair Dataset Pipeline**: Curate, normalize, and store the complete 12,500-pair CDIAL/Bloch/Molesworth corpus (plus a root-family-disjoint test split per IEEE Section VII).
- [ ] **Phase B — PyTorch Neural Training (`MOD-03`, `MOD-04`, `MOD-05`)**: Train the 4-layer Rule-Constrained Transformer, InfoNCE semantic projector, and all 4 baseline/ablation models; compute live test CER, PED, P-BLEU, and chrF++.
- [ ] **Phase C — Integrate Trained Checkpoint into FastAPI**: Load the trained PyTorch model in `/api/v1/reconstruct` alongside `MOD-02` for true hybrid neural + FST inference.
- [ ] **Phase D — Complete BE Project Report (Ch. 6 & Ch. 7)**: Execute and log all 39 test cases (`15` Unit, `12` Integration, `12` System/UAT) in Chapter 6, insert live system screenshots/outputs in Chapter 7, and finalize Acknowledgement, TOC, and Abbreviations.
