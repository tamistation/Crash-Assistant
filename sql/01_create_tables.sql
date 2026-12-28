USE CrashAssistant;
GO

CREATE TABLE Apps (
    AppId    INT IDENTITY(1,1) PRIMARY KEY,
    Name     NVARCHAR(100) NOT NULL,
    RepoName NVARCHAR(200) NOT NULL UNIQUE
);

CREATE TABLE Reports (
    ReportId    INT IDENTITY(1,1) PRIMARY KEY,
    AppId       INT NOT NULL REFERENCES Apps(AppId),  -- foreign key
    IssueNumber INT NOT NULL,
    Title       NVARCHAR(500) NOT NULL,
    Body        NVARCHAR(MAX) NULL,       -- some issues have no description
    Status      NVARCHAR(20) NOT NULL CHECK (Status IN ('open', 'closed')),
    CreatedAt   DATETIME2 NOT NULL,
    ClosedAt    DATETIME2 NULL,           -- empty while the issue is open
    Url         NVARCHAR(500) NOT NULL,
    CONSTRAINT UQ_Reports_App_Issue UNIQUE (AppId, IssueNumber)  -- no duplicates
);

CREATE TABLE Labels (
    LabelId INT IDENTITY(1,1) PRIMARY KEY,
    Name    NVARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE ReportLabels (
    ReportId INT NOT NULL REFERENCES Reports(ReportId),
    LabelId  INT NOT NULL REFERENCES Labels(LabelId),
    PRIMARY KEY (ReportId, LabelId)       -- same label only once per report
);