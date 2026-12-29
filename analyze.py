import pandas as pd
import pyodbc

# 1. Connect to SQL Server
drivers = [d for d in pyodbc.drivers() if "ODBC Driver" in d]
connection = pyodbc.connect(
    f"DRIVER={{{drivers[-1]}}};"
    "SERVER=localhost;"
    "DATABASE=CrashAssistant;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

# 2. Run a query and keep the result as a table in Python
reports = pd.read_sql(
    "SELECT IssueNumber, Title, Body, Status, CreatedAt, ClosedAt FROM Reports",
    connection,
)
connection.close()

# 3. Take a first look
print("Rows and columns:", reports.shape)
print(reports[["IssueNumber", "Title", "Status"]].head())
print(reports["Status"].value_counts())

# 4. How many days did each crash take to close?
reports["DaysToClose"] = (reports["ClosedAt"] - reports["CreatedAt"]).dt.days
print("Average:", round(reports["DaysToClose"].mean(), 1))
print("Median:", reports["DaysToClose"].median())