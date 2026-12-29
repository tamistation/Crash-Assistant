USE CrashAssistant;
GO

CREATE OR ALTER VIEW vw_CrashDashboard AS
SELECT
    IssueNumber,
    Title,
    Status,
    YEAR(CreatedAt) AS ReportYear,
    DATEDIFF(DAY, CreatedAt, ClosedAt) AS DaysToClose,
    CASE  -- uses the first match in this list
        WHEN Body LIKE '%NullPointerException%'     THEN 'NullPointerException'
        WHEN Body LIKE '%IllegalStateException%'    THEN 'IllegalStateException'
        WHEN Body LIKE '%ClassCastException%'       THEN 'ClassCastException'
        WHEN Body LIKE '%IllegalArgumentException%' THEN 'IllegalArgumentException'
        WHEN Body LIKE '%OutOfMemoryError%'         THEN 'OutOfMemoryError'
        WHEN Body LIKE '%SecurityException%'        THEN 'SecurityException'
        WHEN Body LIKE '%SQLiteException%'          THEN 'SQLiteException'
        ELSE 'Other'
    END AS ExceptionType
FROM Reports
WHERE Body NOT LIKE '%Originally reported on Google Code%';
GO