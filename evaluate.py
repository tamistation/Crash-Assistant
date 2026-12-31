import json
import re
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types

from explain_crash import MODELS, build_prompt
from find_similar import find_similar, load_reports

HOW_MANY = 10  # start small, then change this to 50
RESULTS = Path("results_v2.json")  # a new file for each version of the prompt

# The start of each app's own code, to tell it apart from Android's code
OWN_CODE = (
    "com.ichi2", "org.thoughtcrime", "org.signal", "org.wordpress",
    "com.fsck", "app.k9mail", "net.thunderbird", "de.danoeh", "org.schabi",
)


def find_place(crash):
    """Return the class and line where the app's own code failed."""
    root = crash.rfind("Caused by")
    for part in (crash[max(root, 0):], crash):  # root cause first, then the rest
        for method, file, line in re.findall(r"\bat ([\w.$<>]+)\((\w+)\.\w+:(\d+)\)", part):
            if method.startswith(OWN_CODE):
                return file, line
    return None


def ask_ai(client, prompt):
    """Ask each model in turn. Return the answer and the model that gave it."""
    for model in MODELS:
        try:
            response = client.models.generate_content(model=model, contents=prompt)
            if response.text:
                return response.text, model
        except Exception as error:
            print(f"   {model} didn't answer: {str(error)[:100]}")
    return None, None


def check(answer, crash, matches):
    """Mark one answer. None means there was nothing to check."""
    place = find_place(crash)
    right_place = None
    if place:
        right_place = place[0] in answer and place[1] in answer

    level = re.search(r"CONFIDENCE\W*(low|medium|high)", answer, re.IGNORECASE)

    allowed = set(matches["IssueNumber"].astype(str))
    allowed |= set(re.findall(r"#(\d{2,})\b", crash))
    mentioned = set(re.findall(r"#(\d{2,})\b", answer))
    return {
        "right_place": right_place,
        "expected_place": ":".join(place) if place else "",
        "invented": sorted(mentioned - allowed),
        "confidence": level[1].lower() if level else "none",
    }


reports = load_reports()
# sep=None works out if the file uses commas or tabs, because Excel can change it
tests = pd.read_csv("test_set.csv", sep=None, engine="python", encoding="utf-8-sig")
tests = tests.head(HOW_MANY)
results = {}
if RESULTS.exists():
    results = json.loads(RESULTS.read_text(encoding="utf-8"))

load_dotenv()
client = genai.Client(http_options=types.HttpOptions(timeout=90_000))

for number, test in enumerate(tests.itertuples(), start=1):
    name = f"{test.App} #{test.IssueNumber}"
    is_this_one = reports["Url"] == test.Url
    crash = reports[is_this_one].iloc[0]["Body"][:6000]
    others = reports[~is_this_one]  # hide the crash itself from the search
    matches = find_similar(crash, others)

    if name in results:  # already answered, so only mark it again
        results[name].update(check(results[name]["answer"], crash, matches))
        continue

    print(f"{number} of {len(tests)}: {name}")
    answer, model = ask_ai(client, build_prompt(crash, matches))
    if answer is None:
        print("The AI is busy. Run this again later and it will carry on from here.")
        break
    results[name] = {
        "title": test.Title, "url": test.Url, "model": model, "answer": answer,
        **check(answer, crash, matches),
    }
    RESULTS.write_text(json.dumps(results, indent=2), encoding="utf-8")
    time.sleep(10)  # be gentle with the free limit

RESULTS.write_text(json.dumps(results, indent=2), encoding="utf-8")

# Write the answers in a file that is easy to read
with open("answers_v2.md", "w", encoding="utf-8") as file:
    for number, (name, result) in enumerate(results.items(), start=1):
        file.write(f"# {number}. {name}: {result['title']}\n\n{result['url']}\n\n")
        file.write(f"{result['answer']}\n\n---\n\n")

done = results.values()
placed = [r["right_place"] for r in done if r["right_place"] is not None]
print(f"\nAnswers:          {len(results)}")
print(f"Right place:      {sum(placed)} of {len(placed)}")
print(f"Invented reports: {sum(bool(r['invented']) for r in done)} of {len(results)}")
levels = [r["confidence"] for r in done]
print("Confidence:       " + ", ".join(
    f"{levels.count(level)} {level}" for level in ("high", "medium", "low")))