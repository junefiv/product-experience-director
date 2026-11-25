"""Unified flag taxonomy: which category each flag belongs to and its default severity."""

FLAGS = {
    # Product
    "VALUE_UNCLEAR": ("Product", "critical"),
    "NO_DIFFERENTIATION": ("Product", "major"),
    "SWITCHING_COST": ("Product", "major"),
    "FEATURE_GAP": ("Product", "major"),
    "FEATURE_OVERLOAD": ("Product", "minor"),
    # CX
    "ONBOARDING_FRICTION": ("CX", "major"),
    "DELAYED_VALUE": ("CX", "major"),
    "TRUST_DEFICIT": ("CX", "major"),
    "RETENTION_RISK": ("CX", "major"),
    "CONVERSION_BARRIER": ("CX", "major"),
    # UX (ux-stranger flags, MIT, plus PXD additions)
    "TASK_FAILED": ("UX", "critical"),
    "FALSE_SUCCESS": ("UX", "critical"),
    "NO_CONFIRMATION": ("UX", "major"),
    "BROKEN": ("UX", "critical"),
    "DISCOVERABILITY": ("UX", "critical"),
    "INEFFICIENT_PATH": ("UX", "minor"),
    "BACKTRACK": ("UX", "minor"),
    "WRONG_TURN": ("UX", "minor"),
    "HESITATION": ("UX", "minor"),
    "UNCLEAR_LABEL": ("UX", "minor"),
    "UNHELPFUL_ERROR": ("UX", "major"),
    "LOW_EASE": ("UX", "minor"),
    "COGNITIVE_OVERLOAD": ("UX", "major"),
    "MENTAL_MODEL_MISMATCH": ("UX", "major"),
    # UI
    "VISUAL_HIERARCHY": ("UI", "major"),
    "DESIGN_SYSTEM_DRIFT": ("UI", "minor"),
    "TYPOGRAPHY_ISSUE": ("UI", "minor"),
    "SPACING_INCONSISTENCY": ("UI", "polish"),
    "VISUAL_CLUTTER": ("UI", "minor"),
    "AI_SLOP": ("UI", "minor"),
    "BRAND_MISMATCH": ("UI", "minor"),
    # QA
    "RESPONSIVE_BREAK": ("QA", "major"),
    "ACCESSIBILITY_FAILURE": ("QA", "critical"),
    "MISSING_STATE": ("QA", "major"),
    "FUNCTIONAL_REGRESSION": ("QA", "blocker"),
    "DATA_LOSS": ("QA", "blocker"),
    "POSITIVE": ("UX", "polish"),
}

SEVERITY_ORDER = ["blocker", "critical", "major", "minor", "polish"]
SEVERITY_RANK = {s: i for i, s in enumerate(SEVERITY_ORDER)}

# Flags that block a release whatever the score is.
RELEASE_BLOCKING_FLAGS = {"TASK_FAILED", "FALSE_SUCCESS", "BROKEN", "FUNCTIONAL_REGRESSION", "DATA_LOSS"}


def category_of(flag):
    return FLAGS[flag][0]


def worst(severities):
    return min(severities, key=lambda s: SEVERITY_RANK[s])
