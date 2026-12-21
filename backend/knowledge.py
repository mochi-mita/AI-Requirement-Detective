"""Curated NLP knowledge base for AI Requirement Detective.

Contains classification labels and thresholds, the feature catalogue,
ambiguity lexicon, missing-information checklist, risk definitions, and
question templates.
"""

from dataclasses import dataclass
import re

# ---------------------------------------------------------------------------
# Zero-shot classification configuration
# ---------------------------------------------------------------------------

SENTENCE_LABELS: list[str] = [
    "a feature the system must provide",
    "performance",
    "security",
    "scalability",
    "usability",
    "a budget, deadline or technology constraint",
]

SENTENCE_LABEL_TO_TYPE: dict[str, str] = {
    "a feature the system must provide": "functional",
    "performance": "performance",
    "security": "security",
    "scalability": "scalability",
    "usability": "usability",
    "a budget, deadline or technology constraint": "constraint",
}

SENTENCE_THRESHOLD: float = 0.60

DOMAIN_LABELS: list[str] = [
    "complaint or service portal",
    "online shopping",
    "booking system",
    "education platform",
    "healthcare system",
    "human resources management",
    "inventory management",
    "project management",
    "finance application",
    "other software",
]

DOMAIN_THRESHOLD: float = 0.40
DEFAULT_DOMAIN: str = "other software"

MAX_QUESTIONS: int = 12
PRIORITY_ORDER: dict[str, int] = {"high": 0, "medium": 1, "low": 2}

# Matches negation words directly preceding a feature trigger.
NEGATION_PREFIX_PATTERN: re.Pattern[str] = re.compile(
    r"\b(?:no|not|without|cannot|can't|won't|never|do\s+not|don't|does\s+not|doesn't)\s+$",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Feature catalogue
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FeatureSpec:
    """Definition of a detectable software feature and its implications."""

    id: str
    name: str
    patterns: tuple[re.Pattern[str], ...]
    hidden_requirements: tuple[str, ...]
    questions: tuple[dict[str, str], ...]
    implies: tuple[str, ...] = ()


FEATURE_CATALOGUE: tuple[FeatureSpec, ...] = (
    FeatureSpec(
        id="registration",
        name="User registration",
        patterns=(
            re.compile(r"\bregister(?:ing|ed|s)?\b", re.IGNORECASE),
            re.compile(r"\bsign\s+up\b", re.IGNORECASE),
            re.compile(r"\bcreate\s+(?:an?\s+)?account\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Email or phone verification",
            "Password reset",
            "Duplicate account handling",
            "Privacy consent",
        ),
        questions=(
            {
                "priority": "high",
                "topic": "registration",
                "question": "How should users verify their identity during registration (email, phone OTP, or both)?",
            },
        ),
        implies=("login",),
    ),
    FeatureSpec(
        id="login",
        name="User login",
        patterns=(
            re.compile(r"\blog\s*in\b", re.IGNORECASE),
            re.compile(r"\bsign\s*in\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Session expiry",
            "Failed attempt limits",
        ),
        questions=(
            {
                "priority": "medium",
                "topic": "login",
                "question": "What session timeout and failed login lockout rules should apply?",
            },
        ),
    ),
    FeatureSpec(
        id="submission",
        name="Complaint or request submission",
        patterns=(
            re.compile(r"\bsubmit(?:ting|ted|s)?\b", re.IGNORECASE),
            re.compile(r"\bfile\s+(?:a\s+)?(?:complaint|request|claim|ticket)\b", re.IGNORECASE),
            re.compile(r"\blodge\b", re.IGNORECASE),
            re.compile(r"\braise\s+(?:a\s+)?(?:complaint|request)\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Input validation",
            "Unique reference number",
            "Attachment rules",
            "Spam protection",
        ),
        questions=(
            {
                "priority": "medium",
                "topic": "submission",
                "question": "What fields, attachment types, and spam protections are needed for submissions?",
            },
        ),
    ),
    FeatureSpec(
        id="tracking",
        name="Status tracking",
        patterns=(
            re.compile(r"\btrack(?:ing|ed|s)?\b", re.IGNORECASE),
            re.compile(r"\bstatus\s+of\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Status workflow",
            "Staff dashboard to update status",
            "Status history",
            "Access limited to the record owner",
        ),
        questions=(
            {
                "priority": "high",
                "topic": "tracking",
                "question": "What are the exact status stages and who is allowed to view or update each record?",
            },
        ),
    ),
    FeatureSpec(
        id="payments",
        name="Online payments",
        patterns=(
            re.compile(r"\bpay(?:ing|s)?\b", re.IGNORECASE),
            re.compile(r"\bpayments?\b", re.IGNORECASE),
            re.compile(r"\bcheckout\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Payment gateway",
            "Refunds",
            "Failed payment handling",
            "Receipts",
        ),
        questions=(
            {
                "priority": "high",
                "topic": "payments",
                "question": "Which payment gateways, currencies, and refund rules must be supported?",
            },
        ),
    ),
    FeatureSpec(
        id="uploads",
        name="File uploads",
        patterns=(
            re.compile(r"\bupload(?:ing|ed|s)?\b", re.IGNORECASE),
            re.compile(r"\battach(?:ing|ed|ments?|s)?\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "File type and size limits",
            "Malware scanning",
            "Storage",
        ),
        questions=(
            {
                "priority": "high",
                "topic": "uploads",
                "question": "What file formats and maximum file sizes should be allowed for uploads?",
            },
        ),
    ),
    FeatureSpec(
        id="search",
        name="Search and filtering",
        patterns=(
            re.compile(r"\bsearch(?:ing|ed|es)?\b", re.IGNORECASE),
            re.compile(r"\bfilter(?:ing|ed|s)?\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Pagination",
            "Indexing",
        ),
        questions=(
            {
                "priority": "low",
                "topic": "search",
                "question": "Which fields should be searchable or filterable, and how should results be paginated?",
            },
        ),
    ),
    FeatureSpec(
        id="notifications",
        name="Notifications",
        patterns=(
            re.compile(r"\bnotif(?:y|ying|ied|ications?)\b", re.IGNORECASE),
            re.compile(r"\bemail\s+alerts?\b", re.IGNORECASE),
            re.compile(r"\bsms\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Delivery failures",
            "Opt-out",
        ),
        questions=(
            {
                "priority": "low",
                "topic": "notifications",
                "question": "Which events should trigger notifications, and how should opt-out or delivery failures be handled?",
            },
        ),
    ),
    FeatureSpec(
        id="admin",
        name="Admin management",
        patterns=(
            re.compile(r"\badmin(?:istrators?|s)?\b", re.IGNORECASE),
            re.compile(r"\bdashboard\b", re.IGNORECASE),
            re.compile(r"\bmanage\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Roles and permissions",
            "Audit log",
        ),
        questions=(
            {
                "priority": "medium",
                "topic": "admin",
                "question": "What administrative actions and audit logging are required?",
            },
        ),
    ),
    FeatureSpec(
        id="booking",
        name="Booking and appointments",
        patterns=(
            re.compile(r"\bbook(?:ing|ed|s)?\b", re.IGNORECASE),
            re.compile(r"\bappointments?\b", re.IGNORECASE),
            re.compile(r"\breserv(?:e|ing|ed|ations?)\b", re.IGNORECASE),
        ),
        hidden_requirements=(
            "Double-booking prevention",
            "Cancellation",
            "Time zones",
        ),
        questions=(
            {
                "priority": "high",
                "topic": "booking",
                "question": "What cancellation rules, time zone handling, and capacity limits apply to bookings?",
            },
        ),
    ),
    FeatureSpec(
        id="browsing",
        name="Product browsing",
        patterns=(
            re.compile(r"\bbrows(?:e|ing)\s+(?:products|items|catalog(?:ue)?)\b", re.IGNORECASE),
        ),
        hidden_requirements=("Product detail pages", "Pagination"),
        questions=(),
    ),
    FeatureSpec(
        id="cart",
        name="Shopping cart",
        patterns=(
            re.compile(r"\bshopping\s+cart\b", re.IGNORECASE),
            re.compile(r"\badd\s+(?:products|items)\s+to\s+(?:their\s+)?cart\b", re.IGNORECASE),
        ),
        hidden_requirements=("Cart persistence", "Quantity updates"),
        questions=(),
    ),
    FeatureSpec(
        id="orders",
        name="Order placement",
        patterns=(
            re.compile(r"\bplace\s+orders?\b", re.IGNORECASE),
        ),
        hidden_requirements=("Order confirmation", "Order cancellation rules"),
        questions=(),
    ),
    FeatureSpec(
        id="order_history",
        name="Customer order history",
        patterns=(
            re.compile(r"\border\s+history\b", re.IGNORECASE),
        ),
        hidden_requirements=("Order invoice download",),
        questions=(),
    ),
    FeatureSpec(
        id="categories",
        name="Product category management",
        patterns=(
            re.compile(r"\b(?:multiple\s+)?product\s+categor(?:y|ies)\b", re.IGNORECASE),
        ),
        hidden_requirements=("Category hierarchy",),
        questions=(),
    ),
    FeatureSpec(
        id="prescriptions",
        name="Prescription viewing",
        patterns=(re.compile(r"\bprescriptions?\b", re.IGNORECASE),),
        hidden_requirements=("Prescription history",),
        questions=(),
    ),
    FeatureSpec(
        id="medical_records",
        name="Medical records management",
        patterns=(re.compile(r"\b(?:medical|patient)\s+records?\b", re.IGNORECASE),),
        hidden_requirements=("Access audit trail", "Record retention"),
        questions=(),
    ),
    FeatureSpec(
        id="course_enrolment",
        name="Course enrolment",
        patterns=(re.compile(r"\benrol(?:l)?\s+in\s+courses?\b", re.IGNORECASE),),
        hidden_requirements=("Enrolment confirmation",),
        questions=(),
    ),
    FeatureSpec(
        id="lectures",
        name="Recorded lectures",
        patterns=(re.compile(r"\brecorded\s+lectures?\b", re.IGNORECASE),),
        hidden_requirements=("Video streaming",),
        questions=(),
    ),
    FeatureSpec(
        id="study_materials",
        name="Study material downloads",
        patterns=(re.compile(r"\bstudy\s+materials?\b", re.IGNORECASE),),
        hidden_requirements=("Download access control",),
        questions=(),
    ),
    FeatureSpec(
        id="examinations",
        name="Online examinations and results",
        patterns=(
            re.compile(r"\bonline\s+examinations?\b", re.IGNORECASE),
            re.compile(r"\bexamination\s+results?\b", re.IGNORECASE),
        ),
        hidden_requirements=("Timed submission", "Grade publishing"),
        questions=(),
    ),
    FeatureSpec(
        id="account_balance",
        name="Account balance viewing",
        patterns=(re.compile(r"\baccount\s+balances?\b", re.IGNORECASE),),
        hidden_requirements=("Real-time balance sync",),
        questions=(),
    ),
    FeatureSpec(
        id="money_transfer",
        name="Money transfers",
        patterns=(re.compile(r"\btransfer\s+money\b", re.IGNORECASE),),
        hidden_requirements=("Transfer limits", "Two-factor confirmation"),
        questions=(),
    ),
    FeatureSpec(
        id="statements",
        name="Transaction statements",
        patterns=(re.compile(r"\btransaction\s+statements?\b", re.IGNORECASE),),
        hidden_requirements=("PDF/CSV export",),
        questions=(),
    ),
    FeatureSpec(
        id="beneficiaries",
        name="Beneficiary management",
        patterns=(re.compile(r"\bbeneficiar(?:y|ies)\b", re.IGNORECASE),),
        hidden_requirements=("Beneficiary verification",),
        questions=(),
    ),
    FeatureSpec(
        id="salary_slips",
        name="Salary slip viewing",
        patterns=(re.compile(r"\bsalary\s+slips?\b", re.IGNORECASE),),
        hidden_requirements=("PDF download",),
        questions=(),
    ),
    FeatureSpec(
        id="leave_management",
        name="Leave application and approval",
        patterns=(
            re.compile(r"\bapply\s+for\s+leave\b", re.IGNORECASE),
            re.compile(r"\bapprove\s+leave\s+requests?\b", re.IGNORECASE),
        ),
        hidden_requirements=("Leave balance tracking",),
        questions=(),
    ),
    FeatureSpec(
        id="attendance",
        name="Attendance tracking",
        patterns=(re.compile(r"\bcheck\s+attendance\b", re.IGNORECASE),),
        hidden_requirements=("Attendance history",),
        questions=(),
    ),
    FeatureSpec(
        id="reports",
        name="Report generation",
        patterns=(re.compile(r"\bgenerate\s+reports?\b", re.IGNORECASE),),
        hidden_requirements=("Export formats",),
        questions=(),
    ),
)

FEATURE_BY_ID: dict[str, FeatureSpec] = {f.id: f for f in FEATURE_CATALOGUE}


# ---------------------------------------------------------------------------
# Ambiguity lexicon
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AmbiguitySpec:
    """Definition of an ambiguous phrase and its measurable alternative."""

    pattern: re.Pattern[str]
    topic: str
    priority: str
    reason: str
    question: str
    measurable_example: str


AMBIGUITY_LEXICON: tuple[AmbiguitySpec, ...] = (
    AmbiguitySpec(
        pattern=re.compile(r"\bfast\b", re.IGNORECASE),
        topic="performance",
        priority="high",
        reason="The term 'fast' does not specify an acceptable response or load time.",
        question="What page load and response times are acceptable?",
        measurable_example="95% of requests finish within 500 ms.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bquick\b", re.IGNORECASE),
        topic="performance",
        priority="high",
        reason="The term 'quick' is subjective and lacks a measurable latency target.",
        question="What page load and response times are acceptable?",
        measurable_example="Pages load within 2 seconds on a standard broadband connection.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bresponsive\b", re.IGNORECASE),
        topic="performance",
        priority="medium",
        reason="'Responsive' can mean either fast UI feedback or mobile-friendly layout.",
        question="Does 'responsive' refer to mobile screen layouts, UI latency, or both?",
        measurable_example="UI interactions respond within 100 ms and layouts adapt from 360 px to 1440 px.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bsecure\b", re.IGNORECASE),
        topic="security",
        priority="high",
        reason="The term 'secure' does not specify which data is sensitive or which controls apply.",
        question="What data is sensitive and which rules apply?",
        measurable_example="Hashed passwords, HTTPS and role-based access.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bsafe\b", re.IGNORECASE),
        topic="security",
        priority="high",
        reason="The term 'safe' does not define specific security, privacy, or safety requirements.",
        question="What data is sensitive and which rules apply?",
        measurable_example="All personal data encrypted in transit (TLS 1.3) and at rest (AES-256).",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\blarge\s+number\b", re.IGNORECASE),
        topic="scale",
        priority="high",
        reason="'Large number' does not state expected registered or concurrent user counts.",
        question="How many registered and concurrent users are expected?",
        measurable_example="50,000 registered users and 1,000 concurrent users.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bmany\s+users\b", re.IGNORECASE),
        topic="scale",
        priority="high",
        reason="'Many users' does not quantify peak concurrency or total user volume.",
        question="How many registered and concurrent users are expected?",
        measurable_example="10,000 monthly active users and 250 concurrent requests per second.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bscalable\b", re.IGNORECASE),
        topic="scale",
        priority="high",
        reason="'Scalable' does not define the growth target or load threshold.",
        question="What user or traffic growth must the system handle over the next 12 months?",
        measurable_example="Scale from 1,000 to 50,000 daily users without downtime.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\buser-friendly\b", re.IGNORECASE),
        topic="usability",
        priority="medium",
        reason="'User-friendly' is subjective and needs concrete usability criteria.",
        question="What usability or accessibility standards must the interface meet?",
        measurable_example="New users can complete registration in under 2 minutes; WCAG 2.1 AA.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\beasy\s+to\s+use\b", re.IGNORECASE),
        topic="usability",
        priority="medium",
        reason="'Easy to use' does not define target user personas or task completion goals.",
        question="Who are the primary users and what tasks must be effortless for them?",
        measurable_example="First-time users can submit a request in 3 steps or fewer.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bsimple\b", re.IGNORECASE),
        topic="usability",
        priority="low",
        reason="'Simple' is subjective and may conflict with required workflow steps.",
        question="Which steps or fields should be kept minimal for users?",
        measurable_example="Single-page form with no more than 5 required fields.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bmodern\b", re.IGNORECASE),
        topic="ui_design",
        priority="low",
        reason="'Modern' does not specify visual style, browser support, or UI guidelines.",
        question="Are there brand guidelines, design systems, or reference sites to follow?",
        measurable_example="Supports latest 2 versions of Chrome, Safari, Firefox, and Edge.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\battractive\b", re.IGNORECASE),
        topic="ui_design",
        priority="low",
        reason="'Attractive' is subjective without brand or design references.",
        question="What visual design references or brand assets should be used?",
        measurable_example="Follows the client's brand colour palette and typography guide.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bpremium\b", re.IGNORECASE),
        topic="ui_design",
        priority="low",
        reason="'Premium' does not clarify whether it refers to visual polish or paid tiers.",
        question="Does 'premium' refer to visual design quality or a paid subscription tier?",
        measurable_example="Includes a paid tier at $19/month with priority support.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\breliable\b", re.IGNORECASE),
        topic="reliability",
        priority="high",
        reason="'Reliable' does not state an uptime SLA or recovery target.",
        question="What uptime percentage and recovery time are required?",
        measurable_example="99.9% monthly uptime with automated daily backups.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\brobust\b", re.IGNORECASE),
        topic="reliability",
        priority="medium",
        reason="'Robust' does not define fault tolerance or error-handling expectations.",
        question="How should the system behave when external services or networks fail?",
        measurable_example="Retries failed external calls 3 times and logs errors without data loss.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\befficient\b", re.IGNORECASE),
        topic="performance",
        priority="medium",
        reason="'Efficient' does not specify whether it targets speed, cost, or resource usage.",
        question="What resource, cost, or time efficiency target should be met?",
        measurable_example="Processes 1,000 records per minute within 512 MB RAM.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\breal-time\b", re.IGNORECASE),
        topic="performance",
        priority="high",
        reason="'Real-time' can mean sub-second streaming or periodic polling.",
        question="What maximum delay is acceptable for updates to appear?",
        measurable_example="Status updates appear within 2 seconds without page refresh.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bsoon\b", re.IGNORECASE),
        topic="timeline",
        priority="high",
        reason="'Soon' does not provide a target launch date or milestone.",
        question="What is the target launch date or delivery deadline?",
        measurable_example="MVP delivered within 8 weeks of kickoff.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\basap\b", re.IGNORECASE),
        topic="timeline",
        priority="high",
        reason="'ASAP' is not an actionable delivery schedule.",
        question="What is the target launch date or delivery deadline?",
        measurable_example="Beta release by 2026-06-30.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bcheap\b", re.IGNORECASE),
        topic="budget",
        priority="medium",
        reason="'Cheap' does not define a budget ceiling or hosting cost limit.",
        question="What is the available budget for development and monthly hosting?",
        measurable_example="Monthly hosting cost under $50/month.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\baffordable\b", re.IGNORECASE),
        topic="budget",
        priority="medium",
        reason="'Affordable' does not state a concrete budget range.",
        question="What is the available budget for development and ongoing operations?",
        measurable_example="Total project budget between $10,000 and $15,000.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\betc\.?(?=\s|$|[,;!?])", re.IGNORECASE),
        topic="scope",
        priority="medium",
        reason="'etc.' leaves the list of required items open-ended.",
        question="What are all the specific items covered by 'etc.'?",
        measurable_example="Explicitly list every supported document type or feature.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\band\s+so\s+on\b", re.IGNORECASE),
        topic="scope",
        priority="medium",
        reason="'And so on' leaves requirements incomplete and open to interpretation.",
        question="Can you provide the complete list of items instead of 'and so on'?",
        measurable_example="Enumerate all required fields and statuses explicitly.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bsome\b", re.IGNORECASE),
        topic="scope",
        priority="low",
        reason="'Some' is vague when describing quantities or subsets of features.",
        question="Exactly which items or how many are needed?",
        measurable_example="Specify the exact count or list of items.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bvarious\b", re.IGNORECASE),
        topic="scope",
        priority="low",
        reason="'Various' does not enumerate the exact types or categories required.",
        question="Which specific types or categories must be supported?",
        measurable_example="Support PDF, PNG, and DOCX formats.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bas\s+needed\b", re.IGNORECASE),
        topic="scope",
        priority="medium",
        reason="'As needed' does not define the trigger or condition for the behaviour.",
        question="Under what exact conditions should this behaviour occur?",
        measurable_example="Trigger email alerts whenever a ticket remains open for 48 hours.",
    ),
    AmbiguitySpec(
        pattern=re.compile(r"\bif\s+possible\b", re.IGNORECASE),
        topic="scope",
        priority="low",
        reason="'If possible' leaves priority unclear (must-have vs nice-to-have).",
        question="Is this feature a mandatory requirement or an optional nice-to-have?",
        measurable_example="Classified as 'Should Have' for Phase 2 release.",
    ),
)

COMPLAINT_PATTERN: re.Pattern[str] = re.compile(r"\bcomplaints?\b", re.IGNORECASE)
APPLICATION_PATTERN: re.Pattern[str] = re.compile(r"\bapplications?\b", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Missing information checklist
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MissingTopicSpec:
    """Definition of a checklist topic and its concrete evidence patterns."""

    topic: str
    label: str
    severity: str
    why: str
    question: str
    evidence_patterns: tuple[re.Pattern[str], ...]


MISSING_TOPICS: tuple[MissingTopicSpec, ...] = (
    MissingTopicSpec(
        topic="user_roles",
        label="User roles",
        severity="high",
        why="No distinct user roles or permissions (such as admin or staff) are specified.",
        question="Which user roles exist in the system and what can each role do?",
        evidence_patterns=(
            re.compile(
                r"\b(?:admin|administrators?|staff|officer|role|roles|doctors?|teachers?|instructors?|students?|patients?|employees?|customers?)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    MissingTopicSpec(
        topic="performance",
        label="Performance target",
        severity="high",
        why="No concrete response time or latency target (e.g. in ms or seconds) is specified.",
        question="What page load and response times are acceptable?",
        evidence_patterns=(
            re.compile(
                r"\b(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)\s*(?:ms|milliseconds?|s|sec|secs|seconds?)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    MissingTopicSpec(
        topic="scale",
        label="Scale",
        severity="high",
        why="No concrete user, visitor, or request volume is specified.",
        question="How many registered and concurrent users are expected?",
        evidence_patterns=(
            re.compile(
                r"\b\d[\d,]*\s+(?:concurrent\s+|registered\s+|active\s+|daily\s+)?(?:users?|visitors?|requests?|customers?|patients?|students?|employees?|doctors?)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    MissingTopicSpec(
        topic="security",
        label="Security and privacy",
        severity="high",
        why="No concrete security or privacy controls (such as HTTPS, encryption, 2FA, or GDPR) are specified.",
        question="What data is sensitive and which security or privacy rules apply?",
        evidence_patterns=(
            re.compile(
                r"\b(?:encryption|encrypted|https|otp|2fa|gdpr|dpdp|role-based)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    MissingTopicSpec(
        topic="timeline",
        label="Timeline",
        severity="high",
        why="No delivery deadline or project timeline has been specified.",
        question="What is the target launch date or delivery timeline?",
        evidence_patterns=(
            re.compile(r"\b(?:deadline|date)\b", re.IGNORECASE),
            re.compile(
                r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|eighteen|twenty-four)\s*(?:days?|weeks?|months?|years?)\b",
                re.IGNORECASE,
            ),
            re.compile(
                r"\b(?:by\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{4}|before\s+the\s+end\s+of\s+the\s+year)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    MissingTopicSpec(
        topic="platform",
        label="Platform",
        severity="medium",
        why="No target platform (web, mobile, iOS, Android, desktop) is specified.",
        question="Which platforms and devices must the application support?",
        evidence_patterns=(
            re.compile(r"\b(?:web|website|android|ios|mobile|desktop)\b", re.IGNORECASE),
        ),
    ),
    MissingTopicSpec(
        topic="budget",
        label="Budget",
        severity="medium",
        why="No project budget or cost constraint is mentioned.",
        question="What is the available budget for development and hosting?",
        evidence_patterns=(
            re.compile(r"\bbudget\b", re.IGNORECASE),
            re.compile(r"(?:[$€£₹]|\b(?:USD|EUR|GBP|INR)\b)\s*\d[\d,]*(?:\.\d+)?", re.IGNORECASE),
        ),
    ),
    MissingTopicSpec(
        topic="integrations",
        label="Integrations",
        severity="medium",
        why="No external integrations, APIs, or third-party services are mentioned.",
        question="Does the system need to integrate with any external APIs or third-party services?",
        evidence_patterns=(
            re.compile(r"\b(?:integrate|integration|integrations|api|apis|gateway|third-party)\b", re.IGNORECASE),
        ),
    ),
    MissingTopicSpec(
        topic="hosting",
        label="Hosting",
        severity="medium",
        why="No hosting environment or infrastructure preference is specified.",
        question="Where will the application be hosted (cloud provider, on-premise, or managed)?",
        evidence_patterns=(
            re.compile(r"\b(?:host|hosted|hosting|cloud|aws|azure|server|servers)\b", re.IGNORECASE),
        ),
    ),
    MissingTopicSpec(
        topic="data_retention",
        label="Data retention and backup",
        severity="medium",
        why="No data backup or retention policy is mentioned.",
        question="How long should data be retained and what backup schedule is required?",
        evidence_patterns=(
            re.compile(r"\b(?:backup|backups|retain|retention)\b", re.IGNORECASE),
        ),
    ),
    MissingTopicSpec(
        topic="languages_accessibility",
        label="Languages and accessibility",
        severity="low",
        why="No language support or accessibility requirements (such as WCAG) are mentioned.",
        question="Which languages must be supported and are there accessibility standards like WCAG?",
        evidence_patterns=(
            re.compile(
                r"\b(?:multilingual|accessibility|wcag|english|hindi|bengali|spanish|french|german)\b",
                re.IGNORECASE,
            ),
        ),
    ),
)

PERSONAL_DATA_PATTERN: re.Pattern[str] = re.compile(
    r"\b(?:personal\s+data|user\s+data|profile|profiles|email|phone|address)\b",
    re.IGNORECASE,
)
