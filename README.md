# MAR-EVO-XAI: Hybrid Sanskrit-to-Marathi Diachronic Reconstruction

A full-stack research application implementing a hybrid linguistic + neural framework (`MOD-01` to `MOD-06`) for reconstructing Modern Marathi reflexes from Sanskrit etyma through Maharashtri Prakrit and Apabhramsha.

## Project Structure

```text
├── app/                     # Next.js 13 App Router pages
├── components/              # Shared React UI & Recharts/ReactFlow components
├── lib/                     # TypeScript interfaces & utilities
├── services/api.ts          # REST API client wired to FastAPI backend
├── backend/                 # Python FastAPI service (MOD-01, MOD-02, MOD-06)
│   ├── app/
│   │   ├── mod01_phonetics.py   # Unicode NFC, Devanagari<->IPA G2P, 24D features
│   │   ├── mod02_rule_engine.py # FST Sound Laws (R1-R5) & M_rule matrix
│   │   ├── mod06_auditor.py     # Derivation Auditor & provenance tagging
│   │   ├── corpus.py            # Verified cognates & IEEE Table IV benchmarks
│   │   └── schemas.py           # Pydantic v2 models
│   ├── main.py              # FastAPI entrypoint
│   ├── Dockerfile           # Container image for Render/Railway/Cloud Run
│   └── requirements.txt
├── .env.example             # Frontend env template
├── backend/.env.example     # Backend env template
└── Viva_External_QnA.txt    # 26 Viva & External Examiner Q&As
```

## Local Development

### 1. Start the Backend (FastAPI)
```powershell
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### 2. Start the Frontend (Next.js)
```powershell
npm install
npm run dev
```

Open `http://localhost:3000`.

## Deployment

* **Frontend (Vercel / Netlify)**: Set `NEXT_PUBLIC_API_URL` to your deployed backend URL.
* **Backend (Render / Railway / Docker)**: Build using `backend/Dockerfile` and set `CORS_ORIGINS` to your frontend domain.
