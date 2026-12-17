
import sqlite3
import shutil
from pathlib import Path

db_path = Path("database/aegis.db")
backup_path = Path("database/aegis_backup.db")

# Create backup before deletion
shutil.copy2(db_path, backup_path)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

fake_ids = (1, 2, 3, 4, 5)

cursor.execute(
    "SELECT id, hazard_type, location FROM reports WHERE id IN (?, ?, ?, ?, ?)",
    fake_ids
)

print("Reports selected for deletion:")
for report in cursor.fetchall():
    print(report)

confirm = input("Delete these reports? (yes/no): ")

if confirm.lower() == "yes":
    cursor.execute(
        "DELETE FROM reports WHERE id IN (?, ?, ?, ?, ?)",
        fake_ids
    )
    conn.commit()
    print("Deleted reports:", cursor.rowcount)
else:
    print("Deletion cancelled.")

conn.close()
print("Backup saved at:", backup_path)
