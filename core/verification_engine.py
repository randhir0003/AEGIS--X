
def get_verification_priority(severity, confidence_score):

    if severity == "Critical":
        return "Urgent"

    if confidence_score < 50:
        return "Needs Verification"

    if confidence_score < 80:
        return "Review Recommended"

    return "Normal"


def generate_verification_reason(severity, confidence_score):

    reasons = []

    if severity == "Critical":
        reasons.append("Critical severity requires urgent assessment")

    if confidence_score < 50:
        reasons.append("Low evidence confidence")

    elif confidence_score < 80:
        reasons.append("Moderate evidence confidence")

    if not reasons:
        reasons.append("No immediate verification concern")

    return reasons
