#!/usr/bin/env python3
"""
app.py
API Cloud para Renni - Gestión centralizada de eventos y clientes
"""

import os
import json
import logging
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, abort
from flask_cors import CORS
from google.cloud import firestore, pubsub_v1, storage, secretmanager
import redis
from functools import wraps
import jwt
import hashlib
import hmac

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Inicializar Flask
app = Flask(__name__)
CORS(app)

# Inicializar clientes de Google Cloud
db = firestore.Client()
publisher = pubsub_v1.PublisherClient()
subscriber = pubsub_v1.SubscriberClient()
storage_client = storage.Client()
secret_client = secretmanager.SecretManagerServiceClient()

# Configuración
PROJECT_ID = os.getenv('GOOGLE_CLOUD_PROJECT')
REDIS_URL = None
API_KEY = None

def get_secret(secret_name):
    """Obtener secreto de Secret Manager"""
    try:
        name = f"projects/{PROJECT_ID}/secrets/{secret_name}/versions/latest"
        response = secret_client.access_secret_version(request={"name": name})
        return response.payload.data.decode("UTF-8")
    except Exception as e:
        logger.error(f"Error obteniendo secreto {secret_name}: {e}")
        return None

# Cargar configuración desde secretos
try:
    REDIS_URL = get_secret('redis-url')
    API_KEY = get_secret('api-key')
    
    # Inicializar Redis si está disponible
    if REDIS_URL and REDIS_URL != "PLACEHOLDER_VALUE":
        redis_client = redis.from_url(REDIS_URL)
        redis_client.ping()
        logger.info("Conexión Redis establecida")
    else:
        redis_client = None
        logger.warning("Redis no configurado")
        
except Exception as e:
    logger.error(f"Error configurando servicios: {e}")
    redis_client = None

def require_api_key(f):
    """Decorador para requerir API key"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not API_KEY or API_KEY == "PLACEHOLDER_VALUE":
            # En desarrollo, permitir sin API key
            return f(*args, **kwargs)
            
        api_key = request.headers.get('X-API-Key')
        if not api_key or api_key != API_KEY:
            abort(401, description="API key requerida")
        return f(*args, **kwargs)
    return decorated_function

def validate_client_id(client_id):
    """Validar formato de client_id"""
    if not client_id or len(client_id) < 3:
        return False
    return True

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    status = {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'services': {
            'firestore': 'connected',
            'pubsub': 'connected',
            'storage': 'connected',
            'redis': 'connected' if redis_client else 'disconnected'
        }
    }
    
    try:
        # Test Firestore
        db.collection('health').document('test').set({'timestamp': datetime.now()})
        
        # Test Pub/Sub
        topic_path = publisher.topic_path(PROJECT_ID, 'system-health')
        publisher.publish(topic_path, b'health-check')
        
    except Exception as e:
        status['status'] = 'degraded'
        status['error'] = str(e)
        logger.error(f"Health check failed: {e}")
    
    return jsonify(status)

@app.route('/api/events', methods=['POST'])
@require_api_key
def receive_event():
    """Recibir evento de anomalía desde dispositivo edge"""
    try:
        event_data = request.json
        
        # Validar datos requeridos
        required_fields = ['client_id', 'event_type', 'timestamp']
        for field in required_fields:
            if field not in event_data:
                return jsonify({'error': f'Campo requerido: {field}'}), 400
        
        client_id = event_data['client_id']
        if not validate_client_id(client_id):
            return jsonify({'error': 'client_id inválido'}), 400
        
        # Enriquecer evento con metadata
        event_data.update({
            'received_at': datetime.now().isoformat(),
            'source': 'edge_device',
            'processed': False
        })
        
        # Guardar en Firestore
        doc_ref = db.collection('events').document()
        doc_ref.set(event_data)
        event_id = doc_ref.id
        
        # Publicar en Pub/Sub para procesamiento en tiempo real
        topic_path = publisher.topic_path(PROJECT_ID, 'anomaly-events')
        message_data = json.dumps({
            'event_id': event_id,
            'client_id': client_id,
            'event_type': event_data['event_type'],
            'timestamp': event_data['timestamp']
        }).encode()
        
        publisher.publish(topic_path, message_data)
        
        # Actualizar estadísticas del cliente
        client_ref = db.collection('clients').document(client_id)
        client_ref.set({
            'last_event': datetime.now(),
            'total_events': firestore.Increment(1),
            'status': 'active'
        }, merge=True)
        
        # Cache en Redis si está disponible
        if redis_client:
            try:
                cache_key = f"recent_events:{client_id}"
                redis_client.lpush(cache_key, json.dumps(event_data))
                redis_client.ltrim(cache_key, 0, 99)  # Mantener últimos 100
                redis_client.expire(cache_key, 3600)  # Expirar en 1 hora
            except Exception as e:
                logger.warning(f"Error cacheando en Redis: {e}")
        
        logger.info(f"Evento recibido de {client_id}: {event_data['event_type']}")
        
        return jsonify({
            'status': 'success',
            'event_id': event_id,
            'message': 'Evento procesado correctamente'
        })
        
    except Exception as e:
        logger.error(f"Error procesando evento: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.route('/api/health/<client_id>', methods=['POST'])
@require_api_key
def receive_health(client_id):
    """Recibir estado de salud de dispositivo edge"""
    try:
        if not validate_client_id(client_id):
            return jsonify({'error': 'client_id inválido'}), 400
        
        health_data = request.json
        health_data.update({
            'client_id': client_id,
            'received_at': datetime.now().isoformat()
        })
        
        # Actualizar estado en Firestore
        doc_ref = db.collection('clients').document(client_id)
        doc_ref.set({
            'health': health_data,
            'last_seen': datetime.now(),
            'status': 'online' if health_data.get('healthy', False) else 'warning'
        }, merge=True)
        
        # Publicar en Pub/Sub para monitoreo
        topic_path = publisher.topic_path(PROJECT_ID, 'system-health')
        message_data = json.dumps(health_data).encode()
        publisher.publish(topic_path, message_data)
        
        logger.info(f"Health status recibido de {client_id}")
        
        return jsonify({'status': 'success'})
        
    except Exception as e:
        logger.error(f"Error procesando health status: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.route('/api/clients/<client_id>/events', methods=['GET'])
@require_api_key
def get_client_events(client_id):
    """Obtener eventos de un cliente específico"""
    try:
        if not validate_client_id(client_id):
            return jsonify({'error': 'client_id inválido'}), 400
        
        # Parámetros de consulta
        limit = min(int(request.args.get('limit', 50)), 1000)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        event_type = request.args.get('event_type')
        
        # Construir consulta
        query = db.collection('events').where('client_id', '==', client_id)
        
        if event_type:
            query = query.where('event_type', '==', event_type)
        
        if start_date:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            query = query.where('timestamp', '>=', start_dt)
        
        if end_date:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            query = query.where('timestamp', '<=', end_dt)
        
        # Ordenar por timestamp descendente
        query = query.order_by('timestamp', direction=firestore.Query.DESCENDING)
        query = query.limit(limit)
        
        # Ejecutar consulta
        docs = query.stream()
        events = []
        
        for doc in docs:
            event_data = doc.to_dict()
            event_data['id'] = doc.id
            events.append(event_data)
        
        return jsonify({
            'events': events,
            'count': len(events),
            'client_id': client_id
        })
        
    except Exception as e:
        logger.error(f"Error obteniendo eventos: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.route('/api/clients/<client_id>/config', methods=['GET'])
@require_api_key
def get_client_config(client_id):
    """Obtener configuración de un cliente"""
    try:
        if not validate_client_id(client_id):
            return jsonify({'error': 'client_id inválido'}), 400
        
        doc_ref = db.collection('client_configs').document(client_id)
        doc = doc_ref.get()
        
        if doc.exists:
            config = doc.to_dict()
            return jsonify(config)
        else:
            # Crear configuración por defecto
            default_config = {
                'client_id': client_id,
                'confidence_threshold': 0.55,
                'detection_zones': [],
                'alert_settings': {
                    'email_notifications': True,
                    'sms_notifications': False,
                    'webhook_url': None
                },
                'model_version': 'latest',
                'created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat()
            }
            
            doc_ref.set(default_config)
            return jsonify(default_config)
            
    except Exception as e:
        logger.error(f"Error obteniendo configuración: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.route('/api/clients/<client_id>/config', methods=['PUT'])
@require_api_key
def update_client_config(client_id):
    """Actualizar configuración de un cliente"""
    try:
        if not validate_client_id(client_id):
            return jsonify({'error': 'client_id inválido'}), 400
        
        config_updates = request.json
        config_updates['updated_at'] = datetime.now().isoformat()
        
        doc_ref = db.collection('client_configs').document(client_id)
        doc_ref.update(config_updates)
        
        # Notificar al dispositivo edge sobre la actualización
        topic_path = publisher.topic_path(PROJECT_ID, 'client-updates')
        message_data = json.dumps({
            'client_id': client_id,
            'type': 'config_update',
            'timestamp': datetime.now().isoformat()
        }).encode()
        
        publisher.publish(topic_path, message_data)
        
        logger.info(f"Configuración actualizada para {client_id}")
        
        return jsonify({'status': 'success', 'message': 'Configuración actualizada'})
        
    except Exception as e:
        logger.error(f"Error actualizando configuración: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.route('/api/clients', methods=['GET'])
@require_api_key
def list_clients():
    """Listar todos los clientes"""
    try:
        # Parámetros de consulta
        limit = min(int(request.args.get('limit', 100)), 1000)
        status = request.args.get('status')
        
        query = db.collection('clients')
        
        if status:
            query = query.where('status', '==', status)
        
        query = query.order_by('last_seen', direction=firestore.Query.DESCENDING)
        query = query.limit(limit)
        
        docs = query.stream()
        clients = []
        
        for doc in docs:
            client_data = doc.to_dict()
            client_data['client_id'] = doc.id
            clients.append(client_data)
        
        return jsonify({
            'clients': clients,
            'count': len(clients)
        })
        
    except Exception as e:
        logger.error(f"Error listando clientes: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.route('/api/stats/summary', methods=['GET'])
@require_api_key
def get_stats_summary():
    """Obtener resumen de estadísticas del sistema"""
    try:
        # Estadísticas de clientes
        clients_query = db.collection('clients')
        total_clients = len(list(clients_query.stream()))
        
        online_clients = len(list(
            clients_query.where('status', '==', 'online').stream()
        ))
        
        # Estadísticas de eventos (últimas 24 horas)
        yesterday = datetime.now() - timedelta(days=1)
        events_query = db.collection('events').where('timestamp', '>=', yesterday)
        recent_events = list(events_query.stream())
        
        # Agrupar eventos por tipo
        event_types = {}
        for event in recent_events:
            event_data = event.to_dict()
            event_type = event_data.get('event_type', 'unknown')
            event_types[event_type] = event_types.get(event_type, 0) + 1
        
        summary = {
            'timestamp': datetime.now().isoformat(),
            'clients': {
                'total': total_clients,
                'online': online_clients,
                'offline': total_clients - online_clients
            },
            'events': {
                'last_24h': len(recent_events),
                'by_type': event_types
            },
            'system': {
                'status': 'healthy',
                'version': '1.0.0'
            }
        }
        
        return jsonify(summary)
        
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.route('/api/models/latest', methods=['GET'])
@require_api_key
def get_latest_model():
    """Obtener información del modelo más reciente"""
    try:
        bucket = storage_client.bucket(f'renni-models-storage-{PROJECT_ID}')
        
        # Listar modelos disponibles
        blobs = bucket.list_blobs(prefix='models/')
        models = []
        
        for blob in blobs:
            if blob.name.endswith('.zip'):
                models.append({
                    'name': blob.name,
                    'size': blob.size,
                    'updated': blob.updated.isoformat(),
                    'download_url': blob.generate_signed_url(
                        expiration=timedelta(hours=1),
                        method='GET'
                    )
                })
        
        # Ordenar por fecha de actualización
        models.sort(key=lambda x: x['updated'], reverse=True)
        
        return jsonify({
            'latest_model': models[0] if models else None,
            'available_models': models
        })
        
    except Exception as e:
        logger.error(f"Error obteniendo modelos: {e}")
        return jsonify({'error': 'Error interno del servidor'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint no encontrado'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Error interno del servidor'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
