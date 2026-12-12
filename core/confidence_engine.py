
def calculate_confidence(
    report_count,
    has_coordinates,
    has_description,
    age_minutes
):
    """
    Calculate an initial evidence confidence score.

    This is a heuristic score, NOT a statistically
    calibrated probability.
    """

    # 1. Supporting reports: maximum 40 points
    corroboration_score = min(report_count / 3, 1) * 40

    # 2. Location evidence: maximum 25 points
    location_score = 25 if has_coordinates else 0

    # 3. Evidence freshness: maximum 20 points
    if age_minutes <= 30:
        freshness_score = 20
    elif age_minutes <= 120:
        freshness_score = 15
    elif age_minutes <= 360:
        freshness_score = 10
    elif age_minutes <= 1440:
        freshness_score = 5
    else:
        freshness_score = 0

    # 4. Description completeness: maximum 15 points
    description_score = 15 if has_description else 0

    total_score = (
        corroboration_score
        + location_score
        + freshness_score
        + description_score
    )

    return round(total_score, 2)


def get_confidence_level(score):

    if score >= 80:
        return "High Confidence"

    elif score >= 50:
        return "Moderate Confidence"

    else:
        return "Low Confidence"
