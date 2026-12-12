
from core.confidence_engine import (
    calculate_confidence,
    get_confidence_level
)

score = calculate_confidence(
    report_count=3,
    has_coordinates=True,
    has_description=True,
    age_minutes=15
)

level = get_confidence_level(score)

print("Confidence Score:", score)
print("Confidence Level:", level)
