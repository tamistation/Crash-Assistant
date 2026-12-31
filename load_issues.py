import json
from datetime import datetime

import pyodbc

APPS = {
    "ankidroid/Anki-Android": "AnkiDroid",
    "signalapp/Signal-Android": "Signal",
    "wordpress-mobile/WordPress-Android": "WordPress",
    "thunderbird/thunderbird-android": "Thunderbird",
    "AntennaPod/AntennaPod": "AntennaPod",
    "TeamNewPipe/NewPipe": "NewPipe",
}


def to_date(text):
    """Turn GitHub's date text into a Python date. Open issues have none."""
    if text is None:
        return None
    return datetime.fromisoformat(text).replace(tzinfo=None)


def get_app_id(cursor, name, repo):
    """Find an app in the Apps table, or add it."""
    row = cursor.execute("SELECT AppId FROM Apps WHERE RepoName = ?", repo).fetchone()
    if row is None:
        row = cursor.execute(
            "INSERT INTO Apps (Name, RepoName) OUTPUT INSERTED.AppId VALUES (?, ?)",
            name, repo,
        ).fetchone()
    return row[0]


def get_label_id(cursor, name):
    """Find a label in the Labels table, or add it."""
    row = cursor.execute("SELECT LabelId FROM Labels WHERE Name = ?", name).fetchone()
    if row is None:
        row = cursor.execute(
            "INSERT INTO Labels (Name) OUTPUT INSERTED.LabelId VALUES (?)", name
        ).fetchone()
    return row[0]


def load_app(cursor, name, repo):
    """Load one app's issues. Return how many were added and skipped."""
    with open(f"data/{repo.replace('/', '_')}.json", encoding="utf-8") as file:
        issues = json.load(file)

    app_id = get_app_id(cursor, name, repo)
    added = skipped = 0

    for issue in issues:
        exists = cursor.execute(
            "SELECT ReportId FROM Reports WHERE AppId = ? AND IssueNumber = ?",
            app_id, issue["number"],
        ).fetchone()
        if exists:
            skipped += 1
            continue

        report_id = cursor.execute(
            """
            INSERT INTO Reports
                (AppId, IssueNumber, Title, Body, Status, CreatedAt, ClosedAt, Url)
            OUTPUT INSERTED.ReportId
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            app_id, issue["number"], issue["title"], issue["body"] or "",
            issue["state"], to_date(issue["created_at"]),
            to_date(issue["closed_at"]), issue["html_url"],
        ).fetchone()[0]

        # a set removes repeats, so no label is linked twice
        label_ids = {get_label_id(cursor, label["name"]) for label in issue["labels"]}
        for label_id in label_ids:
            cursor.execute(
                "INSERT INTO ReportLabels (ReportId, LabelId) VALUES (?, ?)",
                report_id, label_id,
            )
        added += 1

    return added, skipped


drivers = [d for d in pyodbc.drivers() if "ODBC Driver" in d]
connection = pyodbc.connect(
    f"DRIVER={{{drivers[-1]}}};"
    "SERVER=localhost;"
    "DATABASE=CrashAssistant;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
cursor = connection.cursor()

for repo, name in APPS.items():
    added, skipped = load_app(cursor, name, repo)
    connection.commit()  # save after each app
    print(f"{name}: added {added}, skipped {skipped}")

connection.close()