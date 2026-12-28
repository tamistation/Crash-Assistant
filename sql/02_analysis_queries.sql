USE CrashAssistant;
GO

-- 1. How many crashes are open and closed?
SELECT Status, COUNT(*) AS Total
FROM Reports
GROUP BY Status;

-- 2. Which labels are used most?
SELECT TOP 5 l.Name, COUNT(*) AS Total
FROM Labels l
JOIN ReportLabels rl ON rl.LabelId = l.LabelId
GROUP BY l.Name
ORDER BY Total DESC;

-- 3. How many days does it take to close a crash?
SELECT AVG(DATEDIFF(DAY, CreatedAt, ClosedAt)) AS AvgDays,
       MAX(DATEDIFF(DAY, CreatedAt, ClosedAt)) AS MaxDays
FROM Reports
WHERE ClosedAt IS NOT NULL;

-- 4. How many reports mention NullPointerException?
SELECT COUNT(*) AS Total
FROM Reports
WHERE Body LIKE '%NullPointerException%';

-- 5. Which reports mention OutOfMemoryError, newest first?
SELECT IssueNumber, Title
FROM Reports
WHERE Body LIKE '%OutOfMemoryError%'
ORDER BY CreatedAt DESC;

-- 6. How many crashes were reported each year?
SELECT YEAR(CreatedAt) AS ReportYear, COUNT(*) AS Total
FROM Reports
GROUP BY YEAR(CreatedAt)
ORDER BY ReportYear;

-- 7. Which exceptions are mentioned most?
SELECT e.ExceptionName, COUNT(*) AS Total
FROM (VALUES ('NullPointerException'), ('IllegalStateException'),
             ('ClassCastException'), ('IllegalArgumentException'),
             ('OutOfMemoryError'), ('SecurityException'),
             ('SQLiteException')) AS e(ExceptionName)
JOIN Reports r ON r.Body LIKE '%' + e.ExceptionName + '%'
GROUP BY e.ExceptionName
ORDER BY Total DESC;

-- 8. Which 5 crashes took longest to close?
SELECT TOP 5 IssueNumber, Title,
       DATEDIFF(DAY, CreatedAt, ClosedAt) AS DaysToClose
FROM Reports
WHERE ClosedAt IS NOT NULL
ORDER BY DaysToClose DESC;

-- 9. How many reports have no labels?
SELECT COUNT(*) AS NoLabels
FROM Reports r
LEFT JOIN ReportLabels rl ON rl.ReportId = r.ReportId
WHERE rl.ReportId IS NULL;

-- 10. How did the number of crashes change from the previous year?
WITH Yearly AS (
    SELECT YEAR(CreatedAt) AS ReportYear, COUNT(*) AS Total
    FROM Reports
    GROUP BY YEAR(CreatedAt)
)
SELECT ReportYear, Total,
       Total - LAG(Total) OVER (ORDER BY ReportYear) AS Change
FROM Yearly
ORDER BY ReportYear;