import requests
import datetime
import json
from typing import List, Dict, Any

class HttpTransactionHandler:
    """
    Reemplazo de RedisTransactionHandler que envía datos a API REST en SQL Server
    """
    def __init__(self, api_base_url: str, timeout: int = 10):
        """
        Inicializa el handler HTTP

        Args:
            api_base_url: URL base de la API (ej: http://tu-servidor.com/api/camera)
            timeout: Timeout para peticiones HTTP en segundos
        """
        self.api_base_url = api_base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })

        # Verificar conexión al iniciar
        try:
            response = self.session.get(f"{self.api_base_url}/health", timeout=self.timeout)
            if response.status_code == 200:
                print("Connected to API successfully!")
                print(f"API Response: {response.json()}")
            else:
                print(f"Warning: API health check returned status {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to API: {e}")
            print(f"Make sure the API is running at: {self.api_base_url}")

    def save_transaction(self, transaction_type: str, actions: List[str]):
        """
        Guarda una transacción en la base de datos SQL Server vía API

        Args:
            transaction_type: Tipo de transacción (ej: "transaccion:client_id:cashier_id")
            actions: Lista de acciones/eventos de la transacción
        """
        try:
            payload = {
                "TransactionType": transaction_type,
                "Actions": actions
            }

            response = self.session.post(
                f"{self.api_base_url}/transaction",
                json=payload,
                timeout=self.timeout
            )

            if response.status_code == 200:
                # print(f"Transaction saved successfully: {transaction_type}")
                pass
            else:
                print(f"Error saving transaction: HTTP {response.status_code} - {response.text}")

        except requests.exceptions.Timeout:
            print(f"Timeout saving transaction to API (timeout: {self.timeout}s)")
        except requests.exceptions.RequestException as e:
            print(f"Error saving transaction to API: {e}")

    def save_log(self, log_data: Dict[str, Any]):
        """
        Guarda un log de transacción en la base de datos SQL Server vía API

        Args:
            log_data: Diccionario con datos del log
                     Esperado: ClientId, CashierId, Razon, Eventos, Duracion,
                               Inicio, Fin, PaymentMethod, Type
        """
        try:
            # Mapear nombres de campos de Python a los esperados por la API
            payload = {
                "ClientId": log_data.get("Cliente ID"),
                "CashierId": log_data.get("Cajero ID"),
                "Razon": log_data.get("Razon"),
                "Eventos": log_data.get("Eventos"),
                "Duracion": float(log_data.get("Duracion", 0)),
                "Inicio": log_data.get("Inicio"),
                "Fin": log_data.get("Fin"),
                "PaymentMethod": log_data.get("Payment Method"),
                "Type": log_data.get("Type")
            }

            response = self.session.post(
                f"{self.api_base_url}/log",
                json=payload,
                timeout=self.timeout
            )

            if response.status_code == 200:
                # print(f"Transaction log saved successfully")
                pass
            else:
                print(f"Error saving log: HTTP {response.status_code} - {response.text}")

        except requests.exceptions.Timeout:
            print(f"Timeout saving log to API (timeout: {self.timeout}s)")
        except requests.exceptions.RequestException as e:
            print(f"Error saving log to API: {e}")

    def save_anomaly_alert(self, anomaly_data: Dict[str, Any]):
        """
        Guarda una alerta de anomalía en la base de datos SQL Server vía API

        Args:
            anomaly_data: Diccionario con datos de la anomalía
                         Esperado: Tipo, Descripcion, Timestamp, Estado_Transaccion,
                                   Cliente_ID, Cajero_ID, Severidad
        """
        try:
            payload = {
                "Tipo": anomaly_data.get("Tipo"),
                "Descripcion": anomaly_data.get("Descripcion"),
                "Timestamp": anomaly_data.get("Timestamp"),
                "Estado_Transaccion": anomaly_data.get("Estado_Transaccion"),
                "Cliente_ID": anomaly_data.get("Cliente_ID"),
                "Cajero_ID": anomaly_data.get("Cajero_ID"),
                "Severidad": anomaly_data.get("Severidad")
            }

            response = self.session.post(
                f"{self.api_base_url}/anomaly",
                json=payload,
                timeout=self.timeout
            )

            if response.status_code == 200:
                print(f"Anomaly alert saved successfully: {anomaly_data.get('Tipo')}")
            else:
                print(f"Error saving anomaly: HTTP {response.status_code} - {response.text}")

        except requests.exceptions.Timeout:
            print(f"Timeout saving anomaly to API (timeout: {self.timeout}s)")
        except requests.exceptions.RequestException as e:
            print(f"Error saving anomaly to API: {e}")

    def close(self):
        """Cierra la sesión HTTP"""
        self.session.close()


# Alias para compatibilidad con código existente
RedisTransactionHandler = HttpTransactionHandler
