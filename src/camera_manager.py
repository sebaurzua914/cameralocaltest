#!/usr/bin/env python3
"""
camera_manager.py
Gestor de cámaras con reconexión automática y descubrimiento dinámico
Soluciona problemas de IPs dinámicas y conexiones perdidas
"""

import cv2
import time
import threading
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import subprocess
import sys
import os

# Agregar path para importar módulos locales
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deployment.network_discovery import CameraDiscovery

class CameraConnection:
    def __init__(self, camera_info: dict, credentials: dict = None):
        self.camera_info = camera_info
        self.ip = camera_info['ip']
        self.mac = camera_info.get('mac')
        self.credentials = credentials or {'username': 'admin', 'password': 'admin'}
        
        self.cap = None
        self.is_connected = False
        self.last_frame = None
        self.last_successful_connection = None
        self.connection_attempts = 0
        self.max_attempts = 5
        
        # URLs RTSP a probar
        self.rtsp_urls = self._generate_rtsp_urls()
        self.current_url_index = 0
        
        # Threading
        self.lock = threading.Lock()
        self.reconnect_thread = None
        self.should_reconnect = True
        
        # Estadísticas
        self.stats = {
            'total_connections': 0,
            'failed_connections': 0,
            'last_error': None,
            'uptime_start': None,
            'frames_received': 0
        }
    
    def _generate_rtsp_urls(self) -> List[str]:
        """Generar lista de URLs RTSP comunes para probar"""
        username = self.credentials['username']
        password = self.credentials['password']
        ip = self.ip
        
        urls = [
            # Hikvision
            f"rtsp://{username}:{password}@{ip}:554/Streaming/Channels/101",
            f"rtsp://{username}:{password}@{ip}:554/cam/realmonitor?channel=1&subtype=0",
            f"rtsp://{username}:{password}@{ip}:554/h264/ch1/main/av_stream",
            
            # Dahua
            f"rtsp://{username}:{password}@{ip}:554/cam/realmonitor?channel=1&subtype=1",
            f"rtsp://{username}:{password}@{ip}:554/live/ch1",
            
            # Axis
            f"rtsp://{username}:{password}@{ip}:554/axis-media/media.amp",
            f"rtsp://{username}:{password}@{ip}:554/onvif-media/media.amp",
            
            # Genérico
            f"rtsp://{username}:{password}@{ip}:554/stream1",
            f"rtsp://{username}:{password}@{ip}:554/live",
            f"rtsp://{username}:{password}@{ip}:554/",
            
            # Sin autenticación
            f"rtsp://{ip}:554/stream1",
            f"rtsp://{ip}:554/live",
        ]
        
        return urls
    
    def connect(self) -> bool:
        """Conectar a la cámara"""
        with self.lock:
            if self.is_connected and self.cap and self.cap.isOpened():
                return True
            
            self.stats['total_connections'] += 1
            
            # Probar cada URL RTSP
            for i, url in enumerate(self.rtsp_urls):
                try:
                    logging.info(f"Intentando conectar a {self.ip} con URL: {url}")
                    
                    cap = cv2.VideoCapture(url)
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reducir buffer
                    cap.set(cv2.CAP_PROP_TIMEOUT, 10000)  # 10 segundos timeout
                    
                    if cap.isOpened():
                        # Probar leer un frame
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            self.cap = cap
                            self.is_connected = True
                            self.last_successful_connection = datetime.now()
                            self.connection_attempts = 0
                            self.current_url_index = i
                            self.stats['uptime_start'] = datetime.now()
                            
                            logging.info(f"✓ Conectado a cámara {self.ip}")
                            return True
                    
                    cap.release()
                    
                except Exception as e:
                    logging.warning(f"Error conectando con URL {url}: {e}")
                    continue
            
            self.stats['failed_connections'] += 1
            self.connection_attempts += 1
            logging.error(f"✗ No se pudo conectar a cámara {self.ip}")
            return False
    
    def disconnect(self):
        """Desconectar de la cámara"""
        with self.lock:
            self.should_reconnect = False
            if self.cap:
                self.cap.release()
                self.cap = None
            self.is_connected = False
            
            if self.reconnect_thread and self.reconnect_thread.is_alive():
                self.reconnect_thread.join(timeout=1)
    
    def read_frame(self) -> Tuple[bool, Optional[any]]:
        """Leer frame de la cámara con reconexión automática"""
        with self.lock:
            if not self.is_connected or not self.cap:
                return False, None
            
            try:
                ret, frame = self.cap.read()
                if ret and frame is not None:
                    self.last_frame = frame
                    self.stats['frames_received'] += 1
                    return True, frame
                else:
                    # Frame inválido, marcar como desconectado
                    logging.warning(f"Frame inválido de cámara {self.ip}")
                    self.is_connected = False
                    self._start_reconnect_thread()
                    return False, self.last_frame  # Devolver último frame válido
                    
            except Exception as e:
                logging.error(f"Error leyendo frame de {self.ip}: {e}")
                self.is_connected = False
                self.stats['last_error'] = str(e)
                self._start_reconnect_thread()
                return False, self.last_frame
    
    def _start_reconnect_thread(self):
        """Iniciar hilo de reconexión automática"""
        if not self.should_reconnect:
            return
            
        if self.reconnect_thread and self.reconnect_thread.is_alive():
            return
        
        self.reconnect_thread = threading.Thread(target=self._reconnect_loop, daemon=True)
        self.reconnect_thread.start()
    
    def _reconnect_loop(self):
        """Bucle de reconexión automática"""
        while self.should_reconnect and self.connection_attempts < self.max_attempts:
            time.sleep(5)  # Esperar antes de reintentar
            
            if not self.should_reconnect:
                break
                
            logging.info(f"Reintentando conexión a cámara {self.ip} (intento {self.connection_attempts + 1})")
            
            if self.connect():
                logging.info(f"✓ Reconexión exitosa a cámara {self.ip}")
                break
            
            # Incrementar tiempo de espera exponencialmente
            wait_time = min(30, 5 * (2 ** self.connection_attempts))
            time.sleep(wait_time)
    
    def get_stats(self) -> dict:
        """Obtener estadísticas de la conexión"""
        stats = self.stats.copy()
        if self.stats['uptime_start']:
            stats['uptime_seconds'] = (datetime.now() - self.stats['uptime_start']).total_seconds()
        stats['is_connected'] = self.is_connected
        stats['current_ip'] = self.ip
        stats['mac_address'] = self.mac
        return stats


class CameraManager:
    def __init__(self, config=None):
        self.config = config
        self.cameras: Dict[str, CameraConnection] = {}
        self.discovery = CameraDiscovery()
        self.known_cameras = {}
        
        # Threading para descubrimiento periódico
        self.discovery_thread = None
        self.should_discover = True
        self.discovery_interval = 300  # 5 minutos
        
        # Cargar cámaras conocidas
        self.load_known_cameras()
        
        # Configurar logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
    
    def load_known_cameras(self):
        """Cargar cámaras conocidas desde archivo"""
        try:
            with open('known_cameras.json', 'r') as f:
                self.known_cameras = json.load(f)
            logging.info(f"Cargadas {len(self.known_cameras)} cámaras conocidas")
        except FileNotFoundError:
            logging.info("No hay archivo de cámaras conocidas")
            self.known_cameras = {}
    
    def save_known_cameras(self):
        """Guardar cámaras conocidas a archivo"""
        with open('known_cameras.json', 'w') as f:
            json.dump(self.known_cameras, f, indent=2)
        logging.info("Cámaras conocidas guardadas")
    
    def discover_cameras(self) -> List[dict]:
        """Descubrir cámaras en la red"""
        logging.info("🔍 Iniciando descubrimiento de cámaras...")
        
        discovered = self.discovery.discover_all()
        
        # Actualizar base de datos de cámaras conocidas
        for camera in discovered:
            if camera.get('mac'):
                self.known_cameras[camera['mac']] = camera
        
        self.save_known_cameras()
        return discovered
    
    def find_camera_by_mac(self, mac: str) -> Optional[dict]:
        """Buscar cámara por dirección MAC"""
        if mac in self.known_cameras:
            # Verificar si la IP sigue siendo válida
            camera_info = self.known_cameras[mac]
            if self._test_camera_connectivity(camera_info['ip']):
                return camera_info
            else:
                # IP cambió, buscar nueva IP
                logging.info(f"IP de cámara {mac} cambió, buscando nueva...")
                return self._find_new_ip_for_mac(mac)
        return None
    
    def _test_camera_connectivity(self, ip: str) -> bool:
        """Probar conectividad básica con cámara"""
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(3)
            result = sock.connect_ex((ip, 554))  # Puerto RTSP
            sock.close()
            return result == 0
        except:
            return False
    
    def _find_new_ip_for_mac(self, mac: str) -> Optional[dict]:
        """Buscar nueva IP para una MAC conocida"""
        # Escanear tabla ARP
        try:
            result = subprocess.run(['arp', '-a'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if mac.lower() in line.lower():
                    # Extraer IP
                    if '(' in line and ')' in line:
                        new_ip = line.split('(')[1].split(')')[0]
                        
                        # Actualizar información
                        camera_info = self.known_cameras[mac].copy()
                        camera_info['ip'] = new_ip
                        self.known_cameras[mac] = camera_info
                        self.save_known_cameras()
                        
                        logging.info(f"✓ Nueva IP encontrada para {mac}: {new_ip}")
                        return camera_info
        except Exception as e:
            logging.error(f"Error buscando nueva IP para {mac}: {e}")
        
        return None
    
    def add_camera(self, camera_info: dict, credentials: dict = None) -> str:
        """Agregar cámara al gestor"""
        camera_id = camera_info.get('mac', camera_info['ip'])
        
        if camera_id in self.cameras:
            logging.warning(f"Cámara {camera_id} ya existe")
            return camera_id
        
        connection = CameraConnection(camera_info, credentials)
        self.cameras[camera_id] = connection
        
        # Intentar conectar
        if connection.connect():
            logging.info(f"✓ Cámara {camera_id} agregada y conectada")
        else:
            logging.warning(f"⚠️  Cámara {camera_id} agregada pero no conectada")
        
        return camera_id
    
    def remove_camera(self, camera_id: str):
        """Remover cámara del gestor"""
        if camera_id in self.cameras:
            self.cameras[camera_id].disconnect()
            del self.cameras[camera_id]
            logging.info(f"Cámara {camera_id} removida")
    
    def get_camera_frame(self, camera_id: str) -> Tuple[bool, Optional[any]]:
        """Obtener frame de una cámara específica"""
        if camera_id not in self.cameras:
            return False, None
        
        return self.cameras[camera_id].read_frame()
    
    def get_primary_camera_frame(self) -> Tuple[bool, Optional[any]]:
        """Obtener frame de la cámara principal"""
        if not self.cameras:
            return False, None
        
        # Usar la primera cámara conectada
        for camera_id, camera in self.cameras.items():
            if camera.is_connected:
                return camera.read_frame()
        
        # Si ninguna está conectada, usar la primera disponible
        first_camera = next(iter(self.cameras.values()))
        return first_camera.read_frame()
    
    def reconnect_all_cameras(self):
        """Reconectar todas las cámaras"""
        logging.info("Reconectando todas las cámaras...")
        
        for camera_id, camera in self.cameras.items():
            if not camera.is_connected:
                threading.Thread(target=camera.connect, daemon=True).start()
    
    def start_periodic_discovery(self):
        """Iniciar descubrimiento periódico de cámaras"""
        if self.discovery_thread and self.discovery_thread.is_alive():
            return
        
        self.should_discover = True
        self.discovery_thread = threading.Thread(target=self._discovery_loop, daemon=True)
        self.discovery_thread.start()
        logging.info("Descubrimiento periódico iniciado")
    
    def stop_periodic_discovery(self):
        """Detener descubrimiento periódico"""
        self.should_discover = False
        if self.discovery_thread:
            self.discovery_thread.join(timeout=5)
        logging.info("Descubrimiento periódico detenido")
    
    def _discovery_loop(self):
        """Bucle de descubrimiento periódico"""
        while self.should_discover:
            try:
                # Verificar cámaras existentes
                for camera_id, camera in list(self.cameras.items()):
                    if not camera.is_connected and camera.mac:
                        # Buscar nueva IP por MAC
                        new_info = self.find_camera_by_mac(camera.mac)
                        if new_info and new_info['ip'] != camera.ip:
                            logging.info(f"Actualizando IP de cámara {camera_id}: {camera.ip} -> {new_info['ip']}")
                            camera.ip = new_info['ip']
                            camera.camera_info = new_info
                            camera.rtsp_urls = camera._generate_rtsp_urls()
                
                # Descubrir nuevas cámaras cada cierto tiempo
                if len(self.cameras) == 0:
                    self.discover_cameras()
                
                time.sleep(self.discovery_interval)
                
            except Exception as e:
                logging.error(f"Error en bucle de descubrimiento: {e}")
                time.sleep(60)  # Esperar más tiempo si hay error
    
    def get_all_camera_stats(self) -> Dict[str, dict]:
        """Obtener estadísticas de todas las cámaras"""
        stats = {}
        for camera_id, camera in self.cameras.items():
            stats[camera_id] = camera.get_stats()
        return stats
    
    def health_check(self) -> dict:
        """Verificación de salud del sistema de cámaras"""
        total_cameras = len(self.cameras)
        connected_cameras = sum(1 for cam in self.cameras.values() if cam.is_connected)
        
        health = {
            'timestamp': datetime.now().isoformat(),
            'total_cameras': total_cameras,
            'connected_cameras': connected_cameras,
            'connection_rate': connected_cameras / total_cameras if total_cameras > 0 else 0,
            'cameras': self.get_all_camera_stats()
        }
        
        return health
    
    def shutdown(self):
        """Apagar gestor de cámaras"""
        logging.info("Apagando gestor de cámaras...")
        
        self.stop_periodic_discovery()
        
        for camera_id, camera in self.cameras.items():
            camera.disconnect()
        
        self.cameras.clear()
        logging.info("Gestor de cámaras apagado")


# Integración con el sistema existente
class EnhancedCameraStream:
    """Versión mejorada de CameraStream con gestión automática"""
    
    def __init__(self, username, password, ip, port, channel, 
                 use_video_file=False, video_path=None, transaction_manager=None):
        self.original_config = {
            'username': username,
            'password': password,
            'ip': ip,
            'port': port,
            'channel': channel
        }
        
        self.use_video_file = use_video_file
        self.video_path = video_path
        self.transaction_manager = transaction_manager
        
        # Inicializar gestor de cámaras
        self.camera_manager = CameraManager()
        
        if not use_video_file:
            # Configurar cámara principal
            camera_info = {
                'ip': ip,
                'port': int(port),
                'protocol': 'rtsp'
            }
            credentials = {
                'username': username,
                'password': password
            }
            
            self.primary_camera_id = self.camera_manager.add_camera(camera_info, credentials)
            self.camera_manager.start_periodic_discovery()
        else:
            # Usar archivo de video
            self.video_cap = cv2.VideoCapture(video_path)
            self.primary_camera_id = None
    
    def connect(self):
        """Conectar al stream de cámara"""
        if self.use_video_file:
            return self.video_cap.isOpened()
        else:
            # El gestor de cámaras maneja la conexión automáticamente
            return True
    
    def read_frame(self):
        """Leer frame del stream"""
        if self.use_video_file:
            ret, frame = self.video_cap.read()
            if not ret:
                # Reiniciar video si llegó al final
                self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self.video_cap.read()
            return frame
        else:
            ret, frame = self.camera_manager.get_primary_camera_frame()
            if not ret or frame is None:
                # Crear frame negro como fallback
                import numpy as np
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(frame, "Reconectando camara...", (50, 240), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            return frame
    
    def get_fps(self):
        """Obtener FPS del stream"""
        if self.use_video_file:
            return self.video_cap.get(cv2.CAP_PROP_FPS)
        else:
            return 30  # FPS por defecto para cámaras IP
    
    def release(self):
        """Liberar recursos"""
        if self.use_video_file:
            self.video_cap.release()
        else:
            self.camera_manager.shutdown()
    
    def get_camera_health(self):
        """Obtener estado de salud de las cámaras"""
        if self.use_video_file:
            return {'status': 'video_file', 'healthy': True}
        else:
            return self.camera_manager.health_check()
