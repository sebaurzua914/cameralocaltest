#!/bin/bash
# setup_renni_device.sh
# Script de configuración automática para instalaciones Renni
# Uso: ./setup_renni_device.sh --client-id=CLIENT_001 --location="Local_Centro" --cameras="192.168.1.100,192.168.1.101"

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Función para logging
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

error() {
    echo -e "${RED}[ERROR] $1${NC}"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING] $1${NC}"
}

# Parsear argumentos
CLIENT_ID=""
LOCATION=""
CAMERAS=""
REDIS_URL=""

for i in "$@"; do
    case $i in
        --client-id=*)
            CLIENT_ID="${i#*=}"
            shift
            ;;
        --location=*)
            LOCATION="${i#*=}"
            shift
            ;;
        --cameras=*)
            CAMERAS="${i#*=}"
            shift
            ;;
        --redis-url=*)
            REDIS_URL="${i#*=}"
            shift
            ;;
        *)
            error "Argumento desconocido: $i"
            ;;
    esac
done

# Validar argumentos requeridos
if [ -z "$CLIENT_ID" ] || [ -z "$LOCATION" ]; then
    error "Uso: $0 --client-id=CLIENT_ID --location=LOCATION [--cameras=IP1,IP2] [--redis-url=URL]"
fi

log "Iniciando configuración para cliente: $CLIENT_ID en ubicación: $LOCATION"

# Verificar si estamos en Raspberry Pi
if [ -f /proc/device-tree/model ]; then
    MODEL=$(cat /proc/device-tree/model)
    if [[ $MODEL == *"Raspberry Pi"* ]]; then
        log "Detectado: $MODEL"
    fi
fi

# Actualizar sistema
log "Actualizando sistema..."
sudo apt update && sudo apt upgrade -y

# Instalar dependencias del sistema
log "Instalando dependencias del sistema..."
sudo apt install -y python3-pip python3-venv git curl wget \
    libopencv-dev python3-opencv \
    libatlas-base-dev libhdf5-dev libhdf5-serial-dev \
    libatlas-base-dev libjasper-dev libqtgui4 libqt4-test \
    redis-tools

# Crear directorio de trabajo
WORK_DIR="/opt/renni"
sudo mkdir -p $WORK_DIR
sudo chown $USER:$USER $WORK_DIR

# Clonar o actualizar repositorio
if [ -d "$WORK_DIR/.git" ]; then
    log "Actualizando código existente..."
    cd $WORK_DIR
    git pull
else
    log "Clonando repositorio..."
    git clone https://github.com/JesusMaster/camera-renni.git $WORK_DIR
    cd $WORK_DIR
fi

# Crear entorno virtual
log "Configurando entorno virtual Python..."
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias Python
log "Instalando dependencias Python..."
pip install --upgrade pip
pip install -r requirements.txt

# Crear configuración personalizada
log "Creando configuración personalizada..."
cat > src/config_client.py << EOF
# Configuración generada automáticamente para $CLIENT_ID
import os
from src.config import Config

class ClientConfig(Config):
    # Información del cliente
    CLIENT_ID = "$CLIENT_ID"
    LOCATION = "$LOCATION"
    
    # Configuración de cámaras
EOF

# Configurar cámaras si se proporcionaron
if [ ! -z "$CAMERAS" ]; then
    IFS=',' read -ra CAMERA_ARRAY <<< "$CAMERAS"
    echo "    CAMERA_IPS = [" >> src/config_client.py
    for camera in "${CAMERA_ARRAY[@]}"; do
        echo "        \"$camera\"," >> src/config_client.py
    done
    echo "    ]" >> src/config_client.py
fi

# Configurar Redis si se proporcionó
if [ ! -z "$REDIS_URL" ]; then
    echo "    REDIS_URL = \"$REDIS_URL\"" >> src/config_client.py
fi

# Crear script de inicio personalizado
log "Creando script de inicio..."
cat > start_renni.py << EOF
#!/usr/bin/env python3
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.config_client import ClientConfig
from src.app import AppFactory

# Usar configuración del cliente
import src.config
src.config.Config = ClientConfig

if __name__ == "__main__":
    app = AppFactory.create_app()
    app.run()
EOF

chmod +x start_renni.py

# Crear servicio systemd para el detector
log "Configurando servicio systemd..."
sudo tee /etc/systemd/system/renni-detector.service > /dev/null << EOF
[Unit]
Description=Renni Anomaly Detector
After=network.target
Wants=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$WORK_DIR
Environment=PATH=$WORK_DIR/venv/bin
ExecStart=$WORK_DIR/venv/bin/python $WORK_DIR/start_renni.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Crear servicio systemd para el dashboard
log "Configurando servicio dashboard..."
cd dashboard-renni
npm install

sudo tee /etc/systemd/system/renni-dashboard.service > /dev/null << EOF
[Unit]
Description=Renni Dashboard
After=network.target
Wants=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$WORK_DIR/dashboard-renni
ExecStart=/usr/bin/node server.js
Restart=always
RestartSec=10
Environment=NODE_ENV=production
Environment=CLIENT_ID=$CLIENT_ID
Environment=LOCATION=$LOCATION

[Install]
WantedBy=multi-user.target
EOF

# Recargar systemd
sudo systemctl daemon-reload

# Habilitar servicios
log "Habilitando servicios..."
sudo systemctl enable renni-detector
sudo systemctl enable renni-dashboard

# Crear script de diagnóstico
log "Creando herramientas de diagnóstico..."
cat > diagnostic.py << EOF
#!/usr/bin/env python3
import subprocess
import json
import psutil
import redis
from datetime import datetime

def check_system_resources():
    return {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage('/').percent,
        "temperature": get_cpu_temperature()
    }

def get_cpu_temperature():
    try:
        with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
            temp = float(f.read()) / 1000.0
            return temp
    except:
        return None

def check_services():
    services = ['renni-detector', 'renni-dashboard']
    status = {}
    for service in services:
        try:
            result = subprocess.run(['systemctl', 'is-active', service], 
                                  capture_output=True, text=True)
            status[service] = result.stdout.strip()
        except:
            status[service] = "unknown"
    return status

def check_redis_connection():
    try:
        from src.config_client import ClientConfig
        r = redis.from_url(ClientConfig.REDIS_URL)
        r.ping()
        return {"status": "connected", "info": r.info()}
    except Exception as e:
        return {"status": "error", "error": str(e)}

def run_full_diagnostic():
    report = {
        "timestamp": datetime.now().isoformat(),
        "client_id": "$CLIENT_ID",
        "location": "$LOCATION",
        "system_resources": check_system_resources(),
        "services": check_services(),
        "redis": check_redis_connection()
    }
    
    print(json.dumps(report, indent=2))
    return report

if __name__ == "__main__":
    run_full_diagnostic()
EOF

chmod +x diagnostic.py

# Crear script de actualización
cat > update_renni.sh << EOF
#!/bin/bash
log() {
    echo -e "\033[0;32m[$(date +'%Y-%m-%d %H:%M:%S')] \$1\033[0m"
}

log "Deteniendo servicios..."
sudo systemctl stop renni-detector renni-dashboard

log "Actualizando código..."
git pull

log "Actualizando dependencias..."
source venv/bin/activate
pip install -r requirements.txt

cd dashboard-renni
npm install
cd ..

log "Reiniciando servicios..."
sudo systemctl start renni-detector renni-dashboard

log "Actualización completada"
EOF

chmod +x update_renni.sh

# Configurar firewall básico
log "Configurando firewall..."
sudo ufw --force enable
sudo ufw allow ssh
sudo ufw allow 3000  # Dashboard
sudo ufw allow 8080  # API si es necesario

# Crear directorio de logs
sudo mkdir -p /var/log/renni
sudo chown $USER:$USER /var/log/renni

# Configurar rotación de logs
sudo tee /etc/logrotate.d/renni > /dev/null << EOF
/var/log/renni/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    copytruncate
}
EOF

log "Configuración completada exitosamente!"
log "Cliente: $CLIENT_ID"
log "Ubicación: $LOCATION"
log "Directorio de trabajo: $WORK_DIR"
log ""
log "Para iniciar los servicios:"
log "  sudo systemctl start renni-detector"
log "  sudo systemctl start renni-dashboard"
log ""
log "Para ver el estado:"
log "  sudo systemctl status renni-detector"
log "  sudo systemctl status renni-dashboard"
log ""
log "Para diagnóstico:"
log "  cd $WORK_DIR && python3 diagnostic.py"
log ""
log "Dashboard disponible en: http://$(hostname -I | awk '{print $1}'):3000"

# Ejecutar diagnóstico inicial
log "Ejecutando diagnóstico inicial..."
python3 diagnostic.py

log "¡Instalación completada! Los servicios están listos para iniciarse."
