# Plan de Despliegue Comercial con Google Cloud - Sistema Renni

## RESUMEN EJECUTIVO

Este documento presenta una estrategia completa de despliegue comercial para el sistema de detección de anomalías Renni, utilizando Google Cloud Platform (GCP) para escalabilidad, confiabilidad y gestión centralizada. La solución combina dispositivos edge (Raspberry Pi) en locales con infraestructura cloud para análisis, monitoreo y gestión.

## 1. ARQUITECTURA HÍBRIDA PROPUESTA

### Arquitectura Edge + Cloud
```
┌─────────────────────────────────────────────────────────────────┐
│                        GOOGLE CLOUD PLATFORM                    │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────┐ │
│  │   Cloud     │  │  Firestore  │  │   Cloud     │  │  Cloud  │ │
│  │    Run      │  │  Database   │  │   Storage   │  │   AI    │ │
│  │ (Dashboard) │  │             │  │  (Models)   │  │Platform │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────┘ │
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   Cloud     │  │  Monitoring │  │   Cloud     │             │
│  │   Pub/Sub   │  │   & Logging │  │   Build     │             │
│  │             │  │             │  │   (CI/CD)   │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘
                                │
                        ┌───────┴───────┐
                        │   Internet    │
                        └───────┬───────┘
                                │
┌───────────────────────────────┼───────────────────────────────────┐
│                    LOCALES COMERCIALES                           │
├───────────────────────────────┼───────────────────────────────────┤
│  ┌─────────────┐              │              ┌─────────────┐      │
│  │   Local A   │              │              │   Local B   │      │
│  │             │              │              │             │      │
│  │ ┌─────────┐ │              │              │ ┌─────────┐ │      │
│  │ │Raspberry│ │              │              │ │Raspberry│ │      │
│  │ │   Pi    │ │              │              │ │   Pi    │ │      │
│  │ │ (Edge)  │ │              │              │ │ (Edge)  │ │      │
│  │ └─────────┘ │              │              │ └─────────┘ │      │
│  │      │      │              │              │      │      │      │
│  │ ┌─────────┐ │              │              │ ┌─────────┐ │      │
│  │ │Cámaras  │ │              │              │ │Cámaras  │ │      │
│  │ │IP (1-4) │ │              │              │ │IP (1-4) │ │      │
│  │ └─────────┘ │              │              │ └─────────┘ │      │
│  └─────────────┘              │              └─────────────┘      │
└───────────────────────────────┼───────────────────────────────────┘
```

### Componentes de la Arquitectura

#### Edge (Local)
- **Raspberry Pi 4B 8GB**: Procesamiento local de video
- **Modelos YOLO optimizados**: Detección en tiempo real
- **Conectividad 4G/WiFi**: Backup de conectividad
- **Almacenamiento local**: Cache y backup temporal

#### Cloud (Google Cloud Platform)
- **Cloud Run**: Dashboard web escalable
- **Firestore**: Base de datos NoSQL para eventos
- **Cloud Storage**: Almacenamiento de modelos y videos
- **Cloud Pub/Sub**: Mensajería en tiempo real
- **Cloud Monitoring**: Monitoreo y alertas
- **Cloud Build**: CI/CD automatizado
- **Cloud AI Platform**: Entrenamiento de modelos

## 2. PLAN DE DESPLIEGUE PASO A PASO

### FASE 1: PREPARACIÓN DE INFRAESTRUCTURA CLOUD (Semanas 1-2)

#### Paso 1.1: Configuración de Google Cloud Project
```bash
# 1. Crear proyecto en Google Cloud
gcloud projects create renni-detection-system --name="Renni Detection System"

# 2. Habilitar APIs necesarias
gcloud services enable \
  run.googleapis.com \
  firestore.googleapis.com \
  storage.googleapis.com \
  pubsub.googleapis.com \
  monitoring.googleapis.com \
  cloudbuild.googleapis.com \
  aiplatform.googleapis.com

# 3. Configurar facturación
gcloud billing projects link renni-detection-system --billing-account=BILLING_ACCOUNT_ID
```

#### Paso 1.2: Configuración de Firestore
```bash
# Crear base de datos Firestore
gcloud firestore databases create --region=us-central1

# Configurar índices
gcloud firestore indexes composite create \
  --collection-group=events \
  --field-config field-path=client_id,order=ascending \
  --field-config field-path=timestamp,order=descending
```

#### Paso 1.3: Configuración de Cloud Storage
```bash
# Crear buckets
gsutil mb gs://renni-models-storage
gsutil mb gs://renni-video-captures
gsutil mb gs://renni-client-configs

# Configurar permisos
gsutil iam ch serviceAccount:renni-edge@renni-detection-system.iam.gserviceaccount.com:objectViewer gs://renni-models-storage
```

#### Paso 1.4: Configuración de Pub/Sub
```bash
# Crear topics
gcloud pubsub topics create anomaly-events
gcloud pubsub topics create system-health
gcloud pubsub topics create client-updates

# Crear suscripciones
gcloud pubsub subscriptions create dashboard-events --topic=anomaly-events
gcloud pubsub subscriptions create health-monitoring --topic=system-health
```

### FASE 2: DESARROLLO DE COMPONENTES CLOUD (Semanas 3-4)

#### Paso 2.1: Dashboard Cloud-Native
```dockerfile
# Dockerfile para Cloud Run
FROM node:18-alpine

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
EXPOSE 8080

CMD ["npm", "start"]
```

#### Paso 2.2: API de Gestión Centralizada
```python
# cloud_api.py - API para gestión centralizada
from flask import Flask, request, jsonify
from google.cloud import firestore, pubsub_v1
import os

app = Flask(__name__)
db = firestore.Client()
publisher = pubsub_v1.PublisherClient()

@app.route('/api/events', methods=['POST'])
def receive_event():
    event_data = request.json
    
    # Guardar en Firestore
    doc_ref = db.collection('events').document()
    doc_ref.set(event_data)
    
    # Publicar en Pub/Sub para procesamiento en tiempo real
    topic_path = publisher.topic_path('renni-detection-system', 'anomaly-events')
    publisher.publish(topic_path, json.dumps(event_data).encode())
    
    return jsonify({'status': 'success'})

@app.route('/api/health/<client_id>', methods=['POST'])
def receive_health():
    health_data = request.json
    health_data['client_id'] = client_id
    
    # Actualizar estado en Firestore
    doc_ref = db.collection('clients').document(client_id)
    doc_ref.set(health_data, merge=True)
    
    return jsonify({'status': 'success'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
```

#### Paso 2.3: Sistema de Monitoreo
```yaml
# monitoring.yaml - Configuración de alertas
alertPolicy:
  displayName: "Renni System Health"
  conditions:
    - displayName: "Device Offline"
      conditionThreshold:
        filter: 'resource.type="gce_instance" AND metric.type="custom.googleapis.com/renni/device_status"'
        comparison: COMPARISON_EQUAL
        thresholdValue: 0
        duration: "300s"
  notificationChannels:
    - "projects/renni-detection-system/notificationChannels/EMAIL_CHANNEL"
```

### FASE 3: ADAPTACIÓN DEL SISTEMA EDGE (Semanas 5-6)

#### Paso 3.1: Integración Cloud en Raspberry Pi
```python
# cloud_integration.py
import json
import requests
from google.cloud import pubsub_v1, storage
import os

class CloudIntegration:
    def __init__(self, project_id, client_id):
        self.project_id = project_id
        self.client_id = client_id
        self.api_endpoint = os.getenv('RENNI_API_ENDPOINT')
        self.publisher = pubsub_v1.PublisherClient()
        self.storage_client = storage.Client()
        
    def send_event(self, event_data):
        """Enviar evento de anomalía al cloud"""
        event_data['client_id'] = self.client_id
        event_data['timestamp'] = datetime.now().isoformat()
        
        try:
            # Enviar vía API REST
            response = requests.post(
                f"{self.api_endpoint}/api/events",
                json=event_data,
                timeout=10
            )
            
            if response.status_code != 200:
                # Fallback: guardar localmente para reenvío
                self._save_for_retry(event_data)
                
        except Exception as e:
            print(f"Error enviando evento: {e}")
            self._save_for_retry(event_data)
    
    def send_health_status(self, health_data):
        """Enviar estado de salud del sistema"""
        try:
            response = requests.post(
                f"{self.api_endpoint}/api/health/{self.client_id}",
                json=health_data,
                timeout=5
            )
        except Exception as e:
            print(f"Error enviando health status: {e}")
    
    def download_model_updates(self):
        """Descargar actualizaciones de modelos"""
        try:
            bucket = self.storage_client.bucket('renni-models-storage')
            blob = bucket.blob(f'models/{self.client_id}/latest.zip')
            
            if blob.exists():
                blob.download_to_filename('/tmp/model_update.zip')
                return True
        except Exception as e:
            print(f"Error descargando modelo: {e}")
        return False
```

#### Paso 3.2: Configuración Automática desde Cloud
```python
# config_manager.py
import json
import requests
from google.cloud import firestore

class CloudConfigManager:
    def __init__(self, project_id, client_id):
        self.project_id = project_id
        self.client_id = client_id
        self.db = firestore.Client()
    
    def get_client_config(self):
        """Obtener configuración específica del cliente desde Firestore"""
        doc_ref = self.db.collection('client_configs').document(self.client_id)
        doc = doc_ref.get()
        
        if doc.exists:
            return doc.to_dict()
        else:
            return self._create_default_config()
    
    def update_config(self, config_updates):
        """Actualizar configuración en cloud"""
        doc_ref = self.db.collection('client_configs').document(self.client_id)
        doc_ref.update(config_updates)
    
    def _create_default_config(self):
        """Crear configuración por defecto"""
        default_config = {
            'confidence_threshold': 0.55,
            'detection_zones': [],
            'alert_settings': {
                'email_notifications': True,
                'sms_notifications': False
            },
            'model_version': 'latest'
        }
        
        doc_ref = self.db.collection('client_configs').document(self.client_id)
        doc_ref.set(default_config)
        
        return default_config
```

### FASE 4: SISTEMA DE DESPLIEGUE AUTOMATIZADO (Semanas 7-8)

#### Paso 4.1: CI/CD con Cloud Build
```yaml
# cloudbuild.yaml
steps:
  # Build dashboard
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/renni-dashboard', './dashboard-renni']
  
  # Push to Container Registry
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/renni-dashboard']
  
  # Deploy to Cloud Run
  - name: 'gcr.io/cloud-builders/gcloud'
    args: [
      'run', 'deploy', 'renni-dashboard',
      '--image', 'gcr.io/$PROJECT_ID/renni-dashboard',
      '--platform', 'managed',
      '--region', 'us-central1',
      '--allow-unauthenticated'
    ]
  
  # Build edge image for Raspberry Pi
  - name: 'gcr.io/cloud-builders/docker'
    args: ['buildx', 'build', '--platform', 'linux/arm64', '-t', 'gcr.io/$PROJECT_ID/renni-edge:$SHORT_SHA', '.']
    env:
      - 'DOCKER_CLI_EXPERIMENTAL=enabled'

substitutions:
  _DEPLOY_REGION: us-central1

options:
  machineType: 'E2_HIGHCPU_8'
```

#### Paso 4.2: Script de Instalación Automatizada
```bash
#!/bin/bash
# install_renni_cloud.sh - Instalación automatizada con integración cloud

set -e

# Configuración
PROJECT_ID="renni-detection-system"
CLIENT_ID=""
LOCATION=""
API_ENDPOINT=""

# Parsear argumentos
while [[ $# -gt 0 ]]; do
  case $1 in
    --client-id=*)
      CLIENT_ID="${1#*=}"
      shift
      ;;
    --location=*)
      LOCATION="${1#*=}"
      shift
      ;;
    --api-endpoint=*)
      API_ENDPOINT="${1#*=}"
      shift
      ;;
    *)
      echo "Argumento desconocido: $1"
      exit 1
      ;;
  esac
done

log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1"
}

# Validar argumentos
if [ -z "$CLIENT_ID" ] || [ -z "$LOCATION" ] || [ -z "$API_ENDPOINT" ]; then
    echo "Uso: $0 --client-id=CLIENT_ID --location=LOCATION --api-endpoint=API_ENDPOINT"
    exit 1
fi

log "Iniciando instalación Renni Cloud para cliente: $CLIENT_ID"

# 1. Actualizar sistema
log "Actualizando sistema..."
sudo apt update && sudo apt upgrade -y

# 2. Instalar dependencias
log "Instalando dependencias..."
sudo apt install -y python3-pip python3-venv git curl wget docker.io

# 3. Configurar Google Cloud SDK
log "Instalando Google Cloud SDK..."
curl https://sdk.cloud.google.com | bash
source ~/.bashrc
gcloud init --console-only

# 4. Autenticar con service account
log "Configurando autenticación..."
gcloud auth activate-service-account --key-file=/tmp/service-account-key.json
gcloud config set project $PROJECT_ID

# 5. Descargar imagen Docker del edge
log "Descargando imagen Renni Edge..."
docker pull gcr.io/$PROJECT_ID/renni-edge:latest

# 6. Crear configuración del cliente
log "Creando configuración..."
cat > /opt/renni/client_config.json << EOF
{
  "client_id": "$CLIENT_ID",
  "location": "$LOCATION",
  "api_endpoint": "$API_ENDPOINT",
  "project_id": "$PROJECT_ID"
}
EOF

# 7. Crear servicio systemd
log "Configurando servicio..."
sudo tee /etc/systemd/system/renni-edge.service > /dev/null << EOF
[Unit]
Description=Renni Edge Detection Service
After=docker.service
Requires=docker.service

[Service]
Type=simple
ExecStart=/usr/bin/docker run --rm --name renni-edge \\
  --device /dev/video0:/dev/video0 \\
  -v /opt/renni:/app/config \\
  -e CLIENT_ID=$CLIENT_ID \\
  -e API_ENDPOINT=$API_ENDPOINT \\
  gcr.io/$PROJECT_ID/renni-edge:latest
ExecStop=/usr/bin/docker stop renni-edge
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# 8. Habilitar y iniciar servicio
sudo systemctl daemon-reload
sudo systemctl enable renni-edge
sudo systemctl start renni-edge

log "✅ Instalación completada exitosamente!"
log "Cliente: $CLIENT_ID registrado en $LOCATION"
log "Dashboard disponible en: $API_ENDPOINT/dashboard/$CLIENT_ID"
```

### FASE 5: PORTAL DE GESTIÓN COMERCIAL (Semanas 9-10)

#### Paso 5.1: Portal de Partners/Distribuidores
```javascript
// partner-portal/src/components/ClientManagement.js
import React, { useState, useEffect } from 'react';
import { firestore } from '../firebase';

const ClientManagement = () => {
  const [clients, setClients] = useState([]);
  const [newClient, setNewClient] = useState({
    name: '',
    location: '',
    package: 'basic'
  });

  const createClient = async () => {
    const clientId = `client_${Date.now()}`;
    
    // Crear configuración en Firestore
    await firestore.collection('client_configs').doc(clientId).set({
      ...newClient,
      created_at: new Date(),
      status: 'pending_installation'
    });
    
    // Generar script de instalación personalizado
    const installScript = generateInstallScript(clientId, newClient);
    
    // Enviar por email o descargar
    downloadScript(installScript, `install_${clientId}.sh`);
  };

  const generateInstallScript = (clientId, clientData) => {
    return `#!/bin/bash
# Script de instalación generado automáticamente
# Cliente: ${clientData.name}
# Ubicación: ${clientData.location}

curl -sSL https://install.renni.com/install.sh | bash -s -- \\
  --client-id=${clientId} \\
  --location="${clientData.location}" \\
  --package=${clientData.package} \\
  --api-endpoint=https://api.renni.com
`;
  };

  return (
    <div className="client-management">
      <h2>Gestión de Clientes</h2>
      
      <div className="new-client-form">
        <h3>Nuevo Cliente</h3>
        <input
          type="text"
          placeholder="Nombre del cliente"
          value={newClient.name}
          onChange={(e) => setNewClient({...newClient, name: e.target.value})}
        />
        <input
          type="text"
          placeholder="Ubicación"
          value={newClient.location}
          onChange={(e) => setNewClient({...newClient, location: e.target.value})}
        />
        <select
          value={newClient.package}
          onChange={(e) => setNewClient({...newClient, package: e.target.value})}
        >
          <option value="basic">Básico - $899</option>
          <option value="professional">Profesional - $1,499</option>
          <option value="enterprise">Enterprise - $2,299</option>
        </select>
        <button onClick={createClient}>Crear Cliente</button>
      </div>
      
      <div className="clients-list">
        <h3>Clientes Existentes</h3>
        {clients.map(client => (
          <div key={client.id} className="client-card">
            <h4>{client.name}</h4>
            <p>Ubicación: {client.location}</p>
            <p>Estado: {client.status}</p>
            <p>Paquete: {client.package}</p>
          </div>
        ))}
      </div>
    </div>
  );
};

export default ClientManagement;
```

## 3. ESTRATEGIA DE COMERCIALIZACIÓN

### Modelo de Negocio Cloud-First

#### Paquetes de Servicio
**Paquete Starter Cloud - $1,299**
- Raspberry Pi 4B 8GB configurado
- Dashboard cloud por 1 año
- Soporte para 2 cámaras
- Monitoreo básico 24/7
- Actualizaciones automáticas

**Paquete Business Cloud - $2,199**
- Raspberry Pi 4B 8GB + backup
- Dashboard cloud avanzado por 2 años
- Soporte para 6 cámaras
- Análisis avanzado con IA
- API personalizada
- SLA 99.5%

**Paquete Enterprise Cloud - $3,999**
- Hardware industrial redundante
- Dashboard cloud enterprise por 3 años
- Cámaras ilimitadas
- Análisis predictivo
- Integración ERP/POS
- SLA 99.9%
- Soporte 24/7

#### Modelo de Suscripción SaaS
**Cloud Basic - $49/mes por local**
- Dashboard web
- Almacenamiento 30 días
- Alertas por email
- Soporte por ticket

**Cloud Professional - $99/mes por local**
- Dashboard avanzado
- Almacenamiento 90 días
- Alertas multi-canal
- API access
- Reportes personalizados

**Cloud Enterprise - $199/mes por local**
- Dashboard white-label
- Almacenamiento ilimitado
- Integración completa
- Análisis predictivo
- Soporte dedicado

### Ventajas Competitivas Cloud

1. **Escalabilidad Infinita**: Crece con el cliente sin límites de hardware
2. **Actualizaciones Automáticas**: Nuevas funciones sin intervención técnica
3. **Monitoreo 24/7**: Detección proactiva de problemas
4. **Análisis Centralizado**: Insights de múltiples locales
5. **Backup Automático**: Datos seguros en la nube
6. **Acceso Global**: Dashboard accesible desde cualquier lugar

## 4. IMPLEMENTACIÓN TÉCNICA DETALLADA

### Paso a Paso para Implementar

#### Semana 1: Setup Inicial Google Cloud
```bash
# Día 1-2: Configuración del proyecto
gcloud projects create renni-detection-system
gcloud config set project renni-detection-system

# Día 3-4: Configuración de servicios base
gcloud services enable run.googleapis.com firestore.googleapis.com storage.googleapis.com

# Día 5: Testing inicial
gcloud run deploy hello --image gcr.io/cloudrun/hello --platform managed --region us-central1
```

#### Semana 2: Base de Datos y Storage
```bash
# Configurar Firestore
gcloud firestore databases create --region=us-central1

# Crear buckets de almacenamiento
gsutil mb gs://renni-models-prod
gsutil mb gs://renni-video-captures
gsutil mb gs://renni-client-data
```

#### Semana 3-4: Desarrollo Dashboard Cloud
```javascript
// Migrar dashboard existente a Cloud Run
// Integrar con Firestore
// Implementar autenticación
// Crear APIs REST
```

#### Semana 5-6: Adaptación Edge
```python
# Modificar código Raspberry Pi para integración cloud
# Implementar envío de eventos a Firestore
# Configurar descarga automática de modelos
# Testing de conectividad
```

#### Semana 7-8: Automatización
```yaml
# Configurar CI/CD con Cloud Build
# Crear scripts de instalación automatizada
# Implementar monitoreo y alertas
# Testing end-to-end
```

#### Semana 9-10: Portal Comercial
```javascript
// Desarrollar portal de partners
// Sistema de generación de instalaciones
// Dashboard de ventas y métricas
// Documentación comercial
```

## 5. COSTOS Y PROYECCIONES

### Costos Google Cloud (Mensual)
- **Cloud Run**: $50-200 (según tráfico)
- **Firestore**: $100-500 (según datos)
- **Cloud Storage**: $50-200 (según almacenamiento)
- **Cloud Monitoring**: $20-100
- **Networking**: $30-150
- **Total mensual**: $250-1,150

### Proyección de Ingresos Cloud
**Año 1:**
- 50 clientes × $1,500 promedio = $75,000 (hardware)
- 50 clientes × $75/mes × 12 = $45,000 (SaaS)
- **Total Año 1**: $120,000

**Año 2:**
- 150 clientes × $1,500 promedio = $225,000 (hardware)
- 150 clientes × $75/mes × 12 = $135,000 (SaaS)
- **Total Año 2**: $360,000

**Año 3:**
- 300 clientes × $1,500 promedio = $450,000 (hardware)
- 300 clientes × $75/mes × 12 = $270,000 (SaaS)
- **Total Año 3**: $720,000

### ROI y Métricas
- **Margen bruto**: 70-80%
- **CAC (Customer Acquisition Cost)**: $200-400
- **LTV (Lifetime Value)**: $3,000-8,000
- **Churn rate objetivo**: <5% anual
- **Break-even**: Mes 18

## 6. PLAN DE EJECUCIÓN INMEDIATA

### Próximos 30 Días
1. **Días 1-5**: Setup Google Cloud Project y servicios básicos
2. **Días 6-15**: Migrar dashboard a Cloud Run
3. **Días 16-25**: Adaptar código edge para integración cloud
4. **Días 26-30**: Testing y validación con cliente piloto

### Próximos 90 Días
1. **Mes 1**: Infraestructura base y migración
2. **Mes 2**: Desarrollo de funcionalidades cloud
3. **Mes 3**: Portal comercial y automatización

### Próximos 6 Meses
1. **Meses 1-2**: Desarrollo técnico
2. **Meses 3-4**: Testing y refinamiento
3. **Meses 5-6**: Lanzamiento comercial y primeros clientes

## CONCLUSIÓN

La migración a Google Cloud Platform transformará Renni de un producto local a una plataforma SaaS escalable. Esta estrategia permite:

1. **Crecimiento exponencial** sin limitaciones de hardware
2. **Ingresos recurrentes** a través del modelo SaaS
3. **Operaciones automatizadas** que reducen costos
4. **Experiencia superior** para clientes y partners
5. **Ventaja competitiva** sostenible en el mercado

El plan propuesto es técnicamente viable, comercialmente atractivo y financieramente rentable, posicionando a Renni como líder en detección de anomalías retail con tecnología cloud.
