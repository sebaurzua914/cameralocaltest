using System;
using System.Globalization;
using System.Web.Http;
using KorexCameraApi.Data;
using KorexCameraApi.Models;

namespace KorexCameraApi.Controllers
{
    /// <summary>
    /// API Controller para recibir datos de las cámaras Python
    /// Usa ADO.NET directo sin Entity Framework
    /// Compatible con .NET Framework 4.7.2
    /// </summary>
    [RoutePrefix("api/camera")]
    public class CameraDataController : ApiController
    {
        private KorexDataAccess _dataAccess;

        public CameraDataController()
        {
            _dataAccess = new KorexDataAccess();
        }

        /// <summary>
        /// Endpoint para guardar transacciones
        /// POST: api/camera/transaction
        /// </summary>
        [HttpPost]
        [Route("transaction")]
        public IHttpActionResult SaveTransaction([FromBody] TransactionRequest request)
        {
            try
            {
                if (request == null || request.Actions == null || request.Actions.Length == 0)
                {
                    return BadRequest("Los datos de la transacción son inválidos");
                }

                // Extraer ClientId y CashierId del TransactionType
                // Formato esperado: "transaccion:clientId:cashierId"
                var parts = request.TransactionType.Split(':');
                string clientId = parts.Length > 1 ? parts[1] : null;
                string cashierId = parts.Length > 2 ? parts[2] : null;

                int insertedCount = 0;

                // Guardar cada acción como un registro separado
                foreach (var action in request.Actions)
                {
                    var transaction = new Transaction
                    {
                        TransactionKey = request.TransactionType,
                        ClientId = clientId,
                        CashierId = cashierId,
                        Action = action,
                        CreatedAt = DateTime.Now
                    };

                    _dataAccess.InsertTransaction(transaction);
                    insertedCount++;
                }

                return Ok(new ApiResponse
                {
                    Success = true,
                    Message = $"Transacción guardada exitosamente. {insertedCount} acciones registradas.",
                    Data = new { TransactionType = request.TransactionType, ActionsCount = insertedCount }
                });
            }
            catch (Exception ex)
            {
                return InternalServerError(new Exception($"Error al guardar transacción: {ex.Message}"));
            }
        }

        /// <summary>
        /// Endpoint para guardar logs de transacciones
        /// POST: api/camera/log
        /// </summary>
        [HttpPost]
        [Route("log")]
        public IHttpActionResult SaveLog([FromBody] TransactionLogRequest request)
        {
            try
            {
                if (request == null)
                {
                    return BadRequest("Los datos del log son inválidos");
                }

                // Parsear fechas del formato Python
                DateTime? startTime = null;
                DateTime? endTime = null;

                if (!string.IsNullOrEmpty(request.Inicio))
                {
                    DateTime.TryParseExact(request.Inicio, "yyyy-MM-dd HH:mm:ss",
                        CultureInfo.InvariantCulture, DateTimeStyles.None, out DateTime parsedStart);
                    startTime = parsedStart;
                }

                if (!string.IsNullOrEmpty(request.Fin))
                {
                    DateTime.TryParseExact(request.Fin, "yyyy-MM-dd HH:mm:ss",
                        CultureInfo.InvariantCulture, DateTimeStyles.None, out DateTime parsedEnd);
                    endTime = parsedEnd;
                }

                var log = new TransactionLog
                {
                    ClientId = request.ClientId,
                    CashierId = request.CashierId,
                    Reason = request.Razon,
                    Events = request.Eventos,
                    Duration = request.Duracion,
                    StartTime = startTime,
                    EndTime = endTime,
                    PaymentMethod = request.PaymentMethod,
                    Type = request.Type,
                    LogDate = DateTime.Today,
                    CreatedAt = DateTime.Now
                };

                long logId = _dataAccess.InsertTransactionLog(log);

                return Ok(new ApiResponse
                {
                    Success = true,
                    Message = "Log guardado exitosamente",
                    Data = new { LogId = logId }
                });
            }
            catch (Exception ex)
            {
                return InternalServerError(new Exception($"Error al guardar log: {ex.Message}"));
            }
        }

        /// <summary>
        /// Endpoint para guardar alertas de anomalías
        /// POST: api/camera/anomaly
        /// </summary>
        [HttpPost]
        [Route("anomaly")]
        public IHttpActionResult SaveAnomaly([FromBody] AnomalyAlertRequest request)
        {
            try
            {
                if (request == null)
                {
                    return BadRequest("Los datos de la anomalía son inválidos");
                }

                // Parsear timestamp
                DateTime? timestamp = null;
                if (!string.IsNullOrEmpty(request.Timestamp))
                {
                    DateTime.TryParseExact(request.Timestamp, "yyyy-MM-dd HH:mm:ss",
                        CultureInfo.InvariantCulture, DateTimeStyles.None, out DateTime parsedTimestamp);
                    timestamp = parsedTimestamp;
                }

                var alert = new AnomalyAlert
                {
                    Type = request.Tipo,
                    Description = request.Descripcion,
                    Timestamp = timestamp,
                    TransactionState = request.Estado_Transaccion,
                    ClientId = request.Cliente_ID,
                    CashierId = request.Cajero_ID,
                    Severity = request.Severidad,
                    AlertDate = DateTime.Today,
                    CreatedAt = DateTime.Now
                };

                long alertId = _dataAccess.InsertAnomalyAlert(alert);

                return Ok(new ApiResponse
                {
                    Success = true,
                    Message = "Alerta de anomalía guardada exitosamente",
                    Data = new { AlertId = alertId, Severity = alert.Severity }
                });
            }
            catch (Exception ex)
            {
                return InternalServerError(new Exception($"Error al guardar anomalía: {ex.Message}"));
            }
        }

        /// <summary>
        /// Endpoint de prueba para verificar que la API está funcionando
        /// GET: api/camera/health
        /// </summary>
        [HttpGet]
        [Route("health")]
        public IHttpActionResult HealthCheck()
        {
            try
            {
                // Verificar conexión a base de datos
                var canConnect = _dataAccess.TestConnection();

                return Ok(new ApiResponse
                {
                    Success = true,
                    Message = "API funcionando correctamente",
                    Data = new
                    {
                        DatabaseConnected = canConnect,
                        Timestamp = DateTime.Now,
                        Version = "1.0.0",
                        Framework = "ADO.NET"
                    }
                });
            }
            catch (Exception ex)
            {
                return InternalServerError(new Exception($"Error en health check: {ex.Message}"));
            }
        }

        /// <summary>
        /// Obtener resumen de transacciones del día
        /// GET: api/camera/summary/today
        /// </summary>
        [HttpGet]
        [Route("summary/today")]
        public IHttpActionResult GetTodaySummary()
        {
            try
            {
                var summary = _dataAccess.GetTodaySummary();

                return Ok(new ApiResponse
                {
                    Success = true,
                    Message = "Resumen obtenido exitosamente",
                    Data = new
                    {
                        Date = summary.Date,
                        TotalTransactions = summary.TotalTransactions,
                        TotalAnomalies = summary.TotalAnomalies,
                        AvgDuration = summary.AvgDuration
                    }
                });
            }
            catch (Exception ex)
            {
                return InternalServerError(new Exception($"Error al obtener resumen: {ex.Message}"));
            }
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                _dataAccess?.Dispose();
            }
            base.Dispose(disposing);
        }
    }
}
