import re

import pandas as pd
import pyodbc
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from find_cause import find_exception


def load_reports():
    """Read all crash reports from SQL Server."""
    drivers = [d for d in pyodbc.drivers() if "ODBC Driver" in d]
    connection = pyodbc.connect(
        f"DRIVER={{{drivers[-1]}}};"
        "SERVER=localhost;"
        "DATABASE=CrashAssistant;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    reports = pd.read_sql(
        """
        SELECT a.Name AS App, r.IssueNumber, r.Title, r.Body, r.Url
        FROM Reports r
        JOIN Apps a ON a.AppId = r.AppId
        """,
        connection,
    )
    connection.close()
    reports["RootCause"] = reports["Body"].apply(find_exception)
    return reports


def keep_crash_lines(title, body):
    """Keep the title and the lines that describe the crash. Drop the rest."""
    pattern = r"\bat [\w.$]+\(|Caused by|Exception|Error"
    lines = [line for line in body.split("\n") if re.search(pattern, line)]
    if not lines:
        return title + "\n" + body  # no crash log, so use the description
    return title + "\n" + "\n".join(lines)


def make_vectorizer():
    """Build the word search. It reads names like java.lang.Foo as one word."""
    return TfidfVectorizer(
        stop_words="english",                  # ignore words like "the" and "is"
        token_pattern=r"[A-Za-z_][\w.$]{2,}",  # whole names, no line numbers
        sublinear_tf=True,                     # repeating a word counts less
    )


def find_similar(crash, reports, top=5):
    """Return the past reports most similar to a new crash."""
    # 1. Clean every past report, then turn it into numbers
    texts = [keep_crash_lines(t, b) for t, b in zip(reports["Title"], reports["Body"])]
    vectorizer = make_vectorizer()
    past = vectorizer.fit_transform(texts)

    # 2. Do the same to the new crash, then compare it with every report
    new = vectorizer.transform([keep_crash_lines("", crash)])
    results = reports.copy()
    results["Score"] = cosine_similarity(new, past)[0]

    # 3. Keep the best matches
    return results.sort_values("Score", ascending=False).head(top)


if __name__ == "__main__":
    with open("crash.txt", encoding="utf-8") as file:
        crash = file.read()

    print("Root cause:", find_exception(crash))
    print("\nMost similar past crashes:")
    for _, row in find_similar(crash, load_reports()).iterrows():
        print(f"{row['Score']:.2f}  {row['App']} #{row['IssueNumber']}  {row['Title']}")
        print(f"      {row['RootCause']}  {row['Url']}")