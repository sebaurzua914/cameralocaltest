-- =============================================
-- Script para crear tablas en SQL Server
-- Base de datos: Korex Camera System
-- Compatible con SQL Server 2008+ (Standard 80)
-- =============================================

-- Verificar si estamos en la base de datos correcta
IF DB_NAME() <> 'KorexV1'
BEGIN
    PRINT 'ADVERTENCIA: No estas en la base de datos KorexCameraDB';
    PRINT 'Ejecuta: USE KorexCameraDB; GO';
END
GO

-- Eliminar tablas si existen (opcional - comentar si no quieres recrear)
IF OBJECT_ID('dbo.Camera_Transactions', 'U') IS NOT NULL
    DROP TABLE dbo.Camera_Transactions;
IF OBJECT_ID('dbo.Camera_TransactionLogs', 'U') IS NOT NULL
    DROP TABLE dbo.Camera_TransactionLogs;
IF OBJECT_ID('dbo.Camera_AnomalyAlerts', 'U') IS NOT NULL
    DROP TABLE dbo.Camera_AnomalyAlerts;
GO

-- Eliminar vistas si existen
IF OBJECT_ID('dbo.vw_Camera_DailyTransactionSummary', 'V') IS NOT NULL
    DROP VIEW dbo.vw_Camera_DailyTransactionSummary;
IF OBJECT_ID('dbo.vw_Camera_RecentAnomalies', 'V') IS NOT NULL
    DROP VIEW dbo.vw_Camera_RecentAnomalies;
GO

-- =============================================
-- Tabla: Camera_Transactions
-- Almacena las acciones individuales de cada transaccion
-- =============================================
CREATE TABLE dbo.Camera_Transactions (
    Id BIGINT IDENTITY(1,1) NOT NULL,
    TransactionKey NVARCHAR(200) NOT NULL,
    ClientId NVARCHAR(50) NULL,
    CashierId NVARCHAR(50) NULL,
    Action NVARCHAR(MAX) NULL,
    CreatedAt DATETIME2 NOT NULL DEFAULT GETDATE(),
    CONSTRAINT PK_Transactions PRIMARY KEY CLUSTERED (Id ASC)
);
GO

-- Indices para Camera_Transactions
CREATE NONCLUSTERED INDEX IX_Camera_Transactions_TransactionKey
    ON dbo.Camera_Transactions(TransactionKey);
CREATE NONCLUSTERED INDEX IX_Camera_Transactions_CreatedAt
    ON dbo.Camera_Transactions(CreatedAt);
GO

-- =============================================
-- Tabla: Camera_TransactionLogs
-- Almacena el resumen completo de cada transaccion
-- =============================================
CREATE TABLE dbo.Camera_TransactionLogs (
    Id BIGINT IDENTITY(1,1) NOT NULL,
    ClientId NVARCHAR(50) NULL,
    CashierId NVARCHAR(50) NULL,
    Reason NVARCHAR(200) NULL,
    Events NVARCHAR(MAX) NULL,
    Duration FLOAT NULL,
    StartTime DATETIME2 NULL,
    EndTime DATETIME2 NULL,
    PaymentMethod NVARCHAR(100) NULL,
    Type NVARCHAR(100) NULL,
    LogDate DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
    CreatedAt DATETIME2 NOT NULL DEFAULT GETDATE(),
    CONSTRAINT PK_TransactionLogs PRIMARY KEY CLUSTERED (Id ASC)
);
GO

-- Indices para Camera_TransactionLogs
CREATE NONCLUSTERED INDEX IX_Camera_TransactionLogs_LogDate
    ON dbo.Camera_TransactionLogs(LogDate);
CREATE NONCLUSTERED INDEX IX_Camera_TransactionLogs_ClientId
    ON dbo.Camera_TransactionLogs(ClientId);
CREATE NONCLUSTERED INDEX IX_Camera_TransactionLogs_CashierId
    ON dbo.Camera_TransactionLogs(CashierId);
CREATE NONCLUSTERED INDEX IX_Camera_TransactionLogs_CreatedAt
    ON dbo.Camera_TransactionLogs(CreatedAt);
CREATE NONCLUSTERED INDEX IX_Camera_TransactionLogs_PaymentMethod
    ON dbo.Camera_TransactionLogs(PaymentMethod);
CREATE NONCLUSTERED INDEX IX_Camera_TransactionLogs_Type
    ON dbo.Camera_TransactionLogs(Type);
GO

-- =============================================
-- Tabla: Camera_AnomalyAlerts
-- Almacena alertas de anomalias detectadas
-- =============================================
CREATE TABLE dbo.Camera_AnomalyAlerts (
    Id BIGINT IDENTITY(1,1) NOT NULL,
    Type NVARCHAR(200) NULL,
    Description NVARCHAR(MAX) NULL,
    Timestamp DATETIME2 NULL,
    TransactionState NVARCHAR(100) NULL,
    ClientId NVARCHAR(50) NULL,
    CashierId NVARCHAR(50) NULL,
    Severity NVARCHAR(50) NULL,
    AlertDate DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
    CreatedAt DATETIME2 NOT NULL DEFAULT GETDATE(),
    CONSTRAINT PK_AnomalyAlerts PRIMARY KEY CLUSTERED (Id ASC)
);
GO

-- Indices para Camera_AnomalyAlerts
CREATE NONCLUSTERED INDEX IX_Camera_AnomalyAlerts_AlertDate
    ON dbo.Camera_AnomalyAlerts(AlertDate);
CREATE NONCLUSTERED INDEX IX_Camera_AnomalyAlerts_Severity
    ON dbo.Camera_AnomalyAlerts(Severity);
CREATE NONCLUSTERED INDEX IX_Camera_AnomalyAlerts_Timestamp
    ON dbo.Camera_AnomalyAlerts(Timestamp);
CREATE NONCLUSTERED INDEX IX_Camera_AnomalyAlerts_CreatedAt
    ON dbo.Camera_AnomalyAlerts(CreatedAt);
GO

-- =============================================
-- Vista: vw_Camera_DailyTransactionSummary
-- Resumen diario de transacciones
-- =============================================
CREATE VIEW dbo.vw_Camera_DailyTransactionSummary
AS
SELECT
    LogDate,
    COUNT(*) AS TotalTransactions,
    AVG(Duration) AS AvgDuration,
    SUM(CASE WHEN Type = 'Normal' THEN 1 ELSE 0 END) AS NormalTransactions,
    SUM(CASE WHEN Type = 'Anomaly' THEN 1 ELSE 0 END) AS AnomalyTransactions,
    SUM(CASE WHEN PaymentMethod = 'pago_tarjeta' THEN 1 ELSE 0 END) AS CardPayments,
    SUM(CASE WHEN PaymentMethod = 'dinero_mano' THEN 1 ELSE 0 END) AS CashPayments,
    MIN(StartTime) AS FirstTransaction,
    MAX(EndTime) AS LastTransaction
FROM dbo.Camera_TransactionLogs
GROUP BY LogDate;
GO

-- =============================================
-- Vista: vw_Camera_RecentAnomalies
-- Ultimas 100 anomalias detectadas
-- =============================================
CREATE VIEW dbo.vw_Camera_RecentAnomalies
AS
SELECT TOP 100
    Id,
    Type,
    Description,
    Timestamp,
    ClientId,
    CashierId,
    Severity,
    TransactionState,
    CreatedAt
FROM dbo.Camera_AnomalyAlerts
ORDER BY CreatedAt DESC;
GO

-- =============================================
-- Verificacion y mensaje de exito
-- =============================================
PRINT '===========================================';
PRINT 'TABLAS CREADAS EXITOSAMENTE CON PREFIJO Camera_';
PRINT '===========================================';
PRINT '';
PRINT 'Tablas creadas:';
PRINT '  - Camera_Transactions';
PRINT '  - Camera_TransactionLogs';
PRINT '  - Camera_AnomalyAlerts';
PRINT '';
PRINT 'Vistas creadas:';
PRINT '  - vw_Camera_DailyTransactionSummary';
PRINT '  - vw_Camera_RecentAnomalies';
PRINT '';
PRINT 'Base de datos lista para usar!';
GO
