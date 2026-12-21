# AI Requirement Detective: implementation plan

## 0. Instructions for the AI coding agent
- Read this whole file and README.md before writing code.
- Build one phase at a time (section 10). Run its check, report the result, then stop and wait for approval.
- Do not add a database, user login, paid APIs or a generative LLM. They are out of scope.
- Do not invent results. Everything shown in the UI must come from the API.
- Keep knowledge (word lists, rules, questions) in `knowledge.py` and logic in `analyzer.py`.
- If a library API differs from this plan, check its official docs and say what you changed.

## 1. Goal
A user pastes a software project description. The app returns:
1. What the client wants (explicit requirements)
2. Hidden (implied) requirements
3. Missing information
4. Ambiguous phrases
5. Technical risks
6. Questions to ask before development starts

Sample input:
> We need a website where people can register, submit complaints and track their applications. It should be fast, secure and support a large number of users.

## 2. Approach: hybrid NLP
A zero-shot classifier only scores text against labels. It cannot write requirements or know what is absent. So:

| Task | Method |
|---|---|
| Sentence category | Hugging Face zero-shot classification |
| Project domain | Hugging Face zero-shot classification |
| Explicit features | Regex feature catalogue |
| Ambiguity | Phrase lexicon |
| Missing information | Checklist with evidence patterns |
| Hidden requirements | Map from detected feature to implications |
| Risks | Rules over features, ambiguities and gaps |
| Questions | Templates, ranked and de-duplicated |

## 3. Stack
- Python 3.11 or 3.12, FastAPI, Uvicorn, Pydantic 2, python-dotenv
- `transformers>=5,<6`, `torch`, `sentencepiece`
- Model: `MoritzLaurer/deberta-v3-base-zeroshot-v2.0` (MIT licensed base model, English), run locally, no API key. The first run downloads it.
- Node 22.12 or newer, Vite 8, React 19, plain CSS
- Tests: pytest, httpx

## 4. Structure
```
AI-Requirement-Detective/
├── frontend/
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── src/
│       ├── components/  Header.jsx, InputPanel.jsx, AnalysisCard.jsx, ResultsPanel.jsx
│       ├── api.js
│       ├── App.jsx
│       ├── App.css
│       └── main.jsx
├── backend/
│   ├── main.py
│   ├── analyzer.py
│   ├── knowledge.py
│   ├── requirements.txt
│   └── tests/test_analyzer.py
├── .gitignore
├── .env.example
└── README.md
```

## 5. API contract

`GET /api/health` returns `{"status":"ok","model_loaded":true}`

`POST /api/analyze` takes `{"description":"..."}` (20 to 5000 characters after trimming; otherwise 422).

Response shape (values are examples of the format):
```json
{
  "domain": {"label": "complaint or service portal", "confidence": 0.81},
  "requirements": [{"id":"R1","text":"User registration","type":"functional","evidence":"register"}],
  "hidden_requirements": [{"text":"Password reset","because":"User registration"}],
  "missing": [{"topic":"timeline","label":"Timeline","severity":"high","why":"..."}],
  "ambiguities": [{"phrase":"fast","start":0,"end":4,"reason":"...","measurable_example":"..."}],
  "risks": [{"title":"...","level":"high","reason":"..."}],
  "questions": [{"priority":"high","topic":"performance","question":"..."}],
  "readiness_score": 40,
  "summary": {"requirements":0,"missing":0,"ambiguities":0,"questions":0}
}
```
`type` is one of functional, performance, security, scalability, usability, constraint.
`severity`, `level` and `priority` are high, medium or low.
`start` and `end` index into the trimmed description, counted in Unicode code points.

## 6. Analyzer specification (`analyzer.py`)

`analyze(description, classify) -> dict`. `classify` is passed in, so tests can use a fake and skip the model download.

### 6.1 Preprocess
Trim. Split into sentences on `.`, `!`, `?` and newlines. Do not otherwise alter the text, so that offsets stay correct. Match all patterns case-insensitively with word boundaries.

### 6.2 Classification
Load the pipeline once, in FastAPI's lifespan handler.

- Sentence labels, `multi_label=True`: "a feature the system must provide", "performance", "security", "scalability", "usability", "a budget, deadline or technology constraint". Keep labels scoring at least 0.60.
- Domain labels, `multi_label=False`: "complaint or service portal", "online shopping", "booking system", "education platform", "healthcare system", "finance application", "other software". Below 0.40, report "other software".

Both thresholds are starting values. Tune them in phase 5.

### 6.3 Feature catalogue (`knowledge.py`)
Each entry: id, name, regex patterns, hidden requirements, questions.

| Feature | Triggers | Hidden requirements |
|---|---|---|
| Registration | register, sign up, create account | email or phone verification, password reset, duplicate account handling, privacy consent |
| Login | log in, sign in | session expiry, failed attempt limits |
| Submission | submit, file, lodge, raise a complaint/request | input validation, unique reference number, attachment rules, spam protection |
| Tracking | track, status of | status workflow, staff dashboard to update status, status history, access limited to the owner |
| Payments | pay, payment, checkout | payment gateway, refunds, failed payment handling, receipts |
| Uploads | upload, attach | file type and size limits, malware scanning, storage |
| Search | search, filter | pagination, indexing |
| Notifications | notify, email alert, SMS | delivery failures, opt-out |
| Admin | admin, dashboard, manage | roles and permissions, audit log |
| Booking | book, appointment, reserve | double-booking prevention, cancellation, time zones |

Registration implies login. De-duplicate hidden requirements.
If a sentence is classified as a feature but matches no entry, list the sentence itself as a functional requirement.
Ignore a match directly preceded by "no", "not" or "without".
Each quality label from 6.2 adds a requirement of that type, with the sentence as evidence.

### 6.4 Ambiguity lexicon
Each entry: pattern, reason, question, measurable example. Include at least:

fast, quick, responsive, secure, safe, large number, many users, scalable, user-friendly, easy to use, simple, modern, attractive, premium, reliable, robust, efficient, real-time, soon, ASAP, cheap, affordable, etc., and so on, some, various, as needed, if possible.

Examples:
- fast: "What page load and response times are acceptable?" Example: 95% of requests finish within 500 ms.
- secure: "What data is sensitive and which rules apply?" Example: hashed passwords, HTTPS, role-based access.
- large number: "How many registered and concurrent users are expected?" Example: 50,000 registered, 1,000 concurrent.

Term mismatch rule: if the text contains both "complaint" and "application", flag it and ask whether they are the same thing.

### 6.5 Missing information
A topic is present only if a concrete detail matches. A vague word such as "secure" does not count.

| Topic | Evidence of presence | Severity |
|---|---|---|
| User roles | admin, staff, officer, role | high |
| Performance target | number with ms or seconds | high |
| Scale | number with users, visitors or requests | high |
| Security and privacy | encryption, HTTPS, OTP, 2FA, GDPR, DPDP, role-based | high |
| Timeline | deadline, date, number with days, weeks or months | high |
| Platform | web, website, Android, iOS, mobile, desktop | medium |
| Budget | budget, currency amount | medium |
| Integrations | integrate, API, gateway, third-party | medium |
| Hosting | host, cloud, AWS, Azure, server | medium |
| Data retention and backup | backup, retain, retention | medium |
| Languages and accessibility | language names, multilingual, accessibility, WCAG | low |

### 6.6 Risk rules
- Registration or personal data, with no security detail: personal data exposure (high)
- "large number" or "scalable", with no scale figure: capacity cannot be planned (high)
- Uploads: malicious files (high)
- Payments: fraud and compliance (high)
- Submission: spam and abuse (medium)
- Tracking: one user seeing another's records (high)
- No timeline or budget: scope creep (medium)

### 6.7 Questions
Collect from ambiguities, missing topics and features. Keep one per topic, preferring the ambiguity wording. Sort high to low. Return at most 12.

### 6.8 Readiness score
`100 - 6*(high missing) - 3*(medium missing) - 1*(low missing) - 5*(ambiguities)`, limited to 0..100. Label it in the UI as a heuristic.

## 7. Backend (`main.py`)
- Lifespan loads the model and passes the classifier to `analyze`.
- Define the analyze route with `def`, not `async def`, so inference does not block the event loop.
- CORS allows only `FRONTEND_ORIGIN`.
- If the model fails to load, health reports `model_loaded:false` and analyze returns 503.
- Never log the description text.

## 8. Frontend

### Components
- `App.jsx`: holds description, result, loading and error state.
- `Header.jsx`: product name and one-line purpose.
- `InputPanel.jsx`: textarea, character count, "Try an example", "Analyze description".
- `ResultsPanel.jsx`: score, four counts, the description with ambiguous phrases highlighted, then the sections.
- `AnalysisCard.jsx`: reusable titled list with severity tags.
- `api.js`: fetch call to `VITE_API_URL`, with readable errors.

### Design: "marked-up case file"
- Colors: ink `#172033`, background `#F6F7F9`, surface `#FFFFFF`, accent `#2F4BD8`, ambiguity highlight `#FFE58A`, high risk `#B42318`.
- Fonts: Newsreader for headings, IBM Plex Sans for the rest, with system fallbacks.
- Desktop: input left (40%), results right (60%). One column below 900 px.
- Signature element: the client's own text with vague phrases highlighted. Selecting one shows its reason and question. Highlights must be keyboard accessible.
- Slice the text with `Array.from(text)` so offsets match Python.
- States: empty (show what will appear), loading (say the first run can be slow), error, result.
- "Copy questions" button. Never use `dangerouslySetInnerHTML`.

## 9. Configuration
`.env.example`
```
VITE_API_URL=http://localhost:8000
FRONTEND_ORIGIN=http://localhost:5173
MODEL_NAME=MoritzLaurer/deberta-v3-base-zeroshot-v2.0
```
Set `envDir: '..'` in `vite.config.js`; the backend loads the same root `.env`.
`.gitignore`: `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `node_modules/`, `dist/`.

## 10. Build phases

| Phase | Work | Done when |
|---|---|---|
| 1 | Folders, dependencies, health route, blank React page | Both servers run |
| 2 | `knowledge.py` and rule-based analyzer with a fake classifier | Tests below pass |
| 3 | Real model and `/api/analyze` | Sample input returns valid JSON at `/docs` |
| 4 | Full UI connected to API | All four UI states work |
| 5 | Try 15 varied descriptions, fix false results, tune thresholds | Findings written in README (Phase 5 + 5.1 complete) |
| 6 | Screenshots, pinned versions, clean clone test | Complete (pinned versions, clean-copy verified, README finalized; live browser screenshots manual) |

## 11. Required tests
- Sample input detects Registration, Submission and Tracking.
- Sample input flags "fast", "secure", "large number" and the complaint/application mismatch.
- Sample input reports timeline, budget and scale as missing.
- "Responds within 2 seconds for 500 users" marks performance and scale as present.
- "No payment is required" does not detect Payments.
- "Breakfast menu" does not flag "fast".
- Every ambiguity's offsets reproduce its phrase.
- Input under 20 characters returns 422.

## 12. Later ideas (only after phase 6)
Export to Markdown, a labelled evaluation set with precision and recall, Hindi and Bengali support with a multilingual model, deployment.
