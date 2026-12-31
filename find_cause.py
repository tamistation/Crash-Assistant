import re

import pandas as pd
import pyodbc


def find_exception(text):
    """Return the exception that caused a crash, or None if there isn't one."""
    causes = re.findall(r"Caused by:\s*([\w.$]+)", text)
    if causes:
        full_name = causes[-1]  # the last "Caused by" is the root cause
    else:
        names = re.findall(r"[a-z]\w*\.[\w.$]*(?:Exception|Error)\b", text)
        if not names:
            return None
        full_name = names[0]
    return full_name.split(".")[-1]  # java.lang.Foo -> Foo


if __name__ == "__main__":
    drivers = [d for d in pyodbc.drivers() if "ODBC Driver" in d]
    connection = pyodbc.connect(
        f"DRIVER={{{drivers[-1]}}};"
        "SERVER=localhost;"
        "DATABASE=CrashAssistant;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    reports = pd.read_sql("SELECT IssueNumber, Title, Body FROM Reports", connection)
    connection.close()

    reports["RootCause"] = reports["Body"].apply(find_exception)

    print(reports["RootCause"].value_counts().head(10))
    print("Different exceptions:", reports["RootCause"].nunique())
    print("No exception found:", reports["RootCause"].isna().sum())