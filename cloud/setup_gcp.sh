#!/bin/bash
# setup_gcp.sh
# Script para configurar Google Cloud Platform para Renni

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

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

info() {
    echo -e "${BLUE}[INFO] $1${NC}"
}

# Configuración por defecto
PROJECT_ID="renni-detection-system"
REGION="us-central1"
BILLING_ACCOUNT=""

# Parsear argumentos
while [[ $# -gt 0 ]]; do
  case $1 in
    --project-id=*)
      PROJECT_ID="${1#*=}"
      shift
      ;;
    --region=*)
      REGION="${1#*=}"
      shift
      ;;
    --billing-account=*)
      BILLING_ACCOUNT="${1#*=}"
      shift
      ;;
    *)
      echo "Argumento desconocido: $1"
      exit 1
      ;;
  esac
done

log "=== Configuración de Google Cloud Platform para Renni ==="
log "Proyecto: $PROJECT_ID"
log "Región: $REGION"

# Verificar que gcloud esté instalado
if ! command -v gcloud &> /dev/null; then
    error "Google Cloud SDK no está instalado. Instálalo desde: https://cloud.google.com/sdk/docs/install"
fi

# Verificar autenticación
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q .; then
    log "Iniciando autenticación con Google Cloud..."
    gcloud auth login
fi

# 1. Crear proyecto
log "Creando proyecto Google Cloud..."
if gcloud projects describe $PROJECT_ID &>/dev/null; then
    warning "El proyecto $PROJECT_ID ya existe"
else
    gcloud projects create $PROJECT_ID --name="Renni Detection System"
    log "✓ Proyecto creado: $PROJECT_ID"
fi

# Configurar proyecto activo
gcloud config set project $PROJECT_ID

# 2. Configurar facturación (si se proporciona)
if [ ! -z "$BILLING_ACCOUNT" ]; then
    log "Configurando facturación..."
    gcloud billing projects link $PROJECT_ID --billing-account=$BILLING_ACCOUNT
    log "✓ Facturación configurada"
else
    warning "No se proporcionó cuenta de facturación. Configúrala manualmente en la consola."
fi

# 3. Habilitar APIs necesarias
log "Habilitando APIs de Google Cloud..."
gcloud services enable \
  run.googleapis.com \
  firestore.googleapis.com \
  storage.googleapis.com \
  pubsub.googleapis.com \
  monitoring.googleapis.com \
  cloudbuild.googleapis.com \
  aiplatform.googleapis.com \
  containerregistry.googleapis.com \
  secretmanager.googleapis.com \
  logging.googleapis.com

log "✓ APIs habilitadas"

# 4. Configurar Firestore
log "Configurando Firestore..."
if ! gcloud firestore databases describe --region=$REGION &>/dev/null; then
    gcloud firestore databases create --region=$REGION
    log "✓ Base de datos Firestore creada"
else
    warning "Firestore ya está configurado"
fi

# Crear índices compuestos
log "Creando índices de Firestore..."
cat > firestore_indexes.json << EOF
{
  "indexes": [
    {
      "collectionGroup": "events",
      "queryScope": "COLLECTION",
      "fields": [
        {"fieldPath": "client_id", "order": "ASCENDING"},
        {"fieldPath": "timestamp", "order": "DESCENDING"}
      ]
    },
    {
      "collectionGroup": "events",
      "queryScope": "COLLECTION",
      "fields": [
        {"fieldPath": "client_id", "order": "ASCENDING"},
        {"fieldPath": "event_type", "order": "ASCENDING"},
        {"fieldPath": "timestamp", "order": "DESCENDING"}
      ]
    },
    {
      "collectionGroup": "clients",
      "queryScope": "COLLECTION",
      "fields": [
        {"fieldPath": "status", "order": "ASCENDING"},
        {"fieldPath": "last_seen", "order": "DESCENDING"}
      ]
    }
  ]
}
EOF

gcloud firestore indexes composite create --file=firestore_indexes.json
log "✓ Índices de Firestore creados"

# 5. Configurar Cloud Storage
log "Configurando Cloud Storage..."

# Crear buckets
BUCKETS=(
    "renni-models-storage"
    "renni-video-captures"
    "renni-client-configs"
    "renni-backups"
)

for bucket in "${BUCKETS[@]}"; do
    FULL_BUCKET_NAME="${bucket}-${PROJECT_ID}"
    if gsutil ls gs://$FULL_BUCKET_NAME &>/dev/null; then
        warning "Bucket $FULL_BUCKET_NAME ya existe"
    else
        gsutil mb -l $REGION gs://$FULL_BUCKET_NAME
        log "✓ Bucket creado: $FULL_BUCKET_NAME"
    fi
done

# Configurar lifecycle para video captures (eliminar después de 90 días)
cat > lifecycle.json << EOF
{
  "lifecycle": {
    "rule": [
      {
        "action": {"type": "Delete"},
        "condition": {"age": 90}
      }
    ]
  }
}
EOF

gsutil lifecycle set lifecycle.json gs://renni-video-captures-${PROJECT_ID}
log "✓ Lifecycle configurado para video captures"

# 6. Configurar Pub/Sub
log "Configurando Pub/Sub..."

TOPICS=(
    "anomaly-events"
    "system-health"
    "client-updates"
    "model-updates"
)

for topic in "${TOPICS[@]}"; do
    if gcloud pubsub topics describe $topic &>/dev/null; then
        warning "Topic $topic ya existe"
    else
        gcloud pubsub topics create $topic
        log "✓ Topic creado: $topic"
    fi
done

# Crear suscripciones
SUBSCRIPTIONS=(
    "dashboard-events:anomaly-events"
    "health-monitoring:system-health"
    "client-notifications:client-updates"
    "model-deployment:model-updates"
)

for sub in "${SUBSCRIPTIONS[@]}"; do
    SUB_NAME=$(echo $sub | cut -d: -f1)
    TOPIC_NAME=$(echo $sub | cut -d: -f2)
    
    if gcloud pubsub subscriptions describe $SUB_NAME &>/dev/null; then
        warning "Suscripción $SUB_NAME ya existe"
    else
        gcloud pubsub subscriptions create $SUB_NAME --topic=$TOPIC_NAME
        log "✓ Suscripción creada: $SUB_NAME"
    fi
done

# 7. Crear Service Accounts
log "Creando Service Accounts..."

SERVICE_ACCOUNTS=(
    "renni-edge:Renni Edge Device Service Account"
    "renni-dashboard:Renni Dashboard Service Account"
    "renni-api:Renni API Service Account"
)

for sa in "${SERVICE_ACCOUNTS[@]}"; do
    SA_NAME=$(echo $sa | cut -d: -f1)
    SA_DISPLAY=$(echo $sa | cut -d: -f2)
    
    if gcloud iam service-accounts describe ${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com &>/dev/null; then
        warning "Service Account $SA_NAME ya existe"
    else
        gcloud iam service-accounts create $SA_NAME \
            --display-name="$SA_DISPLAY"
        log "✓ Service Account creado: $SA_NAME"
    fi
done

# Asignar roles a service accounts
log "Asignando roles a Service Accounts..."

# Renni Edge - permisos para enviar datos y descargar modelos
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:renni-edge@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/firestore.user"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:renni-edge@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/storage.objectViewer"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:renni-edge@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/pubsub.publisher"

# Renni Dashboard - permisos para leer datos
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:renni-dashboard@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/firestore.user"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:renni-dashboard@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/pubsub.subscriber"

# Renni API - permisos completos
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:renni-api@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/firestore.user"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:renni-api@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/storage.admin"

gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:renni-api@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role="roles/pubsub.admin"

log "✓ Roles asignados"

# 8. Configurar Secret Manager
log "Configurando Secret Manager..."

# Crear secretos para configuración sensible
SECRETS=(
    "redis-url"
    "api-key"
    "webhook-secret"
)

for secret in "${SECRETS[@]}"; do
    if gcloud secrets describe $secret &>/dev/null; then
        warning "Secret $secret ya existe"
    else
        echo "PLACEHOLDER_VALUE" | gcloud secrets create $secret --data-file=-
        log "✓ Secret creado: $secret (actualiza el valor manualmente)"
    fi
done

# 9. Configurar Cloud Monitoring
log "Configurando Cloud Monitoring..."

# Crear canal de notificación por email
cat > notification_channel.json << EOF
{
  "type": "email",
  "displayName": "Renni Alerts",
  "description": "Email notifications for Renni system alerts",
  "labels": {
    "email_address": "alerts@renni.com"
  }
}
EOF

# Crear política de alertas
cat > alert_policy.json << EOF
{
  "displayName": "Renni System Health",
  "documentation": {
    "content": "Alert when Renni devices go offline or experience issues"
  },
  "conditions": [
    {
      "displayName": "Device Offline",
      "conditionThreshold": {
        "filter": "resource.type=\"generic_node\" AND metric.type=\"custom.googleapis.com/renni/device_status\"",
        "comparison": "COMPARISON_EQUAL",
        "thresholdValue": 0,
        "duration": "300s"
      }
    }
  ],
  "enabled": true,
  "alertStrategy": {
    "autoClose": "1800s"
  }
}
EOF

log "✓ Configuración de monitoreo preparada"

# 10. Crear configuración de Cloud Build
log "Configurando Cloud Build..."

cat > cloudbuild.yaml << EOF
steps:
  # Build dashboard
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/\$PROJECT_ID/renni-dashboard', './dashboard-renni']
  
  # Push dashboard to Container Registry
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/\$PROJECT_ID/renni-dashboard']
  
  # Deploy dashboard to Cloud Run
  - name: 'gcr.io/cloud-builders/gcloud'
    args: [
      'run', 'deploy', 'renni-dashboard',
      '--image', 'gcr.io/\$PROJECT_ID/renni-dashboard',
      '--platform', 'managed',
      '--region', '$REGION',
      '--allow-unauthenticated',
      '--memory', '1Gi',
      '--cpu', '1',
      '--max-instances', '10'
    ]
  
  # Build API
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/\$PROJECT_ID/renni-api', './cloud/api']
  
  # Push API to Container Registry
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/\$PROJECT_ID/renni-api']
  
  # Deploy API to Cloud Run
  - name: 'gcr.io/cloud-builders/gcloud'
    args: [
      'run', 'deploy', 'renni-api',
      '--image', 'gcr.io/\$PROJECT_ID/renni-api',
      '--platform', 'managed',
      '--region', '$REGION',
      '--allow-unauthenticated',
      '--memory', '512Mi',
      '--cpu', '1',
      '--max-instances', '20'
    ]

substitutions:
  _DEPLOY_REGION: $REGION

options:
  machineType: 'E2_HIGHCPU_8'
  logging: CLOUD_LOGGING_ONLY
EOF

log "✓ Configuración de Cloud Build creada"

# 11. Crear archivo de configuración del proyecto
cat > gcp_config.json << EOF
{
  "project_id": "$PROJECT_ID",
  "region": "$REGION",
  "services": {
    "firestore": {
      "database": "(default)",
      "region": "$REGION"
    },
    "storage": {
      "buckets": {
        "models": "renni-models-storage-$PROJECT_ID",
        "videos": "renni-video-captures-$PROJECT_ID",
        "configs": "renni-client-configs-$PROJECT_ID",
        "backups": "renni-backups-$PROJECT_ID"
      }
    },
    "pubsub": {
      "topics": {
        "anomaly_events": "anomaly-events",
        "system_health": "system-health",
        "client_updates": "client-updates",
        "model_updates": "model-updates"
      }
    },
    "service_accounts": {
      "edge": "renni-edge@$PROJECT_ID.iam.gserviceaccount.com",
      "dashboard": "renni-dashboard@$PROJECT_ID.iam.gserviceaccount.com",
      "api": "renni-api@$PROJECT_ID.iam.gserviceaccount.com"
    }
  },
  "endpoints": {
    "api": "https://renni-api-HASH-uc.a.run.app",
    "dashboard": "https://renni-dashboard-HASH-uc.a.run.app"
  }
}
EOF

log "✓ Configuración del proyecto guardada en gcp_config.json"

# Limpiar archivos temporales
rm -f firestore_indexes.json lifecycle.json notification_channel.json alert_policy.json

log "🎉 ¡Configuración de Google Cloud Platform completada!"
log ""
log "Próximos pasos:"
log "1. Actualiza los valores de los secretos en Secret Manager"
log "2. Configura el canal de notificación por email"
log "3. Ejecuta 'gcloud builds submit' para desplegar los servicios"
log "4. Configura el dominio personalizado para los endpoints"
log ""
log "Archivos generados:"
log "- gcp_config.json: Configuración del proyecto"
log "- cloudbuild.yaml: Configuración de CI/CD"
log ""
log "Dashboard de Google Cloud: https://console.cloud.google.com/home/dashboard?project=$PROJECT_ID"
