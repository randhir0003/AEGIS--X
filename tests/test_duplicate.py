
from core.duplicate_detector import find_duplicate_reports

existing_reports = [
    (1, "Rahul", "Flood", "Vijayawada", 16.5062, 80.6480,
     "High", "Waterlogging", "Pending", "2026-12-11"),

    (2, "Aman", "Road Blockage", "Vijayawada", 16.5070, 80.6490,
     "Medium", "Road blocked", "Pending", "2026-12-11")
]

new_report = (
    "Flood",
    16.5063,
    80.6481
)

duplicates = find_duplicate_reports(
    new_report,
    existing_reports
)

print("Duplicate Reports Found:", duplicates)
