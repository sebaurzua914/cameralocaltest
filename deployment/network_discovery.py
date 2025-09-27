#!/usr/bin/env python3
"""
network_discovery.py
Sistema de descubrimiento automático de cámaras IP
Soluciona el problema de IPs dinámicas mediante múltiples métodos
"""

import socket
import subprocess
import json
import time
import threading
from concurrent.futures import ThreadPoolExecutor
import requests
import cv2
import netifaces
import nmap
from zeroconf import ServiceBrowser, Zeroconf, ServiceListener
import xml.etree.ElementTree as ET

class CameraDiscovery:
    def __init__(self):
        self.discovered_cameras = []
        self.known_cameras = {}  # MAC -> Camera info
        self.discovery_methods = [
            self.discover_by_onvif,
            self.discover_by_port_scan,
            self.discover_by_upnp,
            self.discover_by_mdns,
            self.discover_by_arp_scan
        ]
    
    def get_network_range(self):
        """Obtener rango de red local"""
        try:
            # Obtener gateway por defecto
            gateways = netifaces.gateways()
            default_gateway = gateways['default'][netifaces.AF_INET][0]
            
            # Obtener interfaces de red
            for interface in netifaces.interfaces():
                addrs = netifaces.ifaddresses(interface)
                if netifaces.AF_INET in addrs:
                    for addr in addrs[netifaces.AF_INET]:
                        ip = addr['addr']
                        netmask = addr['netmask']
                        
                        # Calcular red
                        network = self.calculate_network(ip, netmask)
                        if self.ip_in_network(default_gateway, network, netmask):
                            return network
            
            return "192.168.1.0/24"  # Fallback
        except:
            return "192.168.1.0/24"
    
    def calculate_network(self, ip, netmask):
        """Calcular dirección de red"""
        ip_parts = [int(x) for x in ip.split('.')]
        mask_parts = [int(x) for x in netmask.split('.')]
        network_parts = [ip_parts[i] & mask_parts[i] for i in range(4)]
        
        # Calcular CIDR
        cidr = sum([bin(x).count('1') for x in mask_parts])
        return f"{'.'.join(map(str, network_parts))}/{cidr}"
    
    def ip_in_network(self, ip, network, netmask):
        """Verificar si IP está en la red"""
        try:
            import ipaddress
            return ipaddress.ip_address(ip) in ipaddress.ip_network(network, strict=False)
        except:
            return False
    
    def discover_by_onvif(self):
        """Descubrimiento por protocolo ONVIF"""
        print("🔍 Buscando cámaras por ONVIF...")
        discovered = []
        
        try:
            from onvif import ONVIFCamera
            
            # Escanear rango de red común
            network_range = self.get_network_range()
            base_ip = network_range.split('/')[0].rsplit('.', 1)[0]
            
            def check_onvif(ip):
                try:
                    # Puertos ONVIF comunes
                    for port in [80, 8080, 8000, 8899]:
                        try:
                            cam = ONVIFCamera(ip, port, 'admin', 'admin')
                            device_info = cam.devicemgmt.GetDeviceInformation()
                            
                            camera_info = {
                                'ip': ip,
                                'port': port,
                                'protocol': 'onvif',
                                'manufacturer': device_info.Manufacturer,
                                'model': device_info.Model,
                                'mac': self.get_mac_address(ip),
                                'method': 'ONVIF'
                            }
                            discovered.append(camera_info)
                            print(f"✓ ONVIF: {ip}:{port} - {device_info.Manufacturer} {device_info.Model}")
                            break
                        except:
                            continue
                except:
                    pass
            
            # Escaneo paralelo
            with ThreadPoolExecutor(max_workers=20) as executor:
                futures = []
                for i in range(1, 255):
                    ip = f"{base_ip}.{i}"
                    futures.append(executor.submit(check_onvif, ip))
                
                for future in futures:
                    future.result()
        
        except ImportError:
            print("⚠️  Librería ONVIF no disponible, instalando...")
            subprocess.run(['pip', 'install', 'onvif-zeep'], check=False)
        
        return discovered
    
    def discover_by_port_scan(self):
        """Descubrimiento por escaneo de puertos RTSP"""
        print("🔍 Buscando cámaras por escaneo de puertos...")
        discovered = []
        
        try:
            nm = nmap.PortScanner()
            network_range = self.get_network_range()
            
            # Escanear puertos comunes de cámaras
            result = nm.scan(network_range, '554,8554,80,8080,8000')
            
            for host in nm.all_hosts():
                if nm[host].state() == 'up':
                    for port in nm[host]['tcp']:
                        if nm[host]['tcp'][port]['state'] == 'open':
                            if port in [554, 8554]:  # Puertos RTSP
                                camera_info = {
                                    'ip': host,
                                    'port': port,
                                    'protocol': 'rtsp',
                                    'mac': self.get_mac_address(host),
                                    'method': 'Port Scan'
                                }
                                
                                # Intentar obtener más información
                                if self.test_rtsp_connection(host, port):
                                    discovered.append(camera_info)
                                    print(f"✓ RTSP: {host}:{port}")
        
        except ImportError:
            print("⚠️  Librería nmap no disponible, instalando...")
            subprocess.run(['pip', 'install', 'python-nmap'], check=False)
        
        return discovered
    
    def discover_by_upnp(self):
        """Descubrimiento por UPnP"""
        print("🔍 Buscando cámaras por UPnP...")
        discovered = []
        
        try:
            # Enviar solicitud M-SEARCH
            msg = \
                'M-SEARCH * HTTP/1.1\r\n' \
                'HOST:239.255.255.250:1900\r\n' \
                'ST:upnp:rootdevice\r\n' \
                'MX:2\r\n' \
                'MAN:"ssdp:discover"\r\n' \
                '\r\n'
            
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(5)
            sock.sendto(msg.encode(), ('239.255.255.250', 1900))
            
            responses = []
            try:
                while True:
                    data, addr = sock.recvfrom(1024)
                    response = data.decode()
                    if 'camera' in response.lower() or 'ipcam' in response.lower():
                        responses.append((response, addr[0]))
            except socket.timeout:
                pass
            
            sock.close()
            
            for response, ip in responses:
                camera_info = {
                    'ip': ip,
                    'protocol': 'upnp',
                    'mac': self.get_mac_address(ip),
                    'method': 'UPnP',
                    'upnp_info': response
                }
                discovered.append(camera_info)
                print(f"✓ UPnP: {ip}")
        
        except Exception as e:
            print(f"⚠️  Error en UPnP: {e}")
        
        return discovered
    
    def discover_by_mdns(self):
        """Descubrimiento por mDNS/Bonjour"""
        print("🔍 Buscando cámaras por mDNS...")
        discovered = []
        
        class CameraListener(ServiceListener):
            def __init__(self, parent):
                self.parent = parent
                self.cameras = []
            
            def add_service(self, zeroconf, type, name):
                info = zeroconf.get_service_info(type, name)
                if info and ('camera' in name.lower() or 'rtsp' in type.lower()):
                    ip = socket.inet_ntoa(info.addresses[0])
                    camera_info = {
                        'ip': ip,
                        'port': info.port,
                        'protocol': 'mdns',
                        'name': name,
                        'mac': self.parent.get_mac_address(ip),
                        'method': 'mDNS'
                    }
                    self.cameras.append(camera_info)
                    print(f"✓ mDNS: {ip}:{info.port} - {name}")
        
        try:
            zeroconf = Zeroconf()
            listener = CameraListener(self)
            
            # Buscar servicios comunes de cámaras
            services = ["_rtsp._tcp.local.", "_http._tcp.local.", "_onvif._tcp.local."]
            browsers = []
            
            for service in services:
                browser = ServiceBrowser(zeroconf, service, listener)
                browsers.append(browser)
            
            time.sleep(10)  # Esperar respuestas
            
            zeroconf.close()
            discovered = listener.cameras
        
        except Exception as e:
            print(f"⚠️  Error en mDNS: {e}")
        
        return discovered
    
    def discover_by_arp_scan(self):
        """Descubrimiento por tabla ARP y fingerprinting"""
        print("🔍 Buscando cámaras por ARP scan...")
        discovered = []
        
        try:
            # Obtener tabla ARP
            result = subprocess.run(['arp', '-a'], capture_output=True, text=True)
            arp_entries = result.stdout.split('\n')
            
            # Vendors conocidos de cámaras IP
            camera_vendors = [
                'hikvision', 'dahua', 'axis', 'uniview', 'tiandy',
                'hanwha', 'bosch', 'panasonic', 'sony', 'vivotek'
            ]
            
            for entry in arp_entries:
                if '(' in entry and ')' in entry:
                    try:
                        ip = entry.split('(')[1].split(')')[0]
                        mac = entry.split('at ')[1].split(' ')[0]
                        
                        # Verificar si es una cámara por MAC vendor
                        vendor = self.get_mac_vendor(mac)
                        if any(cam_vendor in vendor.lower() for cam_vendor in camera_vendors):
                            camera_info = {
                                'ip': ip,
                                'mac': mac,
                                'vendor': vendor,
                                'method': 'ARP Scan'
                            }
                            
                            # Verificar si responde en puertos de cámara
                            if self.test_camera_ports(ip):
                                discovered.append(camera_info)
                                print(f"✓ ARP: {ip} - {vendor}")
                    except:
                        continue
        
        except Exception as e:
            print(f"⚠️  Error en ARP scan: {e}")
        
        return discovered
    
    def get_mac_address(self, ip):
        """Obtener dirección MAC de una IP"""
        try:
            result = subprocess.run(['arp', '-n', ip], capture_output=True, text=True)
            if result.returncode == 0:
                lines = result.stdout.split('\n')
                for line in lines:
                    if ip in line:
                        parts = line.split()
                        for part in parts:
                            if ':' in part and len(part) == 17:
                                return part.upper()
        except:
            pass
        return None
    
    def get_mac_vendor(self, mac):
        """Obtener vendor de dirección MAC"""
        try:
            oui = mac.replace(':', '').upper()[:6]
            # Aquí podrías usar una API o base de datos de OUI
            # Por simplicidad, algunos vendors comunes:
            vendors = {
                '001E09': 'Hikvision',
                '8C8590': 'Dahua',
                '00408C': 'Axis',
                'B4A3A6': 'Uniview'
            }
            return vendors.get(oui, 'Unknown')
        except:
            return 'Unknown'
    
    def test_rtsp_connection(self, ip, port=554, timeout=5):
        """Probar conexión RTSP"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except:
            return False
    
    def test_camera_ports(self, ip):
        """Probar puertos comunes de cámaras"""
        common_ports = [80, 554, 8080, 8000, 8554]
        for port in common_ports:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(2)
                result = sock.connect_ex((ip, port))
                sock.close()
                if result == 0:
                    return True
            except:
                continue
        return False
    
    def discover_all(self):
        """Ejecutar todos los métodos de descubrimiento"""
        print("🚀 Iniciando descubrimiento completo de cámaras...")
        all_cameras = []
        
        for method in self.discovery_methods:
            try:
                cameras = method()
                all_cameras.extend(cameras)
            except Exception as e:
                print(f"⚠️  Error en {method.__name__}: {e}")
        
        # Eliminar duplicados por IP
        unique_cameras = {}
        for camera in all_cameras:
            ip = camera['ip']
            if ip not in unique_cameras:
                unique_cameras[ip] = camera
            else:
                # Combinar información
                unique_cameras[ip].update(camera)
        
        self.discovered_cameras = list(unique_cameras.values())
        return self.discovered_cameras
    
    def save_discovered_cameras(self, filename='discovered_cameras.json'):
        """Guardar cámaras descubiertas"""
        with open(filename, 'w') as f:
            json.dump(self.discovered_cameras, f, indent=2)
        print(f"💾 Cámaras guardadas en {filename}")
    
    def load_known_cameras(self, filename='known_cameras.json'):
        """Cargar cámaras conocidas"""
        try:
            with open(filename, 'r') as f:
                self.known_cameras = json.load(f)
            print(f"📖 Cámaras conocidas cargadas desde {filename}")
        except FileNotFoundError:
            print("📝 No hay archivo de cámaras conocidas")
    
    def update_known_cameras(self):
        """Actualizar base de datos de cámaras conocidas"""
        for camera in self.discovered_cameras:
            if camera.get('mac'):
                self.known_cameras[camera['mac']] = camera
        
        with open('known_cameras.json', 'w') as f:
            json.dump(self.known_cameras, f, indent=2)
        print("💾 Base de datos de cámaras actualizada")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Descubrimiento de cámaras IP')
    parser.add_argument('--method', choices=['onvif', 'port', 'upnp', 'mdns', 'arp', 'all'], 
                       default='all', help='Método de descubrimiento')
    parser.add_argument('--save', action='store_true', help='Guardar resultados')
    parser.add_argument('--load', action='store_true', help='Cargar cámaras conocidas')
    
    args = parser.parse_args()
    
    discovery = CameraDiscovery()
    
    if args.load:
        discovery.load_known_cameras()
    
    if args.method == 'all':
        cameras = discovery.discover_all()
    else:
        method_map = {
            'onvif': discovery.discover_by_onvif,
            'port': discovery.discover_by_port_scan,
            'upnp': discovery.discover_by_upnp,
            'mdns': discovery.discover_by_mdns,
            'arp': discovery.discover_by_arp_scan
        }
        cameras = method_map[args.method]()
    
    print(f"\n📊 Resumen de descubrimiento:")
    print(f"Cámaras encontradas: {len(cameras)}")
    
    for i, camera in enumerate(cameras, 1):
        print(f"\n🎥 Cámara {i}:")
        for key, value in camera.items():
            if key != 'upnp_info':  # Evitar imprimir info muy larga
                print(f"  {key}: {value}")
    
    if args.save:
        discovery.save_discovered_cameras()
        discovery.update_known_cameras()

if __name__ == "__main__":
    main()
