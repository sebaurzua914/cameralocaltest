using System;
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace KorexCameraApi.Models
{
    /// <summary>
    /// Modelo para transacciones individuales
    /// </summary>
    [Table("Camera_Transactions")]
    public class Transaction
    {
        [Key]
        public long Id { get; set; }

        [Required]
        [StringLength(200)]
        public string TransactionKey { get; set; }

        [StringLength(50)]
        public string ClientId { get; set; }

        [StringLength(50)]
        public string CashierId { get; set; }

        public string Action { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.Now;
    }

    /// <summary>
    /// Modelo para logs de transacciones
    /// </summary>
    [Table("Camera_TransactionLogs")]
    public class TransactionLog
    {
        [Key]
        public long Id { get; set; }

        [StringLength(50)]
        public string ClientId { get; set; }

        [StringLength(50)]
        public string CashierId { get; set; }

        [StringLength(200)]
        public string Reason { get; set; }

        public string Events { get; set; }

        public double? Duration { get; set; }

        public DateTime? StartTime { get; set; }

        public DateTime? EndTime { get; set; }

        [StringLength(100)]
        public string PaymentMethod { get; set; }

        [StringLength(100)]
        public string Type { get; set; }

        [Column(TypeName = "date")]
        public DateTime LogDate { get; set; } = DateTime.Today;

        public DateTime CreatedAt { get; set; } = DateTime.Now;
    }

    /// <summary>
    /// Modelo para alertas de anomalías
    /// </summary>
    [Table("Camera_AnomalyAlerts")]
    public class AnomalyAlert
    {
        [Key]
        public long Id { get; set; }

        [StringLength(200)]
        public string Type { get; set; }

        public string Description { get; set; }

        public DateTime? Timestamp { get; set; }

        [StringLength(100)]
        public string TransactionState { get; set; }

        [StringLength(50)]
        public string ClientId { get; set; }

        [StringLength(50)]
        public string CashierId { get; set; }

        [StringLength(50)]
        public string Severity { get; set; }

        [Column(TypeName = "date")]
        public DateTime AlertDate { get; set; } = DateTime.Today;

        public DateTime CreatedAt { get; set; } = DateTime.Now;
    }

    // ===== DTOs para recibir datos desde Python =====

    /// <summary>
    /// DTO para recibir datos de transacción desde Python
    /// </summary>
    public class TransactionRequest
    {
        [Required]
        public string TransactionType { get; set; }

        [Required]
        public string[] Actions { get; set; }
    }

    /// <summary>
    /// DTO para recibir logs desde Python
    /// </summary>
    public class TransactionLogRequest
    {
        public string ClientId { get; set; }
        public string CashierId { get; set; }
        public string Razon { get; set; }
        public string Eventos { get; set; }
        public double Duracion { get; set; }
        public string Inicio { get; set; }
        public string Fin { get; set; }
        public string PaymentMethod { get; set; }
        public string Type { get; set; }
    }

    /// <summary>
    /// DTO para recibir alertas de anomalías desde Python
    /// </summary>
    public class AnomalyAlertRequest
    {
        public string Tipo { get; set; }
        public string Descripcion { get; set; }
        public string Timestamp { get; set; }
        public string Estado_Transaccion { get; set; }
        public string Cliente_ID { get; set; }
        public string Cajero_ID { get; set; }
        public string Severidad { get; set; }
    }

    /// <summary>
    /// Respuesta genérica de la API
    /// </summary>
    public class ApiResponse
    {
        public bool Success { get; set; }
        public string Message { get; set; }
        public object Data { get; set; }
    }
}
