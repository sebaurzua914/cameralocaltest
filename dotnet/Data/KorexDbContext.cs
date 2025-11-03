using System;
using System.Configuration;
using System.Data;
using System.Data.SqlClient;
using KorexCameraApi.Models;

namespace KorexCameraApi.Data
{
    /// <summary>
    /// Data Access Layer usando ADO.NET (sin Entity Framework)
    /// Compatible con .NET Framework 4.7.2
    /// </summary>
    public class KorexDataAccess : IDisposable
    {
        private readonly string _connectionString;
        private SqlConnection _connection;

        public KorexDataAccess()
        {
            _connectionString = ConfigurationManager.ConnectionStrings["KorexConnection"].ConnectionString;
        }

        private SqlConnection GetConnection()
        {
            if (_connection == null)
            {
                _connection = new SqlConnection(_connectionString);
            }
            if (_connection.State != ConnectionState.Open)
            {
                _connection.Open();
            }
            return _connection;
        }

        /// <summary>
        /// Verifica si la base de datos está accesible
        /// </summary>
        public bool TestConnection()
        {
            try
            {
                using (var conn = new SqlConnection(_connectionString))
                {
                    conn.Open();
                    return true;
                }
            }
            catch
            {
                return false;
            }
        }

        /// <summary>
        /// Inserta una transacción en la base de datos
        /// </summary>
        public long InsertTransaction(Transaction transaction)
        {
            const string query = @"
                INSERT INTO Camera_Transactions (TransactionKey, ClientId, CashierId, Action, CreatedAt)
                VALUES (@TransactionKey, @ClientId, @CashierId, @Action, @CreatedAt);
                SELECT CAST(SCOPE_IDENTITY() AS BIGINT);";

            using (var cmd = new SqlCommand(query, GetConnection()))
            {
                cmd.Parameters.AddWithValue("@TransactionKey", transaction.TransactionKey);
                cmd.Parameters.AddWithValue("@ClientId", (object)transaction.ClientId ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@CashierId", (object)transaction.CashierId ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@Action", (object)transaction.Action ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@CreatedAt", transaction.CreatedAt);

                return (long)cmd.ExecuteScalar();
            }
        }

        /// <summary>
        /// Inserta un log de transacción en la base de datos
        /// </summary>
        public long InsertTransactionLog(TransactionLog log)
        {
            const string query = @"
                INSERT INTO Camera_TransactionLogs
                (ClientId, CashierId, Reason, Events, Duration, StartTime, EndTime, PaymentMethod, Type, LogDate, CreatedAt)
                VALUES
                (@ClientId, @CashierId, @Reason, @Events, @Duration, @StartTime, @EndTime, @PaymentMethod, @Type, @LogDate, @CreatedAt);
                SELECT CAST(SCOPE_IDENTITY() AS BIGINT);";

            using (var cmd = new SqlCommand(query, GetConnection()))
            {
                cmd.Parameters.AddWithValue("@ClientId", (object)log.ClientId ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@CashierId", (object)log.CashierId ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@Reason", (object)log.Reason ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@Events", (object)log.Events ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@Duration", log.Duration.HasValue ? (object)log.Duration.Value : DBNull.Value);
                cmd.Parameters.AddWithValue("@StartTime", log.StartTime.HasValue ? (object)log.StartTime.Value : DBNull.Value);
                cmd.Parameters.AddWithValue("@EndTime", log.EndTime.HasValue ? (object)log.EndTime.Value : DBNull.Value);
                cmd.Parameters.AddWithValue("@PaymentMethod", (object)log.PaymentMethod ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@Type", (object)log.Type ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@LogDate", log.LogDate);
                cmd.Parameters.AddWithValue("@CreatedAt", log.CreatedAt);

                return (long)cmd.ExecuteScalar();
            }
        }

        /// <summary>
        /// Inserta una alerta de anomalía en la base de datos
        /// </summary>
        public long InsertAnomalyAlert(AnomalyAlert alert)
        {
            const string query = @"
                INSERT INTO Camera_AnomalyAlerts
                (Type, Description, Timestamp, TransactionState, ClientId, CashierId, Severity, AlertDate, CreatedAt)
                VALUES
                (@Type, @Description, @Timestamp, @TransactionState, @ClientId, @CashierId, @Severity, @AlertDate, @CreatedAt);
                SELECT CAST(SCOPE_IDENTITY() AS BIGINT);";

            using (var cmd = new SqlCommand(query, GetConnection()))
            {
                cmd.Parameters.AddWithValue("@Type", (object)alert.Type ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@Description", (object)alert.Description ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@Timestamp", alert.Timestamp.HasValue ? (object)alert.Timestamp.Value : DBNull.Value);
                cmd.Parameters.AddWithValue("@TransactionState", (object)alert.TransactionState ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@ClientId", (object)alert.ClientId ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@CashierId", (object)alert.CashierId ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@Severity", (object)alert.Severity ?? DBNull.Value);
                cmd.Parameters.AddWithValue("@AlertDate", alert.AlertDate);
                cmd.Parameters.AddWithValue("@CreatedAt", alert.CreatedAt);

                return (long)cmd.ExecuteScalar();
            }
        }

        /// <summary>
        /// Obtiene el resumen de transacciones del día
        /// </summary>
        public DailySummary GetTodaySummary()
        {
            var today = DateTime.Today;

            const string query = @"
                SELECT
                    COUNT(*) AS TotalTransactions,
                    AVG(Duration) AS AvgDuration
                FROM Camera_TransactionLogs
                WHERE LogDate = @Today;

                SELECT COUNT(*) AS TotalAnomalies
                FROM Camera_AnomalyAlerts
                WHERE AlertDate = @Today;";

            using (var cmd = new SqlCommand(query, GetConnection()))
            {
                cmd.Parameters.AddWithValue("@Today", today);

                using (var reader = cmd.ExecuteReader())
                {
                    var summary = new DailySummary { Date = today };

                    // Primera consulta: TransactionLogs
                    if (reader.Read())
                    {
                        summary.TotalTransactions = reader.GetInt32(0);
                        summary.AvgDuration = reader.IsDBNull(1) ? 0.0 : reader.GetDouble(1);
                    }

                    // Segunda consulta: AnomalyAlerts
                    if (reader.NextResult() && reader.Read())
                    {
                        summary.TotalAnomalies = reader.GetInt32(0);
                    }

                    return summary;
                }
            }
        }

        public void Dispose()
        {
            if (_connection != null)
            {
                if (_connection.State != ConnectionState.Closed)
                {
                    _connection.Close();
                }
                _connection.Dispose();
                _connection = null;
            }
        }
    }

    /// <summary>
    /// Clase para el resumen diario
    /// </summary>
    public class DailySummary
    {
        public DateTime Date { get; set; }
        public int TotalTransactions { get; set; }
        public int TotalAnomalies { get; set; }
        public double AvgDuration { get; set; }
    }
}
