# AI Requirement Detective

Finds missing information, ambiguity and hidden requirements in software project descriptions, then lists the questions to ask the client before development starts.

## Problem
Client briefs such as "it should be fast and secure" leave decisions open. Unasked questions turn into rework. A grammar checker fixes the sentence; this tool examines what the sentence fails to say.

## Features
- Extracts what the client asked for
- Suggests hidden requirements (registration implies password reset)
- Highlights vague phrases in the original text
- Lists missing information and technical risks
- Generates prioritised questions
- Shows a heuristic readiness score

## Requirements

### Functional
| ID | The system shall |
|---|---|
| FR1 | Accept a description of 20 to 5000 characters |
| FR2 | Extract explicit requirements and classify them |
| FR3 | Infer hidden requirements and show which feature caused each |
| FR4 | Detect ambiguous phrases and suggest a measurable alternative |
| FR5 | Report missing information with severity |
| FR6 | Report technical risks with reasons |
| FR7 | Generate up to 12 prioritised questions |
| FR8 | Let the user copy the questions |
| FR9 | Show clear empty, loading and error states |

### Non-functional
| ID | Requirement |
|---|---|
| NFR1 | Runs locally on CPU with no paid API |
| NFR2 | Model is loaded once at startup |
| NFR3 | Descriptions are not stored or logged |
| NFR4 | Usable on desktop and mobile, with keyboard access |
| NFR5 | Core analysis is covered by automated tests |

### Software
Python 3.11 or 3.12, Node.js 22.12+, Git, and internet access for the first model download. Allow a few GB of free disk space for dependencies.

## Tech stack
React and Vite (frontend), FastAPI (backend), Hugging Face Transformers with `MoritzLaurer/deberta-v3-base-zeroshot-v2.0`, rule-based NLP in Python, REST API.

## How it works
Description → sentence classification (zero-shot) → feature, ambiguity and gap detection (rules) → risks and questions → dashboard

The model is pretrained and used as is. It classifies sentences and the project domain. The other results come from a curated rule base.

## Setup
```bash
git clone <your-repository-url>
cd AI-Requirement-Detective
cp .env.example .env        # Windows: copy .env.example .env
```

Backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Frontend (second terminal):
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. API docs are at http://localhost:8000/docs.

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Server and model status |
| POST | `/api/analyze` | Body: `{"description": "..."}` |

## Tests
```bash
cd backend
pytest
```

## Limitations
- English only
- Rules can miss unusual wording or flag harmless words
- The score is a heuristic, not a measured quality metric
- Output supports, and does not replace, a requirements discussion

## Screenshots
Store screenshots in `docs/screenshots/` after starting both servers and opening `http://localhost:5173`.

## Troubleshooting
- **First-run model download:** `MoritzLaurer/deberta-v3-base-zeroshot-v2.0` is downloaded from Hugging Face on first startup (~1.5 GB) and cached locally.
- **Offline startup with cache:** If offline with an existing Hugging Face cache, startup may pause ~45–50s while Hub metadata requests time out before falling back to the local cache.
- **`503` on `/api/analyze`:** Check `GET /api/health`. If `model_loaded` is `false`, verify disk space, Python 3.11/3.12, and network access for the initial model download.

## Evaluation and Findings

- **Methodology:** Evaluated 15 varied project descriptions against independently defined expectations using the local `MoritzLaurer/deberta-v3-base-zeroshot-v2.0` model on CPU (`backend/tests/evaluate_real_model.py`).
- **Categories tested (15 total):** E-commerce (3), Booking and reservation (3), Education platforms (3), Healthcare applications (3), and Other software / edge cases including precise metrics, deliberately vague briefs, and negations (3).
- **Domain classification:** 14 of 15 descriptions matched the expected domain (confidences `0.4103` to `0.9905`). One B2B wholesale marketplace brief (`E2`) was classified as `other software` (`0.5992`).
- **False positives discovered & fixed:** `"Users cannot register"` in `O3` previously triggered `User registration` (and the `Personal data exposure` risk) because `NEGATION_PREFIX_PATTERN` only checked `no`, `not`, and `without`. Expanded `NEGATION_PREFIX_PATTERN` in `backend/knowledge.py` to also cover `cannot`, `can't`, `won't`, `never`, `do not`, `don't`, `does not`, and `doesn't`, and added a regression test.
- **Thresholds:** Retained `SENTENCE_THRESHOLD = 0.60` and `DOMAIN_THRESHOLD = 0.40` in `backend/knowledge.py`, as they produced clean separation across all 15 cases without excessive false positives.
- **Remaining limitations:** First-time model loading from cache in offline environments can take ~50s while Hugging Face Hub checks time out; live browser testing requires Chrome remote debugging or manual inspection at `http://localhost:5173`.

## Phase 5.1 — Analysis Quality Refinement

- **Problems discovered:** Broad sentence-level requirements were repeated under multiple quality categories (e.g. an HR system sentence appearing as both `constraint` and `scalability`); HR, inventory, and project management domains fell back to `other software`; and ambiguity items lacked their impact level in the UI.
- **Fixes implemented:**
  - Added `_extract_atomic_constraints` and normalized-text deduplication in `backend/analyzer.py` so numeric scale, latency, platform, security controls, backups, budget, and timeline are extracted as atomic requirements with one primary type.
  - Added `"human resources management"`, `"inventory management"`, and `"project management"` to `DOMAIN_LABELS` in `backend/knowledge.py`.
  - Exposed `"impact"` (`high`, `medium`, `low`) on every ambiguity object and rendered it in `frontend/src/components/ResultsPanel.jsx`.
  - Audited the `"Copy description"` text issue: no such button or state-appending code exists in the frontend; it was an artifact of manual copy-pasting.
- **Verification:** `44` backend tests pass in `0.22s` and `npm run build` succeeds in `117ms`.
