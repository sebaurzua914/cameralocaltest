# Guía de Implementación Paso a Paso - Sistema Renni Cloud

## RESUMEN EJECUTIVO

Esta guía proporciona instrucciones detalladas para implementar el sistema Renni con Google Cloud Platform, transformándolo de una solución local a una plataforma SaaS escalable. El proceso está diseñado para completarse en 10 semanas con un equipo mínimo.

## PRERREQUISITOS

### Herramientas Necesarias
- **Google Cloud SDK**: `gcloud` CLI instalado y configurado
- **Docker**: Para containerización de aplicaciones
- **Git**: Control de versiones
- **Node.js 18+**: Para el dashboard
- **Python 3.9+**: Para la API y edge computing
- **Cuenta Google Cloud**: Con facturación habilitada

### Conocimientos Técnicos
- Experiencia básica con Google Cloud Platform
- Conocimientos de Docker y containerización
- Familiaridad con APIs REST
- Conceptos básicos de CI/CD

## FASE 1: CONFIGURACIÓN INICIAL (Semana 1)

### Día 1-2: Setup de Google Cloud Project

#### Paso 1.1: Instalar Google Cloud SDK
```bash
# macOS
brew install google-cloud-sdk

# Linux
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Windows
# Descargar desde: https://cloud.google.com/sdk/docs/install
```

#### Paso 1.2: Autenticación y Configuración
```bash
# Autenticar con Google Cloud
gcloud auth login

# Listar proyectos existentes
gcloud projects list

# Configurar proyecto por defecto (opcional)
gcloud config set project YOUR_PROJECT_ID
```

#### Paso 1.3: Ejecutar Script de Configuración
```bash
# Clonar el repositorio
git clone https://github.com/JesusMaster/camera-renni.git
cd camera-renni

# Hacer ejecutable el script
chmod +x cloud/setup_gcp.sh

# Ejecutar configuración (reemplazar con tu billing account)
./cloud/setup_gcp.sh \
  --project-id=renni-detection-system \
  --region=us-central1 \
  --billing-account=YOUR_BILLING_ACCOUNT_ID
```

**Resultado esperado:**
- Proyecto Google Cloud creado
- APIs habilitadas
- Firestore configurado
- Cloud Storage buckets creados
- Pub/Sub topics y suscripciones
- Service accounts con permisos

### Día 3-4: Configuración de Secretos

#### Paso 1.4: Actualizar Secretos en Secret Manager
```bash
# Configurar Redis URL (usar tu Redis Cloud existente)
echo "redis://default:b6j83vRTYzLGcO9a29z1bPgbhpk7VVTn@redis-15798.c273.us-east-1-2.ec2.redns.redis-cloud.com:15798" | \
gcloud secrets versions add redis-url --data-file=-

# Generar API key para autenticación
API_KEY=$(openssl rand -hex 32)
echo $API_KEY | gcloud secrets versions add api-key --data-file=-
echo "API Key generada: $API_KEY" # Guardar para uso posterior

# Configurar webhook secret
WEBHOOK_SECRET=$(openssl rand -hex 16)
echo $WEBHOOK_SECRET | gcloud secrets versions add webhook-secret --data-file=-
```

### Día 5: Verificación y Testing

#### Paso 1.5: Verificar Configuración
```bash
# Verificar que todos los servicios estén habilitados
gcloud services list --enabled

# Verificar Firestore
gcloud firestore databases describe --region=us-central1

# Verificar buckets de Storage
gsutil ls

# Verificar topics de Pub/Sub
gcloud pubsub topics list
```

## FASE 2: DESARROLLO Y DESPLIEGUE DE API (Semana 2)

### Día 1-3: Preparar API para Cloud Run

#### Paso 2.1: Crear Dockerfile para API
```dockerfile
# cloud/api/Dockerfile
FROM python:3.9-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY . .

# Exponer puerto
EXPOSE 8080

# Comando de inicio
CMD ["python", "app.py"]
```

#### Paso 2.2: Crear requirements.txt para API
```txt
# cloud/api/requirements.txt
Flask==2.3.3
Flask-CORS==4.0.0
google-cloud-firestore==2.13.1
google-cloud-pubsub==2.18.4
google-cloud-storage==2.10.0
google-cloud-secret-manager==2.16.4
redis==5.0.1
PyJWT==2.8.0
gunicorn==21.2.0
```

#### Paso 2.3: Desplegar API a Cloud Run
```bash
# Navegar al directorio de la API
cd cloud/api

# Build y deploy en un solo comando
gcloud run deploy renni-api \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 512Mi \
  --cpu 1 \
  --max-instances 20 \
  --set-env-vars GOOGLE_CLOUD_PROJECT=renni-detection-system

# Obtener URL del servicio
gcloud run services describe renni-api \
  --platform managed \
  --region us-central1 \
  --format 'value(status.url)'
```

### Día 4-5: Testing de API

#### Paso 2.4: Probar Endpoints de API
```bash
# Obtener API URL
API_URL=$(gcloud run services describe renni-api --platform managed --region us-central1 --format 'value(status.url)')

# Test health check
curl $API_URL/health

# Test con API key (reemplazar con tu API key)
API_KEY="tu_api_key_aqui"

# Test crear evento
curl -X POST $API_URL/api/events \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "client_id": "test_client_001",
    "event_type": "caja_abierta",
    "timestamp": "'$(date -Iseconds)'",
    "confidence": 0.85,
    "location": "zona_1"
  }'

# Test obtener configuración
curl $API_URL/api/clients/test_client_001/config \
  -H "X-API-Key: $API_KEY"
```

## FASE 3: MIGRACIÓN DEL DASHBOARD (Semana 3)

### Día 1-2: Adaptar Dashboard para Cloud

#### Paso 3.1: Modificar Dashboard para usar API Cloud
```javascript
// dashboard-renni/public/js/cloud-config.js
const CLOUD_CONFIG = {
    API_BASE_URL: 'https://renni-api-HASH-uc.a.run.app',
    API_KEY: 'tu_api_key_aqui', // En producción, usar variables de entorno
    WEBSOCKET_URL: null, // Se configurará más tarde
    FEATURES: {
        REAL_TIME_UPDATES: true,
        MULTI_CLIENT: true,
        CLOUD_STORAGE: true
    }
};

// Función para hacer requests autenticados
async function apiRequest(endpoint, options = {}) {
    const url = `${CLOUD_CONFIG.API_BASE_URL}${endpoint}`;
    const headers = {
        'Content-Type': 'application/json',
        'X-API-Key': CLOUD_CONFIG.API_KEY,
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
```

#### Paso 3.2: Actualizar Dashboard JavaScript
```javascript
// dashboard-renni/public/js/dashboard-cloud.js
class CloudDashboard {
    constructor(clientId) {
        this.clientId = clientId;
        this.events = [];
        this.config = null;
        this.init();
    }
    
    async init() {
        await this.loadConfig();
        await this.loadEvents();
        this.setupRealTimeUpdates();
        this.render();
    }
    
    async loadConfig() {
        try {
            this.config = await apiRequest(`/api/clients/${this.clientId}/config`);
            console.log('Configuración cargada:', this.config);
        } catch (error) {
            console.error('Error cargando configuración:', error);
        }
    }
    
    async loadEvents(limit = 50) {
        try {
            const response = await apiRequest(
                `/api/clients/${this.clientId}/events?limit=${limit}`
            );
            this.events = response.events;
            console.log(`${this.events.length} eventos cargados`);
        } catch (error) {
            console.error('Error cargando eventos:', error);
        }
    }
    
    async updateConfig(updates) {
        try {
            await apiRequest(`/api/clients/${this.clientId}/config`, {
                method: 'PUT',
                body: JSON.stringify(updates)
            });
            await this.loadConfig();
            this.render();
        } catch (error) {
            console.error('Error actualizando configuración:', error);
        }
    }
    
    setupRealTimeUpdates() {
        // Polling cada 30 segundos para actualizaciones
        setInterval(async () => {
            await this.loadEvents(10); // Cargar últimos 10 eventos
            this.updateEventsList();
        }, 30000);
    }
    
    render() {
        this.renderConfig();
        this.renderEvents();
        this.renderStats();
    }
    
    renderConfig() {
        const configContainer = document.getElementById('config-container');
        if (!configContainer || !this.config) return;
        
        configContainer.innerHTML = `
            <div class="config-section">
                <h3>Configuración del Cliente</h3>
                <div class="config-item">
                    <label>Umbral de Confianza:</label>
                    <input type="range" 
                           min="0.1" max="1.0" step="0.05" 
                           value="${this.config.confidence_threshold}"
                           onchange="dashboard.updateConfig({confidence_threshold: parseFloat(this.value)})">
                    <span>${this.config.confidence_threshold}</span>
                </div>
                <div class="config-item">
                    <label>Notificaciones por Email:</label>
                    <input type="checkbox" 
                           ${this.config.alert_settings.email_notifications ? 'checked' : ''}
                           onchange="dashboard.updateConfig({alert_settings: {...dashboard.config.alert_settings, email_notifications: this.checked}})">
                </div>
            </div>
        `;
    }
    
    renderEvents() {
        const eventsContainer = document.getElementById('events-container');
        if (!eventsContainer) return;
        
        const eventsHtml = this.events.map(event => `
            <div class="event-card ${event.event_type}">
                <div class="event-header">
                    <span class="event-type">${event.event_type}</span>
                    <span class="event-time">${new Date(event.timestamp).toLocaleString()}</span>
                </div>
                <div class="event-details">
                    <p>Confianza: ${(event.confidence * 100).toFixed(1)}%</p>
                    <p>Ubicación: ${event.location || 'N/A'}</p>
                </div>
            </div>
        `).join('');
        
        eventsContainer.innerHTML = eventsHtml;
    }
    
    renderStats() {
        const statsContainer = document.getElementById('stats-container');
        if (!statsContainer) return;
        
        const today = new Date();
        const todayEvents = this.events.filter(event => {
            const eventDate = new Date(event.timestamp);
            return eventDate.toDateString() === today.toDateString();
        });
        
        const eventTypes = {};
        todayEvents.forEach(event => {
            eventTypes[event.event_type] = (eventTypes[event.event_type] || 0) + 1;
        });
        
        statsContainer.innerHTML = `
            <div class="stats-section">
                <h3>Estadísticas de Hoy</h3>
                <div class="stat-item">
                    <span class="stat-label">Total de Eventos:</span>
                    <span class="stat-value">${todayEvents.length}</span>
                </div>
                ${Object.entries(eventTypes).map(([type, count]) => `
                    <div class="stat-item">
                        <span class="stat-label">${type}:</span>
                        <span class="stat-value">${count}</span>
                    </div>
                `).join('')}
            </div>
        `;
    }
    
    updateEventsList() {
        this.renderEvents();
        this.renderStats();
    }
}

// Inicializar dashboard cuando se carga la página
document.addEventListener('DOMContentLoaded', () => {
    const clientId = new URLSearchParams(window.location.search).get('client_id') || 'demo_client';
    window.dashboard = new CloudDashboard(clientId);
});
```

### Día 3-4: Crear Dockerfile para Dashboard

#### Paso 3.3: Dockerfile para Dashboard
```dockerfile
# dashboard-renni/Dockerfile
FROM node:18-alpine

WORKDIR /app

# Copiar package files
COPY package*.json ./

# Instalar dependencias
RUN npm ci --only=production

# Copiar código fuente
COPY . .

# Crear usuario no-root
RUN addgroup -g 1001 -S nodejs
RUN adduser -S nextjs -u 1001

# Cambiar ownership
RUN chown -R nextjs:nodejs /app
USER nextjs

# Exponer puerto
EXPOSE 3000

# Comando de inicio
CMD ["npm", "start"]
```

#### Paso 3.4: Actualizar package.json
```json
{
  "name": "renni-dashboard-cloud",
  "version": "2.0.0",
  "description": "Renni Cloud Dashboard",
  "main": "server.js",
  "scripts": {
    "start": "node server.js",
    "dev": "nodemon server.js",
    "build": "echo 'Build completed'",
    "test": "echo 'No tests specified'"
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
```

### Día 5: Desplegar Dashboard

#### Paso 3.5: Desplegar Dashboard a Cloud Run
```bash
# Navegar al directorio del dashboard
cd dashboard-renni

# Desplegar
gcloud run deploy renni-dashboard \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --max-instances 10

# Obtener URL
DASHBOARD_URL=$(gcloud run services describe renni-dashboard --platform managed --region us-central1 --format 'value(status.url)')
echo "Dashboard disponible en: $DASHBOARD_URL"
```

## FASE 4: INTEGRACIÓN EDGE-CLOUD (Semana 4)

### Día 1-3: Modificar Código Edge

#### Paso 4.1: Crear Integración Cloud en Raspberry Pi
```python
# src/cloud_integration.py
import os
import json
import requests
import logging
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
        
    def send_event(self, event_data: Dict[str, Any]) -> bool:
        """Enviar evento de anomalía al cloud"""
        try:
            # Enriquecer evento con información del cliente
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
                logger.info(f"Evento enviado exitosamente: {event_data.get('event_type')}")
                return True
            else:
                logger.error(f"Error enviando evento: {response.status_code} - {response.text}")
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
            
            return response.status_code == 200
            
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
    
    def update_config(self, config_updates: Dict[str, Any]) -> bool:
        """Actualizar configuración en el cloud"""
        try:
            response = self.session.put(
                f"{self.api_endpoint}/api/clients/{self.client_id}/config",
                json=config_updates,
                timeout=10
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Error actualizando configuración: {e}")
            return False
```

#### Paso 4.2: Modificar Transaction Manager para Cloud
```python
# Modificar src/transaction_manager.py para integrar cloud
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from cloud_integration import RenniCloudIntegration

class CloudTransactionManager:
    def __init__(self, model_names, config, detector):
        # Inicialización existente...
        self.model_names = model_names
        self.config = config
        self.detector = detector
        
        # Integración cloud
        self.cloud_integration = None
        self._setup_cloud_integration()
    
    def _setup_cloud_integration(self):
        """Configurar integración con cloud"""
        try:
            client_id = getattr(self.config, 'CLIENT_ID', None)
            api_endpoint = getattr(self.config, 'CLOUD_API_ENDPOINT', None)
            api_key = getattr(self.config, 'CLOUD_API_KEY', None)
            
            if client_id and api_endpoint and api_key:
                self.cloud_integration = RenniCloudIntegration(
                    client_id=client_id,
                    api_endpoint=api_endpoint,
                    api_key=api_key
                )
                print(f"✓ Integración cloud configurada para cliente: {client_id}")
            else:
                print("⚠️  Integración cloud no configurada - funcionando en modo local")
                
        except Exception as e:
            print(f"Error configurando integración cloud: {e}")
    
    def _send_event_to_cloud(self, event_type: str, details: dict):
        """Enviar evento al cloud"""
        if not self.cloud_integration:
            return
        
        event_data = {
            'event_type': event_type,
            'details': details,
            'confidence': details.get('confidence', 0.0),
            'location': details.get('zone', 'unknown')
        }
        
        # Enviar de forma asíncrona para no bloquear el procesamiento
        import threading
        thread = threading.Thread(
            target=self.cloud_integration.send_event,
            args=(event_data,)
        )
        thread.daemon = True
        thread.start()
    
    def handle_cash_register_opened(self, detection_data):
        """Manejar evento de caja abierta"""
        # Lógica existente...
        
        # Enviar al cloud
        self._send_event_to_cloud('caja_abierta', {
            'confidence': detection_data.get('confidence', 0.0),
            'zone': detection_data.get('zone', 'main'),
            'timestamp': datetime.now().isoformat()
        })
    
    def handle_receipt_delivered(self, detection_data):
        """Manejar evento de entrega de boleta"""
        # Lógica existente...
        
        # Enviar al cloud
        self._send_event_to_cloud('entrega_boleta', {
            'confidence': detection_data.get('confidence', 0.0),
            'zone': detection_data.get('zone', 'main'),
            'timestamp': datetime.now().isoformat()
        })
```

### Día 4-5: Configuración Edge para Cloud

#### Paso 4.3: Crear Configuración Cloud para Edge
```python
# src/config_cloud.py
import os
from src.config import Config

class CloudConfig(Config):
    # Configuración cloud
    CLIENT_ID = os.getenv('RENNI_CLIENT_ID', 'demo_client_001')
    CLOUD_API_ENDPOINT = os.getenv('RENNI_API_ENDPOINT', 'https://renni-api-HASH-uc.a.run.app')
    CLOUD_API_KEY = os.getenv('RENNI_API_KEY', 'your_api_key_here')
    
    # Configuración de health checks
    HEALTH_CHECK_INTERVAL = 300  # 5 minutos
    CONFIG_SYNC_INTERVAL = 600   # 10 minutos
    
    # Configuración de retry
    MAX_RETRY_ATTEMPTS = 3
    RETRY_DELAY = 5  # segundos
    
    # Configuración local (fallback)
    ENABLE_LOCAL_FALLBACK = True
    LOCAL_STORAGE_PATH = '/tmp/renni_cache'
```

#### Paso 4.4: Script de Instalación Edge
