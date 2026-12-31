import json
import time
from pathlib import Path

import requests

REPOS = [
    "ankidroid/Anki-Android",
    "signalapp/Signal-Android",
    "wordpress-mobile/WordPress-Android",
    "thunderbird/thunderbird-android",
    "AntennaPod/AntennaPod",
    "TeamNewPipe/NewPipe",
]
URL = "https://api.github.com/search/issues"


def download(repo):
    """Download every crash issue from one GitHub repo."""
    issues = []
    page = 1
    while True:
        params = {
            "q": f'repo:{repo} is:issue "FATAL EXCEPTION"',
            "per_page": 100,  # the most GitHub allows per page
            "page": page,
        }
        response = requests.get(URL, params=params, timeout=60)
        response.raise_for_status()  # stop with an error if the request failed
        items = response.json()["items"]
        issues.extend(items)
        time.sleep(7)  # GitHub allows about 10 searches a minute

        if len(items) < 100:  # a page that isn't full is the last one
            return issues
        page += 1


Path("data").mkdir(exist_ok=True)
total = 0
for repo in REPOS:
    issues = download(repo)
    file_name = repo.replace("/", "_") + ".json"  # one file per app
    with open(f"data/{file_name}", "w", encoding="utf-8") as file:
        json.dump(issues, file, indent=2, ensure_ascii=False)
    print(f"{repo}: {len(issues)} issues")
    total += len(issues)

print(f"Saved {total} issues")