import pyodbc

SERVER = "localhost"  # use the same server name you typed in SSMS

drivers = [d for d in pyodbc.drivers() if "ODBC Driver" in d]
print("Drivers found:", drivers)

connection = pyodbc.connect(
    f"DRIVER={{{drivers[-1]}}};"
    f"SERVER={SERVER};"
    "DATABASE=CrashAssistant;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

row = connection.execute("SELECT DB_NAME()").fetchone()
print("Connected to:", row[0])
connection.close()