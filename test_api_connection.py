"""
Script de prueba para verificar la conexión a la API ASP.NET MVC
Ejecuta este script para asegurarte de que la API funciona correctamente
"""

import requests
import json
from datetime import datetime

# CAMBIA ESTA URL A LA DE TU SERVIDOR
API_BASE_URL = "http://localhost/KorexCameraApi/api/camera"

def test_health_check():
    """Prueba el endpoint de health check"""
    print("\n" + "="*60)
    print("TEST 1: Health Check")
    print("="*60)

    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)

        if response.status_code == 200:
            print("✅ API está funcionando correctamente!")
            data = response.json()
            print(f"   Respuesta: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            print(f"   Respuesta: {response.text}")
            return False

    except requests.exceptions.ConnectionError:
        print(f"❌ No se pudo conectar a la API en: {API_BASE_URL}")
        print("   Verifica que:")
        print("   1. IIS esté corriendo")
        print("   2. La aplicación esté publicada")
        print("   3. La URL sea correcta")
        return False
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        return False


def test_save_transaction():
    """Prueba guardar una transacción"""
    print("\n" + "="*60)
    print("TEST 2: Guardar Transacción")
    print("="*60)

    payload = {
        "TransactionType": "transaccion:TEST_CLIENT_001:TEST_CASHIER_001",
        "Actions": [
            "caja_abierta",
            "pago_tarjeta",
            "entrega_boleta"
        ]
    }

    try:
        response = requests.post(
            f"{API_BASE_URL}/transaction",
            json=payload,
            timeout=5
        )

        if response.status_code == 200:
            print("✅ Transacción guardada exitosamente!")
            data = response.json()
            print(f"   Respuesta: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            print(f"   Respuesta: {response.text}")
            return False

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_save_log():
    """Prueba guardar un log de transacción"""
    print("\n" + "="*60)
    print("TEST 3: Guardar Log de Transacción")
    print("="*60)

    now = datetime.now()
    payload = {
        "ClientId": "TEST_CLIENT_001",
        "CashierId": "TEST_CASHIER_001",
        "Razon": "Test de conexión",
        "Eventos": "caja_abierta, pago_tarjeta, entrega_boleta",
        "Duracion": 45.5,
        "Inicio": now.strftime("%Y-%m-%d %H:%M:%S"),
        "Fin": now.strftime("%Y-%m-%d %H:%M:%S"),
        "PaymentMethod": "pago_tarjeta",
        "Type": "Normal"
    }

    try:
        response = requests.post(
            f"{API_BASE_URL}/log",
            json=payload,
            timeout=5
        )

        if response.status_code == 200:
            print("✅ Log guardado exitosamente!")
            data = response.json()
            print(f"   Respuesta: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            print(f"   Respuesta: {response.text}")
            return False

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_save_anomaly():
    """Prueba guardar una alerta de anomalía"""
    print("\n" + "="*60)
    print("TEST 4: Guardar Alerta de Anomalía")
    print("="*60)

    now = datetime.now()
    payload = {
        "Tipo": "Test de Anomalía",
        "Descripcion": "Esta es una anomalía de prueba para verificar la API",
        "Timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
        "Estado_Transaccion": "TransactionActiveState",
        "Cliente_ID": "TEST_CLIENT_001",
        "Cajero_ID": "TEST_CASHIER_001",
        "Severidad": "MEDIA"
    }

    try:
        response = requests.post(
            f"{API_BASE_URL}/anomaly",
            json=payload,
            timeout=5
        )

        if response.status_code == 200:
            print("✅ Anomalía guardada exitosamente!")
            data = response.json()
            print(f"   Respuesta: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            print(f"   Respuesta: {response.text}")
            return False

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_get_summary():
    """Prueba obtener el resumen del día"""
    print("\n" + "="*60)
    print("TEST 5: Obtener Resumen del Día")
    print("="*60)

    try:
        response = requests.get(f"{API_BASE_URL}/summary/today", timeout=5)

        if response.status_code == 200:
            print("✅ Resumen obtenido exitosamente!")
            data = response.json()
            print(f"   Respuesta: {json.dumps(data, indent=2)}")
            return True
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            print(f"   Respuesta: {response.text}")
            return False

    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Ejecuta todas las pruebas"""
    print("\n" + "🔍 INICIANDO PRUEBAS DE CONEXIÓN A LA API".center(60, "="))
    print(f"URL Base: {API_BASE_URL}")

    results = []

    # Test 1: Health Check (crítico)
    if not test_health_check():
        print("\n" + "="*60)
        print("❌ PRUEBAS ABORTADAS")
        print("="*60)
        print("El health check falló. Resuelve este problema antes de continuar.")
        print("\nPosibles soluciones:")
        print("1. Verifica que IIS esté corriendo")
        print("2. Verifica que la aplicación esté publicada en IIS")
        print("3. Verifica la URL en este script y en config.py")
        print("4. Revisa los logs de IIS para más información")
        return

    results.append(("Health Check", True))

    # Test 2: Guardar transacción
    results.append(("Guardar Transacción", test_save_transaction()))

    # Test 3: Guardar log
    results.append(("Guardar Log", test_save_log()))

    # Test 4: Guardar anomalía
    results.append(("Guardar Anomalía", test_save_anomaly()))

    # Test 5: Obtener resumen
    results.append(("Obtener Resumen", test_get_summary()))

    # Resumen final
    print("\n" + "="*60)
    print("📊 RESUMEN DE PRUEBAS")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")

    print("\n" + "-"*60)
    print(f"Resultado: {passed}/{total} pruebas exitosas ({(passed/total)*100:.1f}%)")
    print("="*60)

    if passed == total:
        print("\n🎉 ¡Todas las pruebas pasaron exitosamente!")
        print("Tu API está lista para usar con la aplicación Python.")
        print("\nPróximos pasos:")
        print("1. Actualiza config.py con la URL correcta")
        print("2. Ejecuta tu aplicación principal: python main.py")
        print("3. Verifica los datos en SQL Server")
    else:
        print("\n⚠️ Algunas pruebas fallaron.")
        print("Revisa los errores anteriores y verifica:")
        print("- Conexión a SQL Server")
        print("- Permisos de usuario SQL")
        print("- Configuración de Web.config")
        print("- Logs de IIS para más información")


if __name__ == "__main__":
    main()
