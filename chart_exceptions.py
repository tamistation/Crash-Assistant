from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pyodbc

# 1. Read the crash text from SQL Server
drivers = [d for d in pyodbc.drivers() if "ODBC Driver" in d]
connection = pyodbc.connect(
    f"DRIVER={{{drivers[-1]}}};"
    "SERVER=localhost;"
    "DATABASE=CrashAssistant;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
reports = pd.read_sql("SELECT Body FROM Reports", connection)
connection.close()

# 2. Count how many reports mention each exception
exceptions = [
    "NullPointerException", "IllegalStateException", "ClassCastException",
    "IllegalArgumentException", "OutOfMemoryError", "SecurityException",
    "SQLiteException",
]
counts = {}
for name in exceptions:
    counts[name] = reports["Body"].str.contains(name, case=False, na=False).sum()

totals = pd.Series(counts).sort_values()
print(totals)

# 3. Draw the chart
fig, ax = plt.subplots(figsize=(9, 4.5))
bars = ax.barh(totals.index, totals.values, color="#2a78d6", height=0.6)
ax.bar_label(bars, padding=4)  # write the number beside each bar
ax.set_title("NullPointerException leads the exceptions we checked", loc="left", pad=22)
ax.text(0, 1.03, "Crash reports mentioning each exception (146 reports)",
        transform=ax.transAxes, color="#666666", fontsize=9)
ax.spines[["top", "right", "bottom"]].set_visible(False)
ax.set_xticks([])  # the labels already show the numbers
ax.tick_params(left=False)

# 4. Save it as an image
Path("charts").mkdir(exist_ok=True)
fig.savefig("charts/top_exceptions.png", dpi=150, bbox_inches="tight")
print("Saved charts/top_exceptions.png")