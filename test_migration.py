#!/usr/bin/env python3
"""
Test de migración de Redis a API .NET Core
Este archivo prueba la conexión y envío de datos a la API
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.config import Config
from src.redis_transaction_handler import HttpTransactionHandler
import time

def test_migration():
    """
    Prueba la migración completa con los tres tipos de datos
    """
    print("=== TEST DE MIGRACIÓN REDIS -> API .NET ===")
    print(f"API URL: {Config.REDIS_URL}")
    print(f"ID Dispositivo: {Config.ID_DISPOSITIVO}")
    print(f"Nombre DVR: {Config.NOMBRE_DVR}")  
    print(f"Número Cámara: {Config.NUMERO_CAMARA}")
    print()

    # Crear handler con nueva configuración
    handler = HttpTransactionHandler(
        Config.REDIS_URL,
        Config.ID_DISPOSITIVO,
        Config.NOMBRE_DVR,
        Config.NUMERO_CAMARA
    )

    print("1. Probando envío de TRANSACCIÓN...")
    try:
        handler.save_transaction(
            "transaccion:12:34",
            ["dinero_mano", "entrega_boleta", "caja_abierta"]
        )
        print("   ✅ Transacción enviada exitosamente")
    except Exception as e:
        print(f"   ❌ Error enviando transacción: {e}")

    print("\n2. Probando envío de LOG...")
    try:
        log_data = {
            "Cliente ID": 12,
            "Cajero ID": 34, 
            "Razon": "Cliente ID: 12 salió de zona por gracia",
            "Eventos": "dinero_mano, entrega_boleta",
            "Duracion": 16.9276334718082,
            "Inicio": "2025-08-29 16:36:29",
            "Fin": "2025-08-29 16:36:46",
            "Payment Method": "dinero_mano",
            "Type": "normal"
        }
        handler.save_log(log_data)
        print("   ✅ Log enviado exitosamente")
    except Exception as e:
        print(f"   ❌ Error enviando log: {e}")

    print("\n3. Probando envío de ANOMALÍA...")
    try:
        anomaly_data = {
            "Tipo": "Anomalía Caja Abierta",
            "Descripcion": "Caja registradora abierta por más de 20.0 segundos", 
            "Timestamp": "2025-10-21 16:07:08",
            "Estado_Transaccion": "IdleState",
            "Cliente_ID": "N/A",
            "Cajero_ID": "N/A", 
            "Severidad": "ALTA"
        }
        handler.save_anomaly_alert(anomaly_data)
        print("   ✅ Anomalía enviada exitosamente")
    except Exception as e:
        print(f"   ❌ Error enviando anomalía: {e}")

    handler.close()
    print("\n=== PRUEBA COMPLETADA ===")
    print("Si no hubo errores, la migración funciona correctamente!")
    print("Recuerda verificar que los datos aparezcan en tu base de datos SQL Server")

if __name__ == "__main__":
    test_migration()
