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


def find_similar(crash, reports, top=5):
    """Return the past reports most similar to a new crash."""
    # 1. Turn every past report into numbers, based on its words
    vectorizer = TfidfVectorizer(
        stop_words="english",             # ignore words like "the" and "is"
        token_pattern=r"[A-Za-z]{3,}",    # words only: no times or line numbers
        sublinear_tf=True,                # repeating a word 50 times counts less
    )
    past = vectorizer.fit_transform(reports["Title"] + " " + reports["Body"])

    # 2. Do the same to the new crash, then compare it with every report
    new = vectorizer.transform([crash])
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