import json
from datetime import datetime

import pyodbc

REPO = "ankidroid/Anki-Android"


def to_date(text):
    """Turn GitHub's date text into a Python date. Open issues have none."""
    if text is None:
        return None
    return datetime.fromisoformat(text).replace(tzinfo=None)


# 1. Read the downloaded file
with open("data/ankidroid_issues.json", encoding="utf-8") as file:
    issues = json.load(file)

# 2. Connect to SQL Server
drivers = [d for d in pyodbc.drivers() if "ODBC Driver" in d]
connection = pyodbc.connect(
    f"DRIVER={{{drivers[-1]}}};"
    "SERVER=localhost;"
    "DATABASE=CrashAssistant;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
cursor = connection.cursor()

# 3. Find AnkiDroid in Apps, or add it if it's missing
row = cursor.execute("SELECT AppId FROM Apps WHERE RepoName = ?", REPO).fetchone()
if row is None:
    row = cursor.execute(
        "INSERT INTO Apps (Name, RepoName) OUTPUT INSERTED.AppId VALUES (?, ?)",
        "AnkiDroid", REPO,
    ).fetchone()
app_id = row[0]

added = 0
skipped = 0

for issue in issues:
    # 4. Skip reports that are already in the table
    exists = cursor.execute(
        "SELECT ReportId FROM Reports WHERE AppId = ? AND IssueNumber = ?",
        app_id, issue["number"],
    ).fetchone()
    if exists:
        skipped += 1
        continue

    # 5. Add the report and get its new ID back
    report_id = cursor.execute(
        """
        INSERT INTO Reports
            (AppId, IssueNumber, Title, Body, Status, CreatedAt, ClosedAt, Url)
        OUTPUT INSERTED.ReportId
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        app_id, issue["number"], issue["title"], issue["body"], issue["state"],
        to_date(issue["created_at"]), to_date(issue["closed_at"]), issue["html_url"],
    ).fetchone()[0]

    # 6. Add each label once, then link it to the report
    for label in issue["labels"]:
        row = cursor.execute(
            "SELECT LabelId FROM Labels WHERE Name = ?", label["name"]
        ).fetchone()
        if row is None:
            row = cursor.execute(
                "INSERT INTO Labels (Name) OUTPUT INSERTED.LabelId VALUES (?)",
                label["name"],
            ).fetchone()
        cursor.execute(
            "INSERT INTO ReportLabels (ReportId, LabelId) VALUES (?, ?)",
            report_id, row[0],
        )
    added += 1

# 7. Save everything at once
connection.commit()
connection.close()
print(f"Added {added} reports, skipped {skipped} already there")