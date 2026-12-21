# AI Requirement Detective

Analyzes software project descriptions to uncover missing information, ambiguous phrasing, hidden requirements, and technical risks, then generates prioritized questions to ask the client before development begins.

## Overview

Early-stage client briefs often contain vague statements such as "the system should be fast, secure, and support a large number of users." Unresolved gaps and ambiguities lead to rework later in development.

AI Requirement Detective inspects a plain-text project description (20 to 5,000 characters) and returns a structured requirements case file: explicit requirements, implied hidden requirements, highlighted ambiguities with measurable alternatives, missing information, technical risks, prioritized client questions, and a heuristic readiness score.

## Key Features

- **Explicit Requirement Extraction:** Identifies functional features and atomic constraints (scale, latency, security controls, budget, timeline, and platform) grounded in the original text.
- **Hidden Requirement Inference:** Suggests related requirements based on common feature dependencies (for example, user registration often implies email/phone verification, password reset, and login), rather than treating them as guaranteed mandatory requirements.
- **Interactive Ambiguity Highlighting:** Flags vague terms with exact character offsets, impact levels (`high`, `medium`, `low`), explanations, and measurable examples.
- **Missing Information Checklist:** Checks for concrete evidence across key topics (user roles, performance, scale, security, timeline, platform, budget, integrations, hosting, data retention, and accessibility).
- **Technical Risk Identification:** Flags risks based on detected features, unquantified scale, and missing security or project constraints.
- **Prioritized Client Questions:** Generates up to 12 deduplicated, prioritized questions with one-click clipboard copy.
- **Heuristic Readiness Score:** Computes a 0–100 readiness estimate based on missing topics and ambiguities.

## How It Works

```text
Project Description
  → Zero-Shot Classification (sentence categories & project domain)
  → Rule-Based Knowledge Base (features, negations, ambiguities, gaps, risks)
  → Prioritized Questions & Readiness Score
  → Interactive Case File Dashboard
```

The application uses a **hybrid NLP** approach—no generative LLM is used:

- **Pretrained Zero-Shot Model (`MoritzLaurer/deberta-v3-base-zeroshot-v2.0`):** Classifies sentences into requirement categories and predicts the overall project domain.
- **Curated Python Rule Base:** Handles atomic requirement extraction, negation detection, hidden requirement inference, ambiguity matching, missing-information checks, technical risk rules, and question generation.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Vite 8, JavaScript (JSX), Plain CSS |
| Backend | Python 3.11, FastAPI, Uvicorn, Pydantic 2, python-dotenv |
| NLP / ML | Hugging Face Transformers 5, PyTorch, SentencePiece (`MoritzLaurer/deberta-v3-base-zeroshot-v2.0`) |
| Testing | pytest, httpx |

## System Requirements

- **Python:** 3.11 or 3.12
- **Node.js:** 22.12 or newer
- **Hardware & Network:** Runs locally on CPU (no GPU or paid API key required). Internet access and several GB of free disk space are required on first startup to download the Hugging Face model weights.

## Installation and Setup

Unless otherwise specified, run the commands below from the repository root (`AI-Requirement-Detective/`).

1. **Clone the repository and configure environment variables:**

   ```bash
   git clone https://github.com/mochi-mita/AI-Requirement-Detective.git
   cd AI-Requirement-Detective
   ```

   **macOS / Linux:**

   ```bash
   cp .env.example .env
   ```

   **Windows (Command Prompt):**

   ```cmd
   copy .env.example .env
   ```

2. **Set up the backend** (use `python3.11`, or `python3` / `python` if `python3.11` is not on your `PATH`, as long as it is Python 3.11 or 3.12):

   **macOS / Linux:**

   ```bash
   cd backend
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cd ..
   ```

   **Windows (Command Prompt):**

   ```cmd
   cd backend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   cd ..
   ```

3. **Set up the frontend:**

   ```bash
   cd frontend
   npm install
   cd ..
   ```

## Running the Application

Start the backend and frontend in two separate terminals.

**Terminal 1 — Backend (FastAPI):**

```bash
cd backend
source .venv/bin/activate   # Windows: .venv\Scripts\activate
uvicorn main:app --reload
```

**Terminal 2 — Frontend (Vite):**

```bash
cd frontend
npm run dev
```

- **Application UI:** `http://localhost:5173`
- **Interactive API Docs:** `http://localhost:8000/docs`

> **Note:** On the first run, FastAPI downloads `MoritzLaurer/deberta-v3-base-zeroshot-v2.0` from Hugging Face during startup and caches it locally. This initial download can take several minutes depending on your internet speed and requires sufficient disk space. Subsequent startups load from the local cache.

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Returns server status and whether the model is loaded (`{"status": "ok", "model_loaded": true}`). |
| `POST` | `/api/analyze` | Analyzes a project description (20–5,000 characters after trimming; returns `422` otherwise, or `503` if the model is unavailable). |

**Example Request (`POST /api/analyze`):**

```json
{
  "description": "We need a website where people can register, submit complaints and track their applications. It should be fast, secure and support a large number of users."
}
```

**Example Response (`200 OK`, abbreviated):**

```json
{
  "domain": { "label": "complaint or service portal", "confidence": 0.9947 },
  "requirements": [
    { "id": "R1", "text": "User registration", "type": "functional", "evidence": "register" }
  ],
  "hidden_requirements": [
    { "text": "Password reset", "because": "User registration" }
  ],
  "missing": [
    { "topic": "timeline", "label": "Timeline", "severity": "high", "why": "No delivery deadline or project timeline has been specified." }
  ],
  "ambiguities": [
    {
      "phrase": "fast",
      "start": 106,
      "end": 110,
      "impact": "high",
      "reason": "The term 'fast' does not specify an acceptable response or load time.",
      "measurable_example": "95% of requests finish within 500 ms."
    }
  ],
  "risks": [
    { "title": "Personal data exposure", "level": "high", "reason": "User registration or personal data is present without concrete security controls." }
  ],
  "questions": [
    { "priority": "high", "topic": "performance", "question": "What page load and response times are acceptable?" }
  ],
  "readiness_score": 37,
  "summary": { "requirements": 8, "missing": 10, "ambiguities": 4, "questions": 12 }
}
```

## Running Tests

The backend test suite uses a deterministic fake classifier so tests run offline without downloading model weights:

```bash
cd backend
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pytest -v
```

## Limitations

- **English only:** The zero-shot model and rule base only support English descriptions.
- **Rule-based coverage:** Curated patterns can miss unusual wording or flag harmless terms in unexpected contexts.
- **Heuristic readiness score:** The 0–100 score is a deterministic heuristic based on missing topics and ambiguities, not a statistical measure of project quality.
- **Decision support:** Output is intended to guide a requirements discovery conversation, not replace human judgment.

## Project Structure

```text
AI-Requirement-Detective/
├── backend/
│   ├── main.py              # FastAPI app, lifespan model loader, and API routes
│   ├── analyzer.py          # Core hybrid NLP analysis engine
│   ├── knowledge.py         # Curated feature, ambiguity, and checklist rules
│   ├── requirements.txt     # Pinned Python dependencies
│   └── tests/
│       ├── test_analyzer.py
│       ├── test_api.py
│       └── evaluate_real_model.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── api.js
│       ├── App.jsx
│       ├── App.css
│       ├── main.jsx
│       └── components/
│           ├── Header.jsx
│           ├── InputPanel.jsx
│           ├── AnalysisCard.jsx
│           └── ResultsPanel.jsx
├── .env.example
├── .gitignore
├── IMPLEMENTATION_PLAN.md
└── README.md
```
