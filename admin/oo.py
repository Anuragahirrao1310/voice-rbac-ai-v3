"""
Voice RBAC AI V3
================

Business Resource Detector

Purpose:
    Determine which protected company resource a user's question
    is asking about.

Resources:
    - finance
    - hr
    - sales
    - projects
    - reports
    - operations
    - executive

IMPORTANT:
    This module ONLY identifies the requested resource.

    It does NOT:
        - authenticate the speaker
        - check employee permissions
        - retrieve protected data
        - generate the AI answer

The authorization flow should remain:

    Voice
      ↓
    Authentication
      ↓
    Speech-to-text
      ↓
    Resource detection
      ↓
    RBAC permission check
      ↓
    Company context
      ↓
    LLM
      ↓
    TTS
"""

import re
from typing import Dict, List, Optional, Tuple


# ============================================================
# CONFIGURATION
# ============================================================

RESOURCE_NAMES = (
    "finance",
    "hr",
    "sales",
    "projects",
    "reports",
    "operations",
    "executive",
)


# ============================================================
# RESOURCE VOCABULARY
# ============================================================
#
# Higher weight = stronger evidence.
#
# Generic words such as:
#     current
#     information
#     status
#     performance
#     people
#     team
#
# should NOT strongly determine a resource by themselves.
#

RESOURCE_KEYWORDS: Dict[str, Dict[str, int]] = {

    # ========================================================
    # FINANCE
    # ========================================================

    "finance": {

        # Core
        "finance": 8,
        "financial": 8,
        "money": 4,
        "monetary": 4,

        # Revenue / profit / loss
        "revenue": 7,
        "revenues": 7,
        "profit": 7,
        "profits": 7,
        "loss": 7,
        "losses": 7,
        "earnings": 6,
        "income": 6,
        "turnover": 5,

        # Costs / spending
        "cost": 5,
        "costs": 5,
        "expense": 7,
        "expenses": 7,
        "expenditure": 6,
        "spending": 5,
        "spend": 5,

        # Budget
        "budget": 6,
        "budgets": 6,
        "budgeting": 5,
        "forecast": 5,
        "forecasting": 5,

        # Profitability
        "margin": 5,
        "profit margin": 8,
        "gross profit": 8,
        "net profit": 8,
        "gross margin": 8,
        "net margin": 8,
        "profitability": 7,

        # Cash
        "cash": 5,
        "cash flow": 9,
        "cashflow": 9,
        "cash position": 8,

        # Accounting
        "accounting": 7,
        "accountant": 6,
        "accounts payable": 9,
        "accounts receivable": 9,
        "payable": 6,
        "payables": 6,
        "receivable": 6,
        "receivables": 6,

        # Financial documents
        "balance sheet": 9,
        "income statement": 9,
        "profit and loss": 9,
        "p&l": 9,

        # Capital / assets / liabilities
        "asset": 5,
        "assets": 5,
        "liability": 5,
        "liabilities": 5,
        "capital": 5,
        "debt": 6,
        "investment": 6,
        "investments": 6,

        # Tax
        "tax": 6,
        "taxes": 6,
        "taxation": 6,

        # Payments / billing
        "invoice": 5,
        "invoices": 5,
        "billing": 6,
        "payment": 5,
        "payments": 5,

        # Strong business phrases
        "financial performance": 10,
        "financial condition": 10,
        "financial health": 10,
        "financial results": 10,
        "financial position": 10,
        "financial statement": 9,
        "financial statements": 9,
        "revenue growth": 9,
        "profit growth": 9,
        "cost analysis": 8,
        "financially": 8,
        "budget variance": 9,
        "actual vs budget": 9,
        "doing financially": 9,
        "return on investment": 9,
        "quarterly results": 8,
        "how are we doing financially": 10,
        "annual results": 8,
    },


    # ========================================================
    # HR
    # ========================================================

    "hr": {

        # Core
        "hr": 9,
        "human resources": 10,

        # Employees
        "employee": 7,
        "employees": 7,
        "staff": 6,
        "workforce": 7,
        "headcount": 9,
        "employee count": 10,
        "staff count": 9,
        "workforce size": 9,
        "team members": 6,

        # Hiring
        "hire": 6,
        "hired": 6,
        "hiring": 7,
        "recruit": 6,
        "recruitment": 8,
        "recruiting": 7,
        "candidate": 6,
        "candidates": 6,
        "job vacancy": 7,
        "job vacancies": 7,
        "open position": 7,
        "open positions": 7,
        "new hire": 8,
        "new hires": 8,
        "onboarding": 8,

        # Employee lifecycle
        "joining": 6,
        "joined": 6,
        "resignation": 8,
        "resigned": 8,
        "termination": 8,
        "terminated": 8,
        "promotion": 7,
        "promoted": 7,

        # Payroll / compensation
        "salary": 7,
        "salaries": 7,
        "payroll": 9,
        "compensation": 8,
        "bonus": 6,
        "bonuses": 6,
        "benefits": 6,

        # Attendance / leave
        "leave": 6,
        "attendance": 8,
        "absence": 7,
        "absent": 7,
        "working hours": 7,
        "leave balance": 8,

        # Employee development
        "training": 6,
        "employee training": 8,
        "employee development": 9,
        "performance appraisal": 9,
        "performance review": 9,
        "employee satisfaction": 9,

        # HR metrics
        "employee turnover": 10,
        "staff turnover": 10,
        "employee retention": 10,
        "attrition rate": 10,
        "employee attrition": 10,
        "workforce planning": 9,
        "headcount planning": 10,

        # Other
        "department": 4,
        "employee relations": 9,
    },


    # ========================================================
    # SALES
    # ========================================================

    "sales": {

        # Core
        "sales": 8,
        "sale": 7,

        # Customers
        "customer": 7,
        "customers": 7,
        "client": 7,
        "clients": 7,
        "buyer": 6,
        "buyers": 6,

        # Leads
        "lead": 6,
        "leads": 6,
        "prospect": 6,
        "prospects": 6,

        # Deals
        "deal": 7,
        "deals": 7,
        "closed deal": 9,
        "closed deals": 9,
        "lost deal": 9,
        "lost deals": 9,

        # Orders
        "order": 6,
        "orders": 6,

        # Contracts
        "contract": 6,
        "contracts": 6,

        # Pipeline
        "pipeline": 6,
        "sales pipeline": 10,
        "deal pipeline": 9,

        # Sales metrics
        "conversion": 6,
        "conversion rate": 9,
        "sales target": 10,
        "sales targets": 10,
        "sales growth": 10,
        "sales forecast": 9,
        "sales performance": 9,

        # Customer metrics
        "customer acquisition": 10,
        "customer retention": 10,
        "customer churn": 10,
        "new customers": 8,
        "repeat customers": 8,
        "customer lifetime value": 10,
        "average order value": 9,

        # Commercial
        "units sold": 9,
        "products sold": 9,
        "selling": 5,
        "sold": 4,
        "market share": 8,
        "salesperson": 7,
        "sales team": 7,
        "quotation": 6,
        "quote": 5,
    },


    # ========================================================
    # PROJECTS
    # ========================================================

    "projects": {

        # Core
        "project": 8,
        "projects": 8,

        # Project status
        "project status": 10,
        "project progress": 10,
        "project update": 9,
        "project updates": 9,
        "project completion": 10,

        # Project lifecycle
        "ongoing project": 10,
        "ongoing projects": 10,
        "completed project": 9,
        "completed projects": 9,

        # Planning
        "project planning": 10,
        "project schedule": 10,
        "project timeline": 10,
        "project roadmap": 10,

        # Milestones / deliverables
        "milestone": 8,
        "milestones": 8,
        "project milestone": 10,
        "project milestones": 10,
        "deliverable": 8,
        "deliverables": 8,
        "project deliverable": 10,
        "project deliverables": 10,

        # Deadlines
        "project deadline": 10,
        "project deadlines": 10,
        "project delay": 10,
        "project delays": 10,
        "delayed project": 10,
        "delayed projects": 10,

        # Project people
        "project team": 9,
        "project manager": 9,
        "project owner": 9,

        # Project money
        "project budget": 10,
        "project cost": 10,
        "project expenses": 10,

        # Risk
        "project risk": 10,
        "project risks": 10,

        # Development
        "implementation": 5,
        "deployment": 5,
        "roadmap": 5,
        "sprint": 7,
        "sprints": 7,
        "phase": 5,
        "phases": 5,

        # Project resource
        "resource allocation": 9,
        "project resources": 9,
    },


    # ========================================================
    # REPORTS
    # ========================================================

    "reports": {

        # Core
        "report": 8,
        "reports": 8,
        "reporting": 7,

        # Report types
        "annual report": 10,
        "monthly report": 10,
        "quarterly report": 10,
        "weekly report": 10,

        "management report": 10,
        "executive report": 10,
        "business report": 10,
        "audit report": 10,
        "performance report": 10,

        "financial report": 10,
        "hr report": 10,
        "sales report": 10,
        "project report": 10,
        "operations report": 10,

        "summary report": 10,
        "company report": 9,

        # Reporting actions
        "latest report": 10,
        "latest reports": 10,
        "generate report": 9,
        "show report": 9,
        "show me the report": 10,
        "give me the report": 10,
    },


    # ========================================================
    # OPERATIONS
    # ========================================================

    "operations": {

        # Core
        "operations": 8,
        "operation": 7,

        # Production
        "production": 8,
        "manufacturing": 8,
        "production output": 10,
        "production capacity": 10,
        "production line": 10,

        # Inventory
        "inventory": 8,
        "stock": 6,
        "warehouse": 8,
        "warehouse stock": 10,
        "stock level": 9,
        "inventory level": 9,

        # Supply chain
        "supply": 6,
        "supply chain": 10,
        "supplier": 7,
        "suppliers": 7,
        "procurement": 8,
        "purchasing": 7,
        "purchase order": 9,

        # Logistics
        "logistics": 8,
        "shipment": 7,
        "shipments": 7,
        "shipping": 7,
        "delivery": 7,
        "deliveries": 7,
        "dispatch": 7,

        # Equipment
        "equipment": 6,
        "machine": 6,
        "machines": 6,
        "maintenance": 8,

        # Quality
        "quality control": 10,
        "quality assurance": 10,
        "quality": 5,

        # Materials
        "raw material": 9,
        "raw materials": 9,
        "materials": 5,

        # Facilities
        "facility": 6,
        "facilities": 6,
        "plant": 6,

        # Processes
        "workflow": 6,
        "process": 5,
        "processes": 5,
        "operational process": 9,
    },


    # ========================================================
    # EXECUTIVE
    # ========================================================

    "executive": {

        # Core executive language
        "executive": 9,
        "management": 8,
        "leadership": 8,
        "ceo": 6,

        # General business context
        "business": 5,
        "company": 4,
        "overall": 4,

        # Business health
        "business performance": 10,
        "company performance": 10,
        "overall performance": 10,
        "business health": 10,
        "company health": 10,
        "overall health": 10,
        "business status": 9,
        "company status": 9,

        # Executive summary
        "executive summary": 12,
        "business summary": 10,
        "company summary": 10,
        "overall summary": 10,
        "management summary": 10,

        # KPIs
        "kpi": 9,
        "kpis": 9,
        "key performance indicators": 12,
        "key metrics": 10,
        "business metrics": 9,

        # Risks
        "business risk": 10,
        "business risks": 10,
        "company risk": 10,
        "company risks": 10,
        "major risk": 10,
        "major risks": 10,
        "biggest risk": 10,
        "biggest risks": 10,
        "business concern": 9,
        "business concerns": 9,

        # Opportunities
        "business opportunity": 9,
        "business opportunities": 9,
        "growth opportunity": 9,
        "growth opportunities": 9,

        # Targets / performance
        "target achievement": 9,
        "targets": 5,
        "actual vs target": 10,
        "target vs actual": 10,
        "performance against target": 10,

        # Trends
        "business trend": 9,
        "business trends": 9,
        "company trend": 9,
        "company trends": 9,
        "growth trend": 8,

        # Management questions
        "how is the company doing": 12,
        "how is the business doing": 12,
        "how is the company performing": 12,
        "how is the business performing": 12,
        "how are we doing overall": 12,
        "overall business performance": 12,
        "overall company performance": 12,
        "what should management focus on": 12,
        "what should management be concerned about": 12,
    },
}


# ============================================================
# PHRASE PRIORITY RULES
# ============================================================
#
# These rules resolve situations where two resources contain
# related words.
#

PRIORITY_PHRASES = {

    # HR beats finance for employee payroll questions
    "employee salary": "hr",
    "employee salaries": "hr",
    "employee payroll": "hr",
    "staff salary": "hr",
    "staff salaries": "hr",
    "staff payroll": "hr",

    # Projects beats finance for project-specific money
    "project budget": "projects",
    "project cost": "projects",
    "project expenses": "projects",

    # Sales beats finance for sales-specific revenue
    "sales revenue": "sales",
    "sales growth": "sales",
    "sales target": "sales",

    # Reports explicitly requested
    "annual report": "reports",
    "quarterly report": "reports",
    "monthly report": "reports",
    "management report": "reports",
    "audit report": "reports",

    # Operations-specific
    "production cost": "operations",
    "production output": "operations",
    "warehouse stock": "operations",
    "inventory level": "operations",

    # Executive / management-level questions
    "executive summary": "executive",
    "business summary": "executive",
    "company summary": "executive",
    "business performance": "executive",
    "company performance": "executive",
    "overall performance": "executive",
    "business health": "executive",
    "company health": "executive",
    "business risks": "executive",
    "company risks": "executive",
    "major business risks": "executive",
    "biggest business risk": "executive",
    "biggest business risks": "executive",
    "key performance indicators": "executive",
    "overall company performance": "executive",
    "overall business performance": "executive",
    "how is the company doing": "executive",
    "how is the business doing": "executive",
    "how is the company performing": "executive",
    "how is the business performing": "executive",
    "how are we doing overall": "executive",
}


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_text(text: str) -> str:
    """
    Normalize speech-to-text output.

    Handles:
        - lowercase
        - punctuation
        - repeated spaces
    """

    if not isinstance(text, str):
        return ""

    text = text.lower().strip()

    # Normalize common speech-to-text symbols
    text = text.replace("&", " and ")

    # Remove punctuation
    text = re.sub(r"[^\w\s]", " ", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ============================================================
# WORD / PHRASE MATCHING
# ============================================================

def contains_term(text: str, term: str) -> bool:
    """
    Safe phrase matching.

    Prevents:
        sale
    from incorrectly matching:
        salesforce
    """

    pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"

    return re.search(pattern, text) is not None


# ============================================================
# SCORE ONE RESOURCE
# ============================================================

def score_resource(
    question: str,
    resource: str,
) -> Tuple[int, List[str]]:

    score = 0
    matched_terms: List[str] = []

    vocabulary = RESOURCE_KEYWORDS[resource]

    # Longer phrases first.
    terms = sorted(
        vocabulary.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )

    for term, weight in terms:

        if contains_term(question, term):

            score += weight
            matched_terms.append(term)

    return score, matched_terms


# ============================================================
# PRIORITY PHRASE CHECK
# ============================================================

def detect_priority_phrase(
    question: str,
) -> Optional[str]:

    # Longest phrases first
    phrases = sorted(
        PRIORITY_PHRASES.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )

    for phrase, resource in phrases:

        if contains_term(question, phrase):
            return resource

    return None


# ============================================================
# RESOURCE DETECTOR
# ============================================================

def detect_resource(
    text: str,
    minimum_score: int = 4,
    ambiguity_margin: int = 3,
) -> Dict:

    question = normalize_text(text)

    if not question:

        return {
            "resource": None,
            "confidence": "unknown",
            "score": 0,
            "question": question,
            "matches": [],
            "scores": {},
            "candidates": [],
            "reason": "Empty question",
        }

    # --------------------------------------------------------
    # 1. Strong phrase override
    # --------------------------------------------------------

    priority_resource = detect_priority_phrase(question)

    # --------------------------------------------------------
    # 2. Score every resource
    # --------------------------------------------------------

    scores: Dict[str, int] = {}
    matches: Dict[str, List[str]] = {}

    for resource in RESOURCE_NAMES:

        score, matched_terms = score_resource(
            question,
            resource,
        )

        scores[resource] = score
        matches[resource] = matched_terms

    # --------------------------------------------------------
    # 3. Rank resources
    # --------------------------------------------------------

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    best_resource, best_score = ranked[0]

    second_resource, second_score = ranked[1]

    # --------------------------------------------------------
    # 4. Project-specific financial questions
    # belong to PROJECTS.
    # --------------------------------------------------------

    if (
        "project" in question
        and any(
            term in question
            for term in (
                "budget",
                "cost",
                "expense",
                "expenses",
                "spend",
                "spending",
            )
        )
    ):
        return {
            "resource": "projects",
            "confidence": "high",
            "score": max(
                scores.get("projects", 0),
                10,
            ),
            "question": question,
            "matches": matches.get(
                "projects",
                [],
            ),
            "scores": scores,
            "candidates": ranked[:3],
            "reason": (
                "Project-specific financial "
                "context detected"
            ),
        }

    # --------------------------------------------------------
    # 5. Strong priority phrase
    # --------------------------------------------------------

    if priority_resource:

        priority_score = scores.get(
            priority_resource,
            0,
        )

        return {
            "resource": priority_resource,
            "confidence": "high",
            "score": max(
                priority_score,
                10,
            ),
            "question": question,
            "matches": matches.get(
                priority_resource,
                [],
            ),
            "scores": scores,
            "candidates": ranked[:3],
            "reason": "Strong domain phrase detected",
        }

    # --------------------------------------------------------
    # 6. Nothing detected
    # --------------------------------------------------------

    if best_score < minimum_score:

        return {
            "resource": None,
            "confidence": "unknown",
            "score": best_score,
            "question": question,
            "matches": [],
            "scores": scores,
            "candidates": ranked[:3],
            "reason": "Could not determine requested resource",
        }

    # --------------------------------------------------------
    # 7. Ambiguous question
    # --------------------------------------------------------

    if (
        second_score >= minimum_score
        and
        (best_score - second_score)
        < ambiguity_margin
    ):

        return {
            "resource": None,
            "confidence": "ambiguous",
            "score": best_score,
            "question": question,
            "matches": [],
            "scores": scores,
            "candidates": ranked[:3],
            "reason": (
                "Question matches multiple "
                "company resources"
            ),
        }

    # --------------------------------------------------------
    # 8. Confidence
    # --------------------------------------------------------

    if best_score >= 10:

        confidence = "high"

    elif best_score >= 6:

        confidence = "medium"

    else:

        confidence = "low"

    # --------------------------------------------------------
    # 9. Return
    # --------------------------------------------------------

    return {
        "resource": best_resource,
        "confidence": confidence,
        "score": best_score,
        "question": question,
        "matches": matches[best_resource],
        "scores": scores,
        "candidates": ranked[:3],
        "reason": "Resource detected successfully",
    }


# ============================================================
# SIMPLE RESOURCE HELPER
# ============================================================

def get_resource(
    text: str,
) -> Optional[str]:

    result = detect_resource(text)

    return result["resource"]


# ============================================================
# TEST SUITE
# ============================================================

TEST_QUESTIONS = [

    # --------------------------------------------------------
    # FINANCE
    # --------------------------------------------------------

    (
        "As CEO, what is our current profit?",
        "finance",
    ),

    (
        "What is our financial condition?",
        "finance",
    ),

    (
        "How much revenue did we make this quarter?",
        "finance",
    ),

    (
        "How much money did the company spend?",
        "finance",
    ),

    (
        "What is our cash flow?",
        "finance",
    ),

    (
        "What is our profit margin?",
        "finance",
    ),

    (
        "How are we doing financially?",
        "finance",
    ),

    # --------------------------------------------------------
    # HR
    # --------------------------------------------------------

    (
        "How many employees are currently working?",
        "hr",
    ),

    (
        "What is our current headcount?",
        "hr",
    ),

    (
        "How many people were hired this month?",
        "hr",
    ),

    (
        "What is our employee turnover rate?",
        "hr",
    ),

    (
        "How many employees are on leave?",
        "hr",
    ),

    (
        "What is our current payroll?",
        "hr",
    ),

    # --------------------------------------------------------
    # SALES
    # --------------------------------------------------------

    (
        "How many customers do we have?",
        "sales",
    ),

    (
        "What are our sales this quarter?",
        "sales",
    ),

    (
        "What is our sales pipeline?",
        "sales",
    ),

    (
        "How many deals have we closed?",
        "sales",
    ),

    (
        "What is our customer retention rate?",
        "sales",
    ),

    (
        "How many new customers did we acquire?",
        "sales",
    ),

    # --------------------------------------------------------
    # PROJECTS
    # --------------------------------------------------------

    (
        "Which projects are currently running?",
        "projects",
    ),

    (
        "What is the status of our projects?",
        "projects",
    ),

    (
        "Which projects are delayed?",
        "projects",
    ),

    (
        "What are our project milestones?",
        "projects",
    ),

    (
        "What is the budget for Project Alpha?",
        "projects",
    ),

    (
        "When is Project Alpha expected to finish?",
        "projects",
    ),

    # --------------------------------------------------------
    # REPORTS
    # --------------------------------------------------------

    (
        "Show me the annual report.",
        "reports",
    ),

    (
        "Give me the latest quarterly report.",
        "reports",
    ),

    (
        "Do we have a management report?",
        "reports",
    ),

    (
        "Show me the latest sales report.",
        "reports",
    ),

    # --------------------------------------------------------
    # OPERATIONS
    # --------------------------------------------------------

    (
        "How much inventory do we have?",
        "operations",
    ),

    (
        "What is our current production output?",
        "operations",
    ),

    (
        "Are there any delayed shipments?",
        "operations",
    ),

    (
        "What is our warehouse stock?",
        "operations",
    ),

    (
        "What is our production capacity?",
        "operations",
    ),

    (
        "Are there any supply chain problems?",
        "operations",
    ),

    # --------------------------------------------------------
    # EXECUTIVE
    # --------------------------------------------------------

    (
        "How is the company performing?",
        "executive",
    ),

    (
        "How is the business doing overall?",
        "executive",
    ),

    (
        "Give me an executive summary.",
        "executive",
    ),

    (
        "What are our biggest business risks?",
        "executive",
    ),

    (
        "What is the overall company performance?",
        "executive",
    ),

    (
        "What are our key performance indicators?",
        "executive",
    ),

    (
        "What should management be concerned about?",
        "executive",
    ),

    (
        "What are the biggest risks to our company?",
        "executive",
    ),

    (
        "Give me a summary of our company's performance.",
        "executive",
    ),

    (
        "How are we doing overall?",
        "executive",
    ),

    # --------------------------------------------------------
    # AMBIGUOUS
    # --------------------------------------------------------

    (
        "What is the cost of our current project?",
        None,
    ),

    (
        "Give me information about the company.",
        None,
    ),

    (
        "Tell me about our performance.",
        None,
    ),

    (
        "What is our current status?",
        None,
    ),
]


# ============================================================
# RUN TESTS
# ============================================================

def run_tests() -> None:

    print()
    print("=" * 80)
    print("VOICE RBAC AI V3 RESOURCE CLASSIFIER")
    print("=" * 80)

    passed = 0
    failed = 0

    for question, expected in TEST_QUESTIONS:

        result = detect_resource(question)

        detected = result["resource"]

        success = detected == expected

        if success:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        print()
        print("-" * 80)
        print(status)
        print()
        print("Question:")
        print(question)
        print()
        print("Expected:")
        print(expected)
        print()
        print("Detected:")
        print(detected)
        print()
        print("Confidence:")
        print(result["confidence"])
        print()
        print("Score:")
        print(result["score"])
        print()
        print("Matched:")
        print(result["matches"])
        print()
        print("Top candidates:")
        print(result["candidates"])
        print()
        print("Reason:")
        print(result["reason"])

    print()
    print("=" * 80)
    print(f"PASSED: {passed}")
    print(f"FAILED: {failed}")
    print("=" * 80)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    run_tests()