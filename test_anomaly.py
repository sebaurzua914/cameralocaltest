#!/usr/bin/env python3
"""
Script de prueba para verificar la funcionalidad de detección de anomalías
de caja registradora abierta por más de 20 segundos.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.config import Config
from src.monitor import CashRegisterMonitor
import numpy as np
import time

# Simular detecciones de supervision
class MockDetections:
    def __init__(self, class_ids, confidences):
        self.class_id = np.array(class_ids)
        self.confidence = np.array(confidences)
    
    def __getitem__(self, mask):
        """Permite usar indexing booleano como en supervision.Detections"""
        if isinstance(mask, tuple):
            # Manejar múltiples condiciones con &
            combined_mask = mask[0]
            for m in mask[1:]:
                combined_mask = combined_mask & m
            mask = combined_mask
        
        filtered_class_ids = self.class_id[mask] if len(self.class_id) > 0 else np.array([])
        filtered_confidences = self.confidence[mask] if len(self.confidence) > 0 else np.array([])
        
        return MockDetections(filtered_class_ids, filtered_confidences)
    
    def __len__(self):
        return len(self.class_id)

def test_cash_register_anomaly():
    print("=== PRUEBA DE ANOMALÍA DE CAJA ABIERTA ===")
    
    # Configuración
    config = Config()
    print(f"Timeout configurado: {config.CASH_REGISTER_OPEN_TIMEOUT_SECONDS} segundos")
    
    # Modelo simulado
    model_names = {0: "person", 1: "caja_abierta", 2: "entrega_boleta"}
    
    # Crear monitor
    monitor = CashRegisterMonitor(model_names, "caja_abierta", config)
    
    # Frame simulado
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    
    print("\n1. Probando detección normal (caja cerrada)...")
    detections_closed = MockDetections([], [])
    _, _, is_open, anomaly = monitor.update_and_get_status(frame, detections_closed, 0.5)
    print(f"   Caja abierta: {is_open}, Anomalía: {anomaly}")
    
    print("\n2. Simulando caja abierta por menos de 20 segundos...")
    detections_open = MockDetections([1], [0.8])
    
    for i in range(5):
        _, _, is_open, anomaly = monitor.update_and_get_status(frame, detections_open, 0.5)
        print(f"   Segundo {i+1}: Caja abierta: {is_open}, Anomalía: {anomaly}")
        time.sleep(1)
    
    print("\n3. Simulando caja abierta por MÁS de 20 segundos...")
    # Simular que han pasado 21 segundos modificando el tiempo de inicio
    monitor.cash_register_open_start_time = time.time() - 21
    
    _, _, is_open, anomaly = monitor.update_and_get_status(frame, detections_open, 0.5)
    print(f"   Después de 21 segundos: Caja abierta: {is_open}, Anomalía: {anomaly}")
    
    print("\n4. Probando reset cuando se cierra la caja...")
    _, _, is_open, anomaly = monitor.update_and_get_status(frame, detections_closed, 0.5)
    print(f"   Caja cerrada: Caja abierta: {is_open}, Anomalía: {anomaly}")
    
    print("\n=== PRUEBA COMPLETADA ===")

if __name__ == "__main__":
    test_cash_register_anomaly()
