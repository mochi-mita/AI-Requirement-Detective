"""Automated tests for the rule-based and hybrid analyzer (Phase 2)."""

import pytest

from analyzer import analyze
from knowledge import DOMAIN_LABELS, PRIORITY_ORDER

SAMPLE_INPUT = (
    "We need a website where people can register, submit complaints and track "
    "their applications. It should be fast, secure and support a large number of users."
)


@pytest.fixture
def fake_classify():
    """Return a deterministic fake zero-shot classifier for testing."""

    def _classify(text: str, candidate_labels: list[str], multi_label: bool = False):
        if not multi_label and candidate_labels == DOMAIN_LABELS:
            return {
                "labels": ["complaint or service portal", "other software"],
                "scores": [0.81, 0.12],
            }
        return {
            "labels": ["a feature the system must provide", "performance"],
            "scores": [0.85, 0.25],
        }

    return _classify


# ---------------------------------------------------------------------------
# Mandatory tests from IMPLEMENTATION_PLAN.md (1-8)
# ---------------------------------------------------------------------------


def test_sample_input_detects_registration_submission_tracking(fake_classify):
    result = analyze(SAMPLE_INPUT, fake_classify)
    req_texts = {r["text"] for r in result["requirements"]}
    assert "User registration" in req_texts
    assert "Complaint or request submission" in req_texts
    assert "Status tracking" in req_texts


def test_sample_input_flags_ambiguities_and_mismatch(fake_classify):
    result = analyze(SAMPLE_INPUT, fake_classify)
    phrases = {a["phrase"].lower() for a in result["ambiguities"]}
    assert "fast" in phrases
    assert "secure" in phrases
    assert "large number" in phrases
    assert "applications" in phrases


def test_sample_input_reports_timeline_budget_scale_missing(fake_classify):
    result = analyze(SAMPLE_INPUT, fake_classify)
    missing_topics = {m["topic"] for m in result["missing"]}
    assert "timeline" in missing_topics
    assert "budget" in missing_topics
    assert "scale" in missing_topics


def test_concrete_performance_and_scale_marked_present(fake_classify):
    text = "The system responds within 2 seconds for 500 users on the web."
    result = analyze(text, fake_classify)
    missing_topics = {m["topic"] for m in result["missing"]}
    assert "performance" not in missing_topics
    assert "scale" not in missing_topics


def test_negated_payment_does_not_detect_payments(fake_classify):
    text = "No payment is required for this community portal."
    result = analyze(text, fake_classify)
    req_texts = {r["text"] for r in result["requirements"]}
    assert "Online payments" not in req_texts


def test_breakfast_menu_does_not_flag_fast(fake_classify):
    text = "The application displays a daily breakfast menu for guests."
    result = analyze(text, fake_classify)
    phrases = {a["phrase"].lower() for a in result["ambiguities"]}
    assert "fast" not in phrases


def test_ambiguity_offsets_reproduce_exact_phrase(fake_classify):
    result = analyze(SAMPLE_INPUT, fake_classify)
    assert result["ambiguities"]
    for amb in result["ambiguities"]:
        assert SAMPLE_INPUT[amb["start"] : amb["end"]] == amb["phrase"]


def test_input_under_20_chars_raises_value_error(fake_classify):
    with pytest.raises(ValueError):
        analyze("Too short.", fake_classify)


# ---------------------------------------------------------------------------
# Additional validation, preprocessing, and inference tests (9-30)
# ---------------------------------------------------------------------------


def test_input_exceeding_5000_chars_rejected(fake_classify):
    with pytest.raises(ValueError):
        analyze("a" * 5001, fake_classify)


def test_leading_and_trailing_whitespace_is_trimmed(fake_classify):
    padded = f"   {SAMPLE_INPUT}   \n"
    result = analyze(padded, fake_classify)
    for amb in result["ambiguities"]:
        assert SAMPLE_INPUT[amb["start"] : amb["end"]] == amb["phrase"]


def test_registration_infers_login_and_hidden_requirements(fake_classify):
    text = "Users must be able to register on the website."
    result = analyze(text, fake_classify)
    hidden_texts = {h["text"] for h in result["hidden_requirements"]}
    assert "Password reset" in hidden_texts
    assert "Session expiry" in hidden_texts
    assert "Failed attempt limits" in hidden_texts


def test_duplicate_hidden_requirements_are_removed(fake_classify):
    text = "Users can register and then log in to their account."
    result = analyze(text, fake_classify)
    hidden_texts = [h["text"] for h in result["hidden_requirements"]]
    assert len(hidden_texts) == len(set(hidden_texts))


def test_positive_features_detected_when_another_is_negated(fake_classify):
    text = "No payment is required, but users can register and upload documents."
    result = analyze(text, fake_classify)
    req_texts = {r["text"] for r in result["requirements"]}
    assert "Online payments" not in req_texts
    assert "User registration" in req_texts
    assert "File uploads" in req_texts


def test_personal_data_without_security_triggers_risk(fake_classify):
    text = "Users can register with their email and phone on the website."
    result = analyze(text, fake_classify)
    risk_titles = {r["title"] for r in result["risks"]}
    assert "Personal data exposure" in risk_titles


def test_uploads_trigger_malicious_files_risk(fake_classify):
    text = "Users can upload supporting documents to their profile."
    result = analyze(text, fake_classify)
    risk_titles = {r["title"] for r in result["risks"]}
    assert "Malicious files" in risk_titles


def test_payments_trigger_fraud_and_compliance_risk(fake_classify):
    text = "Customers can complete checkout and make a payment online."
    result = analyze(text, fake_classify)
    risk_titles = {r["title"] for r in result["risks"]}
    assert "Fraud and compliance" in risk_titles


def test_submission_triggers_spam_and_abuse_risk(fake_classify):
    text = "Visitors can submit a complaint through the public form."
    result = analyze(text, fake_classify)
    risk_titles = {r["title"] for r in result["risks"]}
    assert "Spam and abuse" in risk_titles


def test_tracking_triggers_cross_user_access_risk(fake_classify):
    text = "Applicants can track the status of their submitted request."
    result = analyze(text, fake_classify)
    risk_titles = {r["title"] for r in result["risks"]}
    assert "One user seeing another's records" in risk_titles


def test_missing_timeline_or_budget_triggers_scope_creep(fake_classify):
    text = "We need a web portal where users can search records."
    result = analyze(text, fake_classify)
    risk_titles = {r["title"] for r in result["risks"]}
    assert "Scope creep" in risk_titles


def test_domain_confidence_below_040_returns_other_software():
    def low_conf_classify(text, candidate_labels, multi_label=False):
        if not multi_label:
            return {"labels": ["online shopping"], "scores": [0.35]}
        return {"labels": ["a feature the system must provide"], "scores": [0.70]}

    result = analyze(SAMPLE_INPUT, low_conf_classify)
    assert result["domain"]["label"] == "other software"
    assert result["domain"]["confidence"] == 0.35


def test_sentence_labels_below_060_are_filtered_out():
    def threshold_classify(text, candidate_labels, multi_label=False):
        if not multi_label:
            return {"labels": ["other software"], "scores": [0.80]}
        return {
            "labels": ["performance", "security"],
            "scores": [0.59, 0.60],
        }

    text = "The portal should be reliable for all staff."
    result = analyze(text, threshold_classify)
    req_types = {r["type"] for r in result["requirements"]}
    assert "performance" not in req_types
    assert "security" in req_types


def test_requirements_receive_correct_classification_types():
    def multi_type_classify(text, candidate_labels, multi_label=False):
        if not multi_label:
            return {"labels": ["other software"], "scores": [0.80]}
        return {
            "labels": [
                "performance",
                "security",
                "scalability",
                "usability",
                "a budget, deadline or technology constraint",
            ],
            "scores": [0.90, 0.85, 0.80, 0.75, 0.70],
        }

    text = "The system must be built in Python."
    result = analyze(text, multi_type_classify)
    req_types = {r["type"] for r in result["requirements"]}
    assert req_types == {"performance"}


def test_questions_prioritised_high_to_low(fake_classify):
    result = analyze(SAMPLE_INPUT, fake_classify)
    priorities = [PRIORITY_ORDER[q["priority"]] for q in result["questions"]]
    assert priorities == sorted(priorities)


def test_questions_deduplicated_by_topic(fake_classify):
    result = analyze(SAMPLE_INPUT, fake_classify)
    topics = [q["topic"] for q in result["questions"]]
    assert len(topics) == len(set(topics))


def test_at_most_12_questions_returned(fake_classify):
    text = (
        "We need a fast, quick, responsive, secure, safe, scalable, modern, "
        "attractive, premium, reliable, robust, efficient, real-time, cheap, "
        "affordable website where users can register, submit, track, pay, upload, "
        "search, notify, admin, and book appointments."
    )
    result = analyze(text, fake_classify)
    assert len(result["questions"]) <= 12


def test_readiness_score_follows_exact_formula(fake_classify):
    result = analyze(SAMPLE_INPUT, fake_classify)
    high_m = sum(1 for m in result["missing"] if m["severity"] == "high")
    med_m = sum(1 for m in result["missing"] if m["severity"] == "medium")
    low_m = sum(1 for m in result["missing"] if m["severity"] == "low")
    amb_count = len(result["ambiguities"])
    expected = max(0, min(100, 100 - 6 * high_m - 3 * med_m - 1 * low_m - 5 * amb_count))
    assert result["readiness_score"] == expected


def test_readiness_score_clamped_between_0_and_100(fake_classify):
    many_ambiguities = (
        "Build a fast, quick, responsive, secure, safe, scalable, user-friendly, "
        "easy to use, simple, modern, attractive, premium, reliable, robust, "
        "efficient, real-time, cheap, affordable portal with some various features, "
        "etc. and so on as needed if possible."
    )
    result = analyze(many_ambiguities, fake_classify)
    assert 0 <= result["readiness_score"] <= 100


def test_unicode_characters_do_not_break_ambiguity_offsets(fake_classify):
    text = "Café portal — must be fast and secure for €500 budget."
    result = analyze(text, fake_classify)
    for amb in result["ambiguities"]:
        assert text[amb["start"] : amb["end"]] == amb["phrase"]


def test_newline_separated_sentences_processed_correctly(fake_classify):
    text = "Users can register\nUsers can upload files\nUsers can track status"
    result = analyze(text, fake_classify)
    req_texts = {r["text"] for r in result["requirements"]}
    assert "User registration" in req_texts
    assert "File uploads" in req_texts
    assert "Status tracking" in req_texts


def test_output_contains_all_required_top_level_keys(fake_classify):
    result = analyze(SAMPLE_INPUT, fake_classify)
    expected_keys = {
        "domain",
        "requirements",
        "hidden_requirements",
        "missing",
        "ambiguities",
        "risks",
        "questions",
        "readiness_score",
        "summary",
    }
    assert set(result.keys()) == expected_keys
    assert result["summary"] == {
        "requirements": len(result["requirements"]),
        "missing": len(result["missing"]),
        "ambiguities": len(result["ambiguities"]),
        "questions": len(result["questions"]),
    }


def test_cannot_and_contraction_negations_prevent_false_positives(fake_classify):
    text = (
        "Create a public inventory viewer. Users cannot register and no payment is required. "
        "Visitors can search and filter available items on the website."
    )
    result = analyze(text, fake_classify)
    req_texts = {r["text"] for r in result["requirements"]}
    assert "User registration" not in req_texts
    assert "Online payments" not in req_texts
    assert "Search and filtering" in req_texts


def test_atomic_hr_extraction_avoids_duplicate_full_sentences():
    def multi_label_classify(text, candidate_labels, multi_label=False):
        if not multi_label:
            return {"labels": ["human resources management"], "scores": [0.85]}
        return {
            "labels": ["scalability", "a budget, deadline or technology constraint"],
            "scores": [0.85, 0.80],
        }

    text = (
        "We need a web-based HR management system for 500 employees and 20 HR administrators. "
        "Employees can log in, submit leave applications, and track leave status."
    )
    result = analyze(text, multi_label_classify)
    req_texts = [r["text"] for r in result["requirements"]]
    assert "Support 500 employees" in req_texts
    assert "Support 20 HR administrators" in req_texts
    assert "Platform: web-based" in req_texts
    assert "User login" in req_texts
    assert "Employees can submit leave applications" in req_texts
    assert "Complaint or request submission" not in req_texts
    assert "Status tracking" in req_texts
    assert len(req_texts) == len(set(t.lower() for t in req_texts))


def test_hr_security_and_currency_units_preserved(fake_classify):
    text = (
        "All passwords must be hashed and communication must use HTTPS. "
        "The project budget is ₹8 lakh, ₹1.5 crore, ₹50,000, or $10,000."
    )
    result = analyze(text, fake_classify)
    req_texts = {r["text"] for r in result["requirements"]}
    assert "Passwords must be hashed" in req_texts
    assert "Security control: HTTPS" in req_texts
    assert "Budget: ₹8 lakh" in req_texts
    assert "Budget: ₹1.5 crore" in req_texts
    assert "Budget: ₹50,000" in req_texts
    assert "Budget: $10,000" in req_texts


def test_ambiguities_include_impact_levels(fake_classify):
    text = "Build a fast, user-friendly, and modern portal for our team."
    result = analyze(text, fake_classify)
    impacts = {a["phrase"].lower(): a["impact"] for a in result["ambiguities"]}
    assert impacts["fast"] == "high"
    assert impacts["user-friendly"] == "medium"
    assert impacts["modern"] == "low"


def test_ecommerce_full_extraction_timeline_and_platforms(fake_classify):
    text = (
        "We want to develop an online e-commerce platform where customers can browse products, "
        "search for items, add products to their shopping cart, and place orders. Users should be "
        "able to register and log in using their email addresses. The system should support multiple "
        "product categories and allow administrators to add, update, and remove products.\n\n"
        "The website should be fast, secure, user-friendly, and capable of handling a large number "
        "of customers simultaneously. Customers should receive notifications about their orders and "
        "be able to track their delivery status. The platform should support online payments and "
        "maintain customer order history.\n\n"
        "We expect the website to work smoothly on mobile phones and desktop computers. Customer "
        "information and payment details must be protected. The project should be completed within "
        "six months with a budget of ₹8 lakh."
    )
    result = analyze(text, fake_classify)
    req_texts = {r["text"] for r in result["requirements"]}
    for expected in (
        "Product browsing",
        "Search and filtering",
        "Shopping cart",
        "Order placement",
        "User registration",
        "User login",
        "Product category management",
        "Admin management",
        "Notifications",
        "Status tracking",
        "Online payments",
        "Customer order history",
        "Platform: mobile phones",
        "Platform: desktop computers",
        "Timeline: six months",
        "Budget: ₹8 lakh",
    ):
        assert expected in req_texts

    missing_topics = {m["topic"] for m in result["missing"]}
    assert "timeline" not in missing_topics
    assert "budget" not in missing_topics
    assert "platform" not in missing_topics
    assert "user_roles" not in missing_topics


@pytest.mark.parametrize(
    "timeline_phrase",
    [
        "within six months",
        "in 12 weeks",
        "by December 2027",
        "before the end of the year",
        "delivery in 90 days",
    ],
)
def test_timeline_expressions_mark_timeline_present(fake_classify, timeline_phrase):
    text = f"We need a web portal for staff to track requests, {timeline_phrase}."
    result = analyze(text, fake_classify)
    missing_topics = {m["topic"] for m in result["missing"]}
    assert "timeline" not in missing_topics


def test_cross_domain_number_word_latency_and_roles(fake_classify):
    text = (
        "We need a hospital management system where patients can register and book appointments. "
        "Doctors manage appointments. The system must support 5,000 patients and respond within two seconds."
    )
    result = analyze(text, fake_classify)
    req_texts = {r["text"] for r in result["requirements"]}
    assert "Support 5,000 patients" in req_texts
    assert "Respond within two seconds" in req_texts
    missing_topics = {m["topic"] for m in result["missing"]}
    assert "performance" not in missing_topics
    assert "scale" not in missing_topics
    assert "user_roles" not in missing_topics


def test_cross_domain_atomic_features_extracted(fake_classify):
    hospital = (
        "Patients can register, book appointments, view prescriptions and access medical records."
    )
    h_reqs = {r["text"] for r in analyze(hospital, fake_classify)["requirements"]}
    assert {"User registration", "Booking and appointments", "Prescription viewing", "Medical records management"}.issubset(h_reqs)

    banking = (
        "Customers can view account balances, transfer money, download transaction statements and manage beneficiaries."
    )
    b_reqs = {r["text"] for r in analyze(banking, fake_classify)["requirements"]}
    assert {"Account balance viewing", "Money transfers", "Transaction statements", "Beneficiary management"}.issubset(b_reqs)

    employee = (
        "Employees can view salary slips, apply for leave, check attendance, approve leave requests and generate reports."
    )
    e_reqs = {r["text"] for r in analyze(employee, fake_classify)["requirements"]}
    assert {"Salary slip viewing", "Leave application and approval", "Attendance tracking", "Report generation"}.issubset(e_reqs)


