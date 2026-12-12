
from core.verification_engine import (
    get_verification_priority,
    generate_verification_reason
)

test_cases = [
    ("Critical", 90),
    ("High", 35),
    ("Medium", 65),
    ("Low", 90)
]

for severity, score in test_cases:

    priority = get_verification_priority(
        severity, score
    )

    reasons = generate_verification_reason(
        severity, score
    )

    print("\nSeverity:", severity)
    print("Confidence:", score)
    print("Priority:", priority)
    print("Reason:", reasons)
