from ultralytics import YOLO

# Cargar el modelo
model = YOLO('models/model_480_80_12n_140825_ncnn_model')

# Ver las clases
print("Clases del modelo:")
print(model.names)
print(f"\nTotal de clases: {len(model.names)}")