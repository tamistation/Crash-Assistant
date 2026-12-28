import json
import time
from pathlib import Path

import requests

REPO = "ankidroid/Anki-Android"
URL = "https://api.github.com/search/issues"

issues = []
page = 1

while True:
    params = {
        "q": f'repo:{REPO} is:issue "FATAL EXCEPTION"',
        "per_page": 100,  # the most GitHub allows per page
        "page": page,
    }
    response = requests.get(URL, params=params, timeout=30)
    response.raise_for_status()  # stop with an error if the request failed

    items = response.json()["items"]
    issues.extend(items)
    print(f"Page {page}: {len(items)} issues")

    if len(items) < 100:  # a page that isn't full is the last one
        break
    page += 1
    time.sleep(7)  # GitHub allows about 10 searches a minute

Path("data").mkdir(exist_ok=True)
with open("data/ankidroid_issues.json", "w", encoding="utf-8") as file:
    json.dump(issues, file, indent=2, ensure_ascii=False)

print(f"Saved {len(issues)} issues")
print("First one:", issues[0]["number"], issues[0]["title"])