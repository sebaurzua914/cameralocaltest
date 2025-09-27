#!/usr/bin/env python3
"""
configure_client.py
Herramienta de configuración para clientes Renni
Permite configurar dispositivos de forma interactiva o por línea de comandos
"""

import argparse
import json
import os
import sys
import ipaddress
from pathlib import Path
import redis
import cv2

class RenniConfigurator:
    def __init__(self):
        self.config = {
            'client_id': '',
            'location': '',
            'cameras': [],
            'redis_url': '',
            'detection_zones': [],
            'thresholds': {
                'confidence': 0.55,
                'cash_register_timeout': 20.0,
                'idle_reset_timeout': 30.0
            }
        }
    
    def validate_ip(self, ip):
        """Validar dirección IP"""
        try:
            ipaddress.ip_address(ip)
            return True
        except ValueError:
            return False
    
    def test_camera_connection(self, ip, username="admin", password="admin"):
        """Probar conexión con cámara IP"""
        rtsp_url = f"rtsp://{username}:{password}@{ip}:554/cam/realmonitor?channel=1&subtype=0"
        
        print(f"Probando conexión con cámara: {ip}")
        cap = cv2.VideoCapture(rtsp_url)
        
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                print(f"✓ Cámara {ip} conectada correctamente")
                cap.release()
                return True
            else:
                print(f"✗ No se pudo leer frame de cámara {ip}")
        else:
            print(f"✗ No se pudo conectar a cámara {ip}")
        
        cap.release()
        return False
    
    def test_redis_connection(self, redis_url):
        """Probar conexión con Redis"""
        try:
            r = redis.from_url(redis_url)
            r.ping()
            print(f"✓ Conexión Redis exitosa")
            return True
        except Exception as e:
            print(f"✗ Error conectando a Redis: {e}")
            return False
    
    def interactive_setup(self):
        """Configuración interactiva"""
        print("=== Configuración Interactiva Renni ===\n")
        
        # Información básica del cliente
        self.config['client_id'] = input("ID del Cliente: ").strip()
        self.config['location'] = input("Ubicación/Local: ").strip()
        
        # Configuración de cámaras
        print("\n--- Configuración de Cámaras ---")
        while True:
            camera_ip = input("IP de cámara (Enter para terminar): ").strip()
            if not camera_ip:
                break
            
            if not self.validate_ip(camera_ip):
                print("IP inválida, intente nuevamente")
                continue
            
            # Probar conexión
            username = input(f"Usuario para cámara {camera_ip} [admin]: ").strip() or "admin"
            password = input(f"Contraseña para cámara {camera_ip} [admin]: ").strip() or "admin"
            
            if self.test_camera_connection(camera_ip, username, password):
                self.config['cameras'].append({
                    'ip': camera_ip,
                    'username': username,
                    'password': password,
                    'channel': '1'
                })
            else:
                retry = input("¿Agregar cámara de todas formas? (y/N): ").lower()
                if retry == 'y':
                    self.config['cameras'].append({
                        'ip': camera_ip,
                        'username': username,
                        'password': password,
                        'channel': '1'
                    })
        
        # Configuración Redis
        print("\n--- Configuración Redis ---")
        redis_url = input("URL Redis (Enter para usar default): ").strip()
        if redis_url:
            if self.test_redis_connection(redis_url):
                self.config['redis_url'] = redis_url
            else:
                use_anyway = input("¿Usar URL de todas formas? (y/N): ").lower()
                if use_anyway == 'y':
                    self.config['redis_url'] = redis_url
        
        # Configuración de umbrales
        print("\n--- Configuración de Detección ---")
        confidence = input(f"Umbral de confianza [{self.config['thresholds']['confidence']}]: ").strip()
        if confidence:
            try:
                self.config['thresholds']['confidence'] = float(confidence)
            except ValueError:
                print("Valor inválido, usando default")
        
        timeout = input(f"Timeout caja abierta (segundos) [{self.config['thresholds']['cash_register_timeout']}]: ").strip()
        if timeout:
            try:
                self.config['thresholds']['cash_register_timeout'] = float(timeout)
            except ValueError:
                print("Valor inválido, usando default")
    
    def generate_config_file(self, output_path="src/config_client.py"):
        """Generar archivo de configuración"""
        config_content = f'''# Configuración generada automáticamente
# Cliente: {self.config['client_id']}
# Ubicación: {self.config['location']}

import os
from src.config import Config

class ClientConfig(Config):
    # Información del cliente
    CLIENT_ID = "{self.config['client_id']}"
    LOCATION = "{self.config['location']}"
    
    # Configuración de cámaras
'''
        
        if self.config['cameras']:
            primary_camera = self.config['cameras'][0]
            config_content += f'''    USERNAME = "{primary_camera['username']}"
    PASSWORD = "{primary_camera['password']}"
    IP = "{primary_camera['ip']}"
    PORT = "554"
    CHANNEL = "{primary_camera['channel']}"
    
    # Lista de todas las cámaras
    CAMERAS = {json.dumps(self.config['cameras'], indent=8)}
'''
        
        if self.config['redis_url']:
            config_content += f'''    
    # Configuración Redis
    REDIS_URL = "{self.config['redis_url']}"
'''
        
        config_content += f'''    
    # Umbrales de detección
    CONFIDENCE_THRESHOLD = {self.config['thresholds']['confidence']}
    CASH_REGISTER_OPEN_TIMEOUT_SECONDS = {self.config['thresholds']['cash_register_timeout']}
    IDLE_RESET_TIMEOUT_SECONDS = {self.config['thresholds']['idle_reset_timeout']}
    
    # Configuración específica del cliente
    ENABLE_CAPTURE = True
    CAPTURE_DIR = f"capture/{{CLIENT_ID}}"
    SHOW_ANNOTATIONS = True
'''
        
        # Crear directorio si no existe
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Escribir archivo
        with open(output_path, 'w') as f:
            f.write(config_content)
        
        print(f"✓ Configuración guardada en: {output_path}")
    
    def save_json_config(self, output_path="config_client.json"):
        """Guardar configuración en JSON"""
        with open(output_path, 'w') as f:
            json.dump(self.config, f, indent=2)
        print(f"✓ Configuración JSON guardada en: {output_path}")
    
    def load_json_config(self, input_path="config_client.json"):
        """Cargar configuración desde JSON"""
        try:
            with open(input_path, 'r') as f:
                self.config = json.load(f)
            print(f"✓ Configuración cargada desde: {input_path}")
            return True
        except FileNotFoundError:
            print(f"✗ Archivo no encontrado: {input_path}")
            return False
        except json.JSONDecodeError:
            print(f"✗ Error leyendo JSON: {input_path}")
            return False
    
    def validate_config(self):
        """Validar configuración actual"""
        errors = []
        
        if not self.config['client_id']:
            errors.append("ID de cliente requerido")
        
        if not self.config['location']:
            errors.append("Ubicación requerida")
        
        if not self.config['cameras']:
            errors.append("Al menos una cámara requerida")
        
        for i, camera in enumerate(self.config['cameras']):
            if not self.validate_ip(camera['ip']):
                errors.append(f"IP inválida en cámara {i+1}: {camera['ip']}")
        
        if errors:
            print("✗ Errores de validación:")
            for error in errors:
                print(f"  - {error}")
            return False
        else:
            print("✓ Configuración válida")
            return True
    
    def print_summary(self):
        """Mostrar resumen de configuración"""
        print("\n=== Resumen de Configuración ===")
        print(f"Cliente: {self.config['client_id']}")
        print(f"Ubicación: {self.config['location']}")
        print(f"Cámaras configuradas: {len(self.config['cameras'])}")
        
        for i, camera in enumerate(self.config['cameras']):
            print(f"  Cámara {i+1}: {camera['ip']} ({camera['username']})")
        
        if self.config['redis_url']:
            print(f"Redis: Configurado")
        else:
            print(f"Redis: Usando configuración default")
        
        print(f"Umbral confianza: {self.config['thresholds']['confidence']}")
        print(f"Timeout caja: {self.config['thresholds']['cash_register_timeout']}s")

def main():
    parser = argparse.ArgumentParser(description='Configurador Renni')
    parser.add_argument('--client-id', help='ID del cliente')
    parser.add_argument('--location', help='Ubicación del local')
    parser.add_argument('--cameras', help='IPs de cámaras separadas por coma')
    parser.add_argument('--redis-url', help='URL de Redis')
    parser.add_argument('--interactive', '-i', action='store_true', help='Modo interactivo')
    parser.add_argument('--load-json', help='Cargar configuración desde JSON')
    parser.add_argument('--save-json', help='Guardar configuración en JSON')
    parser.add_argument('--output', '-o', default='src/config_client.py', help='Archivo de salida')
    parser.add_argument('--validate', action='store_true', help='Solo validar configuración')
    parser.add_argument('--test-cameras', action='store_true', help='Probar conexión de cámaras')
    
    args = parser.parse_args()
    
    configurator = RenniConfigurator()
    
    # Cargar desde JSON si se especifica
    if args.load_json:
        if not configurator.load_json_config(args.load_json):
            sys.exit(1)
    
    # Modo interactivo
    if args.interactive:
        configurator.interactive_setup()
    else:
        # Configuración por argumentos
        if args.client_id:
            configurator.config['client_id'] = args.client_id
        if args.location:
            configurator.config['location'] = args.location
        if args.cameras:
            camera_ips = [ip.strip() for ip in args.cameras.split(',')]
            for ip in camera_ips:
                if configurator.validate_ip(ip):
                    configurator.config['cameras'].append({
                        'ip': ip,
                        'username': 'admin',
                        'password': 'admin',
                        'channel': '1'
                    })
        if args.redis_url:
            configurator.config['redis_url'] = args.redis_url
    
    # Solo validar
    if args.validate:
        if configurator.validate_config():
            print("✓ Configuración válida")
            sys.exit(0)
        else:
            sys.exit(1)
    
    # Probar cámaras
    if args.test_cameras:
        print("Probando conexión de cámaras...")
        for i, camera in enumerate(configurator.config['cameras']):
            print(f"\nCámara {i+1}:")
            configurator.test_camera_connection(camera['ip'], camera['username'], camera['password'])
        sys.exit(0)
    
    # Validar configuración antes de generar archivos
    if not configurator.validate_config():
        sys.exit(1)
    
    # Mostrar resumen
    configurator.print_summary()
    
    # Guardar JSON si se especifica
    if args.save_json:
        configurator.save_json_config(args.save_json)
    
    # Generar archivo de configuración
    configurator.generate_config_file(args.output)
    
    print(f"\n✓ Configuración completada exitosamente")
    print(f"Archivo generado: {args.output}")

if __name__ == "__main__":
    main()
