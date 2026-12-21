"""Core requirement analysis engine for AI Requirement Detective.

Implements ``analyze(description, classify)`` combining zero-shot sentence and
domain classification with the curated rule base in ``knowledge.py``.
"""

from collections.abc import Callable
import re
from typing import Any

from knowledge import (
    AMBIGUITY_LEXICON,
    APPLICATION_PATTERN,
    COMPLAINT_PATTERN,
    DEFAULT_DOMAIN,
    DOMAIN_LABELS,
    DOMAIN_THRESHOLD,
    FEATURE_BY_ID,
    FEATURE_CATALOGUE,
    MAX_QUESTIONS,
    MISSING_TOPICS,
    NEGATION_PREFIX_PATTERN,
    PERSONAL_DATA_PATTERN,
    PRIORITY_ORDER,
    SENTENCE_LABEL_TO_TYPE,
    SENTENCE_LABELS,
    SENTENCE_THRESHOLD,
    FeatureSpec,
)

ClassifierFn = Callable[..., dict[str, Any]]

MIN_DESCRIPTION_LENGTH = 20
MAX_DESCRIPTION_LENGTH = 5000

SENTENCE_SPLIT_PATTERN: re.Pattern[str] = re.compile(r"(?<!\d)\.(?!\d)|[!?\n]+")


def _preprocess(description: str) -> tuple[str, list[str]]:
    """Trim and validate description, then split into non-empty sentences."""
    if not isinstance(description, str):
        raise ValueError("Description must be a string.")

    trimmed = description.strip()
    length = len(trimmed)
    if length < MIN_DESCRIPTION_LENGTH or length > MAX_DESCRIPTION_LENGTH:
        raise ValueError(
            f"Description must be between {MIN_DESCRIPTION_LENGTH} and "
            f"{MAX_DESCRIPTION_LENGTH} characters after trimming (got {length})."
        )

    sentences = [s.strip() for s in SENTENCE_SPLIT_PATTERN.split(trimmed) if s.strip()]
    return trimmed, sentences


def _classify_domain(description: str, classify: ClassifierFn) -> dict[str, Any]:
    """Classify the overall project domain using the injected classifier."""
    result = classify(
        description,
        candidate_labels=DOMAIN_LABELS,
        multi_label=False,
    )
    labels = result.get("labels", [])
    scores = result.get("scores", [])

    if not labels or not scores:
        return {"label": DEFAULT_DOMAIN, "confidence": 0.0}

    top_label = str(labels[0])
    top_score = float(scores[0])
    if top_score < DOMAIN_THRESHOLD:
        return {"label": DEFAULT_DOMAIN, "confidence": round(top_score, 4)}

    return {"label": top_label, "confidence": round(top_score, 4)}


def _is_negated(text: str, match_start: int) -> bool:
    """Return True if a feature match is directly preceded by no/not/without."""
    prefix = text[:match_start]
    return bool(NEGATION_PREFIX_PATTERN.search(prefix))


def _detect_features_in_sentence(sentence: str) -> list[tuple[FeatureSpec, str]]:
    """Return (FeatureSpec, matched_evidence) pairs found in a sentence."""
    detected: list[tuple[FeatureSpec, str]] = []
    for feature in FEATURE_CATALOGUE:
        for pattern in feature.patterns:
            for match in pattern.finditer(sentence):
                if not _is_negated(sentence, match.start()):
                    detected.append((feature, match.group(0)))
                    break
            else:
                continue
            break
    return detected


def _extract_atomic_constraints(sentence: str) -> list[tuple[str, str, str]]:
    """Extract specific atomic constraints/metrics from a sentence."""
    atomic: list[tuple[str, str, str]] = []
    patterns: list[tuple[re.Pattern[str], str, str]] = [
        (
            re.compile(
                r"\b(\d[\d,]*\s+(?:concurrent\s+|registered\s+|active\s+|daily\s+)?(?:users?|employees?|visitors?|requests?|customers?|patients?|students?|doctors?))\b",
                re.IGNORECASE,
            ),
            "scalability",
            "Support {0}",
        ),
        (
            re.compile(r"\b(\d+\s+(?:HR\s+)?(?:administrators?|admins?|staff|officers?))\b", re.IGNORECASE),
            "functional",
            "Support {0}",
        ),
        (
            re.compile(
                r"\b(within\s+(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)\s*(?:ms|milliseconds?|s|sec|secs|seconds?))\b",
                re.IGNORECASE,
            ),
            "performance",
            "Respond {0}",
        ),
        (
            re.compile(r"\b(web-based|website|mobile(?:\s+phones?|-friendly)?|Android|iOS|desktop(?:\s+computers?)?)\b", re.IGNORECASE),
            "constraint",
            "Platform: {0}",
        ),
        (
            re.compile(r"\b(passwords?\s+must\s+be\s+hashed|hashed\s+passwords?|password\s+hashing)\b", re.IGNORECASE),
            "security",
            "Passwords must be hashed",
        ),
        (
            re.compile(r"\b(HTTPS|encryption|encrypted|2FA|OTP|GDPR|DPDP|role-based\s+access)\b", re.IGNORECASE),
            "security",
            "Security control: {0}",
        ),
        (
            re.compile(r"\b(daily\s+backups?|backups?|retain\s+[^,.]+)\b", re.IGNORECASE),
            "constraint",
            "Data retention: {0}",
        ),
        (
            re.compile(
                r"((?:[$€£₹]|\b(?:USD|EUR|GBP|INR)\b)\s*\d+(?:,\d+)*(?:\.\d+)?(?:\s*(?:lakh|lakhs|crore|crores|million|billion|k|M|B))?)",
                re.IGNORECASE,
            ),
            "constraint",
            "Budget: {0}",
        ),
        (
            re.compile(
                r"\b((?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|eighteen|twenty-four)\s*(?:days?|weeks?|months?|years?)(?:\s+deadline)?|by\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{4}|before\s+the\s+end\s+of\s+the\s+year)\b",
                re.IGNORECASE,
            ),
            "constraint",
            "Timeline: {0}",
        ),
    ]
    for pattern, req_type, template in patterns:
        for match in pattern.finditer(sentence):
            evidence = match.group(1)
            atomic.append((template.format(evidence), req_type, evidence))
    return atomic


def _extract_requirements(
    sentences: list[str],
    classify: ClassifierFn,
) -> tuple[list[dict[str, str]], list[FeatureSpec]]:
    """Extract atomic explicit requirements and track all detected features."""
    requirements: list[dict[str, str]] = []
    seen_req_keys: set[str] = set()
    detected_features: list[FeatureSpec] = []
    seen_feature_ids: set[str] = set()

    def add_requirement(text: str, req_type: str, evidence: str) -> None:
        norm_text = re.sub(r"\s+", " ", text.strip().lower())
        if norm_text in seen_req_keys:
            return
        seen_req_keys.add(norm_text)
        requirements.append(
            {
                "id": f"R{len(requirements) + 1}",
                "text": text,
                "type": req_type,
                "evidence": evidence,
            }
        )

    for sentence in sentences:
        sentence_features = _detect_features_in_sentence(sentence)
        for feature, evidence in sentence_features:
            if feature.id not in seen_feature_ids:
                seen_feature_ids.add(feature.id)
                detected_features.append(feature)
            if feature.id == "submission" and re.search(r"\bleave\s+applications?\b", sentence, re.IGNORECASE):
                add_requirement("Employees can submit leave applications", "functional", sentence)
            else:
                add_requirement(feature.name, "functional", evidence)

        atomic_items = _extract_atomic_constraints(sentence)
        for text, req_type, evidence in atomic_items:
            add_requirement(text, req_type, evidence)

        cls_result = classify(
            sentence,
            candidate_labels=SENTENCE_LABELS,
            multi_label=True,
        )
        labels = cls_result.get("labels", [])
        scores = cls_result.get("scores", [])

        # Pick only the highest-scoring qualifying label if no atomic/feature items were extracted
        # to avoid repeating the same full sentence across multiple categories.
        if not sentence_features and not atomic_items:
            best_label = None
            best_score = 0.0
            for label, score in zip(labels, scores):
                s_val = float(score)
                if s_val >= SENTENCE_THRESHOLD and s_val > best_score:
                    best_score = s_val
                    best_label = str(label)
            if best_label:
                req_type = SENTENCE_LABEL_TO_TYPE.get(best_label)
                if req_type:
                    add_requirement(sentence, req_type, sentence)

    return requirements, detected_features


def _infer_hidden_requirements(
    detected_features: list[FeatureSpec],
) -> tuple[list[dict[str, str]], list[FeatureSpec]]:
    """Infer hidden requirements from detected features, including implications."""
    expanded_features: list[FeatureSpec] = list(detected_features)
    seen_ids: set[str] = {f.id for f in detected_features}

    for feature in detected_features:
        for implied_id in feature.implies:
            if implied_id not in seen_ids and implied_id in FEATURE_BY_ID:
                seen_ids.add(implied_id)
                expanded_features.append(FEATURE_BY_ID[implied_id])

    hidden: list[dict[str, str]] = []
    seen_hidden: set[str] = set()
    for feature in expanded_features:
        for item in feature.hidden_requirements:
            key = item.lower()
            if key in seen_hidden:
                continue
            seen_hidden.add(key)
            hidden.append({"text": item, "because": feature.name})

    return hidden, expanded_features


def _detect_ambiguities(
    trimmed: str,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Find ambiguous phrases with exact Unicode code-point offsets."""
    ambiguities: list[dict[str, Any]] = []
    ambiguity_questions: list[dict[str, str]] = []
    seen_spans: set[tuple[int, int]] = set()

    for spec in AMBIGUITY_LEXICON:
        for match in spec.pattern.finditer(trimmed):
            span = (match.start(), match.end())
            if span in seen_spans:
                continue
            seen_spans.add(span)
            ambiguities.append(
                {
                    "phrase": match.group(0),
                    "start": match.start(),
                    "end": match.end(),
                    "impact": spec.priority,
                    "reason": spec.reason,
                    "measurable_example": spec.measurable_example,
                }
            )
            ambiguity_questions.append(
                {
                    "priority": spec.priority,
                    "topic": spec.topic,
                    "question": spec.question,
                }
            )

    complaint_match = COMPLAINT_PATTERN.search(trimmed)
    application_match = APPLICATION_PATTERN.search(trimmed)
    if complaint_match and application_match:
        span = (application_match.start(), application_match.end())
        if span not in seen_spans:
            seen_spans.add(span)
            ambiguities.append(
                {
                    "phrase": application_match.group(0),
                    "start": application_match.start(),
                    "end": application_match.end(),
                    "impact": "high",
                    "reason": (
                        "Both 'complaint' and 'application' appear in the description, "
                        "which may refer to the same entity or two different workflows."
                    ),
                    "measurable_example": (
                        "Use one consistent term, or define how a complaint differs from an application."
                    ),
                }
            )
            ambiguity_questions.append(
                {
                    "priority": "high",
                    "topic": "terminology",
                    "question": "Do 'complaint' and 'application' refer to the same thing or two different workflows?",
                }
            )

    ambiguities.sort(key=lambda item: (item["start"], item["end"]))
    return ambiguities, ambiguity_questions


def _detect_missing(trimmed: str) -> tuple[list[dict[str, str]], set[str]]:
    """Evaluate missing-information topics against concrete evidence patterns."""
    missing: list[dict[str, str]] = []
    present_topics: set[str] = set()

    for spec in MISSING_TOPICS:
        if any(pattern.search(trimmed) for pattern in spec.evidence_patterns):
            present_topics.add(spec.topic)
        else:
            missing.append(
                {
                    "topic": spec.topic,
                    "label": spec.label,
                    "severity": spec.severity,
                    "why": spec.why,
                }
            )

    return missing, present_topics


def _detect_risks(
    trimmed: str,
    expanded_features: list[FeatureSpec],
    ambiguities: list[dict[str, Any]],
    present_topics: set[str],
) -> list[dict[str, str]]:
    """Apply the seven technical risk rules without duplicates."""
    feature_ids = {f.id for f in expanded_features}
    ambiguity_phrases = {a["phrase"].lower() for a in ambiguities}
    risks: list[dict[str, str]] = []

    if ("registration" in feature_ids or PERSONAL_DATA_PATTERN.search(trimmed)) and (
        "security" not in present_topics
    ):
        risks.append(
            {
                "title": "Personal data exposure",
                "level": "high",
                "reason": "User registration or personal data is present without concrete security controls.",
            }
        )

    if any(p in ambiguity_phrases for p in ("large number", "scalable")) and (
        "scale" not in present_topics
    ):
        risks.append(
            {
                "title": "Capacity cannot be planned",
                "level": "high",
                "reason": "Vague scale expectations ('large number' or 'scalable') are stated without concrete user or request numbers.",
            }
        )

    if "uploads" in feature_ids:
        risks.append(
            {
                "title": "Malicious files",
                "level": "high",
                "reason": "File upload functionality introduces risks of malware, oversized files, and unsafe file types.",
            }
        )

    if "payments" in feature_ids:
        risks.append(
            {
                "title": "Fraud and compliance",
                "level": "high",
                "reason": "Payment processing requires fraud prevention, PCI compliance, and failure/refund handling.",
            }
        )

    if "submission" in feature_ids:
        risks.append(
            {
                "title": "Spam and abuse",
                "level": "medium",
                "reason": "Public submission forms are exposed to automated spam, duplicate entries, and abuse.",
            }
        )

    if "tracking" in feature_ids:
        risks.append(
            {
                "title": "One user seeing another's records",
                "level": "high",
                "reason": "Status tracking requires strict ownership checks so users cannot access other users' records.",
            }
        )

    if "timeline" not in present_topics or "budget" not in present_topics:
        risks.append(
            {
                "title": "Scope creep",
                "level": "medium",
                "reason": "Missing timeline or budget constraints increase the risk of uncontrolled scope expansion.",
            }
        )

    return risks


def _build_questions(
    ambiguity_questions: list[dict[str, str]],
    missing: list[dict[str, str]],
    expanded_features: list[FeatureSpec],
) -> list[dict[str, str]]:
    """Collect, deduplicate by topic (preferring ambiguity wording), sort, and cap."""
    by_topic: dict[str, dict[str, str]] = {}

    for q in ambiguity_questions:
        topic = q["topic"]
        if topic not in by_topic:
            by_topic[topic] = dict(q)

    missing_question_by_topic = {spec.topic: spec.question for spec in MISSING_TOPICS}
    for item in missing:
        topic = item["topic"]
        if topic not in by_topic:
            by_topic[topic] = {
                "priority": item["severity"],
                "topic": topic,
                "question": missing_question_by_topic[topic],
            }

    for feature in expanded_features:
        for q in feature.questions:
            topic = q["topic"]
            if topic not in by_topic:
                by_topic[topic] = dict(q)

    questions = sorted(
        by_topic.values(),
        key=lambda q: PRIORITY_ORDER.get(q["priority"], 99),
    )
    return questions[:MAX_QUESTIONS]


def _calculate_readiness_score(
    missing: list[dict[str, str]],
    ambiguities: list[dict[str, Any]],
) -> int:
    """Compute the 0-100 heuristic readiness score."""
    high_missing = sum(1 for m in missing if m["severity"] == "high")
    medium_missing = sum(1 for m in missing if m["severity"] == "medium")
    low_missing = sum(1 for m in missing if m["severity"] == "low")

    raw_score = (
        100
        - 6 * high_missing
        - 3 * medium_missing
        - 1 * low_missing
        - 5 * len(ambiguities)
    )
    return max(0, min(100, raw_score))


def analyze(description: str, classify: ClassifierFn) -> dict[str, Any]:
    """Analyze a software project description and return structured findings."""
    trimmed, sentences = _preprocess(description)
    domain = _classify_domain(trimmed, classify)
    requirements, detected_features = _extract_requirements(sentences, classify)
    hidden_requirements, expanded_features = _infer_hidden_requirements(detected_features)
    ambiguities, ambiguity_questions = _detect_ambiguities(trimmed)
    missing, present_topics = _detect_missing(trimmed)
    risks = _detect_risks(trimmed, expanded_features, ambiguities, present_topics)
    questions = _build_questions(ambiguity_questions, missing, expanded_features)
    readiness_score = _calculate_readiness_score(missing, ambiguities)

    return {
        "domain": domain,
        "requirements": requirements,
        "hidden_requirements": hidden_requirements,
        "missing": missing,
        "ambiguities": ambiguities,
        "risks": risks,
        "questions": questions,
        "readiness_score": readiness_score,
        "summary": {
            "requirements": len(requirements),
            "missing": len(missing),
            "ambiguities": len(ambiguities),
            "questions": len(questions),
        },
    }
