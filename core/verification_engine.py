"""Priority helpers for the AEGIS-X human verification queue."""


def get_verification_priority(severity, confidence_score):
    severity = str(severity or "").strip().title()
    try:
        score = float(confidence_score)
    except (TypeError, ValueError):
        score = 0.0

    # Critical reports are escalated even when evidence is weak.
    if severity == "Critical":
        return "Urgent"
    if severity == "High" and score < 75:
        return "Urgent"
    if score < 50:
        return "Needs Verification"
    if severity == "High" or score < 75:
        return "Review Recommended"
    return "Normal"


def generate_verification_reason(severity, confidence_score):
    severity = str(severity or "").strip().title()
    try:
        score = float(confidence_score)
    except (TypeError, ValueError):
        score = 0.0

    reasons = []
    if severity == "Critical":
        reasons.append("Critical severity requires immediate human review")
    elif severity == "High":
        reasons.append("High-severity report")

    if score < 50:
        reasons.append("Low evidence score")
    elif score < 75:
        reasons.append("Evidence needs additional corroboration")
    else:
        reasons.append("Evidence score is relatively strong")

    if not reasons:
        reasons.append("Routine verification")

    return reasons
