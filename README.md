# Sistema de Detección para Cajas Registradoras

Este proyecto es un sistema de visión por computadora diseñado para monitorear las interacciones entre cajeros y clientes en un entorno de punto de venta. Utiliza un modelo de detección de objetos YOLO para analizar un flujo de video en tiempo real, identificar eventos clave y gestionar transacciones.

## Características

- **Detección de Objetos en Tiempo Real:** Utiliza un modelo YOLO para detectar objetos como "caja_abierta" y "entrega_boleta".
- **Gestión de Zonas:** Define zonas de interés en el campo de visión de la cámara para monitorear actividades específicas.
- **Monitoreo de Caja Registradora:** Supervisa el estado de la caja registradora (abierta/cerrada).
- **Gestión de Transacciones:** Realiza un seguimiento del ciclo de vida de una transacción, desde que se abre la caja hasta que se entrega el recibo.
- **Anotación de Video:** Muestra el flujo de video con anotaciones en tiempo real, incluyendo cuadros delimitadores, etiquetas y el estado actual de la transacción.
- **Configuración Flexible:** Permite una fácil configuración de los parámetros de la cámara, el modelo y la aplicación a través de un archivo de configuración.
- **Soporte para Video en Vivo y Archivos:** Puede procesar tanto una transmisión de video en vivo desde una cámara IP como un archivo de video pregrabado.

## Estructura del Proyecto

```
/
├── capture/              # Directorio para guardar capturas de video.
├── models/               # Contiene los modelos de detección de objetos.
├── src/                  # Código fuente de la aplicación.
│   ├── app.py            # Lógica principal y fábrica de la aplicación.
│   ├── camera.py         # Gestiona el flujo de video de la cámara.
│   ├── config.py         # Archivo de configuración.
│   ├── detector.py       # Encapsula el detector de objetos YOLO.
│   ├── display.py        # Se encarga de las anotaciones en los fotogramas.
│   ├── frame_processor.py # Procesa cada fotograma del video.
│   ├── monitor.py        # Monitorea la caja registradora.
│   ├── transaction_manager.py # Gestiona la lógica de las transacciones.
│   └── zones.py          # Gestiona las zonas de detección.
├── videos/               # Directorio para archivos de video de entrada.
├── main.py               # Punto de entrada de la aplicación.
├── README.md
└── requirements.txt      # Dependencias del proyecto.
```

## Instalación

1.  **Clonar el repositorio:**
    ```bash
    git clone git@github.com:JesusMaster/camera-renni.git
    cd camera-renni
    ```

2.  **Crear un entorno virtual (recomendado):**
    ```bash
    python -m venv venv
    source venv/bin/activate  # En Windows, usa `venv\Scripts\activate`
    ```

3.  **Instalar las dependencias:**
    ```bash
    pip install -r requirements.txt
    ```

## Configuración

El comportamiento de la aplicación se puede configurar modificando el archivo `src/config.py`. A continuación se describen las principales opciones de configuración:

-   **`USERNAME`, `PASSWORD`, `IP`, `PORT`, `CHANNEL`:** Credenciales y dirección de la cámara IP.
-   **`MODEL_PATH`:** Ruta al modelo de detección de objetos YOLO.
-   **`CONFIDENCE_THRESHOLD`:** Umbral de confianza para las detecciones.
-   **`CAPTURE_DIR`:** Directorio para guardar las capturas de video.
-   **`CASH_REGISTER_CLASS_NAME`:** Nombre de la clase que representa una caja registradora abierta.
-   **`RECEIPT_CLASS_NAME`:** Nombre de la clase que representa la entrega de un recibo.
-   **`USE_VIDEO_FILE_FOR_CAMERA`:** Poner a `True` para usar un archivo de video en lugar de una cámara en vivo.
-   **`VIDEO_FILE_PATH`:** Ruta al archivo de video que se utilizará si `USE_VIDEO_FILE_FOR_CAMERA` es `True`.
-   **`REDIS_URL`:** URL para la conexión a la base de datos Redis.

## Uso

Para ejecutar la aplicación, simplemente corra el siguiente comando desde el directorio raíz del proyecto:

```bash
python main.py
```

La aplicación se iniciará, se conectará a la fuente de video y comenzará a procesar los fotogramas. Se mostrará una ventana de OpenCV con el video anotado. Para detener la aplicación, presione la tecla 'q'.

## Dependencias

-   torch
-   opencv-python
-   ultralytics
-   supervision[tracker]
-   numpy
-   redis
-   flatbuffers
-   humanfriendly
-   ncnn
-   onnx
-   onnxruntime
-   onnxslim
-   protobuf



epochs = 10

history = model.fit(
    train_generator,
    epochs=epochs,
    validation_data=validation_generator
)

class_indices = train_generator.class_indices
idx_to_class = {v: k for k, v in class_indices.items()}
print(idx_to_class)


{
    0: 'ensalada',
    1: 'hamburguesa',
    2: 'pizza',
    3: 'postre',
    4: 'sushi'
}

from tensorflow.keras.preprocessing import image
import numpy as np
import os
import matplotlib.pyplot as plt

test_images_dir = '/content/drive/MyDrive/datasets/restaurante_platos_test'

test_files = ['test1.jpg', 'test2.jpg', 'test3.jpg', 'test4.jpg', 'test5.jpg']

def preprocess_image(img_path):
    img = image.load_img(img_path, target_size=(img_height, img_width))
    img_array = image.img_to_array(img)
    img_array = img_array / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array

for f in test_files:
    img_path = os.path.join(test_images_dir, f)
    if not os.path.exists(img_path):
        continue

    x = preprocess_image(img_path)
    preds = model.predict(x)
    pred_class_idx = np.argmax(preds[0])
    pred_label = idx_to_class.get(pred_class_idx, 'desconocido')

    print(f"Imagen: {f} -> Predicción: {pred_label}, Probabilidades: {preds[0]}")

    img_show = image.load_img(img_path, target_size=(img_height, img_width))
    plt.imshow(img_show)
    plt.title(f"Predicción: {pred_label}")
    plt.axis('off')
    plt.show()












# APUNTES

# FECHA RECEP FAP
FECHA DE RECEPCION NO SEA ANTES QUE LA DE COSECHA
QUE
ERROR TIENE QUE SER COMERIAL NO EXPORTACION

# REVISION QAS 
NINGUN DATO DEBERIA TENER

# RES FRUTA PROCESO
REVISAR DINAMICA FRUTA PROCESO 
DESPACHOS 
EXISTENCIA 

REVISAR KILOS Y PRODUCTORES EN DINAMICAS Y TIENE QUE COMPARARSE 
NORMALMENTE PUEDE SER EN EXISTENCIAS PQ DEMORAN EN CARGAR INFORMACION 
# DET FRUTA PROCESO
FILTRAR Y PODER COMPARAR KILOS 
EN CADA DINAMICA
Y ACTUALIZAR CONSTANTEMENTE 

# LOTES KILO 0 
QUE NO EXISTAN KILOS BIN CON KILOS EN 0 
EN CASO DE FIN DE TURNO EXISTEN REPORTAR

# RESUMEN COMERCIAL REC CE 

QUE NO EXISTAN DIFERENCIAS EN DESPACHO Y EXISTENCIA

SI HAY DIFERENCIAS ME VOY AL 

# DET COMERCIAL

FILTRAR CODIGO PRODUCTOR CALIDAD Y CODIGO CALIBRE Y BUSCAR LAS DIFERENCIAS

# RESUMEN DE CAJAR
VE VARIEDAD ETIQUETADA
DINAMICAS COMPARTIDAS
COMPARAMOS CCANTIDAD DE CAJAS

SI HAY DIFENCIA 
IR AL DETALLE 
COMPARAR PRODUCTOR DESPACHO CAJA DE 2.5 EQUIVALE A DOS EN CASO DE SER DE 5 

# RESUMEN VARIEDAD REAL

LO MISMO SI HAY DIFERENCIA ES POR TEMAS DE ACTUALIZACION
EN CASO DE DIFERENCIA REVISAR EN DETALLE Y LO MAS PROBABLE ES QUE SEA EN UN PROCESO DE REEMBALAJE 

# RESUMEN DE CAJAS DE CEREZAS DE NUEVAS VARIEDADES

# LOTES COMERCIALES
QUE NO HAYAN LOTES COMERCIALES CON KILOS 0 
# RESUMEN COMERCIAL PK PERO DE PROCESO
ENCONTRAR KILOS DE DIFERENCIAS

# INFORME DE PRODUCCION 

PRIMERA DINAMICA
QUE LOS NUMEROS DE PALLET NO EMPIECEN POR PRUEBA (NO PUEDEN ESTAR MAS DE UN DIA EN EXISTENCIA)
DEBERIAN ESTAR EN ORIGEN PACKING 
ORIGEN = PACKING 
EN LA SEGUNDA DINAMICA
QUE LA CATEGORIA QUE TENGA EL PALLET CORRESPONDA

SI EL PALLET ES CONTRAMUESTRA DEBERIA PARTIR POR 00 

CAT = DIFERENCIA MARTIMA DM
P = PALETIZADORA DE IPLA
C07 =  DEL PDA 
DA = DIFERENCIA AEREA 
CORROBORAR LAS INICIALES

EN LA TERCERA QUE LA CATEGORIA CORRESPONDA AL ENVOP 
VERIFICAR EN EN TABLA DE VALIDACION LOS DATOS DEL ENVOP CON LA CATEGORIA 


EN LA CUARTA DINAMICA 
REVISAR QUE LA CATEGORIA 2 SOLAMENTE TENGA CATEGORIA J Y SOLO TENGA 10P DE ENVOP 
EN CASO DE QUE TE MANDE UN ENVOP DIFERENTE ESTA MALO 

QUINTA DINAMICA

VERIFICAR QUE CADA PALLET TENGA LA CANTIDAD DE CAJAS CORRECTAS DEPENDIENDO DEL ENVOP
PREGUNTAR A PROGRAMACION EN CUALQUIER DATO O VER INSTRUCTIVO Y VER ENVOP O VARIEDAD A LA QUE PERTENECE 

SI HACE MENOS CANTIDAD CONFIRMAR QUE SEA CON ESA CANTIDAD 

LOS SALDOS PUEDEN TENER CUALQUIER CANTIDAD,  PUEDEN PONER UN PALLET CON TIPO DE PALLET SALDO Y SERIA UN ERROR 
EN ESE CASO REPORTAR LA DIFERENCIA

SIGUIENTE DINAMICA
REVISAR QUE SOLO HAYA UNA ETIQUETA PARA UN ENVOP Y UNA PLANILLA 
EN ESE CASO CONFIRMAR CON PROGRAMACION O CUADRATURA

VARIEDAD REAL Y VARIEDAD ETIQUETADA
QUE SEAN IGUALES Y UNA SOLA
ME PERDI 

SIGUIENTE

REVISAR QUE CADA PALLET TENGA SU FECHA DE COSECHA Y SU FECHA DE PACKING 

SIGUIENTE 
REVISAR QUE CADA CATEGORIA PUEDA TENER SU ETIQUETA

SIGUIENTE 

# REVISION DE SALGO
COMPRAR SALDOS QUE ESTAN EN PACKING Y LOS SALDOS QUE ESTAN EN PALETIZAJE 

REVISAR QUE SEA SALDO Y QUE LA CANTIDAD SEA IGUAL A LA DE REPALETIZAJE

POR PALLET 

# AJUSTE PESO

REPORTAR CUANDO SEA DIFERENCIA
CUANDO ES DE UN DIA ANTERIOR O DOS DIAS ANTERIORES REPORTAR 

# LOTE COMERCIAL
QUE EL COD CALIBRE QUE SEA IGUAL AL TIPO DE FRUTA

-
CUANDO HAY LOTES SINIESTRADOS
-

-
FRUTA COMERCIAL DE PROCESO
-
-
CORREGIR INGRESO A PROCESO
-

# FECHA PACKING COSECHA
COMPARA QUE LA FECHA DE COSECHA NO SEA POSTERIOR A LA DE FECHA DE PACKING 
FECHA PACKING = FECHA PROCESO 

# CAMBIOS ATRIBUTOS

CAMBIOS 
NO PUEDEN CAMBIAR LOS KILOS 
EL NUMERO NO PEUDE CAMBIAR 

# DESPACHOS 

# PRODUCTOR CUARENTENADO


# CUADRATURA
REVISAR QUE TODOS LOS PROCESOS DEBEN TENER ESTADO CERRADO
SOLO SI ES DE UN DIA ANTERIOR

QUE EL % DE MERMA NO PUEDE SER MAYOR A UNO

FILTRAR SOLO LAS LINEAS NO LAS MANUALES

# ANTIGUEDAD EXISTENCIA PRUTA PROCESO

NO DEBERIA TENER MAS DE 30 DIAS DE EXISTENCIA
 FRUTA DE MERCADO INTERNO 7 DIAS 

 # FECHA MERCADO INTERNO

 REPORTAR CUANDO SON MAYOR A 7 DIAS 

 # EXISEANCIA DE CAJAS

 QUE TODOS LOS PALLETS TENGAN LA INFORMACION Y NO TENGAN INFORMACION EN BLANCO
 EN CASO DE QUE TENGAN INFORMACION EN BLANCO REPORTAR


 # REPAS

 REVISAR QUE LAS CAJAS QUE ENTRARON EN PALETIZAJE SEAN LAS MISMAS QUE SALGAN EN REPALETIZAJE
 SIEMPRE TIENE QUE ESTAR EN 0 

 EN CASO DE ERROR REPORTAR
 

