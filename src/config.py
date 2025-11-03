import os

class Config:
    # General settings
    USERNAME = "casa2"
    PASSWORD = "casa2020"
    IP = "192.168.1.83"
    PORT = "554"
    CHANNEL = "3"
    MODEL_PATH = "./models/model_480_80_12n_140825_ncnn_model/"
    CONFIDENCE_THRESHOLD = 0.55
    CAPTURE_INTERVAL = 0.5
    CAPTURE_DIR = "capture"

    # Class names
    CASH_REGISTER_CLASS_NAME = "caja_abierta"
    RECEIPT_CLASS_NAME = "entrega_boleta"

    # Timeouts and grace periods
    CLIENT_EXIT_GRACE_PERIOD_SECONDS = 4.0
    CASHIER_EXIT_GRACE_PERIOD_SECONDS = 4.0
    IDLE_RESET_TIMEOUT_SECONDS = 30.0
    PAYMENT_COOLDOWN_SECONDS = 2.0

    # Tracking and event settings
    LOST_TRACK_BUFFER_SECONDS = 10.0
    MINIMUM_MATCHING_THRESHOLD = 0.8
    MINIMUM_CONSECUTIVE_FRAMES = 10
    EVENT_PERSISTENCE_FRAMES = 30

    # Video source
    USE_VIDEO_FILE_FOR_CAMERA = False
    VIDEO_FILE_PATH = None #"videos/completas/Renni_ch1_main_20250709170000_20250709171816.mp4" #None

    # Display settings from environment variables
    SHOW_ANNOTATIONS = True

    # API settings (reemplaza Redis)
    # IMPORTANTE: Cambia esta URL a la dirección de tu servidor IIS
    # Formato: http://tu-servidor.com/api/camera
    # Ejemplo local: http://localhost/KorexCameraApi/api/camera
    # Ejemplo VPS: http://192.168.1.100/KorexCameraApi/api/camera
    REDIS_URL = "http://localhost/KorexCameraApi/api/camera"  # CAMBIA ESTO A TU URL

    # Configuración antigua de Redis (comentada para referencia)
    # REDIS_URL = "redis://default:b6j83vRTYzLGcO9a29z1bPgbhpk7VVTn@redis-15798.c273.us-east-1-2.ec2.redns.redis-cloud.com:15798"

    # Frame capture settings
    ENABLE_CAPTURE = False
    
    # Anomaly detection settings
    CASH_REGISTER_OPEN_TIMEOUT_SECONDS = 20.0
