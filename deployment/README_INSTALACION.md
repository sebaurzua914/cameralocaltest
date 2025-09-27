# Guía de Instalación y Despliegue - Sistema Renni

## Resumen Ejecutivo

Este documento proporciona una guía completa para instalar y desplegar el sistema de detección de anomalías Renni en locales comerciales. El sistema utiliza inteligencia artificial para monitorear transacciones en cajas registradoras y detectar anomalías en tiempo real.

## Componentes del Sistema

### Hardware Recomendado
- **Raspberry Pi 4B 8GB** (opción principal)
- **MicroSD 64GB Clase 10**
- **Fuente 5V/3A**
- **Case con ventilación**
- **Cable Ethernet** (recomendado)

### Software Incluido
- Sistema de detección con modelos YOLO optimizados
- Dashboard web para gestión de anomalías
- Herramientas de configuración y diagnóstico
- Scripts de instalación automática

## Proceso de Instalación

### Opción 1: Instalación Automática (Recomendada)

1. **Preparar el dispositivo**
   ```bash
   # Descargar imagen preconfigurada de Raspberry Pi OS
   # Flashear a microSD usando Raspberry Pi Imager
   ```

2. **Ejecutar script de instalación**
   ```bash
   curl -sSL https://raw.githubusercontent.com/JesusMaster/camera-renni/main/deployment/setup_renni_device.sh | bash -s -- \
     --client-id="CLIENTE_001" \
     --location="Local Centro" \
     --cameras="192.168.1.100,192.168.1.101"
   ```

3. **Verificar instalación**
   ```bash
   sudo systemctl status renni-detector
   sudo systemctl status renni-dashboard
   ```

### Opción 2: Instalación Manual

1. **Clonar repositorio**
   ```bash
   git clone https://github.com/JesusMaster/camera-renni.git
   cd camera-renni
   ```

2. **Configurar cliente**
   ```bash
   python3 deployment/configure_client.py --interactive
   ```

3. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   cd dashboard-renni && npm install
   ```

4. **Configurar servicios**
   ```bash
   sudo cp deployment/systemd/*.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable renni-detector renni-dashboard
   ```

## Configuración por Cliente

### Herramienta de Configuración Interactiva

```bash
python3 deployment/configure_client.py --interactive
```

Esta herramienta permite:
- Configurar información del cliente
- Probar conexión con cámaras IP
- Configurar umbrales de detección
- Validar configuración completa

### Configuración por Línea de Comandos

```bash
python3 deployment/configure_client.py \
  --client-id="CLIENTE_001" \
  --location="Local Centro" \
  --cameras="192.168.1.100,192.168.1.101" \
  --redis-url="redis://usuario:password@host:port"
```

### Estructura de Configuración Generada

```python
# src/config_client.py
class ClientConfig(Config):
    CLIENT_ID = "CLIENTE_001"
    LOCATION = "Local Centro"
    
    # Configuración de cámaras
    USERNAME = "admin"
    PASSWORD = "admin123"
    IP = "192.168.1.100"
    
    # Umbrales personalizados
    CONFIDENCE_THRESHOLD = 0.55
    CASH_REGISTER_OPEN_TIMEOUT_SECONDS = 20.0
```

## Verificación y Diagnóstico

### Script de Diagnóstico

```bash
cd /opt/renni
python3 diagnostic.py
```

**Salida esperada:**
```json
{
  "timestamp": "2025-01-15T10:30:00",
  "client_id": "CLIENTE_001",
  "location": "Local Centro",
  "system_resources": {
    "cpu_percent": 25.5,
    "memory_percent": 45.2,
    "disk_percent": 30.1,
    "temperature": 45.6
  },
  "services": {
    "renni-detector": "active",
    "renni-dashboard": "active"
  },
  "redis": {
    "status": "connected"
  }
}
```

### Comandos de Verificación

```bash
# Estado de servicios
sudo systemctl status renni-detector
sudo systemctl status renni-dashboard

# Logs del sistema
sudo journalctl -u renni-detector -f
sudo journalctl -u renni-dashboard -f

# Conectividad de red
ping 192.168.1.100  # IP de cámara
curl -I http://localhost:3000  # Dashboard web

# Recursos del sistema
htop
df -h
```

## Acceso al Dashboard

### URL de Acceso
```
http://[IP_RASPBERRY]:3000
```

### Funcionalidades del Dashboard
- Visualización de anomalías en tiempo real
- Historial de eventos
- Configuración de alertas
- Reportes y estadísticas
- Gestión de cámaras

## Mantenimiento y Actualizaciones

### Actualización del Sistema

```bash
cd /opt/renni
./update_renni.sh
```

### Backup de Configuración

```bash
# Backup automático
tar -czf backup_renni_$(date +%Y%m%d).tar.gz \
  /opt/renni/src/config_client.py \
  /opt/renni/capture/ \
  /var/log/renni/

# Restaurar backup
tar -xzf backup_renni_YYYYMMDD.tar.gz -C /
```

### Monitoreo de Salud

```bash
# Script de monitoreo (ejecutar cada 5 minutos)
*/5 * * * * /opt/renni/health_check.sh
```

## Solución de Problemas Comunes

### Problema: Cámara no conecta

**Síntomas:**
- Error "No se pudo conectar a cámara"
- Pantalla negra en dashboard

**Solución:**
```bash
# Verificar conectividad
ping [IP_CAMARA]

# Probar conexión RTSP
ffplay rtsp://usuario:password@[IP_CAMARA]:554/cam/realmonitor?channel=1&subtype=0

# Verificar configuración
python3 deployment/configure_client.py --test-cameras
```

### Problema: Alto uso de CPU

**Síntomas:**
- Sistema lento
- Temperatura alta (>70°C)

**Solución:**
```bash
# Verificar procesos
htop

# Reducir resolución de cámara
# Editar src/config_client.py
# Agregar: CAMERA_RESOLUTION = (640, 480)

# Reiniciar servicios
sudo systemctl restart renni-detector
```

### Problema: Dashboard no carga

**Síntomas:**
- Error 502/503 en navegador
- Servicio renni-dashboard inactivo

**Solución:**
```bash
# Verificar estado
sudo systemctl status renni-dashboard

# Verificar logs
sudo journalctl -u renni-dashboard -n 50

# Reinstalar dependencias
cd /opt/renni/dashboard-renni
npm install

# Reiniciar servicio
sudo systemctl restart renni-dashboard
```

## Especificaciones Técnicas

### Requisitos de Red
- **Ancho de banda**: 2-5 Mbps por cámara
- **Latencia**: <100ms para cámaras IP
- **Puertos**: 3000 (Dashboard), 554 (RTSP), 6379 (Redis)

### Requisitos de Hardware
- **CPU**: ARM Cortex-A72 (Raspberry Pi 4) o superior
- **RAM**: 4GB mínimo, 8GB recomendado
- **Almacenamiento**: 32GB mínimo, 64GB recomendado
- **Red**: Ethernet 1Gbps o WiFi 802.11ac

### Compatibilidad de Cámaras
- **Protocolos**: RTSP, HTTP, ONVIF
- **Resoluciones**: 720p, 1080p, 4K
- **Formatos**: H.264, H.265, MJPEG
- **Marcas probadas**: Hikvision, Dahua, Axis, Uniview

## Contacto y Soporte

### Niveles de Soporte

**Nivel 1: Documentación**
- Guías en línea
- Videos tutoriales
- FAQ interactivo

**Nivel 2: Soporte Remoto**
- Ticket system
- Acceso SSH remoto
- Diagnóstico automático

**Nivel 3: Soporte On-site**
- Técnico especializado
- Reemplazo de hardware
- Recalibración completa

### Información de Contacto
- **Email**: soporte@renni.com
- **Teléfono**: +56 9 XXXX XXXX
- **Portal**: https://soporte.renni.com
- **Horario**: Lunes a Viernes 9:00-18:00

## Anexos

### A. Lista de Verificación Pre-instalación

- [ ] Raspberry Pi 4B 8GB disponible
- [ ] MicroSD 64GB Clase 10 formateada
- [ ] Fuente 5V/3A oficial
- [ ] Cable Ethernet CAT6
- [ ] Acceso a red local
- [ ] IPs de cámaras identificadas
- [ ] Credenciales de cámaras disponibles
- [ ] Información del cliente confirmada

### B. Lista de Verificación Post-instalación

- [ ] Sistema operativo actualizado
- [ ] Servicios renni-detector y renni-dashboard activos
- [ ] Dashboard accesible desde navegador
- [ ] Cámaras conectadas y transmitiendo
- [ ] Detección funcionando correctamente
- [ ] Redis conectado y almacenando datos
- [ ] Logs sin errores críticos
- [ ] Temperatura del sistema <60°C
- [ ] Backup inicial creado
- [ ] Documentación entregada al cliente

### C. Comandos de Referencia Rápida

```bash
# Estado general del sistema
sudo systemctl status renni-*

# Reiniciar todos los servicios
sudo systemctl restart renni-detector renni-dashboard

# Ver logs en tiempo real
sudo journalctl -u renni-detector -f

# Diagnóstico completo
cd /opt/renni && python3 diagnostic.py

# Actualizar sistema
cd /opt/renni && ./update_renni.sh

# Backup de configuración
tar -czf backup_$(date +%Y%m%d).tar.gz src/config_client.py

# Monitoreo de recursos
htop
df -h
vcgencmd measure_temp  # Solo Raspberry Pi
```

---

**Versión del documento**: 1.0  
**Fecha de actualización**: Enero 2025  
**Autor**: Equipo Técnico Renni
