# Plan Completo Desde Cero - Sistema Renni Cloud

## RESUMEN EJECUTIVO

Este documento proporciona el plan completo paso a paso para implementar el sistema Renni desde cero, incluyendo la preparación de Raspberry Pi, integración cloud, y estrategia comercial. Diseñado para ser ejecutado sin tener hardware físico inicialmente.

## FASE 1: PREPARACIÓN CLOUD (Semana 1) - SIN HARDWARE

### Día 1: Setup Google Cloud Platform

#### 1.1 Crear Cuenta y Proyecto Google Cloud
```bash
# 1. Ir a https://cloud.google.com/
# 2. Crear cuenta (si no tienes)
# 3. Activar $300 de créditos gratuitos

# Instalar Google Cloud SDK
# macOS:
brew install google-cloud-sdk

# Linux:
curl https://sdk.cloud.google.com | bash

# Windows: Descargar desde https://cloud.google.com/sdk/docs/install

# Autenticar
gcloud auth login
gcloud config set project renni-detection-system
```

#### 1.2 Ejecutar Configuración Automática
```bash
# Clonar tu repositorio
git clone https://github.com/JesusMaster/camera-renni.git
cd camera-renni

# Ejecutar setup completo
chmod +x cloud/setup_gcp.sh
./cloud/setup_gcp.sh --project-id=renni-detection-system --region=us-central1
```

**Resultado**: Infraestructura cloud lista (Firestore, Storage, Pub/Sub, etc.)

### Día 2: Configurar Secretos y Seguridad

#### 1.3 Configurar Credenciales
```bash
# Generar API Key segura
API_KEY=$(openssl rand -hex 32)
echo $API_KEY | gcloud secrets versions add api-key --data-file=-
echo "🔑 API Key: $API_KEY" # Guardar en lugar seguro

# Configurar Redis (usar tu URL existente)
echo "redis://default:b6j83vRTYzLGcO9a29z1bPgbhpk7VVTn@redis-15798.c273.us-east-1-2.ec2.redns.redis-cloud.com:15798" | \
gcloud secrets versions add redis-url --data-file=-

# Webhook secret para integraciones
WEBHOOK_SECRET=$(openssl rand -hex 16)
echo $WEBHOOK_SECRET | gcloud secrets versions add webhook-secret --data-file=-
```

### Día 3: Desplegar API Cloud

#### 1.4 Crear y Desplegar API
```bash
# Crear requirements.txt para API
cat > cloud/api/requirements.txt << EOF
Flask==2.3.3
Flask-CORS==4.0.0
google-cloud-firestore==2.13.1
google-cloud-pubsub==2.18.4
google-cloud-storage==2.10.0
google-cloud-secret-manager==2.16.4
redis==5.0.1
PyJWT==2.8.0
gunicorn==21.2.0
requests==2.31.0
EOF

# Crear Dockerfile
cat > cloud/api/Dockerfile << EOF
FROM python:3.9-slim
WORKDIR /app
RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8080
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "app:app"]
EOF

# Desplegar API
cd cloud/api
gcloud run deploy renni-api \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --max-instances 50

# Obtener URL de la API
API_URL=$(gcloud run services describe renni-api --platform managed --region us-central1 --format 'value(status.url)')
echo "🌐 API URL: $API_URL"
```

### Día 4: Desplegar Dashboard Cloud

#### 1.5 Adaptar y Desplegar Dashboard
```bash
# Volver al directorio raíz
cd ../../

# Actualizar package.json del dashboard
cat > dashboard-renni/package.json << EOF
{
  "name": "renni-dashboard-cloud",
  "version": "2.0.0",
  "main": "server.js",
  "scripts": {
    "start": "node server.js",
    "dev": "nodemon server.js"
  },
  "dependencies": {
    "express": "^4.18.2",
    "cors": "^2.8.5",
    "helmet": "^7.0.0",
    "compression": "^1.7.4"
  },
  "engines": {
    "node": ">=18.0.0"
  }
}
EOF

# Crear Dockerfile para dashboard
cat > dashboard-renni/Dockerfile << EOF
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN addgroup -g 1001 -S nodejs && adduser -S nextjs -u 1001
RUN chown -R nextjs:nodejs /app
USER nextjs
EXPOSE 3000
CMD ["npm", "start"]
EOF

# Desplegar dashboard
cd dashboard-renni
gcloud run deploy renni-dashboard \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --max-instances 20

# Obtener URL del dashboard
DASHBOARD_URL=$(gcloud run services describe renni-dashboard --platform managed --region us-central1 --format 'value(status.url)')
echo "📊 Dashboard URL: $DASHBOARD_URL"
```

### Día 5: Testing y Validación

#### 1.6 Probar Sistema Cloud
```bash
# Test API health
curl $API_URL/health

# Test crear evento de prueba
curl -X POST $API_URL/api/events \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "client_id": "demo_client_001",
    "event_type": "caja_abierta",
    "timestamp": "'$(date -Iseconds)'",
    "confidence": 0.85,
    "location": "zona_1"
  }'

# Verificar en dashboard
echo "Abrir: $DASHBOARD_URL?client_id=demo_client_001"
```

**Resultado Semana 1**: Sistema cloud completamente funcional sin hardware.

## FASE 2: PREPARACIÓN RASPBERRY PI (Semana 2) - PREPARAR IMAGEN

### Día 1-2: Crear Imagen Base Raspberry Pi

#### 2.1 Preparar Imagen Raspberry Pi OS
```bash
# Descargar Raspberry Pi Imager
# https://www.raspberrypi.com/software/

# Configurar imagen con:
# - Raspberry Pi OS Lite (64-bit)
# - SSH habilitado
# - Usuario: renni / Password: renni2024
# - WiFi configurado (opcional)
# - Hostname: renni-edge-001
```

#### 2.2 Crear Script de Instalación Edge
```bash
# Crear script de instalación para Raspberry Pi
cat > deployment/install_edge_complete.sh << 'EOF'
#!/bin/bash
# install_edge_complete.sh - Instalación completa para Raspberry Pi

set -e

# Colores
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() { echo -e "${GREEN}[$(date +'%H:%M:%S')] $1${NC}"; }
error() { echo -e "${RED}[ERROR] $1${NC}"; exit 1; }
warning() { echo -e "${YELLOW}[WARNING] $1${NC}"; }

# Parámetros
CLIENT_ID=""
API_ENDPOINT=""
API_KEY=""

# Parsear argumentos
while [[ $# -gt 0 ]]; do
  case $1 in
    --client-id=*) CLIENT_ID="${1#*=}"; shift ;;
    --api-endpoint=*) API_ENDPOINT="${1#*=}"; shift ;;
    --api-key=*) API_KEY="${1#*=}"; shift ;;
    *) error "Argumento desconocido: $1" ;;
  esac
done

# Validar parámetros
[[ -z "$CLIENT_ID" ]] && error "client-id requerido"
[[ -z "$API_ENDPOINT" ]] && error "api-endpoint requerido"
[[ -z "$API_KEY" ]] && error "api-key requerido"

log "🚀 Iniciando instalación Renni Edge"
log "Cliente: $CLIENT_ID"
log "API: $API_ENDPOINT"

# 1. Actualizar sistema
log "📦 Actualizando sistema..."
sudo apt update && sudo apt upgrade -y

# 2. Instalar dependencias del sistema
log "🔧 Instalando dependencias..."
sudo apt install -y \
  python3-pip python3-venv python3-dev \
  git curl wget unzip \
  libopencv-dev python3-opencv \
  libatlas-base-dev libhdf5-dev \
  libjasper-dev libqtgui4 libqt4-test \
  ffmpeg v4l-utils \
  docker.io docker-compose

# 3. Configurar Docker
log "🐳 Configurando Docker..."
sudo usermod -aG docker $USER
sudo systemctl enable docker
sudo systemctl start docker

# 4. Crear directorio de trabajo
WORK_DIR="/opt/renni"
sudo mkdir -p $WORK_DIR
sudo chown $USER:$USER $WORK_DIR

# 5. Clonar repositorio
log "📥 Descargando código..."
if [ -d "$WORK_DIR/.git" ]; then
    cd $WORK_DIR && git pull
else
    git clone https://github.com/JesusMaster/camera-renni.git $WORK_DIR
fi

cd $WORK_DIR

# 6. Crear entorno virtual Python
log "🐍 Configurando Python..."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip

# 7. Instalar dependencias Python
pip install -r requirements.txt
pip install requests google-cloud-storage

# 8. Crear configuración del cliente
log "⚙️  Creando configuración..."
cat > src/config_edge.py << PYEOF
import os
from src.config import Config

class EdgeConfig(Config):
    # Información del cliente
    CLIENT_ID = "$CLIENT_ID"
    
    # Configuración cloud
    CLOUD_API_ENDPOINT = "$API_ENDPOINT"
    CLOUD_API_KEY = "$API_KEY"
    ENABLE_CLOUD_INTEGRATION = True
    
    # Configuración de cámaras (se detectarán automáticamente)
    AUTO_DETECT_CAMERAS = True
    
    # Configuración de health checks
    HEALTH_CHECK_INTERVAL = 300  # 5 minutos
    
    # Configuración local (fallback)
    ENABLE_LOCAL_FALLBACK = True
    LOCAL_STORAGE_PATH = "/tmp/renni_cache"
    
    # Logging
    LOG_LEVEL = "INFO"
    LOG_FILE = "/var/log/renni/edge.log"
PYEOF

# 9. Crear integración cloud
cat > src/cloud_integration.py << 'PYEOF'
import os
import json
import requests
import logging
import threading
import time
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class RenniCloudIntegration:
    def __init__(self, client_id: str, api_endpoint: str, api_key: str):
        self.client_id = client_id
        self.api_endpoint = api_endpoint.rstrip('/')
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'X-API-Key': api_key
        })
        self.health_thread = None
        self.running = False
        
    def start_health_monitoring(self):
        """Iniciar monitoreo de salud"""
        self.running = True
        self.health_thread = threading.Thread(target=self._health_loop, daemon=True)
        self.health_thread.start()
        
    def stop_health_monitoring(self):
        """Detener monitoreo de salud"""
        self.running = False
        
    def _health_loop(self):
        """Loop de monitoreo de salud"""
        while self.running:
            try:
                health_data = self._collect_health_data()
                self.send_health_status(health_data)
                time.sleep(300)  # 5 minutos
            except Exception as e:
                logger.error(f"Error en health loop: {e}")
                time.sleep(60)
    
    def _collect_health_data(self) -> Dict[str, Any]:
        """Recopilar datos de salud del sistema"""
        import psutil
        
        try:
            # Temperatura de CPU (Raspberry Pi)
            temp = None
            try:
                with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                    temp = float(f.read()) / 1000.0
            except:
                pass
            
            return {
                'timestamp': datetime.now().isoformat(),
                'healthy': True,
                'system': {
                    'cpu_percent': psutil.cpu_percent(interval=1),
                    'memory_percent': psutil.virtual_memory().percent,
                    'disk_percent': psutil.disk_usage('/').percent,
                    'temperature': temp,
                    'uptime': time.time() - psutil.boot_time()
                },
                'cameras': {
                    'connected': 1,  # Se actualizará dinámicamente
                    'status': 'active'
                }
            }
        except Exception as e:
            logger.error(f"Error recopilando health data: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'healthy': False,
                'error': str(e)
            }
        
    def send_event(self, event_data: Dict[str, Any]) -> bool:
        """Enviar evento de anomalía al cloud"""
        try:
            event_payload = {
                'client_id': self.client_id,
                'timestamp': datetime.now().isoformat(),
                **event_data
            }
            
            response = self.session.post(
                f"{self.api_endpoint}/api/events",
                json=event_payload,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"✓ Evento enviado: {event_data.get('event_type')}")
                return True
            else:
                logger.error(f"✗ Error enviando evento: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Excepción enviando evento: {e}")
            return False
    
    def send_health_status(self, health_data: Dict[str, Any]) -> bool:
        """Enviar estado de salud del sistema"""
        try:
            response = self.session.post(
                f"{self.api_endpoint}/api/health/{self.client_id}",
                json=health_data,
                timeout=5
            )
            
            if response.status_code == 200:
                logger.debug("✓ Health status enviado")
                return True
            else:
                logger.warning(f"✗ Error enviando health: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error enviando health status: {e}")
            return False
    
    def get_config(self) -> Optional[Dict[str, Any]]:
        """Obtener configuración desde el cloud"""
        try:
            response = self.session.get(
                f"{self.api_endpoint}/api/clients/{self.client_id}/config",
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Error obteniendo configuración: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Excepción obteniendo configuración: {e}")
            return None
PYEOF

# 10. Modificar main.py para integración cloud
cat > main_cloud.py << 'PYEOF'
#!/usr/bin/env python3
import sys
import os
import logging
from datetime import datetime

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/renni/edge.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Importar configuración edge
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from src.config_edge import EdgeConfig
from src.cloud_integration import RenniCloudIntegration
from src.app import AppFactory

def main():
    logger.info("🚀 Iniciando Renni Edge con integración cloud")
    
    config = EdgeConfig()
    
    # Configurar integración cloud
    cloud_integration = None
    if config.ENABLE_CLOUD_INTEGRATION:
        try:
            cloud_integration = RenniCloudIntegration(
                client_id=config.CLIENT_ID,
                api_endpoint=config.CLOUD_API_ENDPOINT,
                api_key=config.CLOUD_API_KEY
            )
            cloud_integration.start_health_monitoring()
            logger.info(f"✓ Integración cloud activa para cliente: {config.CLIENT_ID}")
        except Exception as e:
            logger.error(f"✗ Error configurando cloud: {e}")
    
    # Crear y ejecutar aplicación
    try:
        app = AppFactory.create_app()
        
        # Inyectar integración cloud si está disponible
        if cloud_integration and hasattr(app, 'frame_processor'):
            app.frame_processor.cloud_integration = cloud_integration
        
        logger.info("✓ Aplicación iniciada correctamente")
        app.run()
        
    except KeyboardInterrupt:
        logger.info("🛑 Deteniendo aplicación...")
    except Exception as e:
        logger.error(f"💥 Error en aplicación: {e}")
    finally:
        if cloud_integration:
            cloud_integration.stop_health_monitoring()
        logger.info("👋 Aplicación detenida")

if __name__ == "__main__":
    main()
PYEOF

# 11. Crear servicio systemd
log "🔧 Configurando servicio systemd..."
sudo mkdir -p /var/log/renni
sudo chown $USER:$USER /var/log/renni

sudo tee /etc/systemd/system/renni-edge.service > /dev/null << SERVICEEOF
[Unit]
Description=Renni Edge Detection Service
After=network.target
Wants=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$WORK_DIR
Environment=PATH=$WORK_DIR/venv/bin
ExecStart=$WORK_DIR/venv/bin/python $WORK_DIR/main_cloud.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
SERVICEEOF

# 12. Habilitar servicio
sudo systemctl daemon-reload
sudo systemctl enable renni-edge

# 13. Crear script de diagnóstico
cat > diagnostic_edge.py << 'PYEOF'
#!/usr/bin/env python3
import json
import subprocess
import psutil
import requests
from datetime import datetime

def run_diagnostics():
    """Ejecutar diagnóstico completo del sistema edge"""
    
    # Información del sistema
    system_info = {
        'timestamp': datetime.now().isoformat(),
        'hostname': subprocess.getoutput('hostname'),
        'uptime': subprocess.getoutput('uptime'),
        'disk_usage': psutil.disk_usage('/').percent,
        'memory_usage': psutil.virtual_memory().percent,
        'cpu_usage': psutil.cpu_percent(interval=1)
    }
    
    # Temperatura (Raspberry Pi)
    try:
        with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
            system_info['temperature'] = float(f.read()) / 1000.0
    except:
        system_info['temperature'] = None
    
    # Estado de servicios
    services = {}
    for service in ['renni-edge', 'docker']:
        try:
            result = subprocess.run(['systemctl', 'is-active', service], 
                                  capture_output=True, text=True)
            services[service] = result.stdout.strip()
        except:
            services[service] = 'unknown'
    
    # Conectividad
    connectivity = {}
    try:
        response = requests.get('https://www.google.com', timeout=5)
        connectivity['internet'] = 'connected'
    except:
        connectivity['internet'] = 'disconnected'
    
    # Cámaras (detectar dispositivos de video)
    cameras = []
    try:
        result = subprocess.run(['v4l2-ctl', '--list-devices'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            cameras.append({'type': 'usb', 'status': 'detected'})
    except:
        pass
    
    report = {
        'system': system_info,
        'services': services,
        'connectivity': connectivity,
        'cameras': cameras,
        'status': 'healthy' if all(s == 'active' for s in services.values()) else 'warning'
    }
    
    print(json.dumps(report, indent=2))
    return report

if __name__ == "__main__":
    run_diagnostics()
PYEOF

chmod +x diagnostic_edge.py

log "✅ Instalación completada!"
log ""
log "📋 Próximos pasos:"
log "1. Reiniciar el sistema: sudo reboot"
log "2. Verificar servicio: sudo systemctl status renni-edge"
log "3. Ver logs: sudo journalctl -u renni-edge -f"
log "4. Ejecutar diagnóstico: python3 diagnostic_edge.py"
log ""
log "🌐 Dashboard: $API_ENDPOINT"
log "🔑 Cliente ID: $CLIENT_ID"

EOF

chmod +x deployment/install_edge_complete.sh
```

### Día 3-4: Crear Imagen Docker para Edge

#### 2.3 Crear Imagen Docker para Raspberry Pi
```bash
# Crear Dockerfile multi-arquitectura
cat > Dockerfile.edge << 'EOF'
FROM python:3.9-slim

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    libopencv-dev \
    libatlas-base-dev \
    libhdf5-dev \
    libjasper-dev \
    libqtgui4 \
    libqt4-test \
    ffmpeg \
    v4l-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiar requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Instalar dependencias adicionales para edge
RUN pip install requests psutil

# Copiar código fuente
COPY . .

# Variables de entorno
ENV PYTHONPATH=/app
ENV RENNI_CLIENT_ID=demo_client
ENV RENNI_API_ENDPOINT=https://api.renni.com
ENV RENNI_API_KEY=your_api_key

# Exponer puerto para debugging
EXPOSE 8080

# Comando de inicio
CMD ["python", "main_cloud.py"]
EOF

# Build imagen para múltiples arquitecturas
docker buildx create --name multiarch --use
docker buildx build --platform linux/amd64,linux/arm64 -t renni-edge:latest -f Dockerfile.edge .
```

### Día 5: Crear Herramientas de Gestión

#### 2.4 Portal de Gestión de Clientes
```bash
# Crear portal simple para gestión
mkdir -p portal-clientes
cd portal-clientes

# HTML principal
cat > index.html << 'EOF'
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Portal Renni - Gestión de Clientes</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        .card { border: 1px solid #ddd; padding: 20px; margin: 10px 0; border-radius: 8px; }
        .btn { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        .btn:hover { background: #0056b3; }
        .form-group { margin: 10px 0; }
        .form-group label { display: block; margin-bottom: 5px; }
        .form-group input, .form-group select { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }
        .client-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
        .status-online { color: green; }
        .status-offline { color: red; }
        .status-warning { color: orange; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 Portal Renni - Gestión de Clientes</h1>
        
        <div class="card">
            <h2>➕ Crear Nuevo Cliente</h2>
            <form id="clientForm">
                <div class="form-group">
                    <label>Nombre del Cliente:</label>
                    <input type="text" id="clientName" required>
                </div>
                <div class="form-group">
                    <label>Ubicación:</label>
                    <input type="text" id="clientLocation" required>
                </div>
                <div class="form-group">
                    <label>Paquete:</label>
                    <select id="clientPackage">
                        <option value="starter">Starter Cloud - $1,299</option>
                        <option value="business">Business Cloud - $2,199</option>
                        <option value="enterprise">Enterprise Cloud - $3,999</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>Email de Contacto:</label>
                    <input type="email" id="clientEmail" required>
                </div>
                <button type="submit" class="btn">Crear Cliente</button>
            </form>
        </div>
        
        <div class="card">
            <h2>📊 Clientes Activos</h2>
            <div id="clientsList" class="client-list">
                <!-- Se llenará dinámicamente -->
            </div>
        </div>
        
        <div class="card">
            <h2>📈 Estadísticas Generales</h2>
            <div id="generalStats">
                <!-- Se llenará dinámicamente -->
            </div>
        </div>
    </div>

    <script>
        const API_BASE_URL = 'https://renni-api-HASH-uc.a.run.app';
        const API_KEY = 'your_api_key_here';
        
        // Configuración de la API
        async function apiRequest(endpoint, options = {}) {
            const url = `${API_BASE_URL}${endpoint}`;
            const headers = {
                'Content-Type': 'application/json',
                'X-API-Key': API_KEY,
                ...options.headers
            };
            
            const response = await fetch(url, {
                ...options,
                headers
            });
            
            if (!response.ok) {
                throw new Error(`API Error: ${response.status}`);
            }
            
            return response.json();
        }
        
        // Crear nuevo cliente
        document.getElementById('clientForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const clientData = {
                name: document.getElementById('clientName').value,
                location: document.getElementById('clientLocation').value,
                package: document.getElementById('clientPackage').value,
                email: document.getElementById('clientEmail').value,
                created_at: new Date().toISOString(),
                status: 'pending_installation'
            };
            
            const clientId = `client_${Date.now()}`;
            
            try {
                // Crear configuración del cliente
                await apiRequest(`/api/clients/${clientId}/config`, {
                    method: 'PUT',
                    body: JSON.stringify({
                        client_id: clientId,
                        ...clientData,
                        confidence_threshold: 0.55,
                        detection_zones: [],
                        alert_settings: {
                            email_notifications: true,
                            email: clientData.email
                        }
                    })
                });
                
                // Generar script de instalación
                generateInstallScript(clientId, clientData);
                
                alert(`✅ Cliente creado: ${clientId}`);
                document.getElementById('clientForm').reset();
                loadClients();
                
            } catch (error) {
                alert(`❌ Error creando cliente: ${error.message}`);
            }
        });
        
        // Generar script de instalación
        function generateInstallScript(clientId, clientData) {
            const script = `#!/bin/bash
# Script de instalación para ${clientData.name}
# Cliente ID: ${clientId}
# Ubicación: ${clientData.location}
# Paquete: ${clientData.package}

curl -sSL https://raw.githubusercontent.com/JesusMaster/camera-renni/main/deployment/install_edge_complete.sh | bash -s -- \\
  --client-id="${clientId}" \\
  --api-endpoint="${API_BASE_URL}" \\
  --api-key="${API_KEY}"

echo "
