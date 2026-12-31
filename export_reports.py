import re

from find_similar import load_reports


def hide_private(text):
    """Hide email addresses and phone numbers that people left in their reports."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}", "[email]", text)
    return re.sub(r"\+\d[\d ()-]{7,}\d", "[phone]", text)


reports = load_reports()
reports["Title"] = reports["Title"].apply(hide_private)
reports["Body"] = reports["Body"].str[:10_000].apply(hide_private)
reports.to_csv("reports.csv.gz", index=False)
print(f"Saved {len(reports)} reports to reports.csv.gz")