"""Phase 5 evaluation set: 15 varied software project descriptions with expected outcomes.

Run directly with:
    .venv/bin/python tests/evaluate_real_model.py
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analyzer import analyze
from main import MODEL_NAME, load_classifier

EVALUATION_CASES = [
    # 1-3: E-commerce
    {
        "id": "E1",
        "category": "e-commerce",
        "description": (
            "We need an online store where customers can browse products, search by category, "
            "add items to a shopping cart, complete checkout with online payment, and track their orders. "
            "It should be fast and mobile-friendly."
        ),
        "expected_domain": "online shopping",
        "expected_features": {"search", "payments", "tracking"},
        "forbidden_features": {"booking"},
        "expected_ambiguities": {"fast"},
    },
    {
        "id": "E2",
        "category": "e-commerce",
        "description": (
            "Build a B2B wholesale marketplace website. Buyers must register an account, log in, "
            "upload bulk order CSV files, and pay via invoice or card. Admins need a dashboard to manage inventory."
        ),
        "expected_domain": "online shopping",
        "expected_features": {"registration", "login", "uploads", "payments", "admin"},
        "forbidden_features": {"booking"},
        "expected_ambiguities": set(),
    },
    {
        "id": "E3",
        "category": "e-commerce",
        "description": (
            "Create a boutique fashion e-commerce platform with product filtering, checkout, "
            "and email alerts for order status. It should look modern, attractive, and support many users."
        ),
        "expected_domain": "online shopping",
        "expected_features": {"search", "payments", "notifications"},
        "forbidden_features": set(),
        "expected_ambiguities": {"modern", "attractive", "many users"},
    },
    # 4-6: Booking and Reservation
    {
        "id": "B1",
        "category": "booking",
        "description": (
            "We want a salon appointment booking website where clients can create an account, "
            "reserve time slots based on stylist availability, and receive SMS reminders."
        ),
        "expected_domain": "booking system",
        "expected_features": {"registration", "booking", "notifications"},
        "forbidden_features": {"payments"},
        "expected_ambiguities": set(),
    },
    {
        "id": "B2",
        "category": "booking",
        "description": (
            "Develop a hotel room reservation system with online payment at checkout, "
            "booking cancellation, and an admin dashboard to manage room rates."
        ),
        "expected_domain": "booking system",
        "expected_features": {"booking", "payments", "admin"},
        "forbidden_features": set(),
        "expected_ambiguities": set(),
    },
    {
        "id": "B3",
        "category": "booking",
        "description": (
            "A co-working space needs a desk reservation app. Members sign in, book meeting rooms, "
            "and get notified of changes. The app should be easy to use and reliable."
        ),
        "expected_domain": "booking system",
        "expected_features": {"login", "booking", "notifications"},
        "forbidden_features": set(),
        "expected_ambiguities": {"easy to use", "reliable"},
    },
    # 7-9: Education Platforms
    {
        "id": "ED1",
        "category": "education",
        "description": (
            "Build an online learning platform where students can register, enrol in courses, "
            "upload assignments, and view exam results. Instructors and admins manage courses."
        ),
        "expected_domain": "education platform",
        "expected_features": {"registration", "uploads", "admin"},
        "forbidden_features": {"payments"},
        "expected_ambiguities": set(),
    },
    {
        "id": "ED2",
        "category": "education",
        "description": (
            "We need a university examination portal. Students log in to submit answers, "
            "search past papers, and receive email alerts when grades are published."
        ),
        "expected_domain": "education platform",
        "expected_features": {"login", "submission", "search", "notifications"},
        "forbidden_features": set(),
        "expected_ambiguities": set(),
    },
    {
        "id": "ED3",
        "category": "education",
        "description": (
            "Create a tutoring web app with student sign up, session booking, and progress tracking. "
            "It must be user-friendly, safe for minors, and scalable."
        ),
        "expected_domain": "education platform",
        "expected_features": {"registration", "booking", "tracking"},
        "forbidden_features": set(),
        "expected_ambiguities": {"user-friendly", "safe", "scalable"},
    },
    # 10-12: Healthcare Applications
    {
        "id": "H1",
        "category": "healthcare",
        "description": (
            "We need a clinic patient portal where patients register, book doctor appointments, "
            "and upload lab reports. All medical records must use HTTPS and encryption, with role-based access for staff."
        ),
        "expected_domain": "healthcare system",
        "expected_features": {"registration", "booking", "uploads"},
        "forbidden_features": set(),
        "expected_ambiguities": set(),
    },
    {
        "id": "H2",
        "category": "healthcare",
        "description": (
            "Develop a telehealth web application for consultations, SMS appointment reminders, "
            "and prescription tracking. It should be secure and fast."
        ),
        "expected_domain": "healthcare system",
        "expected_features": {"booking", "notifications", "tracking"},
        "forbidden_features": set(),
        "expected_ambiguities": {"secure", "fast"},
    },
    {
        "id": "H3",
        "category": "healthcare",
        "description": (
            "A hospital needs an internal staff dashboard to manage patient admissions, "
            "filter records by ward, and retain backups for 7 years."
        ),
        "expected_domain": "healthcare system",
        "expected_features": {"admin", "search"},
        "forbidden_features": {"payments"},
        "expected_ambiguities": set(),
    },
    # 13-15: Other Software and Edge Cases
    {
        "id": "O1",
        "category": "other_precise",
        "description": (
            "Build an internal HR leave-tracking web tool for 500 users. "
            "API responses must finish within 400 ms. Hosted on AWS with HTTPS, 2FA, "
            "and daily backups. Budget is $15,000 with a 3 months deadline."
        ),
        "expected_domain": "other software",
        "expected_features": {"tracking"},
        "forbidden_features": {"payments", "registration"},
        "expected_ambiguities": set(),
    },
    {
        "id": "O2",
        "category": "other_vague",
        "description": (
            "We want a modern, robust, efficient project management tool that is simple, "
            "affordable, and works in real-time, etc. Add some various reports as needed if possible."
        ),
        "expected_domain": "other software",
        "expected_features": set(),
        "forbidden_features": set(),
        "expected_ambiguities": {
            "modern",
            "robust",
            "efficient",
            "simple",
            "affordable",
            "real-time",
            "etc.",
            "some",
            "various",
            "as needed",
            "if possible",
        },
    },
    {
        "id": "O3",
        "category": "other_negation",
        "description": (
            "Create a public inventory viewer. Users cannot register and no payment is required. "
            "Visitors can search and filter available items on the website."
        ),
        "expected_domain": "other software",
        "expected_features": {"search"},
        "forbidden_features": {"registration", "payments"},
        "expected_ambiguities": set(),
    },
]


def main() -> None:
    t0 = time.perf_counter()
    classifier = load_classifier(MODEL_NAME)
    load_s = time.perf_counter() - t0
    print(f"Model loaded in {load_s:.2f}s")

    results = []
    for case in EVALUATION_CASES:
        t_start = time.perf_counter()
        out = analyze(case["description"], classifier)
        elapsed = time.perf_counter() - t_start
        results.append(
            {
                "id": case["id"],
                "category": case["category"],
                "expected_domain": case["expected_domain"],
                "predicted_domain": out["domain"],
                "requirements": out["requirements"],
                "ambiguities": [a["phrase"] for a in out["ambiguities"]],
                "missing_topics": [m["topic"] for m in out["missing"]],
                "risks": [r["title"] for r in out["risks"]],
                "questions_count": len(out["questions"]),
                "readiness_score": out["readiness_score"],
                "elapsed_s": round(elapsed, 2),
            }
        )

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
