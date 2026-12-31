import json
import re
from pathlib import Path

import pandas as pd

from find_cause import find_exception

APPS = {
    "ankidroid_Anki-Android": "AnkiDroid",
    "signalapp_Signal-Android": "Signal",
    "wordpress-mobile_WordPress-Android": "WordPress",
    "thunderbird_thunderbird-android": "Thunderbird",
    "AntennaPod_AntennaPod": "AntennaPod",
    "TeamNewPipe_NewPipe": "NewPipe",
}
OUTPUT = Path("test_set.csv")


def is_good_test(issue):
    """Keep closed crashes that have a log and a discussion to learn from."""
    body = issue["body"] or ""
    labels = " ".join(label["name"].lower() for label in issue["labels"])
    return (
        issue["state_reason"] == "completed"     # closed as done
        and issue["comments"] >= 2               # people discussed it
        and "duplicate" not in labels
        and len(re.findall(r"\bat [\w.$]+\(", body)) >= 5  # has a stack trace
        and find_exception(body) is not None
    )


rows = []
for file_name, app in APPS.items():
    with open(f"data/{file_name}.json", encoding="utf-8") as file:
        issues = json.load(file)
    good = [issue for issue in issues if is_good_test(issue)]
    print(f"{app}: {len(good)} good crashes")
    for issue in good:
        rows.append({
            "App": app,
            "IssueNumber": issue["number"],
            "Title": issue["title"],
            "RootCause": find_exception(issue["body"]),
            "Url": issue["html_url"],
            "KnownCause": "",
            "KnownFix": "",
        })

# Take up to 9 from each app, so no single app decides the score.
# random_state makes the "random" choice the same every time.
shuffled = pd.DataFrame(rows).sample(frac=1, random_state=42)
test_set = shuffled.groupby("App").head(9).head(50)

if OUTPUT.exists():
    print("test_set.csv already exists, so I left it alone.")
else:
    test_set.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Saved {len(test_set)} crashes to test_set.csv")