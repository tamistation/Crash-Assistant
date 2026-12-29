from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import pyodbc

# 1. Read the reports from SQL Server
drivers = [d for d in pyodbc.drivers() if "ODBC Driver" in d]
connection = pyodbc.connect(
    f"DRIVER={{{drivers[-1]}}};"
    "SERVER=localhost;"
    "DATABASE=CrashAssistant;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
reports = pd.read_sql("SELECT Body, CreatedAt FROM Reports", connection)
connection.close()

# 2. Leave out 33 old reports that were copied from Google Code in July 2015
imported = reports["Body"].str.contains("Originally reported on Google Code", na=False)
reports = reports[~imported]

# 3. Count the reports in each year
per_year = reports["CreatedAt"].dt.year.value_counts().sort_index()
print(per_year)

# 4. Draw the chart
fig, ax = plt.subplots(figsize=(9, 4.5))
bars = ax.bar(per_year.index.astype(str), per_year.values, color="#2a78d6", width=0.6)
ax.bar_label(bars, padding=3)
ax.set_title("Crash reports peaked in 2020", loc="left", pad=22)
ax.text(0, 1.03, "AnkiDroid crash reports opened each year (113 reports, imports removed)",
        transform=ax.transAxes, color="#666666", fontsize=9)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.set_yticks([])  # the labels already show the numbers
ax.tick_params(bottom=False)

# 5. Save it as an image
Path("charts").mkdir(exist_ok=True)
fig.savefig("charts/crashes_per_year.png", dpi=150, bbox_inches="tight")
print("Saved charts/crashes_per_year.png")